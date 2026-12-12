"""Generate the two-page base-study summary using ReportLab."""
from datetime import date
from functools import partial
import json
from pathlib import Path
import sys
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
from emob_netz.presentation import fleet_variant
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
    '<link href="https://www.now-gmbh.de/wp-content/uploads/2025/01/Einfach-zu-Hause-laden_Studie_Leitstelle-Ladeinfrastruktur.pdf" color="#116b72">NOW-Studienbericht</link> · '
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

def main():
    r=json.loads((ROOT/'results/data/study_results.json').read_text());cases={x['spec']['label']:x for x in r['cases']};years={x['label']:x['summary'] for x in r['year_screen']['cases']}
    no_ev=json.loads((ROOT/'results/data/no_ev_stress_comparison.json').read_text())
    headroom=json.loads((ROOT/'results/data/control_headroom_sensitivity.json').read_text())
    interventions = json.loads((ROOT / 'results/data/interventions.json').read_text())
    thermal = json.loads((ROOT / 'results/data/thermal_year.json').read_text())
    service_limit = STUDY_CONFIG['service_max_additional_departure_deficit_kwh']
    coincidence = json.loads((ROOT / 'results/data/charging_coincidence.json').read_text())
    static = coincidence['static_at_base_net_import_peak']
    sensitivity_peak = max(c['sensitivity_hotspot_peak']['rise_k'] for c in thermal['cases'])
    winding = thermal['winding_model']
    higher = max(headroom['cases'], key=lambda c: c['base_pq_scale'])
    deficits = departure_deficits(interventions)
    affected = sum(value > service_limit for value in deficits)
    weeks = [week for run in interventions for week in run['weeks']]
    replacement = replacement_comparison(weeks)
    reserve = reserve_comparison(weeks)
    _, base, changed = sensitivity_values()
    _, _, hottest, _ = thermal_comparison(thermal)
    k=cases['critical_base250_all_86'];single=r['single400_comparison']['summary'];parallel=r['reinforcement_comparison']['summary'];events=r['rating_exceedance_events']
    def german_number(x,n=1):return f'{x:.{n}f}'.replace('.',',')
    if k["service"]["additional_unserved_driving_kwh"] != reserve["extra_drive_kwh"]:
        raise ValueError("Report the additional unserved drive energy separately")
    reference_name = fleet_variant(1042, 1.0)
    story=[p('Elektromobilität im Niederspannungsnetz','StudyTitle'),p('Kurzfassung der Modellstudie zur Netzplanung','StudyHeading')]
    story += [
        callout(
            f'<b>Bei ursprünglicher Last reicht der 250-kVA-Trafo aus.</b> Die Referenzflotte erreicht über 343 Tage '
            f'höchstens {german_number(years["reference"]["max_trafo_percent"])} %. Bei 2,5-facher Wirk- und Blindlast und '
            'fester Mittelspannung von 1,025 pu hält die ideale Regelung den Nennstrom ein. '
            f'In {affected} von {len(interventions)} Varianten übersteigt das zusätzliche Abfahrtsdefizit jedoch '
            f'{german_number(service_limit)} kWh. Mit 15 Minuten Stellverzug bleibt in jeder Variante eine Überlast. '
            'Mit 400 kVA bleibt die Spannung bei 1,025 pu im engeren Band, bei 1,00 pu fällt sie darunter.'
        ),
        p('Warum die statische Rechnung zu einem anderen Ergebnis kommt', 'StudyHeading'),
        p(f'Bei 86 Ladepunkten ergibt die FNN-Interpolation am höchsten Nettobezug der Basislast '
          f'{german_number(static["FNN"]["trafo_loading_percent"])} % Trafoauslastung, mit ländlichem Zuschlag '
          f'{german_number(static["FNN_rural"]["trafo_loading_percent"])} %. Mit Zuschlag sind das '
          f'{german_number(static["FNN_rural"]["ev_kw"])} kW Ladeleistung. In der Zeitreihe über 343 Tage '
          f'erreicht die Flotte höchstens {german_number(coincidence["peak_power"]["ev_kw"])} kW. '
          'Ladeleistung und Trafoauslastung erreichen ihre Spitzen zu verschiedenen Zeiten.'),
    ]
    story+=[p('Modell und Datenbasis','StudyHeading'),p('<b>Referenznetz:</b> SimBench 1-LV-rural2--0-sw, 250-kVA-Transformator und vier Niederspannungsabgänge. Im 86-EV-Fall liegt an <b>jedem der 86 geeigneten H0-Knoten ein EV</b>. Das ist vollständige Abdeckung der Modellkandidaten, keine nachgewiesene EV-Quote der realen Haushalte.'),p('<b>Szenario, synthetische Mobilität:</b> SimBEV/MiD-basierte, auf etwa 6.000 / 12.000 / 25.000 km pro Jahr ausgerichtete Bedarfsfälle; NOW-Befragung als Referenz, ohne Bevölkerungsgewichte. Fahrzeugannahme: 60 kWh, 11 kW AC, 90 % Ladewirkungsgrad. SimBench-Lasten und PV bleiben im Basisfall erhalten.')]
    story+=[p('Entscheidung im Überblick','StudyHeading'),p('Tabelle 1. Betrieb und Eingriffsbedarf im Referenznetz','StudyCaption'),table([
      ['Betriebsfall','Befund','Einordnung'],
      ['Basislast, 86 EV; 343 Tage',f'Trafo max. {german_number(years["reference"]["max_trafo_percent"])} % im mittleren Bedarfsfall','Kein Eingriff unter den untersuchten Bedingungen'],
      ['Basis-P/Q ×2,5; 28 Tage',f'Trafo max. {german_number(cases["base250_86"]["baseline"]["max_trafo_percent"])} %','Kurzer Zeitraum übersieht spätere Engpässe'],
      ['Derselbe Stressfall; 343 Tage',f'Trafo max. {german_number(years["base250"]["max_trafo_percent"])} %; {german_number(events["total_hours"],2)} h über Nennwert','Steuerung für alle betroffenen Wochen prüfen']
    ],[155,153,183])]
    story+=[p('<b>Stressfall, keine Prognose:</b> Die Basis-P/Q-Faktoren 2 und 2,5 wurden nach dem leicht belasteten Basisfall zur Prüfung der Kapazitätsreserve ergänzt. Der EV-Bedarf bleibt gleich. Daraus folgt weder eine reale Lastprognose noch ein automatisch notwendiger Netzausbau.','StudyNote')]
    story += [
        p('<b>Auswahl der Wochen.</b> Die acht kritischen Wochen der Referenzflotte A mit 100 % Ladeschwelle '
          'stammen aus der Grundstudie. Die Erweiterung prüft die Flotten A und B mit jeweils 100 % und 85 % '
          'Ladeschwelle. Sie erfasst je Variante alle Wochen mit Überlast oder zu geringer Spannungsreserve '
          'beim ungesteuerten Laden am 250-kVA-Trafo.', 'StudyNote'),
        p(f'<b>Einzelner 400-kVA-Trafo im erweiterten Vergleich:</b> In {len(weeks)} Variantenwochen erreichen die Leitungen bis zu '
          f'{german_number(replacement["line_percent"])}&nbsp;%, die niedrigste Spannung liegt bei {german_number(replacement["after_pu"],4)} pu. '
          '<link href="pdf:Netzplanung_Elektromobilitaet_Bericht_DE.pdf" color="#116b72">Zum ausführlichen Ergebnisbericht</link>.','StudyNote'),
        p(f'<b>Ohne EV, gleiche acht Wochen:</b> Bei Basis-P/Q ×2,5 erreicht der Trafo {german_number(no_ev["no_ev"]["max_trafo_percent"],2)} %, '
          f'die niedrigste Spannung liegt bei {german_number(no_ev["no_ev"]["min_voltage_pu"],4)} pu.','StudyNote'),
    ]
    story+=[PageBreak(),p('Handlungsoptionen','StudyHeading'),p(f'Grundstudie mit 86 EV, acht kritische Wochen, {reference_name}, Basislast P und Q ×2,5. Je Woche folgen 48 h Nachlauf.','StudyNote')]
    rows=[['Option','Trafo max. [%]','Leitung max. [%]','U min. [pu]','Überschreitung [h]']]
    for label,summary in [('250 kVA, ungesteuert',k['baseline']),('250 kVA, ideal gesteuert',k['controlled']),('Ein 400-kVA-Trafo, ungesteuert',single),('2 × 250 kVA parallel, ungesteuert',parallel)]:
        rows.append([label,german_number(summary['max_trafo_percent'],2),german_number(summary['max_line_percent'],2),german_number(summary['min_voltage_pu'],4),german_number(summary['violation_hours'],2)])
    departures = format(k['service']['completed_departures'], ',').replace(',', '.')
    options = table(rows,[157,76,80,75,103])
    options.setStyle(TableStyle([('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
    story += [
        p('Tabelle 2. Maßnahmenvergleich bei gleicher Nachfrage','StudyCaption'),
        options,
        p('Netz- und Servicebewertung','StudyHeading'),
        p(f'<b>Ideale Steuerung.</b> In den acht Wochen bleiben Trafo und Leitungen bei höchstens 100 % und die Spannung bei 0,90–1,10 pu. '
          f'Gegenüber ungesteuertem Laden fehlen bei Abfahrt höchstens <b>{german_number(k["service"]["max_additional_departure_deficit_kwh"],3)} kWh</b> zusätzlich. '
          f'In {len(weeks)} Variantenwochen ohne Nachlauf sind es bis zu <b>{german_number(max(deficits),2)} kWh</b>. '
          f'{affected} von {len(interventions)} Varianten überschreiten {german_number(service_limit)} kWh. '
          f'Zusätzliche ungedeckte Fahrenergie in beiden Vergleichen: {reserve["extra_drive_kwh"]:g} kWh.'),
        p(f'Erfasst wurden {departures} abgeschlossene Aufenthalte. Die Regelung begrenzt die '
          f'Ladeleistung insgesamt {german_number(k["control"]["active_hours"],2)} h, am Stück bis zu {german_number(k["control"]["longest_episode_hours"],2)} h. '
          f'Im 48-h-Nachlauf tritt kein neuer Netzengpass auf, der maximale verbleibende Unterschied im Ladezustand beträgt '
          f'{german_number(k["service"]["max_48h_state_gap_kwh"],3)} kWh. Unter idealer Steuerung liegt die Spitze praktisch '
          'am Nennstrom. Bei Basis-P/Q plus 1 % '
          f'beträgt das größte zusätzliche Abfahrtsdefizit {german_number(higher["max_additional_departure_deficit_kwh"],3)} kWh. '
          'Bei kurzen Aufenthalten bleibt das nominale Ladeziel teils auch ohne Regelung unerreicht.','StudyNote'),
        p(f'<b>Spannungsreserve.</b> Das Band 0,95–1,05 pu dient zur Wochenauswahl und Reserveprüfung. '
          f'Bei idealer Regelung fällt die Spannung in {reserve["dip_count"]} von {len(weeks)} Fällen für jeweils '
          f'{reserve["minutes_per_dip_week"]} Minuten unter 0,95 pu, bis auf {german_number(reserve["ideal_min_pu"],4)} pu. '
          f'Mit 400 kVA beträgt der Abstand zur Untergrenze bei 1,025 pu Einspeisung nur '
          f'{german_number(reserve["margin_pu"],4)} pu. Bei 1,00 pu sinkt die Mindestspannung auf '
          f'<b>{german_number(min(changed["voltage"]),4)} pu</b>. In {changed["dips"]} von {len(weeks)} Fällen fällt sie unter 0,95 pu.'),
        p(f'<b>15 Minuten Stellverzug.</b> Am 250-kVA-Trafo gilt die Leistungsgrenze der vorigen Viertelstunde. '
          f'Bei 1,025 pu ergeben 100 % und 95 % Regelziel jeweils {german_number(base["hours"],2)} h Überlast über alle '
          f'{len(weeks)} Variantenwochen. Das größte zusätzliche Abfahrtsdefizit steigt von '
          f'{german_number(max(base["deficit"]),3)} auf {german_number(max(changed["deficit"]),3)} kWh.'),
        p('Was die Überlast für die Temperatur bedeutet', 'StudyHeading'),
        p(f'Im Reservetest der Referenzflotte verteilen sich {german_number(events["total_hours"],2)} h über 100 % '
          f'auf {events["episodes"]} Ereignisse. Das längste dauert {round(events["longest_episode_hours"]*60)} Minuten. '
          f'Über 340 Tage je Variante ergibt das vereinfachte Modell bei {winding["effective_minutes"]:g} min '
          f'effektiver Wicklungszeitkonstante maximal {german_number(hottest["rise_k"],2)} K über Umgebung. '
          f'Das entspricht {german_number(20+hottest["rise_k"],2)} °C bei 20 °C und '
          f'{german_number(hottest["temperature_c"],2)} °C bei 35 °C. Mit {winding["sensitivity_effective_minutes"]:g} min '
          f'sind es {german_number(sensitivity_peak,2)} K bzw. {german_number(thermal["ambient_c"]+sensitivity_peak,2)} °C bei 35 °C. '
          'Daraus lässt sich keine Lebensdauer ableiten.'),
    ]
    story+=[p('Grenzen','StudyHeading'),p('Je Scan 49 vollständige Wochen (343 Tage) ohne Zeitumstellung. Symmetrische AC-Lastflüsse in 15-Minuten-Schritten erlauben keine normgerechte Beurteilung der Spannungsqualität. Die Regelung kennt den Netzzustand. Die Wochenvergleiche belegen keinen durchgehend geregelten Jahresbetrieb. Standort, Phasenaufteilung, Schutz und Kosten sind separat zu prüfen.','StudyNote')]
    story += [
        p('Nachweis', 'StudyHeading'),
        p('Ergebnisse in results/data/ und Rechenweg in METHODIK.md. '
          '<link href="https://www.vde.com/studie-gzf" color="#116b72">VDE FNN Gleichzeitigkeit</link> · '
          '<link href="https://webstore.iec.ch/en/publication/34351" color="#116b72">IEC 60076-7:2018, § 8.2, Gl. (5)–(8), Tab. 4</link>.',
          'StudyNote'),
        p(DATA_SOURCES, 'StudyNote'),
    ]
    path=ROOT/'results/reports/Netzplanung_Elektromobilitaet_Kurzfassung_DE.pdf'
    doc=SimpleDocTemplate(str(path),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=37,bottomMargin=50,title=PDF_TITLE + " | Kurzfassung",author=PDF_AUTHOR)
    draw_footer=partial(footer,edition_date=date.today())
    doc.build(story,onFirstPage=draw_footer,onLaterPages=draw_footer)
    from pypdf import PdfReader
    pages=len(PdfReader(path).pages)
    if pages!=2:raise ValueError(f'Expected two pages, generated {pages}')
    print(path, pages, 'pages')
if __name__=='__main__':main()
