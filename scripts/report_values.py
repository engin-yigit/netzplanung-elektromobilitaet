"""Summarize metrics from the saved weekly and thermal results."""
from datetime import date, timedelta
from emob_netz.operating_cases import OPERATING_CASES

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


def thermal_comparison(report):
    cases = report["cases"]
    at_load = max((c["at_max_load_interval_end"] for c in cases), key=lambda p: p["loading_percent"])
    ref = next(c["hotspot_peak"] for c in cases if (c["seed"], c["threshold"]) == (1042, 1.0))
    hot = max((c["hotspot_peak"] for c in cases), key=lambda p: p["rise_k"])
    delta = {k: hot[k] - ref[k] for k in ("rise_k", "winding_over_oil_k", "top_oil_rise_k")}
    return at_load, ref, hot, delta
