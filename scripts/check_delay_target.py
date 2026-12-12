"""Compare two transformer targets with identical 15-minute actuation delay."""

import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta

from field_study import (
    C, DEMAND, OPERATING_CASES, RATING_PERCENT, ROOT, STRESS, VEHICLE_COUNT,
    Grid, cohort, delay_case, demand, history, paired_week,
)

DATA = ROOT / "results/data"
TARGET = 95.0
REFERENCE = C["thermal_limit_percent"]


def assess(run):
    seed, threshold = run["seed"], run["threshold"]
    source = DEMAND / f"{cohort(seed)}.npz"
    if hashlib.sha256(source.read_bytes()).hexdigest() != run["demand_sha256"]:
        raise ValueError("Fleet differs from the original intervention comparison")
    drive, home, external, clock = demand(seed)
    energy, power, unmet = history(drive, home, external, threshold=threshold)
    grid = Grid(dict(count=VEHICLE_COUNT, placement=STRESS["placement"],
                     base=STRESS["base_scale"], pv=STRESS["pv_scale"]))
    if grid.net.trafo.sn_mva.tolist() != [0.25] or grid.net.ext_grid.vm_pu.tolist() != [1.025]:
        raise ValueError("Expected the original 250 kVA transformer at 1.025 pu")
    offset = timedelta(days=OPERATING_CASES["annual_scan"]["vehicle_offset_days"])
    weeks = []
    for saved in run["weeks"]:
        start = saved["week"]
        vehicle = (date.fromisoformat(start) + offset).isoformat()
        pairs = paired_week(grid.time, clock, start, vehicle)
        first = int(pairs.vehicle_step.iloc[0])
        week = dict(week=start)
        for key, target in (("reference", REFERENCE), ("sensitivity", TARGET)):
            grid.trafo_target_percent = target
            trace = []
            row = delay_case(grid, pairs, energy, unmet, drive, home, external,
                             1, threshold, power[:, first - 1], trace=trace)
            if len(trace) != 672:
                raise ValueError("Incomplete delayed-control week")
            row["trafo_overload_hours"] = sum(m["trafo"] > RATING_PERCENT for m in trace) / 4
            row["peak_interval_start"] = pairs.grid_time.iloc[
                max(range(len(trace)), key=lambda i: trace[i]["trafo"])
            ].isoformat()
            week[key] = row
        original = next(c for c in saved["control"] if c["delay_minutes"] == 15)
        if any(abs(week["reference"][k] - v) > 1e-7 for k, v in original.items()):
            raise ValueError(f"Different delayed reference for {seed}, {threshold}, {start}")
        weeks.append(week)
    if grid.balance_error > 1e-4:
        raise ValueError("Power imbalance in delayed-control comparison")
    return dict(seed=seed, threshold=threshold, demand_sha256=run["demand_sha256"],
                weeks=weeks, converged_load_flows=grid.flows,
                max_grid_balance_error_kw=grid.balance_error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    runs = json.loads((DATA / "interventions.json").read_text())
    if len(runs) != 4 or sum(len(run["weeks"]) for run in runs) != 21:
        raise ValueError("Expected all 21 original intervention weeks")
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        cases = list(pool.map(assess, runs))
    result = dict(network=C["network_code"], transformer_kva=250, mv_pu=1.025,
                  base_pq_scale=STRESS["base_scale"], reference_target_percent=REFERENCE,
                  sensitivity_target_percent=TARGET, release_gap_pp=REFERENCE-C["control_release_thermal_percent"],
                  rating_percent=REFERENCE, delay_minutes=15, cases=cases)
    output = DATA / "delay_target_sensitivity.json"
    temp = output.with_suffix(".json.tmp")
    temp.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    temp.replace(output)


if __name__ == "__main__":
    main()
