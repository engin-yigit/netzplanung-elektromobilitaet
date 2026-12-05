"""Check results, source checksums, physical balances and document links."""
import sys,json,hashlib,unittest,io
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'))
from summarize_study import collect
from report_values import current_definition_check
from replay_peak import peak_charging, peak_grid, transformer_voltage_check
from verify_delivery import check_document_links

def main():
    result=unittest.TextTestRunner(stream=io.StringIO()).run(unittest.defaultTestLoader.discover(str(ROOT/'tests')))
    if not result.wasSuccessful():raise AssertionError(str(result.failures)+str(result.errors))
    table,reports=collect()
    if len(table)!=63 or len(table[table.decision=='input_rejected'])!=2:raise AssertionError('Unexpected study scope')
    summary=json.loads((ROOT/'results/data/study_results.json').read_text())
    calculated=[r for r in reports if 'checks' in r]
    grid_balance_passed=bool(calculated) and all(r['checks']['max_grid_balance_error_kw']<=1e-4 for r in calculated)
    battery_balance_passed=bool(calculated) and all(r['service']['max_step_balance_error_kwh']<=1e-7 for r in calculated)
    if not grid_balance_passed or not battery_balance_passed:raise AssertionError('One load case failed a balance check')
    broad_hashes_checked=0
    for row in summary['year_screen']['cases']:
        if row['covered_days']!=343 or row['max_grid_balance_error_kw']>1e-4:raise AssertionError('Extended scan incomplete or power balance violated')
        file=ROOT/f"results/generated/study_demand/{row['critical_spec']['mobility']}.npz"
        if hashlib.sha256(file.read_bytes()).hexdigest()!=row['demand_sha256']:raise AssertionError('The extended scan input changed')
        broad_hashes_checked+=1
    rein=json.loads((ROOT/'results/data/reinforcement_comparison.json').read_text())
    if hashlib.sha256((ROOT/'results/generated/study/critical_base250_all_86.json').read_bytes()).hexdigest()!=rein['critical_case_sha256']:raise AssertionError('Reinforcement case changed')
    single=json.loads((ROOT/'results/data/single400_comparison.json').read_text())
    if single['critical_case_sha256']!=rein['critical_case_sha256'] or single['demand_sha256']!=rein['demand_sha256']:raise AssertionError('Equipment alternatives use different critical demand')
    if single['max_grid_balance_error_kw']>1e-4:raise AssertionError('Power balance violated with the 400 kVA transformer')
    before=single['original_parameters'];after=single['replacement_parameters']
    if before['sn_mva']!=.25 or after['sn_mva']!=.4 or before['vkr_percent']==after['vkr_percent'] or before['pfe_kw']==after['pfe_kw']:raise AssertionError('Transformer type was not fully replaced')
    if any(before[k]!=after[k] for k in ['vn_hv_kv','vn_lv_kv','shift_degree','tap_pos']):raise AssertionError('Operating point or vector group changed after replacement')
    import pandas as pd
    original=pd.read_csv(ROOT/'results/generated/study/critical_base250_all_86_uncontrolled.csv')
    replacement=pd.read_csv(ROOT/'results/generated/study/single400_counterfactual.csv')
    import numpy as np
    if not original[['block','step']].equals(replacement[['block','step']]) or not np.allclose(original.ev_kw,replacement.ev_kw,atol=1e-9,rtol=0):raise AssertionError('The comparison uses different time steps or charging powers')
    if len(replacement)!=single['converged_load_flows']:raise AssertionError('Incomplete results for the 400 kVA option')
    # Independently rerun complete AC power flow at voltage and loading extremes.
    from run_study import Grid,history,pp
    critical=json.loads((ROOT/'results/generated/study/critical_base250_all_86.json').read_text())
    no_ev=json.loads((ROOT/'results/data/no_ev_stress_comparison.json').read_text())
    no_ev_source=ROOT/'results/generated/study/critical_base250_all_86_uncontrolled.csv'
    no_ev_record_checked=(no_ev['source_csv_sha256']==hashlib.sha256(no_ev_source.read_bytes()).hexdigest()
                          and no_ev['checks']['paired_steps']==critical['baseline']['steps']==5376
                          and no_ev['checks']['fresh_full_ac_extrema_checks']>0
                          and no_ev['checks']['max_fresh_extrema_metric_difference']<=1e-4
                          and no_ev['checks']['max_zero_request_metric_difference']<=1e-4
                          and no_ev['checks']['max_grid_balance_error_kw']<=1e-4
                          and abs(no_ev['at_86_ev_trafo_peak']['original']['trafo_percent']-critical['baseline']['max_trafo_percent'])<=1e-6
                          and abs(no_ev['at_86_ev_voltage_min']['original']['min_voltage_pu']-critical['baseline']['min_voltage_pu'])<=1e-6)
    if not no_ev_record_checked:raise AssertionError('Paired comparison without EV differs')
    headroom=json.loads((ROOT/'results/data/control_headroom_sensitivity.json').read_text())
    headroom_cases=headroom['cases']
    expected_labels=['critical_base250_all_86','critical_base250_minus_1_percent_86','critical_base250_plus_1_percent_86']
    headroom_record_checked=(headroom['original_case_sha256']==hashlib.sha256((ROOT/'results/generated/study/critical_base250_all_86.json').read_bytes()).hexdigest()
                             and headroom['demand_sha256']==critical['demand_sha256']
                             and headroom['transformer_nameplate_kva']==250.
                             and [c['label'] for c in headroom_cases]==expected_labels)
    if headroom_record_checked:
        for item in headroom_cases:
            case=json.loads((ROOT/f"results/generated/study/{item['label']}.json").read_text())
            headroom_record_checked &= (case['spec']['blocks']==critical['spec']['blocks']
                                        and case['demand_sha256']==critical['demand_sha256']
                                        and case['rules_sha256']==critical['rules_sha256']
                                        and abs(item['controlled_max_trafo_percent']-case['controlled']['max_trafo_percent'])<=1e-8
                                        and abs(item['max_additional_departure_deficit_kwh']-case['service']['max_additional_departure_deficit_kwh'])<=1e-8
                                        and item['decision']==case['decision']
                                        and item['max_grid_balance_error_kw']<=1e-4)
    if not headroom_record_checked:raise AssertionError('Control headroom sensitivity differs')
    grid=Grid(critical['spec']);pp.change_std_type(grid.net,grid.net.trafo.index[0],single['std_type'],element='trafo')
    with np.load(ROOT/'results/generated/study_demand/reference.npz') as z:
        energy,power,unserved=history(z['drive'],z['home'],z['external'])
    extrema=set([replacement.trafo.idxmax(),replacement.line.idxmax(),replacement.umin.idxmin()])
    for i in extrema:
        grid.first=True;grid.apply(int(original.loc[i,'grid_step']));fresh=grid.solve(power[:,int(replacement.loc[i,'step'])])
        if max(abs(fresh[k]-replacement.loc[i,k]) for k in ['trafo','line','umin','umax'])>1e-4:raise AssertionError('Replayed AC power flow with 400 kVA differs')
    source_states_checked=0
    for name in ['low','reference','high','work']:
        with np.load(ROOT/f'results/generated/study_demand/{name}.npz') as z:
            if np.any((z['drive']>0)&(z['external']>0)) or np.any(z['home']&((z['drive']>0)|(z['external']>0))):raise AssertionError('Driving and charging states overlap')
        source_states_checked+=1
    solver=json.loads((ROOT/'results/data/solver_verification.json').read_text())
    solver_verified=bool(solver) and all(max(x['max_voltage_error_pu'],x['line_loading_error_percent'],x['trafo_loading_error_percent'])<=1e-4 for x in solver)
    if not solver_verified:raise AssertionError('Power flow integration produces different values')
    control=json.loads((ROOT/'results/data/controller_verification.json').read_text())
    controller_verified=(len(control)==2 and min(x['command_kw'] for x in control)>=4.2
                         and control[0]['after']['trafo']>100 and control[1]['after']['trafo']<=100
                         and control[1]['after']['line']<=100)
    if not controller_verified:raise AssertionError('Control integration check failed')
    single400_verified=bool(extrema)
    link_count = check_document_links()
    output=dict(date=datetime.now(ZoneInfo('Europe/Berlin')).date().isoformat(),unit_tests_run=result.testsRun,unit_tests_passed=result.wasSuccessful(),scenario_records=len(table),input_rejection_records=int((table.decision=='input_rejected').sum()),broad_scan_cases=len(summary['year_screen']['cases']),broad_scan_days_per_case=343,local_links_checked=link_count,grid_balance_passed=grid_balance_passed,battery_balance_passed=battery_balance_passed,demand_hashes_passed=(broad_hashes_checked==len(summary['year_screen']['cases']) and broad_hashes_checked>0),source_state_overlap_checks_passed=(source_states_checked==4),solver_integration_verified=solver_verified,controller_integration_verified=controller_verified,single400_same_demand_and_fresh_ac_verified=single400_verified,no_ev_stress_record_checked=no_ev_record_checked,control_headroom_record_checked=bool(headroom_record_checked))
    crossing = json.loads((ROOT / 'results/data/peak_headroom.json').read_text())
    output['current_definition_check'] = current_definition_check(crossing, single['original_parameters'])
    grid = peak_grid(no_ev)
    grid_step = no_ev['at_86_ev_trafo_peak']['original']['grid_step']
    output['transformer_voltage_approximation'] = transformer_voltage_check(grid, grid_step, peak_charging(grid))
    (ROOT/'results/data/validation.json').write_text(json.dumps(output,indent=2)+'\n');print(json.dumps(output,indent=2))
if __name__=='__main__':main()
