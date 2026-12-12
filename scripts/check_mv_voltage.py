"""Replay the same uncontrolled 400 kVA weeks at two fixed MV setpoints."""

import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta

import pandas as pd

from field_study import DEMAND, ROOT, STRESS, VEHICLE_COUNT, cohort, demand
from run_study import C, Grid, history, paired_week, pp, summarize
from emob_netz.operating_cases import OPERATING_CASES

DATA = ROOT / "results/data"
REFERENCE_PU = 1.025
SENSITIVITY_PU = 1.0


def calculate_week(grid, pairs, power, setpoint):
    grid.net.ext_grid.loc[:, "vm_pu"] = setpoint
    grid.first = True
    rows = []
    for g, v in zip(pairs.grid_step, pairs.vehicle_step):
        grid.apply(g)
        rows.append(grid.solve(power[:, v]))
    frame = pd.DataFrame(rows)
    mv_bus = grid.net.ext_grid.bus.iloc[0]
    if len(frame) != 672 or abs(grid.net.res_bus.at[mv_bus, "vm_pu"] - setpoint) > 1e-9:
        raise ValueError("Incomplete week or incorrect MV setpoint")
    return dict(
        **summarize(frame),
        below_095_hours=float((frame.umin < C["voltage_sensitivity"][0]).sum() / 4),
        minimum_interval_start=pairs.grid_time.iloc[frame.umin.idxmin()].isoformat(),
    )


def assess(run):
    seed, threshold = run["seed"], run["threshold"]
    source = DEMAND / f"{cohort(seed)}.npz"
    if hashlib.sha256(source.read_bytes()).hexdigest() != run["demand_sha256"]:
        raise ValueError("Fleet differs from the original intervention comparison")
    drive, home, external, clock = demand(seed)
    _, power, _ = history(drive, home, external, threshold=threshold)
    grid = Grid(dict(count=VEHICLE_COUNT, placement=STRESS["placement"],
                     base=STRESS["base_scale"], pv=STRESS["pv_scale"]))
    net = grid.net
    if len(net.trafo) != 1 or net.ext_grid.vm_pu.tolist() != [REFERENCE_PU]:
        raise ValueError("Expected one transformer and one 1.025 pu MV source")
    idx = net.trafo.index[0]
    tap = net.trafo.at[idx, "tap_pos"]
    kind = json.loads((DATA / "single400_comparison.json").read_text())["std_type"]
    pp.change_std_type(net, idx, kind, element="trafo")
    if net.trafo.at[idx, "sn_mva"] != 0.4 or net.trafo.at[idx, "tap_pos"] != tap:
        raise ValueError("Unexpected transformer rating or changed tap")
    offset = timedelta(days=OPERATING_CASES["annual_scan"]["vehicle_offset_days"])
    weeks = []
    for original in run["weeks"]:
        start = original["week"]
        vehicle = (date.fromisoformat(start) + offset).isoformat()
        pairs = paired_week(grid.time, clock, start, vehicle)
        reference = calculate_week(grid, pairs, power, REFERENCE_PU)
        if any(abs(reference[k] - v) > 1e-7 for k, v in original["single400"].items()):
            raise ValueError(f"Reference differs for {seed}, {threshold}, {start}")
        sensitivity = calculate_week(grid, pairs, power, SENSITIVITY_PU)
        weeks.append(dict(week=start, reference=reference, sensitivity=sensitivity))
    if grid.flows != 2 * 672 * len(weeks) or grid.balance_error > 1e-4:
        raise ValueError("Incomplete AC calculation or power imbalance")
    return dict(seed=seed, threshold=threshold, demand_sha256=run["demand_sha256"],
                weeks=weeks, converged_load_flows=grid.flows,
                max_grid_balance_error_kw=grid.balance_error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    source = DATA / "interventions.json"
    runs = json.loads(source.read_text())
    if len(runs) != 4 or sum(len(run["weeks"]) for run in runs) != 21:
        raise ValueError("Expected the 21 original intervention weeks")
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        cases = list(pool.map(assess, runs))
    result = dict(network=C["network_code"], transformer_kva=400,
                  base_pq_scale=STRESS["base_scale"], reference_mv_pu=REFERENCE_PU,
                  sensitivity_mv_pu=SENSITIVITY_PU,
                  selection="21 unveränderte Variantenwochen aus interventions.json, ungesteuert",
                  cases=cases)
    output = DATA / "mv_voltage_sensitivity.json"
    temp = output.with_suffix(".json.tmp")
    temp.write_text(json.dumps(result, indent=2, allow_nan=False, ensure_ascii=False) + "\n")
    temp.replace(output)


if __name__ == "__main__":
    main()
