"""Compute the 250 kVA transformer thermal response from four saved uncontrolled scans."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from emob_netz.thermal import SENSITIVITY_K22, WINDING_K22, temperature_rises, winding_parameters
from emob_netz.operating_cases import OPERATING_CASES
from emob_netz.presentation import fleet_variant
from verify_delivery import verify_thermal

RESULTS = ROOT / "results"
OUTPUT = RESULTS / "data" / "thermal_year.json"
PORTABLE_LOADS = ROOT / "data/thermal_loads.npz"
STEP = pd.Timedelta(minutes=15)
WARMUP = OPERATING_CASES["thermal"]["warmup_hours"] * 4
AMBIENT_C = OPERATING_CASES["thermal"]["ambient_c"]
ANNUAL = OPERATING_CASES["annual_scan"]


def thermal_snapshot(clock, load, oil, winding, i, minute):
    """Use a zero-based minute index. Trailing means exclude the current interval."""
    rise = float(oil[i, minute] + winding[i, minute])
    return dict(
        time=(clock[i] + pd.Timedelta(minutes=int(minute) + 1)).isoformat(),
        load_interval_start=clock[i].isoformat(),
        rise_k=rise,
        temperature_c=AMBIENT_C + rise,
        top_oil_rise_k=float(oil[i, minute]),
        winding_over_oil_k=float(winding[i, minute]),
        loading_percent=float(load[i]),
        previous_loading_percent=float(load[i - 1]),
        preceding_6h_mean_percent=float(load[i - 24 : i].mean()),
        preceding_12h_mean_percent=float(load[i - 48 : i].mean()),
    )


def thermal_peaks(clock, loading, loss_ratio, *, k22=WINDING_K22):
    """Carry both states through adjacent intervals and reinitialize after each gap."""
    if (
        len(clock) != len(loading)
        or clock.empty
        or clock.hasnans
        or not clock.is_unique
        or not clock.is_monotonic_increasing
    ):
        raise ValueError(
            "Expected a unique, ascending timeline with one load value per interval"
        )
    starts = np.r_[0, np.flatnonzero(clock[1:] - clock[:-1] != STEP) + 1]
    sections = []
    hot_peak = None
    oil_peak = None
    load_peak = None
    for start, stop in zip(starts, [*starts[1:], len(clock)]):
        if stop - start <= WARMUP:
            raise ValueError(
                "Thermal section ends during the 24-hour warm-up"
            )
        load = loading[start:stop]
        oil, winding = temperature_rises(load, loss_ratio, k22=k22)
        sections.append(
            dict(
                start=clock[start].isoformat(),
                end=(clock[stop - 1] + STEP).isoformat(),
                input_steps=int(stop - start),
                evaluated_steps=int(stop - start - WARMUP),
            )
        )
        hot = oil[WARMUP:] + winding[WARMUP:]
        row, minute = np.unravel_index(hot.argmax(), hot.shape)
        section_clock = clock[start:stop]
        if hot_peak is None or hot[row, minute] > hot_peak["rise_k"]:
            hot_peak = thermal_snapshot(
                section_clock, load, oil, winding, WARMUP + row, minute
            )
        i = WARMUP + load[WARMUP:].argmax()
        if load_peak is None or load[i] > load_peak["loading_percent"]:
            load_peak = thermal_snapshot(section_clock, load, oil, winding, i, 14)
        row, minute = np.unravel_index(oil[WARMUP:].argmax(), oil[WARMUP:].shape)
        oil_rise = float(oil[WARMUP + row, minute])
        if oil_peak is None or oil_rise > oil_peak["rise_k"]:
            time = clock[start + WARMUP + row] + pd.Timedelta(minutes=int(minute) + 1)
            oil_peak = dict(
                time=time.isoformat(),
                rise_k=oil_rise,
                temperature_c=AMBIENT_C + oil_rise,
            )
    return dict(
        sections=sections,
        evaluated_steps=sum(s["evaluated_steps"] for s in sections),
        hotspot_peak=hot_peak,
        top_oil_peak=oil_peak,
        at_max_load_interval_end=load_peak,
    )


def screen_case(run, loss_ratio, archive):
    seed, threshold = run["seed"], run["threshold"]
    path = (
        RESULTS / "generated/year_screen" / f"field_{seed}_{round(100 * threshold)}.csv"
    )
    # Each source row marks the start of an actual quarter hour in the 2016 SimBench calendar.
    epoch = pd.Timestamp("2016-01-01", tz="Europe/Berlin")
    omitted = {w["grid_start"] for w in run["omitted_weeks"]}
    mondays = pd.date_range(ANNUAL["first_grid_monday"], ANNUAL["last_grid_monday"], freq="7D", tz=epoch.tz)
    weeks = [w for w in mondays if w.date().isoformat() not in omitted]
    expected_steps = np.concatenate(
        [int((w - epoch) / STEP) + np.arange(672) for w in weeks]
    )
    week_labels = np.repeat([w.date().isoformat() for w in weeks], 672)
    if archive is None or path.exists():
        frame = pd.read_csv(
            path,
            usecols=["grid_start", "grid_step", "trafo"],
            float_precision="round_trip",
        )
        if not (
            np.array_equal(frame.grid_step, expected_steps)
            and np.array_equal(frame.grid_start, week_labels)
        ):
            raise ValueError(
                f"CSV does not contain the saved complete weeks: {path.name}"
            )
        load = frame.trafo.to_numpy()
        if archive is not None and not np.array_equal(load, archive[path.stem]):
            raise ValueError(f"The supplied load series differs from {path.name}")
    else:
        load = archive[path.stem]
    steps = expected_steps if archive is None else archive["grid_step"]
    if not np.array_equal(steps, expected_steps) or load.shape != steps.shape:
        raise ValueError(f"Incomplete or inconsistent thermal calendar: {path.name}")
    clock = pd.DatetimeIndex(epoch + pd.to_timedelta(steps * 15, unit="min"))
    peak = int(load.argmax())
    if (
        steps[peak] != run["peak_grid_step"]
        or abs(load[peak] - run["max_trafo_percent"]) > 1e-5
        or (load > 100.000001).sum() / 4 != run["hours_above_rating"]
    ):
        raise ValueError(f"The load series differs from mobility_year.json: {path.name}")
    main = thermal_peaks(clock, load, loss_ratio)
    sensitivity = thermal_peaks(clock, load, loss_ratio, k22=SENSITIVITY_K22)
    if main["top_oil_peak"] != sensitivity["top_oil_peak"]:
        raise ValueError("Winding response changed the independent top-oil result")
    case = dict(
        seed=seed,
        threshold=threshold,
        source=str(path.relative_to(ROOT)),
        loading_float64_le_sha256=hashlib.sha256(
            load.astype("<f8").tobytes()
        ).hexdigest(),
        **main,
        sensitivity_hotspot_peak=sensitivity["hotspot_peak"],
        sensitivity_at_max_load_interval_end=sensitivity["at_max_load_interval_end"],
    )
    return case, steps, load


def calculate(archive=None):
    annual = json.loads((RESULTS / "data" / "mobility_year.json").read_text())
    field = json.loads((RESULTS / "data" / "field_study.json").read_text())
    # Use the loss ratio from the original rural2 transformer in the weekly AC study.
    ratios = {
        r["loss_ratio"]
        for r in field["network_cases"]
        if r["network"] == "1-LV-rural2--0-sw"
    }
    if len(ratios) != 1:
        raise ValueError("Expected exactly one loss ratio for the rural2 transformer")
    ratio = ratios.pop()
    cases = []
    inputs = {}
    for run in annual:
        case, steps, load = screen_case(run, ratio, archive)
        if "grid_step" in inputs and not np.array_equal(steps, inputs["grid_step"]):
            raise ValueError("The four thermal load series must share one grid timeline")
        inputs["grid_step"] = steps
        inputs[Path(case["source"]).stem] = load
        cases.append(case)
    report = dict(
        network="1-LV-rural2--0-sw",
        transformer_kva=250,
        base_pq_scale=2.5,
        loss_ratio=ratio,
        ambient_c=AMBIENT_C,
        winding_model=winding_parameters(),
        warmup_hours_per_section=WARMUP / 4,
        portable_loads=str(PORTABLE_LOADS.relative_to(ROOT)),
        cases=cases,
    )
    verify_thermal(report)
    return report, inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Recompute and compare against saved results without writing files",
    )
    args = parser.parse_args()
    if args.check:
        with np.load(PORTABLE_LOADS, allow_pickle=False) as archive:
            report, _ = calculate(archive)
        saved = json.loads(OUTPUT.read_text())
        verify_thermal(saved)
        # Compare calendars and load checksums exactly. Allow rounding error in temperatures.
        for current, previous in zip(report["cases"], saved["cases"]):
            for key in (
                "hotspot_peak", "top_oil_peak", "at_max_load_interval_end",
                "sensitivity_hotspot_peak", "sensitivity_at_max_load_interval_end",
            ):
                for name, value in current[key].items():
                    if isinstance(value, float):
                        np.testing.assert_allclose(
                            value, previous[key][name], rtol=0, atol=1e-8
                        )
                        previous[key][name] = value
        if saved != report:
            raise ValueError(
                "Inputs, peak times or analysis duration differ from thermal_year.json"
            )
    else:
        report, inputs = calculate()
        with NamedTemporaryFile(dir=PORTABLE_LOADS.parent, delete=False) as tmp:
            np.savez_compressed(tmp, **inputs)
        Path(tmp.name).replace(PORTABLE_LOADS)
        with NamedTemporaryFile(mode="w", dir=RESULTS, delete=False) as tmp:
            tmp.write(json.dumps(report, indent=2, allow_nan=False) + "\n")
        Path(tmp.name).replace(OUTPUT)
    peak_case = max(report["cases"], key=lambda c: c["hotspot_peak"]["rise_k"])
    peak = peak_case["hotspot_peak"]
    line = (
        f"{peak_case['evaluated_steps'] // 96} days per variant | {peak['rise_k']:.1f} K | "
        f"{peak['temperature_c']:.1f} °C | {peak['time']} | "
        f"{fleet_variant(peak_case['seed'], peak_case['threshold'])}"
    )
    print(line.replace(".", ","))


if __name__ == "__main__":
    main()
