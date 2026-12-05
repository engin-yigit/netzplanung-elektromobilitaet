# Elektromobilität im Niederspannungsnetz

*Modellstudie mit Python und pandapower · Ländliche SimBench-Referenznetze*

![Python 3.11](https://img.shields.io/badge/Python-3.11-blue) ![pandapower 3.4.0](https://img.shields.io/badge/pandapower-3.4.0-orange) ![Lizenz MIT](https://img.shields.io/badge/Lizenz-MIT-green)

## Auf einen Blick

**Frage.** Reicht der Ortsnetztrafo für 86 private Ladepunkte, und wann ist ein größerer Trafo eine sinnvolle Option?

**Ergebnis im Modell.** Bei ursprünglicher Basislast reicht der 250-kVA-Trafo im Referenzlauf aus. Im Reservetest schafft ein einzelner 400-kVA-Trafo elektrische Reserve und hält das engere Spannungsband ein. Die ideale Ladesteuerung hält den Nennstrom ein, während das zusätzliche Abfahrtsdefizit in drei der vier Varianten den Studiengrenzwert überschreitet. Mit 15 Minuten Stellverzug bleibt in allen vier Varianten eine Überlast.

| Kennzahl | Wert | Bedeutung |
| --- | --- | --- |
| Trafoauslastung | **117,7 %** | Spitze des ungesteuerten 250-kVA-Trafos |
| Zusätzliches Abfahrtsdefizit | **3,40 kWh** | Maximum bei idealer Regelung |
| Mindestspannung | **0,9541 pu** | Mit einem 400-kVA-Trafo bei ungesteuertem Laden |

![Die ideale Regelung hält den Nennstrom in allen vier Varianten ein. Bei 15 Minuten Stellverzug überschreiten alle vier Varianten den Nennstrom.](results/figures/interventions_comparison.png)

*Ein Punkt je Variante und Option, ausgewertet über dieselben 21 Kombinationen aus kritischer Woche und Variante.*

**Grenzen.** Der Reservetest am SimBench-Referenznetz rural2 nutzt zwei synthetische Flotten, 1,025 pu feste Mittelspannung und 2,5-fache Basislast (Wirk- und Blindleistung). Eine Investitionsentscheidung vor Ort erfordert Lastmessungen, die Phasenaufteilung, Trafodaten sowie eine Prüfung von Schutz und Kosten.

[Bericht (PDF)](results/reports/Netzplanung_Elektromobilitaet_Bericht_DE.pdf) · [Kurzfassung (PDF)](results/reports/Netzplanung_Elektromobilitaet_Kurzfassung_DE.pdf) · [Methodik](METHODIK.md)

<details>
<summary><b>English summary</b></summary>

Can a local distribution transformer serve 86 private charging points, and when would a larger unit be an option? The rural2 model tests two synthetic fleets under a fixed medium-voltage supply of 1.025 per unit and 2.5 times the base load. In that stress test, the uncontrolled transformer reaches 117.7%, ideal control limits transformer current with up to 3.40 kWh of additional departure energy shortfall, and a single 400 kVA transformer raises the minimum voltage to 0.9541 per unit. A real investment decision requires local measurements, phase allocation, transformer data, protection assessment and costs.

</details>

## Fragestellung und Vorgehen

Die Studie vergleicht im Referenznetz rural2 ungesteuertes Laden mit drei Optionen: idealer Ladesteuerung, Ladesteuerung mit 15 Minuten Stellverzug und einem einzelnen 400-kVA-Ersatztrafo. Die Studienkriterien umfassen den Nennstrom, das engere Spannungsband von 0,95 bis 1,05 pu und höchstens 0,5 kWh zusätzliches Energiedefizit je Abfahrt. [Versuchsaufbau und Kriterien](METHODIK.md)

| Frage | Rechnung und Nachweis |
|---|---|
| Wann fallen Eigenlast, PV und Heimladung zusammen? | Symmetrischer AC-Lastfluss in 15-Minuten-Schritten. Vier breite Scans mit je 49 vollständigen Wochen, acht ausgewählte Wochen für den detaillierten Eingriff. [Grundstudie](results/data/study_results.json) |
| Welchen Anteil hat die Heimladung? | Gleiche Netzzustände mit und ohne Fahrzeuge. Am Zeitpunkt der höchsten Trafolast steigt die Auslastung von 57,0 auf 117,7 %. [Gepaarter Vergleich](results/data/no_ev_stress_comparison.json) |
| Wie empfindlich ist dieses Ergebnis? | Zwei ländliche SimBench-Netze, zwei Mobilitätsstichproben, zwei Laderegeln, März- und Augustwoche, Original- und Stresslast. Gesonderter Vergleich mit Messwerten aus Kusterdingen und vereinfachte thermische Rechnung. [Versuchscode](scripts/field_study.py) · [Feldmittelwerte und Quellenbeleg](data/field_reference.json) |
| Was bringt ein größerer Trafo in der Grundstudie? | Bei identischer Last und unveränderten Leitungen erreicht der einzelne 400-kVA-Ersatz in den acht kritischen Wochen der Referenzflotte 72,9 %, die minimale Spannung steigt auf 0,9591 pu. [Parametrierung und Ergebnisse](results/data/single400_comparison.json) |

Hein et al. untersuchen auf demselben rural2-Netz, wie Strompreise und Wärmepumpen zeitgleiche Lastspitzen beeinflussen. Die vorliegende Studie vergleicht am selben Ladebedarf den Stellverzug der lokalen Regelung, zusätzliche Abfahrtsdefizite und den Austausch des Transformators. [Hein et al., Modell und Versuchsplan](https://arxiv.org/html/2610.05916v2#S3.SS1)

## Ergebnisse

### Ladesteuerung und Trafotausch

Der Maßnahmenvergleich verwendet für jede Option dieselben 21 Kombinationen aus kritischer Woche und Mobilitätsvariante. Vor der Auswahl der Wochen wurden vier Varianten mit je 343 Tagen gesichtet. [Maßnahmendaten](results/data/interventions.json)

- **250 kVA mit Ladesteuerung.** Bei vollständiger Kenntnis des aktuellen Netzzustands und sofortiger Umsetzung hält der Trafo in allen vier Varianten den Nennstrom ein. In drei Varianten fehlen bei mindestens einer Abfahrt gegenüber ungesteuertem Laden mehr als die im Projekt tolerierten 0,5 kWh (größtes zusätzliches Defizit 3,40 kWh). In den acht kritischen Wochen der Grundstudie mit der Referenzflotte beträgt das Maximum derselben Messgröße 0,179 kWh. Die zusätzliche ungedeckte Fahrenergie beträgt 0 kWh. Bei einem angenommenen Stellverzug von 15 Minuten überschreitet der Trafo in allen vier Varianten den Nennstrom. Die nötige Betriebsreserve im Feld bleibt offen.
- **Einzelner 400-kVA-Ersatz ohne Ladesteuerung.** In denselben Wochen erreicht der Trafo höchstens 72,9 %. Gegenüber dem ungesteuerten 250-kVA-Trafo steigt die niedrigste Spannung von **0,9408 auf 0,9541 pu**. Die Spannung bleibt im engeren Band von 0,95–1,05 pu. Die unveränderten Leitungen erreichen mit 400 kVA maximal **89,8 %**. Der Tausch schafft elektrische Reserve. Ob eine reale Station die Investition braucht, bleibt offen. Dafür fehlen Lastmessungen, Phasenaufteilung, Trafodaten und Kosten. [Vergleich aller betroffenen Wochen](results/data/interventions.json)

Beide Spannungsminima fallen in die Woche ab **25.01.2016 / 23.01.2017**, die maximale Leitungsauslastung mit 400 kVA in die Woche ab **04.01.2016 / 02.01.2017**. Jeweils zuerst steht der Wochenbeginn des Netzprofils, danach der des Fahrzeugprofils. [Ergebnisbericht](results/reports/Netzplanung_Elektromobilitaet_Bericht_DE.pdf)

Bei 146,8 kW gleichzeitiger Ladeleistung am Zeitpunkt der höchsten Trafoauslastung im Referenz-Stressfall erreicht der Trafo schon mit 102,7 kVA Vorlast auf der Oberspannungsseite seinen Nennstrom. Der berechnete P/Q-Faktor beträgt 1,774. Diese Schwelle gilt für den untersuchten Zeitpunkt und die räumliche Lastverteilung. [Gepaarte Grenzrechnung](results/data/peak_headroom.json)

### Einfluss von Flotte und Beobachtungszeit

**Auswahl der Wochen.** In den vier Wochen der Grundstudie (Beginn 8. Februar, 18. April, 8. August und 7. November 2016) erreicht die Referenzflotte im Stressfall 93,5 %. Die Woche ab 7. März liegt außerhalb dieser Auswahl und erreicht mit derselben Flotte 117,7 %. In der Märzwoche erreicht die zweite Mobilitätsstichprobe bei sofortigem Laden nur 87,0 % Trafoauslastung. Ihr Maximum über 343 Tage liegt jedoch bei **116,4 %**, in der Januarwoche. Für die beiden synthetischen Flotten mit je zwei Laderegeln liegen die Maxima des 250-kVA-Trafos unter der erhöhten Basislast bei **113,1–117,7 %**, die Überschreitungsdauer bei **1,75–2,75 Stunden**. Eine einzelne vermeintlich kritische Woche hätte die Planungsentscheidung verändert. Das zweite Referenznetz bleibt in den zwei dort untersuchten Wochen unter 95 % Trafoauslastung. [Breite Mobilitätsscans](results/data/mobility_year.json)

### Ladegleichzeitigkeit und Feldvergleich

Unter den ursprünglichen SimBench-Lastprofilen erreicht die Referenzflotte über 343 Tage eine Ladeleistung von **147,3 kW**. Das sind **15,6 %** der installierten 946 kW (86 × 11 kW). Die Interpolation der FNN-Stützwerte ergibt 22,8 %, mit ländlichem Zuschlag 27,3 %. Am selben Basislastmaximum steigt die statisch berechnete Auslastung des 250-kVA-Trafos durch diesen Zuschlag von 122,3 % auf 140,7 %. In der Zeitreihe ist der Trafo bei maximaler EV-Leistung zu 67,0 % ausgelastet. Seine eigene Spitze von 81,4 % tritt zu einem anderen Zeitpunkt auf. [Leistungs- und Fahrzeugvergleich](results/data/charging_coincidence.json)

Im Modell laden gleichzeitig höchstens 14 von 86 Fahrzeugen. Beim freien Laden in Kusterdingen sind es höchstens 4 von 8 Fahrzeugen mit unterschiedlichen Ladeleistungen. Der Vergleich betrachtet Fahrzeugzahlen und Ladeleistung als eigene Messgrößen. [Feldmittelwerte und Quellenbeleg](data/field_reference.json)

### Thermische Einordnung

Die modellierte Heißpunktübertemperatur erreicht über 340 ausgewertete Tage je Variante **73,1 K**. Das ergibt bei konstant 20 °C Umgebung 93,1 °C und bei konstant 35 °C 108,1 °C am Heißpunkt. Die Aussage gilt für die verwendeten Beispielparameter des Transformators und die angenommenen Umgebungstemperaturen. [Thermische Ergebnisse](results/data/thermal_year.json) · [Ergebnisbericht](results/reports/Netzplanung_Elektromobilitaet_Bericht_DE.pdf)

![In vier ausgewählten Wochen bleibt die zeitaufgelöste Trafoauslastung der Grundstudie unter der Nennlast. Der statische FNN-Vergleich überschreitet die Nennlast bei höheren Ladepunktzahlen.](results/figures/planning_comparison.png)

*Grundstudie in vier ausgewählten Wochen je Betrachtungsfall.*

## Validierung

Aus den vier mitgelieferten Trafolastreihen berechnet `.venv/bin/python scripts/screen_thermal_year.py --check` die Erwärmung erneut. Auch „Run All“ im Notebook vergleicht Spitzenwert und Zeitpunkt für jede Variante. [Trafolastreihen](data/thermal_loads.npz)

Die Lieferprüfung gleicht die Ergebnisdateien und lokalen Verweise ab, wiederholt die thermische Rechnung und löst zwei AC-Lastflüsse mit den mitgelieferten Ladeleistungen je Anschlussknoten. Erwartete Trafoauslastung: 57,00 % ohne EV und 117,66 % mit 146,77 kW Heimladeleistung. SimBench liefert die Netzdaten mit dem installierten Paket. Der Kurzlauf prüft die Ergebnisse numerisch.

Der Solverabgleich vergleicht vollständige und wiederverwendete AC-Lastflüsse. Die Reglerprüfung prüft synchron einsetzende Ladeanforderungen. [Solverabgleich](results/data/solver_verification.json) · [Reglerprüfung](results/data/controller_verification.json)

Für die ideale Ladesteuerung gilt am Grenzwert von 100 % eine numerische Toleranz von 0,000001 Prozentpunkten, und die getrennte Bisektionssuche nach dem Nennstrom liefert 100,0000321521 % mit einer Prüftoleranz von 0,001 Prozentpunkten. [Nennstromsuche](results/data/peak_headroom.json)

Die Zeigergleichung mit SimBench-Trafoimpedanz und Nettoleistungen am Spitzenzeitpunkt ergibt 1,005055 pu an der Trafoklemme. Gegenüber dem AC-Lastfluss beträgt die Abweichung 0,000829 pu. Die Prüftoleranz von 0,002 pu berücksichtigt die nachgelagerten Netzverluste an diesem Betriebspunkt. [Methodik](METHODIK.md#nachrechnen) · [Physikalische und numerische Prüfungen](results/data/validation.json)

In einer separaten Linux-Umgebung mit leeren Rechencaches wurden alle 63 ursprünglichen Fallentscheidungen reproduziert. In der Paketprüfung vom 29.11.2026 bestanden 37 Tests. [Reproduktionsvergleich](results/data/reproduction_check.json)

## Grenzen und offene Punkte

- Der Stressfall skaliert ausschließlich die vorhandene Basislast P und Q mit 2,5. PV und EV-Nachfrage bleiben erhalten. Der Faktor dient zur Untersuchung knapper Reserven. Die beiden Mobilitätsstichproben liefern Varianten, keine Eintrittswahrscheinlichkeiten. Die symmetrische Rechnung liefert keine einzelnen Phasenspannungen.
- Für eine reale Investitionsentscheidung sind Lastmessungen, die Phasenaufteilung, Trafodaten sowie eine Prüfung von Schutz und Kosten erforderlich.
- Die nötige Betriebsreserve für eine verzögerte Regelung im Feld bleibt offen.

## Reproduktion

Voraussetzung ist Python 3.11. Im Projektverzeichnis unter Linux:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -c constraints-linux-py311.txt
.venv/bin/python -m pip install -r requirements-docs.txt
.venv/bin/python scripts/verify_delivery.py
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```

**JupyterLab.** Nach der Installation der wissenschaftlichen Pakete den Projektkernel registrieren und das [Arbeitsnotebook](notebooks/Netzplanung_Elektromobilitaet_Studie.ipynb) öffnen:
```bash
.venv/bin/python -m pip install ipykernel jupyterlab
.venv/bin/python -m ipykernel install --user --name emob_netz --display-name "Elektromobilität im Niederspannungsnetz (pandapower 3.4.0)"
.venv/bin/python -m jupyterlab notebooks/Netzplanung_Elektromobilitaet_Studie.ipynb
```
Mit „Run All“ werden Tests, zwei Lastflüsse und der thermische Vergleich ausgeführt. Die vollständige Studie lässt sich im Notebook gesondert aktivieren.

Der Befehl `.venv/bin/python scripts/reproduce.py --workers 2` führt die gesamte wissenschaftliche Rechnung aus. Die [Methodik](METHODIK.md) beschreibt den Versuchsablauf. Das Notebook führt dieselben wissenschaftlichen Schritte mit `RUN_FULL_STUDY = True` aus. Für eine unabhängige Reproduktion in einer Kopie ohne `data/raw/` und `results/generated/` starten. SimBEV-Quellcode und Wahrscheinlichkeitsdaten werden beim ersten Lauf mit Prüfsummen bezogen. Die Cache-Dateien beschleunigen Wiederholungen und werden getrennt von den Lieferergebnissen gehalten.

Die Grafiken werden mit `python scripts/plot_interventions.py`, `python scripts/plot_study.py` und `python scripts/plot_network_loading.py` erzeugt. Für den Ergebnisbericht und die Kurzfassung `.venv/bin/python scripts/write_report.py` bzw. `.venv/bin/python scripts/write_summary.py` ausführen. [Dokumentabhängigkeiten](requirements-docs.txt)

## Projektstruktur

```text
config/       Versuchsparameter und Prüfsummen
data/         Kleine Eingabedateien und Quellenmanifeste
src/emob_netz/ Rechenmodule und gemeinsame Grafikgestaltung
scripts/      Rechen-, Prüf- und Erzeugungsskripte
tests/        Unit-Tests
notebooks/    Ausführbare Studie
results/
  data/       Rechenergebnisse und Prüfnachweise
  tables/     Maschinell lesbare Tabellen
  figures/    Aus den Rechenergebnissen erzeugte Grafiken
  reports/    Zwei deutschsprachige PDF-Berichte
```

- [Konfiguration](config/study.json) und die [Erweiterungen](config/study_extensions.json) legen Versuche und Grenzen der Grundstudie fest.
- [Python-Module](src/emob_netz), [Rechenprogramme](scripts) und [Tests](tests) implementieren und prüfen die Verfahren.
- [Entscheidungstabelle](results/tables/decision_table.csv) enthält 61 berechnete Fälle und zwei dokumentierte Eingabeverwerfungen der Grundstudie. Ausgewählte Wochen und neue Netzvarianten ergänzen diese Tabelle in [field_study.json](results/data/field_study.json).

## Quellen und Lizenz

- [Quellen und Nutzungsbedingungen](THIRD_PARTY.md) dokumentieren die fremden Daten. Der projekteigene Code steht unter der [MIT-Lizenz](LICENSE).
