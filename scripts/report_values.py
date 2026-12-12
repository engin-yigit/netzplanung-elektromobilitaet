"""Summarize metrics from the saved weekly and thermal results."""
from datetime import date, timedelta
import json
from pathlib import Path
from emob_netz.operating_cases import OPERATING_CASES, STUDY_CONFIG

IDEAL_CONTROL_TOLERANCE_PP = OPERATING_CASES["tolerances"]["current_rating_percentage_points"]
RATED_CURRENT_SEARCH_TOLERANCE_PP = OPERATING_CASES["tolerances"]["rated_current_search_percentage_points"]


def current_definition_check(crossing, original_transformer):
    """Reconstruct the HV current ratio at the saved rated-current crossing."""
    point = crossing["with_ev"]
    rated_kva = 1000 * original_transformer["sn_mva"]
    # The high-voltage bus is the slack bus and has the maximum voltage here.
    hv_voltage_pu = point["umax"]
    calculated = 100 * point["hv_kva"] / (rated_kva * hv_voltage_pu)
    return {
        "grid_step": crossing["grid_step"],
        "rated_kva": rated_kva,
        "hv_kva": point["hv_kva"],
        "hv_voltage_pu": hv_voltage_pu,
        "calculated_loading_percent": calculated,
        "reference_loading_percent": point["trafo"],
        "absolute_difference_percentage_points": abs(calculated - point["trafo"]),
    }


def departure_deficits(runs):
    """Find the largest additional departure shortfall per variant with immediate control."""
    return [
        max(control["max_additional_departure_kwh"]
            for week in run["weeks"] for control in week["control"]
            if control["delay_minutes"] == 0)
        for run in runs
    ]


def replacement_comparison(weeks):
    """Find voltage and line-loading extremes with weeks from both profile calendars."""
    before = min(weeks, key=lambda w: w["uncontrolled"]["min_voltage_pu"])
    after = min(weeks, key=lambda w: w["single400"]["min_voltage_pu"])
    line = max(weeks, key=lambda w: w["single400"]["max_line_percent"])

    def profile_weeks(week):
        grid = date.fromisoformat(week)
        # The profiles are offset by 52 weeks in scan_study_year.scan.
        vehicle = grid + timedelta(weeks=52)
        return f"{grid:%d.%m.%Y} / {vehicle:%d.%m.%Y}"

    return {
        "before_pu": before["uncontrolled"]["min_voltage_pu"],
        "after_pu": after["single400"]["min_voltage_pu"],
        "line_percent": line["single400"]["max_line_percent"],
        "voltage_weeks": ", ".join(profile_weeks(w) for w in dict.fromkeys([before["week"], after["week"]])),
        "line_week": profile_weeks(line["week"]),
    }


def reserve_comparison(weeks):
    """Distinguish dips below the reserve band from decision violations."""
    lower, upper = STUDY_CONFIG["voltage_sensitivity"]
    ideal = [next(c for c in w["control"] if c["delay_minutes"] == 0) for w in weeks]
    dips = [c for c in ideal if c["min_voltage_pu"] < lower]
    # tight_voltage_hours combines both edges. Check before attributing it to dips.
    durations = {c["tight_voltage_hours"] for c in dips}
    if max(c["max_voltage_pu"] for c in ideal) > upper or len(durations) != 1:
        raise ValueError("Review the reserve-band description for the new voltage profile")
    return {
        "ideal_min_pu": min(c["min_voltage_pu"] for c in ideal),
        "dip_count": len(dips),
        "minutes_per_dip_week": round(60 * durations.pop()),
        "margin_pu": min(w["single400"]["min_voltage_pu"] for w in weeks) - lower,
        "extra_drive_kwh": max(c["extra_unserved_drive_kwh"] for c in ideal),
    }


def sensitivity_values():
    """Reduce the two paired experiments without pooling unlike operating points."""
    data = Path(__file__).resolve().parents[1] / "results/data"
    def cases(name):
        report = json.loads((data / f"{name}_sensitivity.json").read_text())
        return {(r["seed"], r["threshold"]): r["weeks"] for r in report["cases"]}

    mv, delay = cases("mv_voltage"), cases("delay_target")
    keys = sorted(mv, key=lambda k: (k[0], -k[1]))
    if len(keys) != 4 or mv.keys() != delay.keys() or any(
        [w["week"] for w in mv[k]] != [w["week"] for w in delay[k]] for k in keys
    ):
        raise ValueError("Sensitivity comparisons use different fleets or weeks")
    results = {}
    for mode in ("reference", "sensitivity"):
        voltage = [min(w[mode]["min_voltage_pu"] for w in mv[k]) for k in keys]
        deficit = [max(w[mode]["max_additional_departure_kwh"] for w in delay[k]) for k in keys]
        mv_rows = [w[mode] for k in keys for w in mv[k]]
        delayed = [w[mode] for k in keys for w in delay[k]]
        results[mode] = dict(
            voltage=voltage, deficit=deficit,
            dips=sum(r["below_095_hours"] > 0 for r in mv_rows),
            dip_hours=sum(r["below_095_hours"] for r in mv_rows),
            trafo=max(r["max_trafo_percent"] for r in mv_rows),
            line=max(r["max_line_percent"] for r in mv_rows),
            peak=max(r["max_trafo_percent"] for r in delayed),
            hours=sum(r["trafo_overload_hours"] for r in delayed),
            affected=sum(v > STUDY_CONFIG["service_max_additional_departure_deficit_kwh"] for v in deficit),
        )
    return keys, results["reference"], results["sensitivity"]


def thermal_comparison(report):
    cases = report["cases"]
    at_load = max((c["at_max_load_interval_end"] for c in cases), key=lambda p: p["loading_percent"])
    ref = next(c["hotspot_peak"] for c in cases if (c["seed"], c["threshold"]) == (1042, 1.0))
    hot = max((c["hotspot_peak"] for c in cases), key=lambda p: p["rise_k"])
    delta = {k: hot[k] - ref[k] for k in ("rise_k", "winding_over_oil_k", "top_oil_rise_k")}
    return at_load, ref, hot, delta
