"""Extend the uncontrolled analysis and select critical weeks at the same demand."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_study import Grid,C,ROOT,OUT,history,paired_week,bad,summarize
import pandas as pd,numpy as np
from concurrent.futures import ProcessPoolExecutor
from emob_netz.calendar import IncompleteWeekError
from emob_netz.operating_cases import OPERATING_CASES
YEAR=ROOT/'results/generated/year_screen';YEAR.mkdir(parents=True,exist_ok=True)
ANNUAL = OPERATING_CASES["annual_scan"]
FLEETS = OPERATING_CASES["fleets"]
STRESS = OPERATING_CASES["stress_case"]
OMITTED_WEEK_REASON = "Unvollständiger Block oder Woche mit Zeitumstellung"

def scan(label, mobility=None, threshold=FLEETS["start_thresholds"][0], scale=None, reuse=True):
    path=YEAR/f'{label}.json'
    default_scale = STRESS["base_scale"] if label == "base250" else OPERATING_CASES["field_comparison"]["base_scales"][0]
    spec=dict(label=label,mobility=mobility or ('reference' if label=='base250' else label),
              count=FLEETS["vehicle_count"],placement=STRESS["placement"],
              base=scale if scale is not None else default_scale,pv=STRESS["pv_scale"],
              target=FLEETS["start_thresholds"][0],threshold=threshold)
    source=ROOT/f"results/generated/study_demand/{spec['mobility']}.npz"
    if reuse and path.exists():
        cached = json.loads(path.read_text())
        old = cached["critical_spec"]
        matching = all(old.get(k) == v for k, v in spec.items() if k != "label")
        if (not matching or not (YEAR/f'{label}.csv').is_file()
                or cached['demand_sha256'] != hashlib.sha256(source.read_bytes()).hexdigest()):
            raise ValueError('Cached inputs differ. Use a new output directory')
        # Older scans stored the internal exception message in the public report.
        for week in cached["omitted_weeks"]:
            if week["reason"] == "Incomplete block or daylight-saving transition week":
                week["reason"] = OMITTED_WEEK_REASON
        return cached
    grid=Grid(spec)
    with np.load(source) as z:d=z['drive'];h=z['home'];ext=z['external'];clock=pd.DatetimeIndex(z['time'])
    e,p,u=history(d,h,ext,threshold=threshold);rows=[];blocks=[];omitted=[]
    for start in pd.date_range(ANNUAL["first_grid_monday"], ANNUAL["last_grid_monday"], freq='7D'):
        vehicle=start+pd.Timedelta(days=ANNUAL["vehicle_offset_days"])
        try:
            m = paired_week(grid.time, clock, str(start.date()), str(vehicle.date()))
        except IncompleteWeekError:
            omitted.append(dict(grid_start=str(start.date()), reason=OMITTED_WEEK_REASON))
            continue
        block=dict(label=f'critical_{start.date()}',grid_start=str(start.date()),vehicle_start=str(vehicle.date()))
        blocks.append(block)
        for pair in m.itertuples(index=False):
            grid.apply(pair.grid_step);r=grid.solve(p[:,pair.vehicle_step]);r.update(grid_start=block['grid_start'],vehicle_start=block['vehicle_start'],grid_step=int(pair.grid_step),vehicle_step=int(pair.vehicle_step));rows.append(r)
    f=pd.DataFrame(rows);f.to_csv(YEAR/f'{label}.csv',index=False)
    ids=[f.trafo.idxmax(),f.line.idxmax(),f.umin.idxmin(),f.umax.idxmax()]
    critical=[];seen=set()
    for i in ids:
        row=f.loc[i]
        if row.grid_start not in seen:
            seen.add(row.grid_start);critical.append(dict(label=f'critical_{row.grid_start}',grid_start=row.grid_start,vehicle_start=row.vehicle_start))
    spec['blocks']=critical;spec['label']='critical_'+label+'_86'
    result=dict(label=label,summary=summarize(f),complete_weeks=len(blocks),covered_days=len(blocks)*7,omitted_weeks=omitted,critical_spec=spec,flows=grid.flows,max_grid_balance_error_kw=grid.balance_error,demand_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    path.write_text(json.dumps(result,indent=2)+'\n');print('year_scan',label,result['covered_days'],result['summary'],flush=True)
    return result

if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:results=list(pool.map(scan,['low','reference','high','base250']))
    # Recompute each week with an AC limit violation.
    for result in results:
        frame=pd.read_csv(YEAR/f"{result['label']}.csv")
        violation=(frame.trafo>100+1e-6)|(frame.line>100+1e-6)|(frame.umin<.9-1e-7)|(frame.umax>1.1+1e-7)
        seen={b['grid_start'] for b in result['critical_spec']['blocks']}
        for row in frame.loc[violation,['grid_start','vehicle_start']].drop_duplicates().itertuples(index=False):
            if row.grid_start not in seen:
                result['critical_spec']['blocks'].append(dict(label=f'violation_{row.grid_start}',grid_start=row.grid_start,vehicle_start=row.vehicle_start));seen.add(row.grid_start)
        if violation.any():result['critical_spec']['label']='critical_'+result['label']+'_all_86'
        (YEAR/f"{result['label']}.json").write_text(json.dumps(result,indent=2)+'\n')
    index={'purpose':'Kritische Wochen aus dem ungesteuerten AC-Scan mit unveränderten Entscheidungs- und Regelgrenzen','cases':results}
    (ROOT/'results/generated/year_screen_index.json').write_text(json.dumps(index,indent=2)+'\n')
