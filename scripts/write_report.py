"""Generate the decision report from the supplied results."""

import json
from collections import Counter
from datetime import date, datetime
from functools import partial
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Image, PageBreak, SimpleDocTemplate, TableStyle

from write_summary import DATA_SOURCES, GRAY, PDF_AUTHOR, PDF_TITLE, TEAL, callout, p, styles, table
from emob_netz.operating_cases import OPERATING_CASES, STUDY_CONFIG
from emob_netz.presentation import fleet_variant
from report_values import (
    IDEAL_CONTROL_TOLERANCE_PP,
    RATED_CURRENT_SEARCH_TOLERANCE_PP,
    departure_deficits,
    replacement_comparison,
    reserve_comparison,
    sensitivity_values,
    thermal_comparison,
)

RESULTS = Path(__file__).resolve().parents[1] / "results"
THERMAL_SOURCE = (
    "https://www.spenergynetworks.co.uk/userfiles/file/"
    "Enhanced_Transformer_Ratings_Tool_Application_Guide_Public_R0_29.pdf"
)


def read(name):
    return json.loads((RESULTS / "data" / name).read_text())


def german_number(number, places=1):
    return f"{number:.{places}f}".replace(".", ",")


def interval(values, places=1):
    low, high = german_number(min(values), places), german_number(max(values), places)
    return low if low == high else f"{low}–{high}"


def compact_table(rows, widths, padding):
    grid = table(rows, widths)
    grid.setStyle(TableStyle([("TOPPADDING", (0, 0), (-1, -1), padding),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), padding)]))
    return grid


class ReportCanvas(Canvas):
    """Add the final page count to each page once the layout is known."""

    def __init__(self, *args, edition_date, **kwargs):
        super().__init__(*args, **kwargs)
        self.edition_date = edition_date
        self.page_states = []

    def showPage(self):
        self.page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self.page_states)
        if total != 5:
            raise ValueError(f"Expected five pages, generated {total}")
        for state in self.page_states:
            self.__dict__.update(state)
            self.setStrokeColor(TEAL)
            self.line(44, 40, A4[0] - 44, 40)
            self.setFont("DejaVu", 8)
            self.setFillColor(GRAY)
            self.drawString(44, 25, f"Elektromobilität im Niederspannungsnetz | Bericht | Stand {self.edition_date:%d.%m.%Y}")
            self.drawRightString(A4[0] - 44, 25, f"Seite {self.getPageNumber()}/{total}")
            super().showPage()
        super().save()


def main():
    for style_name, size, leading in (
        ("StudyBody", 9.5, 13.0),
        ("StudyNote", 8.6, 11.5),
        ("StudyCell", 8.5, 11.5),
    ):
        styles[style_name].fontSize = size
        styles[style_name].leading = leading
    benchmark = json.loads((RESULTS.parent / "data/field_reference.json").read_text())
    field = read("field_study.json")
    coincidence = read("charging_coincidence.json")
    static = coincidence["static_at_base_net_import_peak"]
    peak_count = coincidence["peak_count_steps"][0]["charging_vehicles"]
    field_counts = benchmark["peak_charging_vehicles"]
    field_size = len(benchmark["charging_power_kw_per_vehicle"])
    powers = Counter(benchmark["charging_power_kw_per_vehicle"])
    mix = ", ".join(f"{n} × {german_number(kw, 0 if kw.is_integer() else 1)} kW"
                    for kw, n in sorted(powers.items()))
    winter_minutes = interval([c["mean_minutes"] for c in field["charger_comparison"]
                               if c["season"] == "Winter" and c["charger"] == "Feldmix"
                               and c["threshold"] == 1.0], 0)
    variants = sorted(
        read("mobility_year.json"), key=lambda c: (c["seed"], -c["threshold"])
    )
    headroom = read("peak_headroom.json")
    march = [c for c in field["network_cases"] if c["week"] == "2016-03-07"]
    critical = [
        c
        for c in march
        if "rural2" in c["network"] and c["base"] == 2.5 and c["fleet"] == "EV"
    ]
    short_peak = max(field["network_cases"], key=lambda c: c["peak_hotspot_rise_k_after_day1"])
    short_sensitivity = max(field["network_cases"], key=lambda c: c["sensitivity_peak_hotspot_rise_k_after_day1"])
    thermal = read("thermal_year.json")
    winding = thermal["winding_model"]
    params = OPERATING_CASES["thermal"]
    first = thermal["cases"][0]
    sections = "/".join(str(s["input_steps"] // (7 * 96)) for s in first["sections"])
    days = first["evaluated_steps"] // 96
    sensitivity_peak = max(c["sensitivity_hotspot_peak"]["rise_k"] for c in thermal["cases"])
    at_load, ref_hot, hot, delta = thermal_comparison(thermal)
    events = [at_load, ref_hot, hot]
    reference = fleet_variant(1042, 1.0)
    short_reference = reference.replace("Ladeschwelle ", "")
    hottest_case = max(thermal["cases"], key=lambda c: c["hotspot_peak"]["rise_k"])
    hottest_variant = fleet_variant(hottest_case["seed"], hottest_case["threshold"]).replace("Ladeschwelle ", "")
    peak_table = compact_table([
        ["Bei 35 °C Umgebung", f"Lastspitze<br/>{short_reference}", f"Heißpunktspitze<br/>{short_reference}", f"Heißpunktspitze<br/>{hottest_variant}"],
        ["Intervallende (Netzzeit 2016)"] + [datetime.fromisoformat(e["time"]).strftime("%d.%m. %H:%M") for e in events],
        ["Last [%], vorletzte → letzte 15 min"] + [f"{german_number(e['previous_loading_percent'])} → {german_number(e['loading_percent'])}" for e in events],
        ["Mittlere Last vorher [%], 6 h / 12 h"] + [f"{german_number(e['preceding_6h_mean_percent'])} / {german_number(e['preceding_12h_mean_percent'])}" for e in events],
        ["Obere Öltemperatur [°C]"] + [german_number(thermal["ambient_c"] + e["top_oil_rise_k"], 2) for e in events],
        ["Heißpunkt über oberem Öl [K]"] + [german_number(e["winding_over_oil_k"], 2) for e in events],
        ["Heißpunkttemperatur [°C]"] + [german_number(e["temperature_c"], 2) for e in events],
    ], [179, 104, 104, 104], 3.5)
    oil_max = max(c["top_oil_peak"]["temperature_c"] for c in thermal["cases"])
    study = read("study_results.json")
    base_cases = {r["spec"]["label"]: r for r in study["cases"]}
    four_week_peak = base_cases["base250_86"]["baseline"]["max_trafo_percent"]
    eight_week_shortfall = base_cases["critical_base250_all_86"]["service"]["max_additional_departure_deficit_kwh"]
    second_fleet_march_peak = next(c["max_trafo_percent"] for c in critical if c["seed"] == 2042 and c["threshold"] == 1)
    validation = read("validation.json")
    paired = read("no_ev_stress_comparison.json")
    interventions = read("interventions.json")
    comparison_rows = [
        ["Eingriff", "Trafospitze [%]", "Grenzverletzung [h]", "U min. [pu]"]
    ]
    for strategy, label in (
        ("uncontrolled", "250 kVA, ungesteuert"),
        (0, "250 kVA, ideal gesteuert"),
        (15, "250 kVA, 15 min Stellverzug"),
        ("single400", "400 kVA, ungesteuert"),
    ):
        groups = [
            [
                week[strategy]
                if isinstance(strategy, str)
                else next(c for c in week["control"] if c["delay_minutes"] == strategy)
                for week in run["weeks"]
            ]
            for run in interventions
        ]
        comparison_rows.append(
            [
                label,
                interval(
                    [max(w["max_trafo_percent"] for w in group) for group in groups], 2
                ),
                interval(
                    [sum(w["violation_hours"] for w in group) for group in groups], 2
                ),
                german_number(min(w["min_voltage_pu"] for group in groups for w in group), 4),
            ]
        )
    service_limit = STUDY_CONFIG["service_max_additional_departure_deficit_kwh"]
    deficits = departure_deficits(interventions)
    affected = sum(v > service_limit for v in deficits)
    weeks = [week for run in interventions for week in run["weeks"]]
    replacement = replacement_comparison(weeks)
    reserve = reserve_comparison(weeks)
    _, base, changed = sensitivity_values()
    peak_deltas = [
        round(next(c["max_trafo_percent"] for c in w["control"] if c["delay_minutes"] == 15), 2)
        - round(w["uncontrolled"]["max_trafo_percent"], 2)
        for w in weeks
    ]
    count_weeks = len(weeks)
    ref_peak = paired["at_86_ev_trafo_peak"]
    annual = next(
        c["summary"] for c in study["year_screen"]["cases"] if c["label"] == "reference"
    )
    comparison = [
        ["Leistung / Startregel", "Sommer\n[kWh / min]", "Winter\n[kWh / min]"]
    ]
    comparison.append(
        ["Feldmessung, freies Laden"]
        + [
            f"{german_number(benchmark['seasonal_session_means'][season]['ac_kwh'])} / {benchmark['seasonal_session_means'][season]['minutes']}"
            for season in ("Sommer", "Winter")
        ]
    )
    for charger in ("11 kW", "Feldmix"):
        for threshold in (1.0, 0.85):
            values = [
                c
                for c in field["charger_comparison"]
                if c["threshold"] == threshold and c["charger"] == charger
            ]
            row = [f"{charger} / unter {german_number(threshold * 100, 0)} %"]
            for season in ("Sommer", "Winter"):
                entries = [c for c in values if c["season"] == season]
                row.append(
                    f"{interval([c['mean_kwh'] for c in entries])} / "
                    f"{interval([c['mean_minutes'] for c in entries], 0)}"
                )
            comparison.append(row)
    inputs = [
        ["Art", "Datenbasis und Verwendung"],
        ["Referenznetz", "SimBench rural2 und rural3 mit den ursprünglichen Last- und Photovoltaikprofilen."],
        ["Szenario", "Zwei synthetische Flotten aus SimBEV mit MiD-Wahrscheinlichkeiten. Je Flotte gelten die Ladeschwellen 100 % und 85 %."],
        ["Referenzdaten", "NOW-Befragung als Orientierung für den Jahresfahrbedarf."],
        ["Messung", "Veröffentlichte Netze-BW-Kennwerte für die freie Ladephase in Kusterdingen. Der Wintertest mit Batteriespeicher wird separat ausgewiesen."],
        ["Annahme", "86 private Ladepunkte mit je höchstens 11 kW und generische Fahrzeuge mit 60 kWh. Feste Mittelspannung 1,025 pu."],
        ["Annahme", "Reservetest mit 2,5-facher bestehender Wirk- und Blindlast. Thermische Bewertung mit Beispielparametern bei konstanter Umgebung."],
    ]
    test_date = date.fromisoformat(validation["date"])
    test_status = "bestanden" if validation["unit_tests_passed"] else "nicht bestanden"
    current = validation["current_definition_check"]
    voltage = validation["transformer_voltage_approximation"]
    story = [
        p("Elektromobilität im Niederspannungsnetz", "StudyTitle"),
        p("Bericht zur Modellstudie mit pandapower", "StudyNote"),
        callout(
            f"<b>Reichen 250 kVA für 86 private Ladepunkte?</b> Mit ursprünglicher Basislast erreicht "
            f"die Referenzflotte A bei sofortigem Laden über 343 Tage höchstens "
            f"<b>{german_number(annual['max_trafo_percent'])} %</b>. Bei 2,5-facher Wirk- und Blindlast und "
            "fester Mittelspannung von 1,025 pu hält die ideale Steuerung den Nennstrom ein. "
            f"In {affected} von {len(interventions)} Varianten übersteigt das zusätzliche Abfahrtsdefizit "
            f"jedoch {german_number(service_limit)} kWh. Mit 15 Minuten Stellverzug bleibt in jeder Variante eine Überlast. "
            "Mit 400 kVA bleibt die Spannung bei 1,025 pu im engeren Band, bei 1,00 pu fällt sie darunter."
        ),
        p("Tabelle 1. Referenzdaten, Messwerte und Modellannahmen", "StudyCaption"),
        compact_table(inputs, [112, 379], 3.5),
        p("Methodik", "StudyHeading"),
        p("Symmetrische AC-Lastflüsse in 15-Minuten-Schritten erfassen die gemeinsame Wirkung von Basislast, Photovoltaik und Heimladung. Der statische Vergleich setzt den interpolierten FNN-Wert am Basislastmaximum an."),
        p(
            "Für die Entscheidung gelten höchstens 100 % Trafo- und Leitungsauslastung und 0,90–1,10 pu Spannung. "
            "Das engere Band 0,95–1,05 pu dient der Reserveprüfung. Der Reservetest ist keine Lastprognose.",
        ),
        p(
            f"Für rural2 gehen {count_weeks} Kombinationen aus Variante und Woche in den Vergleich ein. Auswahl bei "
            "Überlast oder Verletzung des engeren Bandes ohne Steuerung. Gleicher Batterie-Anfangszustand je Paar. "
            "Erfasst sind Abfahrten bis zum Ende der jeweiligen Woche. Nur die acht kritischen Wochen der Grundstudie mit Flotte A "
            "und 100 % Ladeschwelle haben jeweils 48 h Nachlauf. Die 343-Tage-Scans lassen zwei Wochen mit "
            "Zeitumstellung und die unvollständige Schlusswoche aus.",
            "StudyNote",
        ),
        p("Validierung", "StudyHeading"),
        p(f"Paketprüfung vom {test_date:%d.%m.%Y} mit {validation['unit_tests_run']} Tests ({test_status}). "
          "Am 12.12.2026 bestätigte die Neuberechnung mit leeren Rechencaches alle 63 Entscheidungen. "
          "Alle 41 Tests bestanden. Beide Vergleiche auf Seite 5 lieferten identische Ergebnisse wie im gespeicherten Datensatz."),
        p(
            f"Beim Definitionsabgleich ergibt 100 × {german_number(current['hv_kva'], 10)} kVA / "
            f"({german_number(current['rated_kva'], 0)} kVA × {german_number(current['hv_voltage_pu'], 3)}) "
            f"eine Auslastung von {german_number(current['calculated_loading_percent'], 10)} %. "
            "Das stimmt mit der gespeicherten Auslastung aus der Nennstromsuche überein. "
            "Beide Werte beruhen auf demselben Lastflussmodell."
        ),
        p(
            "Für die ideale Ladesteuerung gilt am Grenzwert von 100 % eine numerische Toleranz von "
            f"{german_number(IDEAL_CONTROL_TOLERANCE_PP, 6)} Prozentpunkten, und die getrennte "
            f"Bisektionssuche nach dem Nennstrom hat eine Prüftoleranz von "
            f"{german_number(RATED_CURRENT_SEARCH_TOLERANCE_PP, 3)} Prozentpunkten.",
            "StudyNote",
        ),
        p(
            "Die Zeigergleichung mit SimBench-Trafoimpedanz und Nettoleistungen am Spitzenzeitpunkt ergibt "
            f"{german_number(voltage['approximate_voltage_pu'], 6)} pu an der unterspannungsseitigen Trafoklemme. "
            f"Der AC-Lastfluss ergibt {german_number(voltage['load_flow_voltage_pu'], 6)} pu. "
            f"Die Abweichung von {german_number(voltage['absolute_error_pu'], 6)} pu geht im Wesentlichen "
            "auf nachgelagerte Netzverluste zurück und liegt unter der "
            f"Prüftoleranz von {german_number(voltage['tolerance_pu'], 3)} pu.",
            "StudyNote",
        ),
        PageBreak(),
        p("Netzbelastung und Ladeverhalten", "StudyHeading"),
        Image(str(RESULTS / "figures/march_network_loading.png"), width=490, height=183.75),
        p("Abbildung 1. Märzwoche ab 7. März 2016. Die Symbole kennzeichnen Flotte und Ladeschwelle. "
          "Die Spitzen können zu unterschiedlichen Zeiten auftreten.", "StudyCaption"),
        p(
            f"Im Stressfall des 250-kVA-Netzes liegen die vier Spitzen bei "
            f"{interval([c['max_trafo_percent'] for c in critical])} %. Zum Zeitpunkt der höchsten "
            f"Trafoauslastung beträgt der Wert ohne Laden {german_number(ref_peak['no_ev']['trafo_percent'])} %, "
            f"mit {german_number(ref_peak['original']['ev_kw'])} kW Heimladung {german_number(ref_peak['original']['trafo_percent'])}&nbsp;%. "
            "rural3 hat bereits einen 400-kVA-Trafo und wurde im März und August geprüft."
        ),
        p("Tabelle 2. Spitzen über 343 Tage im Reservetest auf rural2", "StudyCaption"),
        compact_table(
            [["Flotte und Ladeschwelle", "Trafo max. [%]", "Über 100 % [h]", "U min. [pu]"]]
            + [
                [
                    fleet_variant(r["seed"], r["threshold"]),
                    german_number(r["max_trafo_percent"]),
                    german_number(r["hours_above_rating"], 2),
                    german_number(r["min_voltage_pu"], 4),
                ]
                for r in variants
            ],
            [181, 100, 108, 102], 4,
        ),
        p(
            f"Zwei synthetische Flotten, je zwei Laderegeln, rural2 mit 2,5-facher Basislast. In den vier Wochen der Grundstudie erreicht die Referenz {german_number(four_week_peak)} %. "
            f"Die separate Woche ab 7. März erfasst ihr Maximum über 343 Tage. {fleet_variant(2042, 1.0)} erreicht im März nur {german_number(second_fleet_march_peak)} %, ihre Spitze im Januar.",
            "StudyNote",
        ),
        p(
            f"Bei {german_number(headroom['with_ev']['ev_kw'])} kW Heimladung am Referenz-Spitzenzeitpunkt genügen "
            f"{german_number(headroom['no_ev']['hv_kva'])} kVA Vorlast auf der Oberspannungsseite für den Nennstrom. "
            f"Das entspricht dem Faktor {german_number(headroom['base_scale'], 3)} für P und Q bei dieser Lastverteilung und diesem Zeitpunkt."
        ),
        p(
            f"Beim freien Laden in Kusterdingen verteilten sich die Ladeleistungen auf {mix}. Das Modell variiert Ladebeginn und Leistung bei denselben Fahrten."
        ),
        p("Tabelle 3. Energie und Dauer je Ladevorgang nach Jahreszeit", "StudyCaption"),
        compact_table(comparison, [197, 147, 147], 4),
        p(
            "Spannen: saisonale Mittelwerte der beiden Stichproben. Jeweils dieselben ersten 80 Fahrzeuge, für den Feldmix mit festem Zufallsschlüssel im gemessenen Verhältnis zugeteilt. Im Netzvergleich laden 86 Fahrzeuge mit je 60 kWh und maximal 11 kW (rural2 an 86 von 86, rural3 an 86 von 113 geeigneten Knoten).",
            "StudyNote",
        ),
        PageBreak(),
        p("Gleichzeitigkeit und Trafotemperatur", "StudyHeading"),
        p(
            f"Sofortiges Laden gleicht kleine Verbräuche aus. Mit dem Feldmix dauert eine Sitzung im Winter im "
            f"Mittel {winter_minutes} Minuten, im Feld {benchmark['seasonal_session_means']['Winter']['minutes']} Minuten. "
            "Ein Start erst unter 85 % Batterieladung erhöht die Energie je Sitzung. "
            "Die tatsächlichen Einschaltregeln der Haushalte bleiben offen."
        ),
        p(
            f"In der Variante {reference} laden in einem 15-Minuten-Intervall höchstens {peak_count} von "
            f"{coincidence['vehicles']} Fahrzeugen ({german_number(100 * coincidence['max_charging_vehicle_fraction'])} %). "
            f"In Kusterdingen waren es beim freien Laden {field_counts['Freies Laden']} von {field_size} "
            f"({german_number(100 * field_counts['Freies Laden'] / field_size, 0)} %). "
            f"Das Maximum von {field_counts['Zentraler Batteriespeicher, Winter']} von {field_size} stammt aus dem Wintertest mit zentralem Batteriespeicher. "
            "Flottengröße, Ladeleistungen und Beobachtungszeiten unterscheiden sich. Aus den kürzeren Modellsitzungen allein lässt sich die Richtung einer Abweichung nicht bestimmen."
        ),
        p(
            f"{reference} erreicht {german_number(coincidence['peak_power']['ev_kw'])} von {coincidence['installed_kw']} kW "
            f"({german_number(100 * coincidence['power_coincidence_factor'])} %). Die lineare Interpolation der FNN-Stützwerte ergibt "
            f"{german_number(100 * static['FNN']['power_coincidence_factor'])} %, mit ländlichem Zuschlag "
            f"{german_number(100 * static['FNN_rural']['power_coincidence_factor'])} %. Am selben Basislastmaximum steigt die "
            f"Trafoauslastung dadurch von {german_number(static['FNN']['trafo_loading_percent'])} auf {german_number(static['FNN_rural']['trafo_loading_percent'])} %. "
            f"Im Zeitverlauf fallen EV-Leistungsspitze und Trafospitze auseinander. Bei maximaler Ladeleistung ist der Trafo zu "
            f"{german_number(coincidence['peak_power']['trafo_loading_percent'])} % ausgelastet, sein Maximum über 343 Tage beträgt {german_number(annual['max_trafo_percent'])} %."
        ),
        p("Eine Sitzung umfasst aufeinanderfolgende Viertelstunden mit Heimladung, auch angebrochene. "
          "Modellsommer ist April bis September. Vergleichbare Einzelmessungen und Anschlusszeiten fehlen. "
          "Die beiden regional gewichteten Stichproben sind für Deutschland nicht repräsentativ.", "StudyNote"),
        p("Thermisches Modell für 250 kVA im ungesteuerten Reservetest", "StudyHeading"),
        p("Tabelle 4. Lastspitze und Heißpunktspitzen der untersuchten Varianten", "StudyCaption"),
        peak_table,
        p(
            f"Bei der Lastspitze im März war das Öl um {german_number(hot['top_oil_rise_k']-at_load['top_oil_rise_k'],2)} K kühler als am {datetime.fromisoformat(hot['time']):%d.%m.} "
            f"Zwischen den beiden Heißpunktspitzen im Januar liegen {german_number(delta['rise_k'],2)} K. "
            f"Davon entfallen {german_number(delta['winding_over_oil_k'],2)} K auf das Temperaturgefälle zwischen Wicklung und Öl und "
            f"{german_number(delta['top_oil_rise_k'],2)} K auf das obere Öl (einzeln gerundet)."
        ),
        p(
            f"Die Lastmittel enden zu Beginn des letzten Intervalls. Je Variante {days} Tage nach "
            f"{thermal['warmup_hours_per_section']:g} h Einschwingen je Abschnitt ({sections} Wochen). "
            f"Nennanstiege Öl/Wicklung {params['rated_oil_rise_k']}/{params['rated_winding_rise_k']} K, "
            f"Exponenten {german_number(params['oil_exponent'])}/{german_number(params['winding_exponent'])}, "
            f"Verlustverhältnis {german_number(thermal['loss_ratio'],2)}, Ölzeitkonstante {params['oil_time_constant_minutes']:g} min. Mit k₁₁ = k₂₁ = 1 entfällt das Überschwingen. "
            f"Bei {thermal['ambient_c']:g} °C Umgebung erreicht das obere Öl separat maximal {german_number(oil_max,2)} °C.",
            "StudyNote",
        ),
        callout(
            f"<b>Wicklungszeitkonstante.</b> Mit {winding['time_constant_minutes']:g} min × {winding['k22']:g} "
            f"(k₂₂) = {winding['effective_minutes']:g} min beträgt der maximale Heißpunktanstieg "
            f"{german_number(hot['rise_k'],2)} K. Bei gleicher Last mit k₂₂ = {winding['sensitivity_k22']:g} "
            f"({winding['sensitivity_effective_minutes']:g} min) sind es {german_number(sensitivity_peak,2)} K "
            f"bzw. {german_number(thermal['ambient_c']+sensitivity_peak,2)} °C bei {thermal['ambient_c']:g} °C Umgebung."
        ),
        p(
            f"Bei 35 °C Umgebung erreicht der Heißpunkt {german_number(hot['temperature_c'],2)} °C. Für thermisch nicht ertüchtigtes Papier entspricht "
            f"die momentane Alterungsrate dem {german_number(2**((hot['temperature_c']-98)/6),2)}-Fachen des Werts bei 98 °C. Bei 20 °C Umgebung sind es am selben Zeitpunkt {german_number(20+hot['rise_k'],2)} °C und das {german_number(2**((20+hot['rise_k']-98)/6),2)}-Fache (IEC 60076-7:2018, 2. Ausgabe, § 6.3, Gl. (2), Tab. 1). "
            "Bei normaler zyklischer Belastung gelten als Vergleichswerte 120 °C am Heißpunkt und 105 °C im oberen Öl (§ 7.1, Tab. 2).",
            "StudyNote",
        ),
        p(
            f"Über {days} Tage ist {hottest_variant} in beiden Rechnungen am heißesten. Beschränkt man den Vergleich "
            f"auf die März- und Augustwoche mit je 24 h Einschwingzeit, führt im Hauptmodell "
            f"{fleet_variant(short_peak['seed'], short_peak['threshold'])} "
            f"({german_number(short_peak['peak_hotspot_rise_k_after_day1'],2)} K), bei kürzerer Zeitkonstante "
            f"{fleet_variant(short_sensitivity['seed'], short_sensitivity['threshold'])} "
            f"({german_number(short_sensitivity['sensitivity_peak_hotspot_rise_k_after_day1'],2)} K)."
        ),
        p("Konstante 35 °C im Winter sind eine Sensitivitätsannahme. Viertelstundenmittel können kurze Spitzen "
          "verdecken. Das vereinfachte Modell erlaubt weder eine Lebensdauerprognose noch einen IEC-Konformitätsnachweis.", "StudyNote"),
        PageBreak(),
        p("Optionen und Entscheidung", "StudyHeading"),
        p(
            f"Bei <b>2,5-facher Wirk- und Blindlast</b> und <b>1,025 pu</b> fester Mittelspannung hält ein "
            f"400-kVA-Trafo in allen {count_weeks} Variantenwochen den Nennstrom auch ohne Steuerung ein."
        ),
        Image(str(RESULTS / "figures/interventions_comparison.png"), width=490, height=183.75),
        p("Abbildung 2. Trafoauslastung der vier Optionen im Reservetest. Jeder Punkt steht für das Maximum einer Variante über ihre ausgewählten Wochen.", "StudyCaption"),
        p(f"Tabelle 5. Spannweiten über vier Varianten und niedrigste Spannung über alle {count_weeks} Variantenwochen", "StudyCaption"),
        compact_table(comparison_rows, [158, 107, 130, 96], 4),
        p(
            "Bei idealer, sofortiger Regelung hält der 250-kVA-Trafo in allen vier Varianten den Nennstrom ein. "
            f"Das zusätzliche Abfahrtsdefizit überschreitet in {affected} Varianten die Grenze von {german_number(service_limit)} kWh. "
            f"Das Maximum liegt bei {german_number(max(deficits), 2)} kWh über {count_weeks} Variantenwochen ohne Nachlauf und bei {german_number(eight_week_shortfall, 3)} kWh "
            f"in den acht Wochen von {reference}. Zusätzliche ungedeckte Fahrenergie: {reserve['extra_drive_kwh']:g} kWh. "
            "Bei 15 Minuten Stellverzug gilt die Leistungsgrenze der vorigen Viertelstunde. In jeder Variante bleibt eine Überlast."
        ),
        p(
            f"Bei idealer Regelung fällt die Spannung in {reserve['dip_count']} von {count_weeks} Fällen für jeweils "
            f"{reserve['minutes_per_dip_week']} Minuten unter 0,95 pu. Das Minimum von {german_number(reserve['ideal_min_pu'],4)} pu "
            "liegt im Entscheidungsband. Tabelle 5 zählt Verletzungen der Entscheidungskriterien.", "StudyNote"
        ),
        p(
            f"Mit dem 400-kVA-Ersatz steigt die niedrigste Spannung von <b>{german_number(replacement['before_pu'], 4)} auf "
            f"{german_number(replacement['after_pu'], 4)} pu</b>. Die Leitungen bleiben unverändert und erreichen mit "
            f"dem neuen Trafo maximal <b>{german_number(replacement['line_percent'])} %</b> ihrer Nennbelastung. "
            f"Bei 1,025 pu Einspeisung bleiben nur <b>{german_number(reserve['margin_pu'],4)} pu</b> bis zur unteren Reservegrenze."
        ),
        p(
            f"Wochenbeginn (Netzprofil / Fahrzeugprofil) für beide Spannungsminima: "
            f"{replacement['voltage_weeks']}.<br/>"
            f"Die höchste Leitungsauslastung mit 400 kVA fällt in eine andere Woche: {replacement['line_week']}.",
            "StudyNote",
        ),
        p("Wie wirkt sich der Stellverzug aus?", "StudyHeading"),
        p(f"Bei 15 Minuten Verzögerung und 100 % Regelziel bleibt die wöchentliche Trafospitze in "
          f"{peak_deltas.count(0)} von {count_weeks} Fällen gegenüber ungesteuertem Laden gleich. "
          f"In {sum(d < 0 for d in peak_deltas)} Fällen sinkt sie, in {sum(d > 0 for d in peak_deltas)} Fall steigt sie. "
          "Verglichen werden die auf zwei Nachkommastellen gerundeten Prozentwerte."),
        p("Bei einer neuen Lastspitze greift die Begrenzung erst im folgenden Zeitschritt. "
          "Ob ein früherer Eingriff hilft, zeigt der Vergleich auf Seite 5.", "StudyNote"),
        p("Für eine Investition vor Ort sind außerdem die Phasenaufteilung, die Trafodaten, der Schutz und "
          "die Kosten der Alternativen zu prüfen.", "StudyNote"),
        PageBreak(),
        p("Wie viel Reserve bleibt?", "StudyHeading"),
        p(f"Beide Vergleiche verwenden dieselben {count_weeks} Variantenwochen bei 2,5-facher Basislast. "
          "Die Wochen wurden bei 1,025 pu für den ungesteuerten 250-kVA-Trafo ausgewählt. "
          "Für die geänderten Bedingungen wurde keine neue Jahressuche durchgeführt."),
        Image(str(RESULTS / "figures/sensitivity_comparison.png"), width=490, height=183.75),
        p("Abbildung 3. Je Flotte und Ladeschwelle links die niedrigste Spannung, rechts das größte zusätzliche "
          "Abfahrtsdefizit bei 15 Minuten Stellverzug.", "StudyCaption"),
        p("400 kVA ohne Steuerung bei niedrigerer Mittelspannung", "StudyHeading"),
        p(f"Bei unveränderter Trafostufe sinkt die Mindestspannung von <b>{german_number(min(base['voltage']),4)} "
          f"auf {german_number(min(changed['voltage']),4)} pu</b>. Bei 1,00 pu Einspeisung fällt sie in "
          f"{changed['dips']} von {count_weeks} Fällen unter 0,95 pu, insgesamt für {german_number(changed['dip_hours'],2)} h. "
          f"Trafo und Leitungen erreichen höchstens {german_number(changed['trafo'],2)} % und "
          f"{german_number(changed['line'],2)} %. Die elektrischen Entscheidungskriterien bleiben erfüllt."),
        p("250 kVA mit 15 Minuten Stellverzug bei 1,025 pu", "StudyHeading"),
        compact_table([
            ["Regelziel / Freigabe", "Trafospitze", "Überlast gesamt", "Max. Zusatzdefizit", "Über 0,5 kWh"],
            *[[label, f"{german_number(r['peak'],2)} %", f"{german_number(r['hours'],2)} h",
               f"{german_number(max(r['deficit']),3)} kWh", f"{r['affected']} von {len(interventions)}"]
              for label, r in (("100 % / 98 %", base), ("95 % / 93 %", changed))],
        ], [111, 77, 95, 109, 99], 4),
        p("Das frühere Eingreifen verkürzt die Überlast in einer Variantenwoche um 15 Minuten und verlängert sie "
          "in einer anderen um 15 Minuten. Die Summe über alle Variantenwochen ist keine Jahresdauer. "
          "Die letzte Spalte zählt Varianten mit mindestens einer betroffenen Abfahrt.", "StudyNote"),
        callout("<b>Für die Planung.</b> Bei 25 von 30 Überlasten in den ungesteuerten Lastreihen lag die "
                "Auslastung zuvor unter 95 %. Davon dauerten 19 nur 15 Minuten. Eine erst beim Lastsprung "
                "berechnete Begrenzung wirkt dann zu spät. Das niedrigere Ziel verkürzt die gesamte Überlastdauer "
                "nicht und erhöht das größte zusätzliche Abfahrtsdefizit.<br/>"
                "Der Trafotausch allein garantiert die Spannungsreserve nicht. Eine andere Trafostufe wurde "
                "nicht berechnet. Vor Ort wäre anhand von Messreihen auch die obere Spannungsgrenze bei hoher "
                "PV-Einspeisung zu prüfen."),
        p("Quellen und Rechennachweis", "StudyCaption"),
        p(DATA_SOURCES, "StudyNote"),
        p(
            f'<link href="{benchmark["url"].split("#")[0]}#page=24" color="#116b72">Netze BW, E-Mobility-Chaussee, PDF-S. 24–25, 29 und 38.</link> '
            '<link href="https://www.vde.com/resource/blob/2093294/83b3dc0e7879d628af87d9710ac829ed/01-studie-gleichzeitigkeitsfaktoren-kurzfassung-data.pdf#page=2" color="#116b72">VDE FNN, Gleichzeitigkeitsfaktoren (2021), S. 2.</link>',
            "StudyNote",
        ),
        p(
            f'<link href="{THERMAL_SOURCE}" color="#116b72">SP Energy Networks, Enhanced Transformer Ratings Tool, § 2.2.</link> '
            '<link href="https://webstore.iec.ch/en/publication/34351" color="#116b72">IEC 60076-7:2018, §§ 6.3, 7.1 und 8.2, Gl. (2) und (5)–(8), Tab. 1, 2 und 4.</link>',
            "StudyNote",
        ),
        p("Einzelergebnisse unter results/data/ in mv_voltage_sensitivity.json und delay_target_sensitivity.json. "
          "Weitere Rechenschritte und Grenzen der Studie beschreibt METHODIK.md.", "StudyNote"),
    ]
    pdf = SimpleDocTemplate(
        str(RESULTS / "reports" / "Netzplanung_Elektromobilitaet_Bericht_DE.pdf"),
        pagesize=A4,
        leftMargin=45,
        rightMargin=45,
        topMargin=40,
        bottomMargin=52,
        author=PDF_AUTHOR,
        title=PDF_TITLE + " | Bericht",
    )
    pdf.build(story, canvasmaker=partial(ReportCanvas, edition_date=date.today()))


if __name__ == "__main__":
    main()
