"""Evaluate paired base-load sensitivity over eight critical weeks."""
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_study import Grid, OUT, ROOT, C, run


def summarize_case(report, nameplate_kva):
    controlled = report['controlled']
    peak = controlled['max_trafo_percent']
    return dict(
        label=report['spec']['label'], base_pq_scale=report['spec']['base'],
        decision=report['decision'],
        baseline_max_trafo_percent=report['baseline']['max_trafo_percent'],
        baseline_violation_hours=report['baseline']['violation_hours'],
        controlled_max_trafo_percent=peak,
        controlled_nameplate_margin_percentage_points=100.-peak,
        controlled_nameplate_margin_kva=(100.-peak)*nameplate_kva/100.,
        controlled_violation_hours=controlled['violation_hours'],
        controlled_min_voltage_pu=controlled['min_voltage_pu'],
        controlled_below_0_95_pu_hours=controlled['tight_voltage_hours'],
        recovery_violation_hours=report['recovery']['violation_hours'],
        max_additional_departure_deficit_kwh=report['service']['max_additional_departure_deficit_kwh'],
        additional_unserved_driving_kwh=report['service']['additional_unserved_driving_kwh'],
        control_active_hours=report['control']['active_hours'],
        converged_ac_flows=report['checks']['converged_load_flows'],
        max_grid_balance_error_kw=report['checks']['max_grid_balance_error_kw'])


def main():
    original_path = OUT / 'critical_base250_all_86.json'
    original = json.loads(original_path.read_text())
    spec = original['spec']
    if spec['count'] != 86 or spec['base'] != 2.5 or len(spec['blocks']) != 8:
        raise AssertionError('Unexpected control reference case')
    nameplate_kva = float(Grid(spec).net.trafo.sn_mva.iloc[0] * 1000)
    if nameplate_kva != 250.:
        raise AssertionError('Unexpected transformer nameplate rating')

    cases = [original]
    for label, factor in [('minus_1_percent', .99), ('plus_1_percent', 1.01)]:
        variant = dict(spec, label=f'critical_base250_{label}_86', base=spec['base']*factor)
        run(variant)
        cases.append(json.loads((OUT / f"{variant['label']}.json").read_text()))

    for case in cases:
        changed = {key for key in spec if case['spec'][key] != spec[key]}
        if changed - {'label', 'base'} or case['spec']['blocks'] != spec['blocks']:
            raise AssertionError('Parameters other than active and reactive base load have changed')
        if case['demand_sha256'] != original['demand_sha256']:
            raise AssertionError('Sensitivity cases use different EV demand')
        if case['rules_sha256'] != original['rules_sha256']:
            raise AssertionError('Sensitivity cases use different study rules')
        if case['checks']['max_grid_balance_error_kw'] > 1e-4:
            raise AssertionError('Network power balance violated')

    result = dict(
        date=datetime.now(ZoneInfo('Europe/Berlin')).date().isoformat(),
        scope='Dieselben acht kritischen Wochen und Fahrzeughistorien. Nachträgliche Sensitivität der Basislast P/Q um ±1 %.',
        original_case_sha256=hashlib.sha256(original_path.read_bytes()).hexdigest(),
        demand_sha256=original['demand_sha256'],
        transformer_nameplate_kva=nameplate_kva,
        cases=[summarize_case(case, nameplate_kva) for case in cases],
        interpretation='Die Reserve bis zum Nennwert ist Scheinleistung in kVA. Die Entscheidungen gelten für die gepaarten Wochen und den idealen Regler.')
    path = ROOT / 'results/data/control_headroom_sensitivity.json'
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
