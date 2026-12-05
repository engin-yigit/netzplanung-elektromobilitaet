"""Compare eight critical weeks with and without 86 EVs on the same network."""
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_study import Grid, ROOT, summarize


def point(frame, index):
    row = frame.iloc[index]
    return dict(block=str(row.block), vehicle_step=int(row.step),
                grid_step=int(row.grid_step), trafo_percent=float(row.trafo),
                min_voltage_pu=float(row.umin), ev_kw=float(row.ev_kw))


def main():
    source = ROOT / 'results/generated/study/critical_base250_all_86_uncontrolled.csv'
    original = pd.read_csv(source)
    critical = json.loads((ROOT / 'results/generated/study/critical_base250_all_86.json').read_text())
    spec = critical['spec']
    if (spec['count'] != 86 or spec['base'] != 2.5 or spec['pv'] != 1.
            or len(spec['blocks']) != 8 or len(original) != 8 * 672):
        raise AssertionError('Unexpected selection of critical stress cases')
    if set(original.block) != {block['label'] for block in spec['blocks']}:
        raise AssertionError('Critical week identifiers do not match')
    if original.duplicated(['block', 'step']).any():
        raise AssertionError('Duplicate paired time step')
    if not np.isclose(original.trafo.max(), critical['baseline']['max_trafo_percent'], atol=1e-6):
        raise AssertionError('Reference EV peak does not match the source CSV')

    grid = Grid(dict(spec, label='critical_base250_all_0', count=0))
    rows = []
    for pair in original.itertuples(index=False):
        grid.apply(int(pair.grid_step))
        result = grid.solve(np.empty(0))
        rows.append(dict(block=pair.block, step=int(pair.step),
                         grid_step=int(pair.grid_step), **result))
    no_ev = pd.DataFrame(rows)
    if not no_ev[['block', 'step', 'grid_step']].equals(original[['block', 'step', 'grid_step']]):
        raise AssertionError('Unpaired time steps in the no-EV case')
    if grid.balance_error > 1e-4:
        raise AssertionError('Power balance violated in the no-EV case')

    # Both networks must match when EV power is zero.
    zero_request = original.ev_kw.abs() < 1e-8
    if not zero_request.any():
        raise AssertionError('No zero-EV-power time steps for the cross-check')
    metrics = ['trafo', 'line', 'umin', 'umax']
    agreement = max(float(np.max(np.abs(original.loc[zero_request, key].to_numpy()
                                        - no_ev.loc[zero_request, key].to_numpy())))
                    for key in metrics)
    if agreement > 1e-4:
        raise AssertionError('The no-EV comparison does not match at zero vehicle load')

    peak = int(original.trafo.idxmax())
    voltage = int(original.umin.idxmin())
    no_ev_peak = int(no_ev.trafo.idxmax())
    no_ev_voltage = int(no_ev.umin.idxmin())
    fresh_extrema = {peak, voltage, no_ev_peak, no_ev_voltage}
    fresh_error = 0.
    for index in fresh_extrema:
        grid.first = True
        grid.apply(int(original.iloc[index].grid_step))
        fresh = grid.solve(np.empty(0))
        fresh_error = max(fresh_error, *(abs(fresh[key] - float(no_ev.iloc[index][key]))
                                           for key in metrics))
    if fresh_error > 1e-4:
        raise AssertionError('Fresh AC calculation differs at the specified extreme')
    peak_86 = point(original, peak)
    peak_0 = point(no_ev, peak)
    low_86 = point(original, voltage)
    low_0 = point(no_ev, voltage)
    output = dict(
        date=datetime.now(ZoneInfo('Europe/Berlin')).date().isoformat(),
        scope='Dieselben acht kritischen Wochen mit 5.376 gepaarten Viertelstunden. Der EV-freie Vergleich umfasst diese Wochen.',
        condition=dict(network_code='1-LV-rural2--0-sw', base_pq_scale=2.5,
                       pv_scale=1., ev_count_original=86, ev_count_comparison=0),
        source_csv_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        blocks=[block['label'] for block in spec['blocks']],
        no_ev=summarize(no_ev),
        original_86_ev=summarize(original),
        at_86_ev_trafo_peak=dict(original=peak_86, no_ev=peak_0,
                                 paired_trafo_difference_percentage_points=peak_86['trafo_percent']-peak_0['trafo_percent']),
        at_86_ev_voltage_min=dict(original=low_86, no_ev=low_0,
                                   paired_min_voltage_difference_pu=low_0['min_voltage_pu']-low_86['min_voltage_pu']),
        no_ev_extrema=dict(max_trafo=point(no_ev, no_ev_peak), min_voltage=point(no_ev, no_ev_voltage)),
        thresholds=dict(no_ev_nameplate_exceedance_hours=float((no_ev.trafo > 100+1e-6).sum()*.25),
                        original_nameplate_exceedance_hours=float((original.trafo > 100+1e-6).sum()*.25),
                        no_ev_below_0_95_pu_hours=float((no_ev.umin < .95).sum()*.25),
                        original_below_0_95_pu_hours=float((original.umin < .95).sum()*.25)),
        checks=dict(paired_steps=len(no_ev), converged_ac_flows=grid.flows,
                    fresh_full_ac_extrema_checks=len(fresh_extrema),
                    max_fresh_extrema_metric_difference=fresh_error,
                    max_grid_balance_error_kw=grid.balance_error,
                    original_zero_ev_request_steps=int(zero_request.sum()),
                    max_zero_request_metric_difference=agreement),
        interpretation='Modellunterschied unter sonst gleichen Bedingungen im selben Zeitschritt. Keine Bevölkerungsprognose oder lineare Zerlegung.')
    path = ROOT / 'results/data/no_ev_stress_comparison.json'
    path.write_text(json.dumps(output, indent=2, allow_nan=False) + '\n')
    print(json.dumps({key: output[key] for key in ['no_ev', 'at_86_ev_trafo_peak',
                                                  'at_86_ev_voltage_min', 'thresholds', 'checks']}, indent=2))


if __name__ == '__main__':
    main()
