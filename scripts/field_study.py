"""Repeat the field comparison and paired AC power flow with pinned SimBEV inputs."""

import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from build_study_demand import generate
from fetch_simbev import main as fetch_sources
from run_study import (
    Grid,
    C,
    ROOT,
    choose_control,
    history,
    paired_week,
    step,
    summarize,
    update_hold,
)

from emob_netz.operating_cases import OPERATING_CASES
from emob_netz.thermal import SENSITIVITY_K22, hotspot_rise, winding_parameters

FLEETS = OPERATING_CASES["fleets"]
FIELD = OPERATING_CASES["field_comparison"]
STRESS = OPERATING_CASES["stress_case"]
TOLERANCES = OPERATING_CASES["tolerances"]
SEEDS = tuple(FLEETS["seeds"])
GRIDS = tuple(FIELD["networks"])
WEEKS = tuple(tuple(week) for week in FIELD["weeks"])
THRESHOLDS = tuple(FLEETS["start_thresholds"])
VEHICLE_COUNT = FLEETS["vehicle_count"]
REFERENCE_THETA = next(c["theta"] for c in C["mobility_cases"] if c["label"] == "reference")
REFERENCE_VARIANT = FLEETS["reference_variant"]
POSITIVE_CHARGING_KW = TOLERANCES["positive_charging_kw"]
RATING_PERCENT = C["thermal_limit_percent"] + TOLERANCES["current_rating_percentage_points"]
HOME_KW = float(C["home_station_kw"])
CAPACITY_KWH = float(C["capacity_kwh"])
WARMUP_STEPS = OPERATING_CASES["thermal"]["warmup_hours"] * 4
DEMAND = ROOT / "results/generated/study_demand"


def cohort(seed):
    return "reference" if seed == SEEDS[0] else f"reference_seed{seed}"


def demand(seed):
    name = cohort(seed)
    archive = DEMAND / f"{name}.npz"
    record = json.loads((DEMAND / f"{name}.json").read_text())
    if (record["seed"], record["vehicles"], record["theta"], record["variant"]) != (
        seed,
        VEHICLE_COUNT,
        REFERENCE_THETA,
        REFERENCE_VARIANT,
    ) or hashlib.sha256(archive.read_bytes()).hexdigest() != record["archive_sha256"]:
        raise ValueError(f"Unverified fleet: {name}")
    with np.load(archive) as data:
        return tuple(data[key] for key in ("drive", "home", "external", "time"))


def sessions(power, clock):
    """Find contiguous positive AC charging sessions with observed starts and ends in the study year."""
    clock = pd.DatetimeIndex(clock)
    starts, ends, energies = [], [], []
    for row in power:
        changes = np.diff(np.r_[False, row > POSITIVE_CHARGING_KW, False].astype(int))
        for start, end in zip(
            np.flatnonzero(changes == 1), np.flatnonzero(changes == -1)
        ):
            if (
                start == 0
                or end == len(row)
                or not (clock[start - 1].year == clock[end].year == 2017)
            ):
                continue
            starts.append(start)
            ends.append(end)
            energies.append(0.25 * row[start:end].sum())
    times = clock[starts]
    summer = (times.month >= FIELD["first_summer_month"]) & (times.month <= FIELD["last_summer_month"])
    result = []
    for season, mask in (("Sommer", summer), ("Winter", ~summer)):
        result.append(
            dict(
                season=season,
                sessions=int(mask.sum()),
                mean_kwh=float(np.mean(np.asarray(energies)[mask])),
                mean_minutes=float(np.mean((np.asarray(ends) - starts)[mask]) * 15),
                starts_19_to_23_pct=float(
                    100 * np.mean((times.hour[mask] >= FIELD["evening_start_hour"]) &
                                  (times.hour[mask] < FIELD["evening_end_hour"]))
                ),
            )
        )
    return result


def paired_cases(job):
    network, scale = job
    spec = dict(count=VEHICLE_COUNT, placement=STRESS["placement"], base=scale, pv=STRESS["pv_scale"])
    grid = Grid(spec, network_code=network)
    rows, control = [], []
    for seed in SEEDS:
        drive, home, external, clock = demand(seed)
        for threshold in THRESHOLDS:
            energy, power, unmet = history(drive, home, external, threshold=threshold)
            for grid_start, vehicle_start in WEEKS:
                pairs = paired_week(grid.time, clock, grid_start, vehicle_start)
                profiles = [("EV", power)]
                if seed == SEEDS[0] and threshold == THRESHOLDS[0]:
                    profiles.append(("0 EV", np.zeros((VEHICLE_COUNT, 1))))
                for label, profile in profiles:
                    records = []
                    grid.first = True
                    for g, v in zip(pairs.grid_step, pairs.vehicle_step):
                        grid.apply(g)
                        records.append(
                            grid.solve(profile[:, v if label == "EV" else 0])
                        )
                    frame = pd.DataFrame(records)
                    row = dict(
                        network=network,
                        base=scale,
                        week=grid_start,
                        fleet=label,
                        seed=seed if label == "EV" else None,
                        threshold=threshold if label == "EV" else None,
                        **summarize(frame),
                    )
                    row["line_over_h"] = float((frame.line > RATING_PERCENT).sum() / 4)
                    row["trafo_over_h"] = float((frame.trafo > RATING_PERCENT).sum() / 4)
                    row["below_095_h"] = float((frame.umin < C["voltage_sensitivity"][0]).sum() / 4)
                    trafo = grid.net.trafo.iloc[0]
                    ratio = 10 * trafo.sn_mva * trafo.vkr_percent / trafo.pfe_kw
                    rise = hotspot_rise(frame.trafo, ratio)
                    row["loss_ratio"] = float(ratio)
                    row["peak_hotspot_rise_k_after_day1"] = float(rise[WARMUP_STEPS:].max())
                    sensitivity = hotspot_rise(frame.trafo, ratio, k22=SENSITIVITY_K22)
                    row["sensitivity_peak_hotspot_rise_k_after_day1"] = float(
                        sensitivity[WARMUP_STEPS:].max()
                    )
                    rows.append(row)
                if (network, scale, seed, threshold, grid_start) == (
                    GRIDS[0],
                    STRESS["base_scale"],
                    SEEDS[0],
                    THRESHOLDS[0],
                    WEEKS[0][0],
                ):
                    for latency in STRESS["control_delay_steps"]:
                        control.append(
                            delay_case(
                                grid,
                                pairs,
                                energy,
                                unmet,
                                drive,
                                home,
                                external,
                                latency,
                            )
                        )
    return rows, control, grid.balance_error


def delay_case(
    grid,
    pairs,
    baseline,
    unmet,
    drive,
    home,
    external,
    latency,
    threshold=THRESHOLDS[0],
    previous_power=None,
    *,
    trace=None,
):
    """Use ideal state knowledge and apply the delay after computing the setpoint."""
    first = int(pairs.vehicle_step.iloc[0])
    e = baseline[:, first].copy()
    active = np.zeros(len(e), dtype=bool)
    if threshold < THRESHOLDS[0]:
        if previous_power is None:
            raise ValueError(
                "The previous uncontrolled state is missing for an active charging request"
            )
        active = (previous_power > 0.0) & (e < CAPACITY_KWH - 1e-8)
    held = np.zeros_like(active)
    previous_limits = np.full(len(e), HOME_KW, dtype=float)
    rows, deficits, missed = [], [0.0], 0.0
    grid.first = True
    for g, v in zip(pairs.grid_step, pairs.vehicle_step):
        grid.apply(g)
        args = (
            e,
            active,
            drive[:, v],
            home[:, v],
            external[:, v],
            CAPACITY_KWH,
            THRESHOLDS[0],
            threshold,
        )
        proposal = step(*args, np.full(len(e), HOME_KW, dtype=float))
        raw = grid.solve(proposal[2])
        held = update_hold(grid, held)
        actual, metrics, cap = choose_control(
            grid, *args[:5], THRESHOLDS[0], threshold, held, proposal, raw
        )
        if latency:
            actual = step(*args, previous_limits)
            metrics = grid.solve(actual[2])
        previous_limits = np.where(held, cap, HOME_KW)
        e, active, _, unserved, _ = actual
        dep = home[:, v] & ~home[:, v + 1]
        deficits.append(float(np.max(baseline[:, v + 1][dep] - e[dep], initial=0)))
        missed += float(np.maximum(0, unserved - unmet[:, v]).sum())
        if trace is not None:
            trace.append(metrics)
        rows.append(metrics)
    return dict(
        delay_minutes=latency * 15,
        max_additional_departure_kwh=max(deficits),
        extra_unserved_drive_kwh=missed,
        **summarize(pd.DataFrame(rows)),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    fetch_sources()
    benchmark = json.loads((ROOT / "data/field_reference.json").read_text())
    field = []
    matched = []
    archives = {}
    for seed in SEEDS:
        if not (DEMAND / f"{cohort(seed)}.json").exists():
            generate(cohort(seed), REFERENCE_THETA, VEHICLE_COUNT, seed, REFERENCE_VARIANT)
        drive, home, external, clock = demand(seed)
        archives[str(seed)] = hashlib.sha256(
            (DEMAND / f"{cohort(seed)}.npz").read_bytes()
        ).hexdigest()
        # Apply the observed 4:1:3 power mix to the first 80 vehicles.
        mixed = np.tile(benchmark["charging_power_kw_per_vehicle"], FIELD["charger_mix_repetitions"])
        mixed = np.random.default_rng(FIELD["charger_mix_seed"]).permutation(mixed)
        mix_count = len(mixed)
        for threshold in THRESHOLDS:
            for name, limits in (("11 kW", np.full(mix_count, HOME_KW, dtype=float)), ("Feldmix", mixed)):
                _, charging, _ = history(
                    drive[:mix_count],
                    home[:mix_count],
                    external[:mix_count],
                    threshold=threshold,
                    limits=limits,
                )
                matched.extend(
                    dict(seed=seed, threshold=threshold, charger=name, **row)
                    for row in sessions(charging, clock)
                )
            _, power, _ = history(drive, home, external, threshold=threshold)
            field.extend(
                dict(seed=seed, threshold=threshold, **row)
                for row in sessions(power, clock)
            )
    jobs = [(net, scale) for net in GRIDS for scale in FIELD["base_scales"]]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        blocks = list(pool.map(paired_cases, jobs))
    result = dict(
        demand_sha256=archives,
        winding_model=winding_parameters(),
        charger_comparison=matched,
        seasonal_sessions=field,
        network_cases=[row for rows, _, _ in blocks for row in rows],
        delay=[row for _, rows, _ in blocks for row in rows],
        max_balance_error_kw=max(err for _, _, err in blocks),
    )
    output = ROOT / "results/data/field_study.json"
    temp = output.with_suffix(".json.tmp")
    temp.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    temp.replace(output)


if __name__ == "__main__":
    main()
