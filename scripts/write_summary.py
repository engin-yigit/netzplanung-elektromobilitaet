"""Generate the two-page base-study summary using ReportLab."""
from datetime import date
from functools import partial
import json
from pathlib import Path
import sys
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from emob_netz.presentation import fleet_variant
from report_values import departure_deficits, replacement_comparison, thermal_comparison
FONT=Path('/usr/share/fonts/truetype/dejavu')
for face,file in [('DejaVu','DejaVuSans.ttf'),('DejaVu-Bold','DejaVuSans-Bold.ttf')]:pdfmetrics.registerFont(TTFont(face,str(FONT/file)))
pdfmetrics.registerFontFamily('DejaVu',normal='DejaVu',bold='DejaVu-Bold',italic='DejaVu',boldItalic='DejaVu-Bold')
NAVY=colors.HexColor('#183545');BLUE=colors.HexColor('#1F4E79');TEAL=colors.HexColor('#116b72');GRAY=colors.HexColor('#53636c')
PDF_AUTHOR = "Engin Yiğit"
PDF_TITLE = "Elektromobilität im Niederspannungsnetz – Planungsentscheidung"
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='StudyBody',fontName='DejaVu',fontSize=9.7,leading=14,spaceAfter=7,textColor=NAVY))
styles.add(ParagraphStyle(name='StudyNote',fontName='DejaVu',fontSize=8,leading=11,spaceAfter=5,textColor=GRAY))
styles.add(ParagraphStyle(name='StudyTitle',fontName='DejaVu-Bold',fontSize=20,leading=25,spaceAfter=8,textColor=BLUE))
styles.add(ParagraphStyle(name='StudyHeading',fontName='DejaVu-Bold',fontSize=12,leading=16,spaceBefore=10,spaceAfter=6,textColor=BLUE))
styles.add(ParagraphStyle(name='StudyCaption',fontName='DejaVu-Bold',fontSize=8.5,leading=11,spaceBefore=4,spaceAfter=4,textColor=BLUE,keepWithNext=True))
styles.add(ParagraphStyle(name='StudyCell',fontName='DejaVu',fontSize=8,leading=11,textColor=NAVY))

def p(text,style='StudyBody'):return Paragraph(text,styles[style])
def table(rows,widths):
    data=[[p(str(c),'StudyCell') for c in row] for row in rows]
    t=Table(data,colWidths=widths,hAlign='LEFT',repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dcebef')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,0),.7,TEAL),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#d8e0e4'))]))
    return t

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
    service_limit = json.loads((ROOT / 'config/study.json').read_text())['service_max_additional_departure_deficit_kwh']
    deficits = departure_deficits(interventions)
    affected = sum(value > service_limit for value in deficits)
    weeks = [week for run in interventions for week in run['weeks']]
    replacement = replacement_comparison(weeks)
    _, _, hottest, _ = thermal_comparison(thermal)
    k=cases['critical_base250_all_86'];single=r['single400_comparison']['summary'];parallel=r['reinforcement_comparison']['summary'];events=r['rating_exceedance_events']
    def german_number(x,n=1):return f'{x:.{n}f}'.replace('.',',')
    reference_name = fleet_variant(1042, 1.0)
    story=[p('Elektromobilität im Niederspannungsnetz','StudyTitle'),p('Kurzfassung der Modellstudie zur Netzplanung','StudyHeading')]
    headline = (
        '<b>Kernbefund:</b> Bei ursprünglicher Basislast reicht der 250-kVA-Trafo im Referenzlauf aus. '
        'Im Reservetest hält die ideale Ladesteuerung den Nennstrom ein. '
        f'Das zusätzliche Abfahrtsdefizit überschreitet in {affected} von {len(interventions)} Varianten '
        'den Studiengrenzwert. Mit 15 Minuten Stellverzug bleibt in allen vier Varianten eine Überlast. '
        'Ein einzelner 400-kVA-Trafo schafft elektrische Reserve und hält das engere Spannungsband ein. '
        'Der Beobachtungszeitraum beeinflusst die Entscheidung.'
    )
    callout=Table([[p(headline)]],colWidths=[A4[0]-84]);callout.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#eef6f6')),('BOX',(0,0),(-1,-1),.6,TEAL),('LEFTPADDING',(0,0),(-1,-1),10),('RIGHTPADDING',(0,0),(-1,-1),10),('TOPPADDING',(0,0),(-1,-1),10),('BOTTOMPADDING',(0,0),(-1,-1),5)]));story+=[callout]
    story+=[p('Planungsfrage','StudyHeading'),p('Wann reicht das bestehende Netz aus, wann kann eine vorübergehende Ladesteuerung die gewählten Netz- und Servicekriterien einhalten und was verändert eine physische Verstärkung? Verglichen werden ein statischer FNN-basierter Ansatz und zeitaufgelöste AC-Lastflüsse bei denselben Ladepunkten.')]
    story+=[p(f'Im 86-EV-Referenzfall liefert der statische FNN-Vergleich {german_number(cases["reference_86"]["static"][1]["trafo"])} %, die 343-Tage-Zeitreihe {german_number(years["reference"]["max_trafo_percent"])} %. Der statische Ansatz setzt {german_number(cases["reference_86"]["static"][1]["ev_kw"])} kW EV-Beitrag am Basislastmaximum an; die vier ausgewählten Wochen zeigen höchstens {german_number(cases["reference_86"]["baseline"]["max_ev_kw"])} kW EV-Leistung. Der Unterschied ist deshalb nicht allein ein Zeithorizont-Effekt und widerlegt den statischen Ansatz nicht.')]
    story+=[p('Modell und Datenbasis','StudyHeading'),p('<b>Referenznetz:</b> SimBench 1-LV-rural2--0-sw, 250-kVA-Transformator und vier Niederspannungsabgänge. Im 86-EV-Fall liegt an <b>jedem der 86 geeigneten H0-Knoten ein EV</b>. Das ist vollständige Abdeckung der Modellkandidaten, keine nachgewiesene EV-Quote der realen Haushalte.'),p('<b>Szenario, synthetische Mobilität:</b> SimBEV/MiD-basierte, auf etwa 6.000 / 12.000 / 25.000 km pro Jahr ausgerichtete Bedarfsfälle; NOW-Befragung als Referenz, ohne Bevölkerungsgewichte. Fahrzeugannahme: 60 kWh, 11 kW AC, 90 % Ladewirkungsgrad. SimBench-Lasten und PV bleiben im Basisfall erhalten.')]
    story+=[p('Entscheidung im Überblick','StudyHeading'),p('Tabelle 1. Betrieb und Eingriffsbedarf im Referenznetz','StudyCaption'),table([
      ['Betriebsfall','Befund','Einordnung'],
      ['Basislast, 86 EV; 343 Tage',f'Trafo max. {german_number(years["reference"]["max_trafo_percent"])} % im mittleren Bedarfsfall','Kein Eingriff unter den untersuchten Bedingungen'],
      ['Basis-P/Q x2,5; 28 Tage',f'Trafo max. {german_number(cases["base250_86"]["baseline"]["max_trafo_percent"])} %','Kurzer Zeitraum übersieht spätere Engpässe'],
      ['Derselbe Stressfall; 343 Tage',f'Trafo max. {german_number(years["base250"]["max_trafo_percent"])} %; {german_number(events["total_hours"],2)} h über Nennwert','Steuerung für alle betroffenen Wochen prüfen']
    ],[155,153,A4[0]-84-308])]
    story+=[Spacer(1,8),p('<b>Stressfall, keine Prognose:</b> Die Basis-P/Q-Faktoren 2 und 2,5 wurden nach dem leicht belasteten Basisfall zur Prüfung der Kapazitätsreserve ergänzt. Der EV-Bedarf bleibt gleich. Daraus folgt weder eine reale Lastprognose noch ein automatisch notwendiger Netzausbau.','StudyNote')]
    story += [
        p(f'<b>Einzelner 400-kVA-Trafo im erweiterten Vergleich:</b> In {len(weeks)} Variantenwochen erreichen die Leitungen bis zu '
          f'{german_number(replacement["line_percent"])} %, die niedrigste Spannung liegt bei {german_number(replacement["after_pu"],4)} pu. '
          '<link href="pdf:Netzplanung_Elektromobilitaet_Bericht_DE.pdf" color="#116b72">Ergebnisbericht Netzplanung_Elektromobilitaet_Bericht_DE.pdf</link>.','StudyNote'),
        p(f'<b>Ohne EV, gleiche acht Wochen:</b> Bei Basis-P/Q x2,5 erreicht der Trafo {german_number(no_ev["no_ev"]["max_trafo_percent"],2)} %, '
          f'die niedrigste Spannung liegt bei {german_number(no_ev["no_ev"]["min_voltage_pu"],4)} pu.','StudyNote'),
    ]
    story+=[PageBreak(),p('Handlungsoptionen','StudyHeading'),p(f'Grundstudie mit 86 EV, acht kritische Wochen, {reference_name}, Basislast P und Q ×2,5.','StudyNote')]
    rows=[['Option','Trafo max. [%]','Leitung max. [%]','U min. [pu]','Überschreitung [h]']]
    for label,summary in [('250 kVA, ungesteuert',k['baseline']),('250 kVA, lokale Steuerung',k['controlled']),('Ein 400-kVA-Trafo, ungesteuert',single),('2 x 250 kVA parallel, ungesteuert',parallel)]:
        rows.append([label,german_number(summary['max_trafo_percent'],2),german_number(summary['max_line_percent'],2),german_number(summary['min_voltage_pu'],4),german_number(summary['violation_hours'],2)])
    departures = format(k['service']['completed_departures'], ',').replace(',', '.')
    options = table(rows,[157,76,80,75,A4[0]-84-388])
    options.setStyle(TableStyle([('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
    story += [
        p('Tabelle 2. Maßnahmenvergleich bei gleicher Nachfrage','StudyCaption'),
        options,
        p('Netz- und Servicebewertung','StudyHeading'),
        p(f'<b>{reference_name}:</b> Die ideale Steuerung hält die Studienkriterien in den acht kritischen Wochen ein '
          f'(Trafo höchstens 100 %, Spannungsband 0,90 bis 1,10 pu). Das größte zusätzliche Energiedefizit bei einer Abfahrt '
          f'gegenüber ungesteuertem Laden beträgt <b>{german_number(k["service"]["max_additional_departure_deficit_kwh"],3)} kWh</b>. '
          f'In der Erweiterung über {len(weeks)} Variantenwochen überschreiten {affected} von {len(interventions)} Varianten '
          f'das Servicekriterium von {german_number(service_limit)} kWh. Das Maximum derselben Messgröße beträgt <b>{german_number(max(deficits),2)} kWh</b>. '
          'Die zusätzliche ungedeckte Fahrenergie beträgt in beiden Vergleichen 0 kWh.'),
        p(f'Erfasst wurden {departures} abgeschlossene Aufenthalte. Die Regelung begrenzt die '
          f'Ladeleistung insgesamt {german_number(k["control"]["active_hours"],2)} h, am Stück bis zu {german_number(k["control"]["longest_episode_hours"],2)} h. '
          f'Im 48-h-Nachlauf tritt kein neuer Netzengpass auf, der maximale verbleibende Unterschied im Ladezustand beträgt '
          f'{german_number(k["service"]["max_48h_state_gap_kwh"],3)} kWh. Bei idealer Steuerung verbleiben in der Spitze '
          f'{german_number(1000*headroom["cases"][0]["controlled_nameplate_margin_kva"])} VA bis zum Nennwert, bei Basis-P/Q plus 1 % '
          f'beträgt das größte zusätzliche Abfahrtsdefizit {german_number(headroom["cases"][2]["max_additional_departure_deficit_kwh"],3)} kWh. '
          'Bei kurzen Aufenthalten bleibt das nominale Ladeziel teils auch ohne Regelung unerreicht.','StudyNote'),
        p('<b>Engere Spannungsreserve:</b> Die Steuerung unterschreitet 0,95 pu für 0,25 h, auch bei Basis-P/Q plus/minus 1 %. '
          'Beide physischen Alternativen halten diese Grenze in den acht Wochen ein. '
          'Die Alternativen unterscheiden sich in Topologie und Gesamtleistung. Der Einzeltrafo nutzt eigene Bibliothekswerte für '
          'Impedanz und Verluste. Kosten, Schutz, Standort und Investitionszeitpunkt bleiben offen.'),
    ]
    story+=[p('Nennwertüberschreitung ist kein thermischer Schadensnachweis','StudyHeading'),p(f'Die {german_number(events["total_hours"],2)} h über 100 % verteilen sich auf <b>{events["episodes"]} Ereignisse</b>; das längste dauert {int(round(events["longest_episode_hours"]*60))} Minuten. {german_number(events["peak_loading_percent"])} % ist der Spitzenwert, nicht die Belastung während der gesamten Überschreitungsdauer. Zulässigkeit und Alterung erfordern Lastvorgeschichte, Umgebungstemperatur und ein thermisches Modell. Das Nennwert-Screening ersetzt diese Prüfung nicht.')]
    story += [p(f'In der thermischen Erweiterung über 340 Tage je Variante liegt der Heißpunkt um bis zu '
                f'{german_number(hottest["rise_k"])} K über der Umgebung und erreicht damit bei konstant 20 °C '
                f'{german_number(20 + hottest["rise_k"])} °C bzw. bei konstant 35 °C {german_number(35 + hottest["rise_k"])} °C.','StudyNote')]
    story+=[p('Grenzen','StudyHeading'),p('49 vollständige Wochen (343 Tage) pro breitem Screening; Zeitumstellungs- und unvollständige Randwochen ausgeschlossen. 15-Minuten-Schritte, keine Prüfung der Spannungsqualität nach Norm. Balancierter AC-Lastfluss, ein Referenznetz und Flotte A in der Grundstudie; keine gemessene gemeinsame Haushalts-/PV-/EV-Verteilung. Steuerung mit idealer Zustandskenntnis und ohne Kommunikationsverzug. Kritische Wochen starten paarweise mit gleichem Ausgangszustand; kein Nachweis eines durchgehend gesteuerten Jahresbetriebs. Eine alternative Mobilitätseingabe wurde wegen überlappender Lade-/Fahrereignisse verworfen.','StudyNote')]
    story+=[p('Nachweis','StudyHeading'),p('Ergebnisse: study_results.json, no_ev_stress_comparison.json, control_headroom_sensitivity.json, interventions.json und thermal_year.json. Quellen: <link href="https://simbench.de/de/downloads/" color="#116b72">SimBench</link>, <link href="https://doi.org/10.5281/zenodo.7609683" color="#116b72">SimBEV/MiD</link>, <link href="https://www.now-gmbh.de/wp-content/uploads/2025/01/Einfach-zu-Hause-laden_Studie_Leitstelle-Ladeinfrastruktur.pdf" color="#116b72">NOW</link>, <link href="https://www.vde.com/studie-gzf" color="#116b72">VDE FNN Gleichzeitigkeit</link>, <link href="https://webstore.iec.ch/en/publication/34351" color="#116b72">IEC 60076-7:2018, § 6.3, Gl. (2), Tab. 1</link>.','StudyNote')]
    path=ROOT/'results/reports/Netzplanung_Elektromobilitaet_Kurzfassung_DE.pdf'
    doc=SimpleDocTemplate(str(path),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=37,bottomMargin=50,title=PDF_TITLE,author=PDF_AUTHOR)
    draw_footer=partial(footer,edition_date=date.today())
    doc.build(story,onFirstPage=draw_footer,onLaterPages=draw_footer)
    from pypdf import PdfReader
    pages=len(PdfReader(path).pages)
    if pages!=2:raise ValueError(f'Expected two pages, generated {pages}')
    print(path, pages, 'pages')
if __name__=='__main__':main()
