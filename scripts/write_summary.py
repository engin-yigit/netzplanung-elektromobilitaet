"""Generate the two-page base-study summary using ReportLab."""
from datetime import date
from functools import partial
import json
from pathlib import Path
import sys
import re
from matplotlib import get_data_path
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,PageBreak
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from emob_netz.operating_cases import STUDY_CONFIG
from report_values import departure_deficits, replacement_comparison, reserve_comparison, sensitivity_values, thermal_comparison
FONT = Path(get_data_path()) / 'fonts' / 'ttf'
for face, filename in [('DejaVu', 'DejaVuSans.ttf'), ('DejaVu-Bold', 'DejaVuSans-Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(face, str(FONT / filename)))
pdfmetrics.registerFontFamily('DejaVu',normal='DejaVu',bold='DejaVu-Bold',italic='DejaVu',boldItalic='DejaVu-Bold')
NAVY=colors.HexColor('#183545');BLUE=colors.HexColor('#1F4E79');TEAL=colors.HexColor('#116b72');GRAY=colors.HexColor('#53636c')
PDF_AUTHOR = "Engin Yiğit"
PDF_TITLE = "Elektromobilität im Niederspannungsnetz – Planungsentscheidung"
DATA_SOURCES = (
    'Daten aus <link href="https://simbench.de/de/downloads/" color="#116b72">SimBench</link> und '
    '<link href="https://doi.org/10.5281/zenodo.7609683" color="#116b72">SimBEV/MiD (T. Röpcke)</link> '
    'unter der <link href="https://opendatacommons.org/licenses/odbl/1-0/" color="#116b72">Open Database License 1.0</link>. '
    'Eigene Auswertung der <link href="https://www.govdata.de/suche/daten/einfach-zu-hause-laden-studie-zum-ladeverhalten-von-privatpersonen-mit-elektrofahrzeug-und-eige" color="#116b72">NOW-Befragung</link> '
    '(<link href="https://creativecommons.org/licenses/by/4.0/" color="#116b72">CC BY 4.0</link>). '
    '<link href="https://www.now-gmbh.de/wp-content/uploads/2025/01/Einfach-zu-Hause-laden_Studie_Leitstelle-Ladeinfrastruktur.pdf" color="#116b72">NOW-Studienbericht</link> | '
    '<link href="https://www.pandapower.org/references/" color="#116b72">pandapower (Thurner et al.)</link>.'
)
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='StudyBody',fontName='DejaVu',fontSize=9.7,leading=14,spaceAfter=7,textColor=NAVY))
styles.add(ParagraphStyle(name='StudyNote',fontName='DejaVu',fontSize=8.5,leading=11.5,spaceAfter=5,textColor=GRAY))
styles.add(ParagraphStyle(name='StudyTitle',fontName='DejaVu-Bold',fontSize=20,leading=25,spaceAfter=8,textColor=BLUE))
styles.add(ParagraphStyle(name='StudyHeading',fontName='DejaVu-Bold',fontSize=12,leading=16,spaceBefore=10,spaceAfter=6,textColor=BLUE))
styles.add(ParagraphStyle(name='StudyCaption',fontName='DejaVu-Bold',fontSize=8.5,leading=11,spaceBefore=4,spaceAfter=4,textColor=BLUE,keepWithNext=True))
styles.add(ParagraphStyle(name='StudyCell',fontName='DejaVu',fontSize=8.5,leading=11.5,textColor=NAVY))

styles.add(ParagraphStyle(name='HeaderCell', parent=styles['StudyCell'],
                          fontName='DejaVu-Bold', textColor=colors.white))


def p(text, style='StudyBody'):
    text = re.sub(r"(?<=\d) (?=(?:%|°C|kWh|kVA|kW|pu|min|K|h)(?!\w))", "&nbsp;", text)
    return Paragraph(text, styles[style])


def table(rows, widths):
    data = [[p(str(cell), 'HeaderCell' if i == 0 else 'StudyCell') for cell in row]
            for i, row in enumerate(rows)]
    result = Table(data, colWidths=widths, hAlign='LEFT', repeatRows=1, spaceAfter=6)
    result.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#edf4f6'), colors.white]),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LINEBELOW', (0, -1), (-1, -1), .6, TEAL),
    ]))
    return result


def callout(text):
    box = Table([[p(text)]], colWidths=[491], hAlign='LEFT', spaceAfter=6)
    box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#eaf5f3')),
        ('LINEBEFORE', (0, 0), (0, -1), 3, TEAL),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 9),
    ]))
    return box


def footer(canvas,doc,*,edition_date):
    canvas.setStrokeColor(TEAL);canvas.line(42,39,A4[0]-42,39)
    canvas.setFont('DejaVu',8);canvas.setFillColor(GRAY)
    canvas.drawString(42,26,f'Elektromobilität im Niederspannungsnetz | Kurzfassung | Stand {edition_date:%d.%m.%Y}')
    canvas.drawRightString(A4[0]-42,26,f'Seite {doc.page}/2')

def german_number(number, places=1):
    return f"{number:.{places}f}".replace(".", ",")


def percent(number):
    return german_number(number, 0 if round(number, 1) == 100 or float(number).is_integer() else 1)


def base_options(study, reference):
    rows = [["Option", "Trafo max. [%]", "Leitung max. [%]", "U min. [pu]", "Verletzung [h]"]]
    for label, result in (
        ("250 kVA, ungesteuert", reference["baseline"]),
        ("250 kVA, ideal gesteuert", reference["controlled"]),
        ("400 kVA, ungesteuert", study["single400_comparison"]["summary"]),
        ("2 × 250 kVA parallel, ungesteuert", study["reinforcement_comparison"]["summary"]),
    ):
        rows.append([label, percent(result["max_trafo_percent"]), percent(result["max_line_percent"]),
                     german_number(result["min_voltage_pu"], 4), german_number(result["violation_hours"], 2)])
    return table(rows, [163, 75, 85, 78, 90])


def limits():
    return p(
        "SimBench rural2 ist ein Referenznetz und bildet keine konkrete Station ab. Die 2,5-fache Basislast "
        "dient als Stresstest und erlaubt keine Lastprognose. Die beiden synthetischen Flotten zeigen Varianten "
        "ohne Aussage zur Eintrittswahrscheinlichkeit. Die symmetrische Rechnung liefert keine einzelnen "
        "Phasenspannungen. Für eine Investition braucht es Lastmessungen, die Phasenaufteilung, Trafodaten "
        "und eine Prüfung von Schutz und Kosten. Wie viel Betriebsreserve die verzögerte Regelung erfordert, "
        "bleibt offen.", "StudyNote"
    )


def main():
    def read(name):
        return json.loads((ROOT / "results/data" / name).read_text())

    study = read("study_results.json")
    cases = {c["spec"]["label"]: c for c in study["cases"]}
    years = {c["label"]: c["summary"] for c in study["year_screen"]["cases"]}
    reference = cases["critical_base250_all_86"]
    interventions = read("interventions.json")
    thermal = read("thermal_year.json")
    service_limit = STUDY_CONFIG["service_max_additional_departure_deficit_kwh"]
    coincidence = read("charging_coincidence.json")
    static = coincidence["static_at_base_net_import_peak"]
    deficits = departure_deficits(interventions)
    affected = sum(value > service_limit for value in deficits)
    weeks = [week for run in interventions for week in run["weeks"]]
    replacement = replacement_comparison(weeks)
    reserve = reserve_comparison(weeks)
    _, base, changed = sensitivity_values()
    _, _, hottest, _ = thermal_comparison(thermal)
    if reference["service"]["additional_unserved_driving_kwh"] != reserve["extra_drive_kwh"]:
        raise ValueError("Report the additional unserved drive energy separately")
    story = [
        p("Elektromobilität im Niederspannungsnetz", "StudyTitle"),
        p("Kurzfassung der Modellstudie mit pandapower", "StudyNote"),
        callout(
            "<b>Reichen 250 kVA für 86 private Ladepunkte?</b><br/>"
            "Bei ursprünglicher Basislast reicht der 250-kVA-Trafo für die Referenzflotte aus. "
            f"In 343 Tagen erreicht er höchstens <b>{german_number(years['reference']['max_trafo_percent'])} %</b>. "
            "Im Stresstest mit 2,5-facher Basislast steigt die Auslastung ohne Steuerung auf "
            f"<b>{german_number(years['base250']['max_trafo_percent'])} %</b>. Die ideale Steuerung hält "
            "den Nennstrom ein. Reagiert sie 15 Minuten später, bleibt der Trafo zeitweise überlastet."
        ),
        p("Wann fallen die Lastspitzen zusammen?", "StudyHeading"),
        p("Im SimBench-Netz rural2 kann jedes der 86 Fahrzeuge zu Hause mit bis zu 11 kW laden. "
          "Wie stark der Trafo belastet wird, hängt davon ab, wann die Haushalte Strom beziehen, "
          "Photovoltaikanlagen einspeisen und Fahrzeuge laden. Die Rechnung erfasst jede Viertelstunde von 49 vollständigen Wochen."),
        p("Die statische Rechnung setzt die gleichzeitige Ladeleistung beim höchsten Nettobezug der Basislast an. "
          "Mit den Gleichzeitigkeitsfaktoren des Forums Netztechnik/Netzbetrieb im VDE (FNN) ergibt sich "
          f"eine Trafoauslastung von {german_number(static['FNN']['trafo_loading_percent'])} %, mit ländlichem "
          f"Zuschlag von {german_number(static['FNN_rural']['trafo_loading_percent'])} %. "
          f"In der Zeitreihe ist der Trafo bei der höchsten Ladeleistung von {german_number(coincidence['peak_power']['ev_kw'], 0)} kW "
          f"dagegen nur zu {german_number(coincidence['peak_power']['trafo_loading_percent'])} % ausgelastet. "
          "Seine eigene Spitze tritt zu einer anderen Zeit auf."),
        p("Was ändert die Wahl der Wochen?", "StudyHeading"),
        p("Im Stresstest steigen Wirk- und Blindleistung der vorhandenen Lasten auf das 2,5-Fache. "
          "Photovoltaik und Ladebedarf bleiben gleich. Die Mittelspannung liegt bei 1,025 pu, "
          "wobei 1,000 pu der Nennspannung entspricht."),
        p(f"In vier ausgewählten Wochen erreicht die Referenzflotte A bei sofortigem Laden höchstens "
          f"{german_number(cases['base250_86']['baseline']['max_trafo_percent'])} %. Die höchste Auslastung "
          "fällt jedoch in eine Märzwoche außerhalb dieser Auswahl. "
          f"Über die 343 Tage liegt der Trafostrom bei Flotte A insgesamt {german_number(study['rating_exceedance_events']['total_hours'], 2)} Stunden über dem Nennstrom."),
        p("Grundstudie mit acht kritischen Wochen", "StudyHeading"),
        p("Die Grundstudie vergleicht vier Optionen für Flotte A bei 100 % Ladeschwelle. "
          "Auf jede Woche folgen 48 Stunden, in denen die Regelung aktiv bleibt. "
          "Als Grenzverletzung zählt eine Auslastung von Trafo oder Leitungen über 100 % "
          "oder eine Spannung außerhalb des Bandes von 0,900 bis 1,100 pu."),
        p("Tabelle 1. Höchste Auslastung, niedrigste Spannung und Dauer der Grenzverletzungen", "StudyCaption"),
        base_options(study, reference),
        p("Die ideale Steuerung vermeidet alle elektrischen Grenzverletzungen. Bei der Abfahrt fehlen gegenüber "
          f"ungesteuertem Laden höchstens <b>{german_number(reference['service']['max_additional_departure_deficit_kwh'], 3)} kWh</b> "
          "in der Batterie. Wie stark dieses Ergebnis von der Fahrzeugflotte abhängt, zeigt der erweiterte Vergleich."),
        PageBreak(),
        p("Zwei Flotten und zwei Ladeschwellen", "StudyHeading"),
        p("Die Fahrzeuge der Flotten A und B beginnen zu laden, sobald der Ladezustand je nach Variante unter 100 % bzw. 85 % liegt. "
          "In den Vergleich gehen alle Wochen ein, in denen bei ungesteuertem Laden am 250-kVA-Trafo eine "
          "Überlast auftritt oder die Spannung das engere Band von 0,950 bis 1,050 pu verlässt. "
          f"So ergeben sich {len(weeks)} Kombinationen aus Variante und Woche. Hier zählen nur Abfahrten innerhalb der Woche."),
        p("Wie viel Energie fehlt bei der Abfahrt?", "StudyHeading"),
        p(f"Die ideale Steuerung hält den Nennstrom ein, doch in {affected} von {len(interventions)} Varianten "
          f"fehlen bei mindestens einer Abfahrt mehr als die zugelassenen {german_number(service_limit)} kWh. "
          f"Das größte zusätzliche Defizit beträgt <b>{german_number(max(deficits), 2)} kWh</b>. "
          f"Die zusätzliche ungedeckte Fahrenergie bleibt bei {reserve['extra_drive_kwh']:g} kWh."),
        p(f"Bei 15 Minuten Stellverzug gilt die Leistungsgrenze der vorigen Viertelstunde. "
          f"Sinkt das Regelziel für die Trafoauslastung von 100 % auf 95 %, bleibt die gesamte Überlastdauer "
          f"in den ausgewählten Wochen bei {german_number(base['hours'], 2)} Stunden. Das größte zusätzliche "
          f"Defizit je Abfahrt steigt von {german_number(max(base['deficit']), 2)} auf {german_number(max(changed['deficit']), 2)} kWh."),
        p("Wie viel Spannungsreserve schafft ein größerer Trafo?", "StudyHeading"),
        p(f"Bei idealer Regelung fällt die Spannung in {reserve['dip_count']} von {len(weeks)} Fällen für jeweils "
          f"{reserve['minutes_per_dip_week']} Minuten unter 0,950 pu. Das Minimum von {german_number(reserve['ideal_min_pu'], 4)} pu "
          "liegt noch im Entscheidungsband."),
        callout(
            f"Mit einem einzelnen 400-kVA-Trafo ohne Steuerung steigt die Mindestspannung bei 1,025 pu "
            f"Mittelspannung von {german_number(replacement['before_pu'], 4)} auf <b>{german_number(replacement['after_pu'], 4)} pu</b>. "
            f"Die Leitungen erreichen höchstens {german_number(replacement['line_percent'])} %. "
            f"Bis zur unteren Grenze des engeren Bandes bleiben nur {german_number(reserve['margin_pu'], 4)} pu. "
            f"Bei 1,000 pu Mittelspannung sinkt das Minimum auf <b>{german_number(min(changed['voltage']), 4)} pu</b>. "
            f"In {changed['dips']} von {len(weeks)} Fällen fällt die Spannung zeitweise unter 0,950 pu."
        ),
        p("Erwärmung des 250-kVA-Trafos", "StudyHeading"),
        p(f"Im ungesteuerten Stresstest liegt die heißeste Stelle der Wicklung über 340 Tage je Variante "
          f"höchstens {german_number(hottest['rise_k'])} K über der Umgebung. Das entspricht "
          f"{german_number(20 + hottest['rise_k'])} °C bei 20 °C und {german_number(hottest['temperature_c'])} °C bei 35 °C Umgebung. "
          "Die beispielhaften Trafoparameter erlauben keine Lebensdauerprognose."),
        p("Grenzen", "StudyHeading"),
        limits(),
        p("Quellen und Bericht", "StudyCaption"),
        p('<link href="pdf:Netzplanung_Elektromobilitaet_Bericht_DE.pdf" color="#116b72">Ausführlicher Ergebnisbericht</link> | '
          '<link href="https://www.vde.com/studie-gzf" color="#116b72">VDE FNN, Gleichzeitigkeit</link> | '
          '<link href="https://webstore.iec.ch/en/publication/34351" color="#116b72">IEC 60076-7:2018, § 8.2, Gl. (5)–(8), Tab. 4</link>',
          "StudyNote"),
        p(DATA_SOURCES, "StudyNote"),
    ]
    path = ROOT/'results/reports/Netzplanung_Elektromobilitaet_Kurzfassung_DE.pdf'
    doc=SimpleDocTemplate(str(path),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=37,bottomMargin=50,title=PDF_TITLE + " | Kurzfassung",author=PDF_AUTHOR)
    draw_footer=partial(footer,edition_date=date.today())
    doc.build(story,onFirstPage=draw_footer,onLaterPages=draw_footer)
    from pypdf import PdfReader
    pages=len(PdfReader(path).pages)
    if pages!=2:raise ValueError(f'Expected two pages, generated {pages}')
    print(path.name, pages, 'pages')
if __name__=='__main__':main()
