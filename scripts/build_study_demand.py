"""Build annual driving profiles calibrated using mobility data only."""
import json, sys, os, hashlib
from pathlib import Path
from contextlib import redirect_stdout, redirect_stderr
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from emob_netz.simbev_inputs import SCENARIOS_DIR, prepare
from emob_netz.simbev_audit import audit_events, restore_omitted_idle
from emob_netz.operating_cases import OPERATING_CASES, SIMBEV_CONFIG

SIMBEV = SIMBEV_CONFIG
DEMAND = OPERATING_CASES["study_demand"]
FLEETS = OPERATING_CASES["fleets"]
STEP_MINUTES = SIMBEV["step_minutes"]
STEP_HOURS = STEP_MINUTES / 60


def generate(label, theta, vehicles, seed=SIMBEV["seed"],
             variant=FLEETS["reference_variant"], work_availability=SIMBEV["work_availability"]):
    config = dict(SIMBEV, seed=seed, work_availability=work_availability)
    path,source=prepare(config,variant,'study_'+label,vehicles,False)
    folder=path.parent.parent
    # The source uses this distribution column as weights rather than a cumulative distribution.
    for file in (folder/'probability'/config['region']).glob('distance_*.csv'):
        frame=pd.read_csv(file)
        weights=frame.distribution.to_numpy(float)
        logw=np.log(np.maximum(weights,DEMAND["minimum_probability_weight"]))+theta*frame.distance.to_numpy(float)/DEMAND["distance_weight_scale_km"]
        frame['distribution']=np.exp(logw-logw.max())
        frame.to_csv(file,index=False)
    sys.path.insert(0,str(source))
    from simbev.simbev_class import SimBEV
    from simbev.car import Car
    original=Car.export
    captured=[]
    def capture(car,directory,model):
        frame=pd.DataFrame(car.output)
        if model is not None:
            # Use the same numeric representation for generation and reproduction.
            event_file = folder / f'full_events_{len(captured):03d}.csv'
            frame.to_csv(event_file, index=False)
            frame = pd.read_csv(event_file)
        if model is not None:(folder/f'full_grid_{len(captured):03d}.json').write_text(json.dumps(car.grid_timeseries_list,default=lambda v:v.item() if hasattr(v,'item') else str(v)))
        start = pd.Timestamp(model.start_date if model is not None else DEMAND["cached_event_start"])
        audit = audit_events(
            frame, origin=start,
            evaluation_start=config["evaluation_start"], evaluation_end=config["evaluation_end_exclusive"],
            capacity_kwh=config["capacity_kwh"], efficiency=config["charging_efficiency"],
            balance_tolerance=config["checks"]["full_history_balance_tolerance_kwh"],
            soc_rounding_allowance=config["checks"]["soc_rounding_allowance"],
            charge_rounding_tolerance=config["checks"]["charge_energy_rounding_tolerance_kwh"],
        )
        full,_=restore_omitted_idle(frame.loc[frame.event_time.gt(0)].reset_index(drop=True),STEP_MINUTES)
        n=int((pd.Timestamp(DEMAND["storage_end_exclusive"])-start)/pd.Timedelta(minutes=STEP_MINUTES))
        drive=np.zeros(n); home=np.zeros(n,dtype=bool); external=np.zeros(n)
        for row in full.itertuples(index=False):
            a,b=int(row.event_start),int(row.event_start+row.event_time)
            b=min(b,n)
            if a>=n or b<=a: continue
            if row.location=='driving':
                drive[a:b]+=max(0,-row.energy_battery)/int(row.event_time)
            elif row.location=='home': home[a:b]=True
        for entry in car.grid_timeseries_list:
            if not str(entry['charging_use_case']).startswith('home'):
                a,b=int(entry['start']),min(n,int(entry['end']))
                external[a:b]+=float(entry['chargepower_timestep'])*STEP_HOURS
        if np.any(home & ((drive>0)|(external>0))) or np.any((drive>0)&(external>0)): raise ValueError('Incompatible states or overlapping charging and driving')
        captured.append((drive,home,external,audit,start))
        return original(car,directory,model) if model is not None else None
    # Recheck the complete source fleet after changing the adapter.
    files=sorted(folder.glob('full_events_*.csv'))
    expected_parameters=dict(theta=theta,vehicles=vehicles,seed=seed,variant=variant,work_availability=work_availability,source_commit=config['source_commit'])
    cache_manifest=folder/'full_events_parameters.json'
    cache_matches=cache_manifest.exists() and json.loads(cache_manifest.read_text())==expected_parameters
    if cache_manifest.exists() and not cache_matches:raise ValueError('Inherited fleet parameters changed')
    if cache_matches and len(files)==vehicles and all((folder/f'full_grid_{i:03d}.json').exists() for i in range(vehicles)):
        from types import SimpleNamespace
        for i,file in enumerate(files):
            capture(SimpleNamespace(output=pd.read_csv(file),grid_timeseries_list=json.loads((folder/f'full_grid_{i:03d}.json').read_text())),None,None)
    else:
        cache_manifest.write_text(json.dumps(expected_parameters,indent=2)+'\n')
        Car.export=capture
    try:
        with (folder/'study_run.log').open('w') as log,redirect_stdout(log),redirect_stderr(log):
            if len(captured)!=vehicles:
                model,cfg=SimBEV.from_config(path);model.setup();model.run_multi()
    finally: Car.export=original
    if len(captured)!=vehicles: raise ValueError('Vehicles are missing')
    out=ROOT/'results/generated/study_demand';out.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(out/f'{label}.npz',drive=np.array([x[0] for x in captured]),home=np.array([x[1] for x in captured]),external=np.array([x[2] for x in captured]),time=pd.date_range(captured[0][4],periods=len(captured[0][0]),freq=pd.Timedelta(minutes=STEP_MINUTES)).to_numpy(dtype='datetime64[m]'))
    km=[x[3]['evaluation_distance_km'] for x in captured]
    result={'label':label,'theta':theta,'seed':seed,'vehicles':vehicles,'variant':variant,'work_availability':work_availability,'median_km':float(np.median(km)),'range_km':[float(min(km)),float(max(km))],'distance_km':km,'archive_sha256':hashlib.sha256((out/f'{label}.npz').read_bytes()).hexdigest()}
    (out/f'{label}.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='distance_km'}),flush=True)
    return result


def build_work_boundary():
    out=ROOT/'results/generated/study_demand'
    with np.load(out/'reference.npz') as z:
        drive=z['drive'];home=z['home'];external=z['external'].copy();clock=z['time']
    origin=pd.Timestamp(clock[0]);work=np.zeros_like(home)
    files=sorted((SCENARIOS_DIR/'study_reference').glob('full_events_*.csv'))
    if len(files)!=FLEETS["vehicle_count"]:raise ValueError('The workplace comparison requires the complete reference driving history')
    for i,file in enumerate(files):
        f=pd.read_csv(file)
        for row in f.loc[f.location.eq('work') & f.event_time.gt(0)].itertuples(index=False):
            a,b=int(row.event_start),min(work.shape[1],int(row.event_start+row.event_time))
            work[i,a:b]=True
    if np.any(work & (home | (drive>0))):raise ValueError('Workplace charging overlaps a trip')
    external[work]=np.maximum(external[work],DEMAND["workplace_offer_kw"] * STEP_HOURS)
    np.savez_compressed(out/'work.npz',drive=drive,home=home,external=external,time=clock)
    meta=json.loads((out/'reference.json').read_text());meta.update(label='work',work_availability=1.,method='Dieselben Referenzfahrten, 11 kW AC-Angebot bei ruhendem Fahrzeug am Arbeitsplatz, begrenzt durch die freie Batteriekapazität',archive_sha256=hashlib.sha256((out/'work.npz').read_bytes()).hexdigest())
    (out/'work.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('Paired workplace charging case created',flush=True)


def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--calibrate',action='store_true');args=p.parse_args()
    out=ROOT/'results/generated/study_demand';out.mkdir(parents=True,exist_ok=True)
    if args.calibrate:
        rows=[]
        coarse = [(f"calibration_{i}", theta) for i, theta in enumerate(DEMAND["calibration_theta"])]
        for label, theta in [*coarse, *DEMAND["calibration_refinements"].items()]:
            rows.append(generate(label,theta,DEMAND["calibration_vehicle_count"]))
        (out/'calibration.json').write_text(json.dumps(rows,indent=2)+'\n')
    else:
        config=json.loads((ROOT/'config/study.json').read_text())
        for c in config['mobility_cases']+json.loads((ROOT/'config/study_extensions.json').read_text())['mobility_cases']:
            file=out/f"{c['label']}.json"
            if file.exists():
                meta=json.loads(file.read_text())
                if meta.get('status')!='input_rejected':
                    archive=out/f"{c['label']}.npz"
                    if hashlib.sha256(archive.read_bytes()).hexdigest()!=meta['archive_sha256'] or meta['theta']!=c['theta'] or meta['seed']!=FLEETS["seeds"][0] or meta['vehicles']!=FLEETS["vehicle_count"]:
                        raise ValueError('Cached demand does not match the configured parameters')
                print('Cached',c['label'],flush=True);continue
            if c['label']=='work':
                build_work_boundary();continue
            try:
                generate(c['label'],c['theta'],FLEETS["vehicle_count"],FLEETS["seeds"][0],
                         c.get('variant',FLEETS["reference_variant"]),c.get('work_availability',SIMBEV["work_availability"]))
            except ValueError:
                # Keep rejecting the known invalid input identified by its checksum.
                # Do not repair or shrink the fleet after the fact.
                expected=json.loads((ROOT/'results/data/demand_source_rejections.json').read_text())[0]
                evidence=ROOT/expected['evidence_events']
                if c['label']!='purpose42' or not evidence.exists() or hashlib.sha256(evidence.read_bytes()).hexdigest()!=expected['failed_raw_sha256']:
                    raise
                file.write_text(json.dumps(expected,indent=2)+'\n')
                print('Confirmed known overlap for purpose 42 and rejected the input',flush=True)
if __name__=='__main__':main()
