"""Run the pinned SimBEV source in-process without installing the package."""
import argparse
import configparser
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import json
import os
from pathlib import Path
import sys
import zipfile
import numpy as np
import pandas as pd

from emob_netz.simbev_audit import audit_events, probability_key

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS_DIR = ROOT / 'results/generated/simbev_scenarios'
os.environ.setdefault('MPLCONFIGDIR', str(ROOT/'.cache/matplotlib'))
os.environ.setdefault('XDG_CACHE_HOME', str(ROOT/'.cache'))


def prepare(config, variant, label, vehicles, short):
    raw = ROOT/'data/raw/simbev_audit'
    source = raw/'source'
    manifest = json.loads((ROOT/'data/simbev_manifest.json').read_text())
    if (hashlib.sha256((raw/'source.zip').read_bytes()).hexdigest() != manifest['source_zip_sha256']
            or hashlib.sha256((raw/'probability.zip').read_bytes()).hexdigest() != manifest['probability_sha256']):
        raise ValueError('Source version checksum changed')
    if config['source_commit'] != manifest['source_commit'] or config['step_minutes'] != 15:
        raise ValueError('This study requires the pinned source and quarter-hour resolution')
    with zipfile.ZipFile(raw/'source.zip') as archive:
        prefix = archive.namelist()[0].split('/')[0]+'/'
        for member in archive.namelist():
            rel = member.removeprefix(prefix)
            if rel.startswith(('simbev/','scenarios/default/')) and not member.endswith('/'):
                if (source/rel).read_bytes() != archive.read(member):
                    raise ValueError(f'Extracted source changed: {rel}')
    scenario = SCENARIOS_DIR/label
    scenario.mkdir(parents=True, exist_ok=True)
    for path in (source/'scenarios/default').glob('*.csv'):
        target = scenario/path.name
        if not target.exists():
            target.write_bytes(path.read_bytes())
    seen = set()
    with zipfile.ZipFile(raw/'probability.zip') as archive:
        for name in archive.namelist():
            if not name.startswith(f"probability/{config['region']}/") or not name.endswith('.csv'):
                continue
            base = Path(name).name
            if any(x in base for x in ['41_private', '42_ridesharing']) and variant not in base:
                continue
            key = probability_key(base, config['region'])
            if key and key in seen:
                raise ValueError(f'Duplicate probability key: {key}')
            if key:
                seen.add(key)
            target = scenario/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(name))
    if len(seen) != 21:
        raise ValueError('Expected seven distinct trip purposes for distance, speed and dwell time')
    pd.DataFrame([{'region_id':config['region'], 'RegioStaR7':config['region'], config['vehicle_type']:vehicles}]).to_csv(scenario/'regions.csv', index=False)
    tech = pd.read_csv(scenario/'tech_data.csv')
    tech = tech.loc[tech.type.eq(config['vehicle_type'])].copy()
    tech.loc[:, 'max_charging_capacity_slow'] = config['vehicle_acceptance_kw']
    tech.loc[:, 'battery_capacity'] = config['capacity_kwh']
    tech.to_csv(scenario/'tech_data.csv', index=False)
    access = pd.read_csv(scenario/'home_work_private.csv', index_col=0)
    access.loc['home',config['region']] = config['home_availability']
    access.loc['work',config['region']] = config['work_availability']
    access.to_csv(scenario/'home_work_private.csv')
    power = pd.read_csv(scenario/'charging_probability_by_usecase.csv', index_col=0)
    power_column = str(float(config['home_station_kw']))
    power[power_column] = 0.
    power.loc[['home','work'], :] = 0.
    power.loc[['home','work'], power_column] = 1.
    power.to_csv(scenario/'charging_probability_by_usecase.csv')
    cfg = configparser.ConfigParser()
    cfg.read(source/'scenarios/default/configs/default.cfg')
    cfg['basic'].update({'input_type':'probability', 'input_directory':str(scenario/'probability'),
                         'eta_cp':str(config['charging_efficiency']), 'stepsize':'15',
                         'start_date':config['simulation_start'] if not short else '2016-12-18',
                         'end_date':config['simulation_end'] if not short else '2017-01-16'})
    cfg['commercial_vehicles']['enabled'] = 'false'
    cfg['sim_params'].update({'num_threads':'1', 'seed':str(config['seed']), 'private_only_run':'false'})
    cfg['output'].update({'vehicle_csv':'true','analyze':'false','timing':'false'})
    path = scenario/'configs/study.cfg'
    path.parent.mkdir(exist_ok=True)
    with path.open('w') as stream:
        cfg.write(stream)
    return path, source


def run_case(config, variant, label, vehicles, short):
    path, source = prepare(config, variant, label, vehicles, short)
    sys.path.insert(0, str(source))
    from simbev.simbev_class import SimBEV
    from simbev.car import Car
    from simbev.helpers.helpers import export_metadata
    original = Car.export

    def capture(car, region_directory, model):
        # Preserve distance, destination and warm-up events before the source export
        # truncates and reformats them. Keep the source files intact.
        frame = pd.DataFrame(car.output)
        frame.to_csv(Path(region_directory)/(car.file_name.replace('_events.csv','_raw_events.csv')), index=False)
        return original(car, region_directory, model)

    Car.export = capture
    try:
        with (path.parent.parent/'run.log').open('w') as log, redirect_stdout(log), redirect_stderr(log):
            model, cfg = SimBEV.from_config(path)
            model.setup()
            model.run_multi()
            export_metadata(model, cfg)
    finally:
        Car.export = original
    rows, hashes = [], {}
    for file in sorted(model.save_directory.rglob('*_raw_events.csv')):
        frame = pd.read_csv(file)
        row = audit_events(frame, origin=model.start_date, evaluation_start=config['evaluation_start'],
                           evaluation_end='2017-01-16' if short else config['evaluation_end_exclusive'],
                           capacity_kwh=config['capacity_kwh'], efficiency=config['charging_efficiency'],
                           balance_tolerance=config['checks']['full_history_balance_tolerance_kwh'],
                           soc_rounding_allowance=config['checks']['soc_rounding_allowance'],
                           charge_rounding_tolerance=config['checks']['charge_energy_rounding_tolerance_kwh'])
        rows.append({'file':file.name, **row})
        hashes[file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
    if len(rows) != vehicles:
        raise ValueError(f'Source provided {len(rows)} of {vehicles} vehicles. Log: {path.parent.parent}/run.log')
    km = np.array([row['evaluation_distance_km'] for row in rows])
    result = {'variant':variant, 'short_run':short, 'vehicles':vehicles,
              'source_result_path':str(model.save_directory.relative_to(ROOT)),
              'distance_km_quantiles':dict(zip(['min','p10','median','p90','max'],np.quantile(km,[0,.1,.5,.9,1]).tolist())),
              'max_balance_error_kwh':max(row['full_history_balance_error_kwh'] for row in rows),
              'event_hashes':hashes, 'vehicle_metrics':rows}
    out = SCENARIOS_DIR/f'{label}_audit.json'
    out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(label, result['vehicles'], result['distance_km_quantiles'], flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    config = json.loads((ROOT/'config/simbev.json').read_text())
    outputs = []
    for variant in config['purpose4_variants']:
        label = ('smoke_' if args.smoke else 'annual_')+variant
        outputs.append(run_case(config, variant, label, 3 if args.smoke else config['vehicles'], args.smoke))
    variant = config['purpose4_variants'][0]
    repeated = run_case(config, variant, ('smoke_' if args.smoke else 'annual_')+variant+'_repeat',
                        3 if args.smoke else config['vehicles'], args.smoke)
    same = repeated['event_hashes'] == outputs[0]['event_hashes']
    if not same:
        raise RuntimeError('Source events generated with the same seed have different checksums')
    result = {'config':config, 'cases':outputs, 'same_seed_event_hashes_equal':same,
              'repeat_case_path':repeated['source_result_path'],
              'status':'Quellmodell geprüft. Die Kalibrierung der Fahrzeugpopulation bleibt offen.'}
    (ROOT/'results/generated'/('simbev_smoke.json' if args.smoke else 'simbev_checks.json')).write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
