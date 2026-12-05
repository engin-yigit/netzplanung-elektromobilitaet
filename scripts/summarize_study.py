"""Build the decision table and figures from verified study cases."""
import json,sys,os,hashlib
from pathlib import Path
from protocol import protocol_digest
from datetime import date
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.cache/matplotlib'))
sys.path.insert(0,str(ROOT/'scripts'))
from run_study import specs,C,OUT,history
import numpy as np,pandas as pd
from plot_study import main as plot_study

def collect(require_complete=True):
    records=[];reports=[];digests={}
    for spec in specs():
        file=OUT/f"{spec['label']}.json"
        if not file.exists():
            if require_complete:raise ValueError(f'Missing study case: {file}')
            continue
        r=json.loads(file.read_text())
        if r['rules_sha256']!=protocol_digest(ROOT/'config/study.json'):raise ValueError('Different study protocols')
        if r['decision']=='input_rejected':
            reports.append(r);records.append(dict(case=spec['label'],mobility=spec['mobility'],ev_count=spec['count'],decision='input_rejected',flows=0));continue
        name=spec['mobility']
        if name not in digests:digests[name]=hashlib.sha256((ROOT/f'results/generated/study_demand/{name}.npz').read_bytes()).hexdigest()
        if r['demand_sha256']!=digests[name]:raise ValueError('Cached case uses different demand')
        if r['checks']['max_grid_balance_error_kw']>1e-4:raise ValueError('Network power balance violated')
        if r['service']['max_step_balance_error_kwh']>1e-7:raise ValueError('Battery energy balance violated')
        reports.append(r)
        static={x['method']:x for x in r['static']}
        b,c=r['baseline'],r['controlled'];service=r['service'];rein=r.get('reinforcement',{})
        records.append(dict(case=spec['label'],mobility=spec['mobility'],ev_count=spec['count'],analysis_hours=b['steps']*.25,placement=spec['placement'],base_scale=spec['base'],pv_scale=spec['pv'],target=spec['target'],start_threshold=spec['threshold'],decision=r['decision'],baseline_trafo_percent=b['max_trafo_percent'],baseline_line_percent=b['max_line_percent'],baseline_umin=b['min_voltage_pu'],baseline_umax=b['max_voltage_pu'],baseline_violation_hours=b['violation_hours'],controlled_trafo_percent=c['max_trafo_percent'],controlled_line_percent=c['max_line_percent'],controlled_umin=c['min_voltage_pu'],controlled_violation_hours=c['violation_hours'],control_hours=r['control']['active_hours'],longest_control_episode_hours=r['control']['longest_episode_hours'],max_additional_departure_deficit_kwh=service['max_additional_departure_deficit_kwh'],additional_unserved_driving_kwh=service['additional_unserved_driving_kwh'],baseline_unserved_driving_kwh=r['baseline_service']['unserved_driving_kwh_in_analysis_weeks'],baseline_unmet_target_departures=r['baseline_service']['departures_below_nominal_target_by_0_5kwh'],baseline_total_departures=r['baseline_service']['completed_departures'],FNN_decision=static['FNN']['decision'],FNN_rural_decision=static['FNN_rural']['decision'],static_FNN_rural_trafo_percent=static['FNN_rural'].get('trafo'),tight_voltage_hours=b['tight_voltage_hours'],reinforcement_status=rein.get('status','not_needed'),reinforced_violation_hours=rein.get('uncontrolled_after_upgrade',{}).get('violation_hours'),flows=r['checks']['converged_load_flows']))
    return pd.DataFrame(records),reports

def main():
    frame,reports=collect()
    frame.rename(columns={'base_scale': 'base_scale_factor', 'pv_scale': 'pv_scale_factor', 'target': 'target_soc_fraction', 'start_threshold': 'start_soc_fraction', 'baseline_umin': 'baseline_umin_pu', 'baseline_umax': 'baseline_umax_pu', 'controlled_umin': 'controlled_umin_pu', 'baseline_unmet_target_departures': 'baseline_unmet_target_departure_count', 'baseline_total_departures': 'baseline_departure_count', 'flows': 'converged_load_flow_count'}).to_csv(
        ROOT / 'results/tables/decision_table.csv', index=False
    )
    mobility={name:json.loads((ROOT/f'results/generated/study_demand/{name}.json').read_text()) for name in ['low','reference','high','purpose42','work']}
    rows=[]
    for name,m in mobility.items():
        if m.get('status')=='input_rejected':
            rows.append(dict(case=name,status='input_rejected',reason=m['reason']));continue
        source=ROOT/f'results/generated/study_demand/{name}.npz'
        if hashlib.sha256(source.read_bytes()).hexdigest()!=m['archive_sha256']:raise ValueError('Demand checksum mismatch')
        with np.load(source) as z:
            t=pd.DatetimeIndex(z['time']);mask=(t>='2017-01-01')&(t<'2018-01-01')
            energy,power,unserved=history(z['drive'],z['home'],z['external'])
            ids=np.flatnonzero(mask);home_ac=float(power[:,mask].sum()*.25)
            external_ac=float((energy[:,ids[-1]+1].sum()-energy[:,ids[0]].sum()+z['drive'][:,mask].sum()-unserved[:,mask].sum())/.9-home_ac)
            rows.append(dict(case=name,annual_home_ac_kwh=home_ac,annual_accepted_external_ac_kwh=external_ac,home_energy_fraction=home_ac/(home_ac+external_ac),annual_unserved_drive_kwh=float(unserved[:,mask].sum()),median_annual_km=m['median_km'],min_km=m['range_km'][0],max_km=m['range_km'][1],annual_battery_driving_kwh=float(z['drive'][:,mask].sum()),external_ac_offer_kwh=float(z['external'][:,mask].sum()),home_presence_hours=float(z['home'][:,mask].sum()*.25),vehicles=m['vehicles'],seed=m['seed'],theta=m['theta']))
    pd.DataFrame(rows).rename(columns={'vehicles': 'vehicle_count'}).to_csv(
        ROOT / 'results/tables/mobility_cases.csv', index=False
    )
    compact={'date':date.today().isoformat(),'case_count':len(frame),'total_converged_load_flows':int(frame.flows.sum()),'decision_counts':frame.decision.value_counts().to_dict(),'max_grid_balance_error_kw':max(r['checks']['max_grid_balance_error_kw'] for r in reports if 'checks' in r),'max_battery_step_balance_error_kwh':max(r['service']['max_step_balance_error_kwh'] for r in reports if 'checks' in r),'main_protocol_sha256':protocol_digest(ROOT/'config/study.json'),'extensions_sha256':protocol_digest(ROOT/'config/study_extensions.json'),'mobility':rows,'year_screen':json.loads((ROOT/'results/generated/year_screen_index.json').read_text()),'cases':reports}
    reinforcement=json.loads((ROOT/'results/data/reinforcement_comparison.json').read_text())
    compact['reinforcement_comparison']=reinforcement
    single=json.loads((ROOT/'results/data/single400_comparison.json').read_text())
    compact['single400_comparison']=single
    annual=pd.read_csv(ROOT/'results/generated/year_screen/base250.csv')
    exceeded=annual.loc[annual.trafo>100+1e-6]
    groups=exceeded.groupby(exceeded.grid_step.diff().ne(1).cumsum()).size()
    compact['rating_exceedance_events']={'total_hours':len(exceeded)*.25,'episodes':len(groups),'longest_episode_hours':float(groups.max()*.25),'peak_loading_percent':float(exceeded.trafo.max()),'interpretation':'Überschreitung des Nennstroms. Der Spitzenwert liegt nicht während der gesamten Überschreitungsdauer an. Die thermische Zulässigkeit erfordert eine gesonderte Prüfung.'}
    compact['rounding_check']={'work_annual_home_energy_percent':100*next(x for x in rows if x['case']=='work')['home_energy_fraction'],'reference_28day_trafo_peak_percent':float(frame.loc[frame.case.eq('reference_86'),'baseline_trafo_percent'].iloc[0]),'independent_metrics':True}
    compact['total_research_converged_load_flows']=compact['total_converged_load_flows']+sum(x['flows'] for x in compact['year_screen']['cases'])+reinforcement['converged_load_flows']+single['converged_load_flows']
    (ROOT/'results/data/study_results.json').write_text(json.dumps(compact,indent=2,allow_nan=False)+'\n')
    plot_study()
    print(json.dumps({k:v for k,v in compact.items() if k not in ['cases','mobility','year_screen']},indent=2))



if __name__ == '__main__':
    main()
