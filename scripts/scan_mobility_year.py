"""Check the March result against 49 weeks of the stress case."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from field_study import RATING_PERCENT, ROOT, SEEDS, STRESS, THRESHOLDS, cohort, demand
from scan_study_year import YEAR, scan


def scan_mobility(case):
    seed, threshold = case
    demand(seed)  # Check provenance and checksum before running power flow.
    label = f"field_{seed}_{round(100 * threshold)}"
    result = scan(label, cohort(seed), threshold, STRESS["base_scale"], reuse=False)
    data = pd.read_csv(YEAR / f"{label}.csv")
    over = data.trafo > RATING_PERCENT
    peak = data.loc[data.trafo.idxmax()]
    if (
        result["complete_weeks"] != 49
        or len(data) != 49 * 672
        or result["max_grid_balance_error_kw"] > 1e-4
    ):
        raise ValueError("Incomplete AC calculation or power balance violation")
    return dict(
        seed=seed,
        threshold=threshold,
        demand_sha256=result["demand_sha256"],
        omitted_weeks=result["omitted_weeks"],
        **result["summary"],
        weeks_above_rating=int(data.loc[over, "grid_start"].nunique()),
        hours_above_rating=float(over.sum() / 4),
        peak_week=peak.grid_start,
        peak_grid_step=int(peak.grid_step),
        peak_vehicle_step=int(peak.vehicle_step),
        max_balance_error_kw=result["max_grid_balance_error_kw"],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(
            pool.map(scan_mobility, [(s, t) for s in SEEDS for t in THRESHOLDS])
        )
    path = ROOT / "results/data/mobility_year.json"
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(rows, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


if __name__ == "__main__":
    main()
