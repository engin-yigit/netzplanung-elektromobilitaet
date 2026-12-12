"""Verify the published evidence without large input archives or time series."""

import itertools
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from protocol import protocol_digest
from emob_netz.thermal import winding_parameters
from report_values import (
    IDEAL_CONTROL_TOLERANCE_PP,
    RATED_CURRENT_SEARCH_TOLERANCE_PP,
    current_definition_check,
    departure_deficits,
    replacement_comparison,
)

RESULTS = ROOT / "results" / "data"


def read(name):
    return json.loads((RESULTS / name).read_text())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_link(document, target):
    url = urlsplit(target)
    if url.scheme in ("http", "https"):
        return 0
    path = unquote(url.path)
    local = (document.parent / path).resolve() if path else document
    require(not url.scheme and not url.netloc and not Path(path).is_absolute()
            and local.is_relative_to(ROOT) and local.exists(),
            f"Invalid relative link in {document.name}: {target}")
    if local.suffix.lower() == ".pdf" and url.fragment.startswith("page="):
        page = int(url.fragment.partition("=")[2])
        require(1 <= page <= len(PdfReader(local).pages),
                f"PDF page out of range in {document.name}: {target}")
    return 1


def check_document_links():
    """Count and check local links in the public Markdown and notebook."""
    links = 0
    for document in (
        ROOT / "README.md",
        ROOT / "THIRD_PARTY.md",
        ROOT / "METHODIK.md",
    ):
        links += sum(check_link(document, target) for target in
                     re.findall(r"\[[^\]]+\]\(([^)]+)\)", document.read_text()))
    notebook = ROOT / "notebooks/Netzplanung_Elektromobilitaet_Studie.ipynb"
    for cell in json.loads(notebook.read_text())["cells"]:
        if cell["cell_type"] == "markdown":
            links += sum(check_link(notebook, target) for target in
                         re.findall(r"\[[^\]]+\]\(([^)]+)\)", "".join(cell["source"])))
    return links


def check_pdf_links(path):
    reader = PdfReader(path)
    checked = 0
    for page in reader.pages:
        for item in page.get("/Annots", ()):
            annotation = item.get_object()
            if annotation.get("/Subtype") != "/Link":
                continue
            action = annotation["/A"] if "/A" in annotation else None
            if action and action.get("/S") == "/URI":
                checked += check_link(path, action["/URI"])
            if action and action.get("/S") == "/GoToR":
                target = action["/F"]
                if not isinstance(target, str):
                    target = target.get("/UF") or target["/F"]
                checked += check_link(path, target)
                destination = action["/D"]
                target_pdf = PdfReader((path.parent / unquote(target)).resolve())
                if isinstance(destination, str):
                    require(destination in target_pdf.named_destinations,
                            f"Unknown PDF destination in {path.name}: {target}")
                else:
                    require(0 <= destination[0] < len(target_pdf.pages),
                            f"PDF destination page out of range in {path.name}: {target}")
            if (action and action.get("/S") == "/GoTo") or "/Dest" in annotation:
                destination = annotation["/Dest"] if "/Dest" in annotation else action["/D"]
                if isinstance(destination, str):
                    require(destination in reader.named_destinations,
                            f"Unknown internal PDF destination in {path.name}")
                else:
                    require(any(destination[0] == p.indirect_reference for p in reader.pages),
                            f"Invalid internal PDF page reference in {path.name}")
                checked += 1
    return checked


def verify_thermal(report):
    # Independent reference peaks (8 min, 4 min, local time) for the supplied loads.
    expected = {
        (1042, 1.0): (65.45, 65.81, "2016-01-22T17:00:00+01:00"),
        (1042, 0.85): (66.57, 67.42, "2016-12-24T13:45:00+01:00"),
        (2042, 1.0): (71.92, 72.15, "2016-01-27T18:15:00+01:00"),
        (2042, 0.85): (72.76, 73.13, "2016-01-27T18:15:00+01:00"),
    }
    cases = report["cases"]
    require(
        len(cases) == 4
        and {(c["seed"], c["threshold"]) for c in cases} == set(expected),
        "Incomplete thermal comparison",
    )
    require(
        abs(report["loss_ratio"] - 3.75) < 1e-10
        and report["ambient_c"] == 35
        and report["warmup_hours_per_section"] == 24
        and report["winding_model"] == winding_parameters()
        and report["winding_model"]["time_constant_minutes"] == 4
        and report["winding_model"]["effective_minutes"] == 8
        and report["winding_model"]["sensitivity_effective_minutes"] == 4,
        "Thermal assumptions changed",
    )
    for case in cases:
        sections = case["sections"]
        require(
            [s["input_steps"] for s in sections] == [n * 672 for n in (11, 30, 8)]
            and all(s["evaluated_steps"] == s["input_steps"] - 96 for s in sections)
            and sum(s["evaluated_steps"] for s in sections)
            == case["evaluated_steps"]
            == 340 * 96,
            "Incorrect state carry-over or warm-up coverage",
        )
        main, sensitivity, time = expected[case["seed"], case["threshold"]]
        for key, rise in (("hotspot_peak", main), ("sensitivity_hotspot_peak", sensitivity)):
            p = case[key]
            require(
                abs(p["rise_k"] - rise) < 0.005
                and p["time"] == time
                and abs(p["rise_k"] - p["top_oil_rise_k"] - p["winding_over_oil_k"]) < 1e-8
                and abs(p["temperature_c"] - report["ambient_c"] - p["rise_k"]) < 1e-8,
                f"{key} differs for seed {case['seed']} and threshold {case['threshold']}",
            )
    hottest = max(cases, key=lambda c: c["hotspot_peak"]["rise_k"])["hotspot_peak"]
    ref = next(c for c in cases if (c["seed"], c["threshold"]) == (1042, 1.0))
    electrical = max(cases, key=lambda c: c["at_max_load_interval_end"]["loading_percent"])
    at_load = electrical["at_max_load_interval_end"]
    require(
        electrical is ref
        and at_load["time"] == "2016-03-09T17:30:00+01:00"
        and round(at_load["loading_percent"], 1) == 117.7
        and round(at_load["temperature_c"], 2) == 94.83
        and round(electrical["sensitivity_at_max_load_interval_end"]["temperature_c"], 2) == 97.23,
        "Reference load peak or interval-end temperature differs",
    )
    ref_hot = ref["hotspot_peak"]
    require(
        [round(hottest[k] - ref_hot[k], 2) for k in ("rise_k", "winding_over_oil_k", "top_oil_rise_k")]
        == [7.31, 5.49, 1.82], "Temperature-difference decomposition differs",
    )
    require(
        round(hottest["rise_k"], 1) == 72.8
        and round(hottest["temperature_c"], 1) == 107.8
        and round(max(c["top_oil_peak"]["temperature_c"] for c in cases), 1) == 80.0,
        "Temperature maxima differ from the reference",
    )


def verify_mv_voltage(report, interventions):
    require(
        report["network"] == "1-LV-rural2--0-sw" and report["transformer_kva"] == 400
        and report["base_pq_scale"] == 2.5 and report["reference_mv_pu"] == 1.025
        and report["sensitivity_mv_pu"] == 1.0,
        "Unexpected MV voltage comparison setup",
    )
    results = []
    for pair, original in zip(report["cases"], interventions, strict=True):
        require(
            all(pair[key] == original[key] for key in ("seed", "threshold", "demand_sha256"))
            and pair["converged_load_flows"] == 2 * 672 * len(original["weeks"])
            and pair["max_grid_balance_error_kw"] <= 1e-4,
            "MV comparison fleet, coverage or power balance differs",
        )
        for week, saved in zip(pair["weeks"], original["weeks"], strict=True):
            ref, lower = week["reference"], week["sensitivity"]
            results.append(lower)
            require(
                week["week"] == saved["week"]
                and all(abs(ref[k] - v) <= 1e-7 for k, v in saved["single400"].items())
                and lower["steps"] == ref["steps"] == 672
                and lower["max_ev_kw"] == ref["max_ev_kw"]
                and 0.90 <= lower["min_voltage_pu"] < ref["min_voltage_pu"]
                and (lower["min_voltage_pu"] < 0.95) == (lower["below_095_hours"] > 0)
                and lower["max_voltage_pu"] <= 1.05
                and ref["below_095_hours"] == 0
                and 0 <= lower["below_095_hours"] == lower["tight_voltage_hours"] <= 168
                and lower["violation_hours"] == 0,
                "MV comparison weeks, reference metrics or charging load differ",
            )
    require(
        len(results) == 21
        and sum(r["below_095_hours"] > 0 for r in results) == 20
        and sum(r["below_095_hours"] for r in results) == 26.75
        and round(min(r["min_voltage_pu"] for r in results), 4) == 0.9271
        and round(max(r["max_trafo_percent"] for r in results), 2) == 74.85
        and round(max(r["max_line_percent"] for r in results), 2) == 92.30,
        "400 kVA results at 1.00 pu differ from the documented comparison",
    )


def verify_delay_target(report, interventions):
    require(
        report["network"] == "1-LV-rural2--0-sw" and report["transformer_kva"] == 250
        and report["mv_pu"] == 1.025 and report["base_pq_scale"] == 2.5
        and report["rating_percent"] == report["reference_target_percent"] == 100
        and report["sensitivity_target_percent"] == 95 and report["release_gap_pp"] == 2
        and report["delay_minutes"] == 15,
        "Unexpected delayed-control settings",
    )
    weeks = []
    for pair, original in zip(report["cases"], interventions, strict=True):
        require(
            all(pair[k] == original[k] for k in ("seed", "threshold", "demand_sha256"))
            and pair["max_grid_balance_error_kw"] <= 1e-4
            and pair["converged_load_flows"] >= 4 * 672 * len(original["weeks"]),
            "Delayed-control input, flow count or power balance differs",
        )
        for w, saved in zip(pair["weeks"], original["weeks"], strict=True):
            ref = next(r for r in saved["control"] if r["delay_minutes"] == 15)
            require(w["week"] == saved["week"]
                    and all(abs(w["reference"][k] - v) <= 1e-7 for k, v in ref.items()),
                    "Delayed reference differs from interventions.json")
            weeks.append(w)
    for key, deficit, affected in (("reference", 3.396, 3), ("sensitivity", 3.466, 4)):
        rows = [w[key] for w in weeks]
        require(
            len(rows) == 21 and all(
                r["steps"] == 672 and r["delay_minutes"] == 15
                and r["max_trafo_percent"] > 100.000001
                and 0 < r["trafo_overload_hours"] == r["violation_hours"]
                and r["extra_unserved_drive_kwh"] == 0 for r in rows
            )
            and sum(r["trafo_overload_hours"] for r in rows) == 8.25
            and round(max(r["max_trafo_percent"] for r in rows), 2) == 117.66
            and round(max(r["max_additional_departure_kwh"] for r in rows), 3) == deficit
            and sum(any(w[key]["max_additional_departure_kwh"] > 0.50000001
                        for w in case["weeks"]) for case in report["cases"]) == affected,
            "Delayed-control results differ from the documented comparison",
        )
    differences = [w["sensitivity"]["trafo_overload_hours"] - w["reference"]["trafo_overload_hours"]
                   for w in weeks]
    require(sorted(differences) == [-0.25] + [0.0] * 19 + [0.25],
            "Unexpected change in weekly overload duration")


def verify():
    field = read("field_study.json")
    annual = read("mobility_year.json")
    thermal = read("thermal_year.json")
    verify_thermal(thermal)
    base = read("study_results.json")
    require(base["main_protocol_sha256"] == protocol_digest(ROOT / "config/study.json")
            and base["extensions_sha256"] == protocol_digest(ROOT / "config/study_extensions.json"),
            "Study protocol does not match the saved results")
    expected_omissions = [
        {"grid_start": start, "reason": "Unvollständiger Block oder Woche mit Zeitumstellung"}
        for start in ("2016-03-21", "2016-10-24", "2016-12-26")
    ]
    base_scans = base["year_screen"]["cases"]
    require(len(base_scans) == 4 and all(
        run["omitted_weeks"] == expected_omissions for run in base_scans + annual
    ), "Unexpected omitted weeks or German explanations in the annual scans")
    rows = field["network_cases"]
    require(field["winding_model"] == thermal["winding_model"],
            "Weekly and annual winding parameters differ")
    # The hottest weekly case changes with k22, unlike the annual maximum.
    for metric, threshold, rise in (
        ("peak_hotspot_rise_k_after_day1", 0.85, 61.09),
        ("sensitivity_peak_hotspot_rise_k_after_day1", 1.0, 62.23),
    ):
        require(rows and all(0 < r[metric] < float("inf") for r in rows),
                f"Invalid weekly temperature rise for {metric}")
        peak = max(rows, key=lambda row: row[metric])
        require(
            (peak["network"], peak["base"], peak["week"], peak["seed"], peak["threshold"])
            == ("1-LV-rural2--0-sw", 2.5, "2016-03-07", 1042, threshold)
            and abs(peak[metric] - rise) < 0.005,
            f"Weekly thermal peak differs for {metric}",
        )
    cases = {(1042, 1.0), (1042, 0.85), (2042, 1.0), (2042, 0.85)}
    groups = itertools.product(
        ("1-LV-rural2--0-sw", "1-LV-rural3--0-sw"),
        (1.0, 2.5),
        ("2016-03-07", "2016-08-08"),
    )
    for grid, scale, week in groups:
        block = [
            r
            for r in rows
            if (r["network"], r["base"], r["week"]) == (grid, scale, week)
        ]
        require(
            len(block) == 5
            and {(r["seed"], r["threshold"]) for r in block} == cases | {(None, None)},
            f"Missing or duplicate comparison: {grid}/{scale}/{week}",
        )
        require(all(r["steps"] == 672 for r in block), "Incomplete week")
    require(
        len(rows) == 40 and field["max_balance_error_kw"] <= 1e-4,
        "Weekly runs failed coverage or power balance checks",
    )
    require(
        len(annual) == 4 and {(r["seed"], r["threshold"]) for r in annual} == cases,
        "Incomplete annual comparison",
    )
    for run in annual:
        load_case = next(c for c in thermal["cases"] if (c["seed"], c["threshold"]) == (run["seed"], run["threshold"]))
        require(abs(load_case["at_max_load_interval_end"]["loading_percent"] - run["max_trafo_percent"]) < 1e-5,
                "Peak load in the thermal window differs from the 343-day AC run")
        require(
            run["steps"] == 343 * 96
            and run["max_balance_error_kw"] <= 1e-4,
            "Annual runs failed coverage or power balance checks",
        )
        require(
            run["demand_sha256"] == field["demand_sha256"][str(run["seed"])],
            "Different demand",
        )
        for week in rows:
            if (week["network"], week["base"], week["seed"], week["threshold"]) == (
                "1-LV-rural2--0-sw",
                2.5,
                run["seed"],
                run["threshold"],
            ):
                require(
                    week["max_trafo_percent"] <= run["max_trafo_percent"] + 1e-5
                    and week["min_voltage_pu"] >= run["min_voltage_pu"] - 1e-5,
                    "Annual and weekly extrema differ",
                )
    ref = next(r for r in annual if (r["seed"], r["threshold"]) == (1042, 1.0))
    original = next(r for r in base["year_screen"]["cases"] if r["label"] == "base250")
    require(
        ref["demand_sha256"] == original["demand_sha256"], "Reference fleet changed"
    )
    for key in (
        "max_trafo_percent",
        "min_voltage_pu",
        "violation_hours",
        "max_line_percent",
    ):
        require(
            abs(ref[key] - original["summary"][key]) < 1e-5,
            f"Reference run differs: {key}",
        )
    checks = read("interventions.json")
    require(
        len(checks) == 4 and {(r["seed"], r["threshold"]) for r in checks} == cases,
        "Missing intervention scenario",
    )
    for run in checks:
        wide = next(
            r
            for r in annual
            if (r["seed"], r["threshold"]) == (run["seed"], run["threshold"])
        )
        weeks = run["weeks"]
        require(
            run["demand_sha256"] == wide["demand_sha256"]
            and run["max_grid_balance_error_kw"] < 1e-4,
            "Intervention case demand or power balance differs",
        )
        require(
            len(weeks) == len({w["week"] for w in weeks})
            and wide["peak_week"] in {w["week"] for w in weeks},
            "Peak week is missing or a week is duplicated",
        )
        for key in ("violation_hours", "tight_voltage_hours"):
            require(
                abs(sum(w["uncontrolled"][key] for w in weeks) - wide[key]) < 1e-6,
                f"Affected hours were lost when selecting intervention weeks: {key}",
            )
        for w in weeks:
            require(
                sorted(r["delay_minutes"] for r in w["control"]) == [0, 15]
                and all(
                    r["steps"] == 672
                    for r in [*w["control"], w["single400"], w["uncontrolled"]]
                ),
                "Incomplete intervention week",
            )
    selected_weeks = [week for run in checks for week in run["weeks"]]
    reference_case = next(r for r in base["cases"] if r["spec"]["label"] == "critical_base250_all_86")
    shortfalls = departure_deficits(checks)
    service_limit = json.loads((ROOT / "config/study.json").read_text())["service_max_additional_departure_deficit_kwh"]
    require(
        len(reference_case["spec"]["blocks"]) == 8
        and round(reference_case["service"]["max_additional_departure_deficit_kwh"], 3) == 0.179
        and sum(value > service_limit for value in shortfalls) == 3
        and round(max(shortfalls), 2) == 3.40,
        "Departure shortfalls or comparison scope differ from the report",
    )
    for run in checks:
        controls = [r for w in run["weeks"] for r in w["control"]]
        immediate = [r for r in controls if r["delay_minutes"] == 0]
        delayed = [r for r in controls if r["delay_minutes"] == 15]
        require(
            max(r["max_trafo_percent"] for r in immediate) <= 100.0 + IDEAL_CONTROL_TOLERANCE_PP
            and all(abs(r["extra_unserved_drive_kwh"]) <= 1e-6 for r in immediate)
            and max(r["max_trafo_percent"] for r in delayed) > 100.0,
            "The control comparison differs from the operating decision",
        )
    replacement = replacement_comparison(selected_weeks)
    require(
        len(selected_weeks) == 21
        and round(replacement["before_pu"], 4) == 0.9408
        and round(replacement["after_pu"], 4) == 0.9541
        and round(replacement["line_percent"], 1) == 89.8
        and replacement["voltage_weeks"] == "25.01.2016 / 23.01.2017"
        and replacement["line_week"] == "04.01.2016 / 02.01.2017",
        "Transformer comparison or profile weeks differ from the report",
    )
    verify_mv_voltage(read("mv_voltage_sensitivity.json"), checks)
    verify_delay_target(read("delay_target_sensitivity.json"), checks)
    crossing = read("peak_headroom.json")
    require(
        abs(crossing["with_ev"]["trafo"] - 100.0) < RATED_CURRENT_SEARCH_TOLERANCE_PP
        and round(crossing["base_scale"], 3) == 1.774
        and round(crossing["no_ev"]["hv_kva"], 1) == 102.7
        and crossing["with_ev"]["line"] < 100.0
        and crossing["with_ev"]["umin"] >= 0.95
        and crossing["no_ev"]["ev_kw"] == 0.0
        and 0.0 < crossing["no_ev"]["hv_kva"] < crossing["with_ev"]["hv_kva"],
        "Invalid rated-current threshold",
    )
    definition = current_definition_check(crossing, read("single400_comparison.json")["original_parameters"])
    require(definition["absolute_difference_percentage_points"] < 1e-8,
            "The HV current definition differs from the saved transformer loading")
    sessions = field["charger_comparison"]
    expected = set(itertools.product(cases, ("11 kW", "Feldmix"), ("Winter", "Sommer")))
    require(
        len(sessions) == 16
        and {((r["seed"], r["threshold"]), r["charger"], r["season"]) for r in sessions}
        == expected,
        "Incomplete field comparison",
    )
    require(
        all(
            r["sessions"] > 0 and 0 < r["mean_kwh"] < 70 and r["mean_minutes"] >= 15
            for r in sessions
        ),
        "Invalid charging-session statistics",
    )
    require(
        sorted(r["delay_minutes"] for r in field["delay"]) == [0, 15]
        and all(r["steps"] == 672 for r in field["delay"]),
        "Invalid control delay results",
    )
    links = check_document_links()
    reports = ROOT / "results/reports"
    pdf_links = sum(check_pdf_links(reports / f"Netzplanung_Elektromobilitaet_{kind}_DE.pdf")
                    for kind in ("Kurzfassung", "Bericht"))
    return dict(
        paired_week_cases=len(rows),
        paired_week_ac_steps=sum(r["steps"] for r in rows),
        annual_variants=len(annual),
        thermal_evaluated_days_per_variant=[
            c["evaluated_steps"] // 96 for c in thermal["cases"]
        ],
        annual_ac_steps=sum(r["steps"] for r in annual),
        intervention_cohort_weeks=sum(len(r["weeks"]) for r in checks),
        charger_season_comparisons=len(sessions),
        current_definition_check=definition,
        checked_local_links=links,
        checked_local_pdf_links=pdf_links,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/screen_thermal_year.py"), "--check"],
        cwd=ROOT, check=True,
    )
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/replay_peak.py")], cwd=ROOT, check=True
    )
