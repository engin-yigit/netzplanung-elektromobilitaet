"""Evaluate charging control and transformer replacement for each selected stress week."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from field_study import RATING_PERCENT, ROOT, STRESS, VEHICLE_COUNT, Grid, delay_case, demand, history, paired_week, summarize
from run_study import C, pp
from scan_study_year import YEAR


def assess(run):
    seed, threshold = run["seed"], run["threshold"]
    yearly = pd.read_csv(YEAR / f"field_{seed}_{round(100 * threshold)}.csv")
    require_review = (
        (yearly.trafo > RATING_PERCENT)
        | (yearly.line > RATING_PERCENT)
        | (yearly.umin < C["voltage_sensitivity"][0])
        | (yearly.umax > C["voltage_sensitivity"][1])
    )
    selected = yearly.loc[require_review, "grid_start"].unique()
    drive, home, external, clock = demand(seed)
    energy, power, unmet = history(drive, home, external, threshold=threshold)
    spec = dict(count=VEHICLE_COUNT, placement=STRESS["placement"],
                base=STRESS["base_scale"], pv=STRESS["pv_scale"])
    grid, replaced = Grid(spec), Grid(spec)
    trafo = replaced.net.trafo.index[0]
    std_type = json.loads((ROOT / "results/data/single400_comparison.json").read_text())[
        "std_type"
    ]
    pp.change_std_type(replaced.net, trafo, std_type, element="trafo")
    if (
        replaced.net.trafo.at[trafo, "sn_mva"] != 0.4
        or replaced.net.trafo.at[trafo, "tap_pos"]
        != grid.net.trafo.at[trafo, "tap_pos"]
    ):
        raise ValueError("Unexpected transformer type or tap position")
    weeks = []
    for start in sorted(selected):
        block = yearly[yearly.grid_start == start]
        pairs = paired_week(grid.time, clock, start, block.vehicle_start.iloc[0])
        if (
            len(block) != 672
            or not (
                block.vehicle_step.to_numpy() == pairs.vehicle_step.to_numpy()
            ).all()
        ):
            raise ValueError("Calendar differs from the full scan")
        first = int(pairs.vehicle_step.iloc[0])
        controlled = [
            delay_case(
                grid,
                pairs,
                energy,
                unmet,
                drive,
                home,
                external,
                latency,
                threshold,
                power[:, first - 1],
            )
            for latency in STRESS["control_delay_steps"]
        ]
        replacement = []
        replaced.first = True
        for g, v in zip(pairs.grid_step, pairs.vehicle_step):
            replaced.apply(g)
            replacement.append(replaced.solve(power[:, v]))
        weeks.append(
            dict(
                week=start,
                uncontrolled=summarize(block),
                control=controlled,
                single400=summarize(pd.DataFrame(replacement)),
            )
        )
    if not weeks or max(grid.balance_error, replaced.balance_error) > 1e-4:
        raise ValueError("Incomplete intervention comparison or power balance violation")
    return dict(
        seed=seed,
        threshold=threshold,
        demand_sha256=run["demand_sha256"],
        weeks=weeks,
        max_grid_balance_error_kw=max(grid.balance_error, replaced.balance_error),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    runs = json.loads((ROOT / "results/data/mobility_year.json").read_text())
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(assess, runs))
    output = ROOT / "results/data/interventions.json"
    temp = output.with_suffix(".json.tmp")
    temp.write_text(json.dumps(rows, indent=2, allow_nan=False) + "\n")
    temp.replace(output)


if __name__ == "__main__":
    main()
