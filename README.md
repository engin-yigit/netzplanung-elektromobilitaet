# Elektromobilität im Niederspannungsnetz

*Modellstudie mit Python und pandapower · Ländliche SimBench-Referenznetze · Stand 12. Dezember 2026*

![Python 3.11](https://img.shields.io/badge/Python-3.11-blue) ![pandapower 3.4.0](https://img.shields.io/badge/pandapower-3.4.0-orange) ![Code unter MIT](https://img.shields.io/badge/Code-MIT-green)

## Auf einen Blick

**Frage.** Reicht der Ortsnetztrafo für 86 private Ladepunkte, und wann ist ein größerer Trafo eine sinnvolle Option?

**Ergebnis im Modell.** Bei ursprünglicher Basislast reicht der 250-kVA-Trafo für die Referenzflotte mit sofortigem Ladebeginn aus. Über 343 Tage erreicht er höchstens 81,4 % Auslastung.

**Reservetest.** Bei 2,5-facher Basislast (Wirk- und Blindleistung) und fester Mittelspannung von 1,025 pu hält ein einzelner 400-kVA-Trafo das engere Spannungsband von 0,95 bis 1,05 pu ein. Bei 1,00 pu Einspeisung sinkt die Mindestspannung mit demselben Trafo auf **0,9271 pu**. Am 250-kVA-Trafo hält die ideale Ladesteuerung den Nennstrom ein. In drei von vier Varianten übersteigt das zusätzliche Energiedefizit bei der Abfahrt jedoch 0,5 kWh. Mit 15 Minuten Stellverzug bleibt in allen vier Varianten eine Überlast.

| Kennzahl im Reservetest | Wert | Betriebsfall |
| --- | --- | --- |
| Maximale Trafoauslastung | **117,7 %** | 250 kVA, ungesteuert |
| Größtes zusätzliches Defizit je Abfahrt | **3,40 kWh** | 250 kVA, ideale Regelung |
| Mindestspannung bei idealer Regelung | **0,9462 pu** | 250 kVA, unter 0,95 pu in 3 von 21 Fällen |
| Mindestspannung nach Trafotausch | **0,9541 pu** | 400 kVA, ungesteuert, 0,0041 pu Reserve bis 0,95 pu |

*Die Tabelle gilt für 1,025 pu Einspeisung. Alle Werte beziehen sich auf dieselben 21 Kombinationen aus kritischer Woche und Variante. Die vier Varianten ergeben sich aus zwei synthetischen Flotten und zwei Ladeschwellen.*

![Die ideale Regelung hält den Nennstrom in allen vier Varianten ein. Bei 15 Minuten Stellverzug überschreiten alle vier Varianten den Nennstrom.](results/figures/interventions_comparison.png)

*Jeder Punkt zeigt die höchste Trafoauslastung einer Variante für die jeweilige Option.*

**Grenzen.** Der Reservetest im SimBench-Referenznetz rural2 ist keine Lastprognose. Eine Investitionsentscheidung vor Ort erfordert Lastmessungen, die Phasenaufteilung, Trafodaten sowie eine Prüfung von Schutz und Kosten.

[Bericht (PDF)](results/reports/Netzplanung_Elektromobilitaet_Bericht_DE.pdf) · [Kurzfassung (PDF)](results/reports/Netzplanung_Elektromobilitaet_Kurzfassung_DE.pdf) · [Methodik](METHODIK.md)

<details>
<summary><b>English summary</b></summary>

With 86 private charging points and the original base load, the 250 kVA transformer in the rural2 model reaches a peak loading of 81.4% for the reference fleet over 343 days. The stress test multiplies the existing active and reactive loads by 2.5 and fixes the medium-voltage supply at 1.025 per unit. It compares two synthetic fleets and two charging thresholds.

Without control, peak loading reaches 117.7%. Ideal control keeps transformer current within its rating, but the additional energy shortfall at departure exceeds 0.5 kWh in three of four variants and peaks at 3.40 kWh. With a 15-minute delay, overloads persist in all four variants. Across the 21 selected combinations of variant and week, the minimum voltage is 0.9462 per unit with ideal control and 0.9541 per unit with an uncontrolled 400 kVA replacement. The study uses 0.95 per unit to assess voltage margin and 0.90 per unit as the lower limit for the electrical assessment.

With the same 21 combinations and a supply voltage of 1.00 per unit, the 400 kVA replacement reaches a minimum of 0.9271 per unit. In a separate comparison at 1.025 per unit with the 250 kVA transformer and a 15-minute delay, lowering the control target from 100% to 95% leaves total overload time unchanged at 8.25 hours. The largest additional shortfall at departure rises from 3.396 to 3.466 kWh. These totals cover the selected weeks only.

A site-specific investment decision requires local measurements, phase allocation, transformer data, protection assessment and costs.

</details>

## Fragestellung und Vorgehen

Die Studie vergleicht im Referenznetz rural2 ungesteuertes Laden mit idealer Ladesteuerung, einer um 15 Minuten verzögerten Steuerung und einem einzelnen 400-kVA-Ersatztrafo.

- **Elektrische Entscheidungskriterien.** Trafo und Leitungen dürfen höchstens zu 100 % ausgelastet sein. Die Spannungen müssen in jeder Viertelstunde zwischen **0,90 und 1,10 pu** liegen.
- **Spannungsreserve.** Das engere Band von **0,95 bis 1,05 pu** dient zur Auswahl kritischer Wochen und zur Bewertung der Reserve. Eine Abweichung von diesem Band allein führt in der Grundstudie zu keiner Eingriffsentscheidung.
- **Mobilität.** Gegenüber ungesteuertem Laden toleriert die Studie höchstens 0,5 kWh zusätzliches Energiedefizit je Abfahrt und 0,001 kWh zusätzliche ungedeckte Fahrenergie. [Versuchsaufbau und Kriterien](METHODIK.md)

| Frage | Rechnung und Nachweis |
|---|---|
| Wann fallen Eigenlast, PV und Heimladung zusammen? | Symmetrischer AC-Lastfluss in 15-Minuten-Schritten über je 49 volle Wochen. Die Grundstudie prüft drei Stufen des Fahrbedarfs bei ursprünglicher Basislast und den Referenzbedarf bei 2,5-facher Basislast. Für diesen letzten Fall werden acht Wochen im Detail untersucht. [Grundstudie](results/data/study_results.json) |
| Welchen Anteil hat die Heimladung? | Gleiche Netzzustände mit und ohne Fahrzeuge. Am Zeitpunkt der höchsten Trafolast steigt die Auslastung von 57,0 auf 117,7 %. [Gepaarter Vergleich](results/data/no_ev_stress_comparison.json) |
| Wie empfindlich ist dieses Ergebnis? | Zwei ländliche SimBench-Netze, zwei Mobilitätsstichproben, zwei Laderegeln, März- und Augustwoche, Original- und Stresslast. Gesonderter Vergleich mit Messwerten aus Kusterdingen und vereinfachte thermische Rechnung. [Versuchscode](scripts/field_study.py) · [Feldmittelwerte und Quellenbeleg](data/field_reference.json) |
| Was bringt ein größerer Trafo in der Grundstudie? | Bei identischer Last und unveränderten Leitungen erreicht der einzelne 400-kVA-Ersatz in den acht kritischen Wochen der Referenzflotte 72,9 %, die minimale Spannung steigt auf 0,9591 pu. [Parametrierung und Ergebnisse](results/data/single400_comparison.json) |

Hein et al. untersuchen auf demselben rural2-Netz, wie Strompreise und Wärmepumpen zeitgleiche Lastspitzen beeinflussen. Die vorliegende Studie vergleicht am selben Ladebedarf den Stellverzug der lokalen Regelung, zusätzliche Abfahrtsdefizite und den Austausch des Transformators. [Hein et al., Modell und Versuchsplan](https://arxiv.org/html/2610.05916v2#S3.SS1)

## Ergebnisse

### Ladesteuerung und Trafotausch

Für den erweiterten Reservetest wurden die Flotten A und B jeweils mit Ladeschwellen von 100 % und 85 % über 343 Tage untersucht. In den Vergleich gingen alle Wochen ein, in denen bei ungesteuertem Laden am 250-kVA-Trafo ein Betriebsmittel überlastet war oder die Spannung das engere Band verließ. Für jede Option ergeben sich dieselben 21 Kombinationen aus Variante und Woche. [Maßnahmendaten](results/data/interventions.json)

- **250 kVA mit idealer Ladesteuerung.** Bei sofortiger Reaktion auf den aktuellen Netzzustand sind die elektrischen Entscheidungskriterien in allen vier Varianten erfüllt. In 3 von 21 Kombinationen fällt die Spannung für jeweils 15 Minuten unter 0,95 pu. Das Minimum beträgt **0,9462 pu**. In drei der vier Varianten übersteigt das zusätzliche Defizit bei mindestens einer Abfahrt 0,5 kWh. Es erreicht maximal **3,40 kWh**, gegenüber 0,179 kWh in den acht kritischen Wochen der Grundstudie mit der Referenzflotte. Die zusätzliche ungedeckte Fahrenergie beträgt 0 kWh.
- **250 kVA mit 15 Minuten Stellverzug.** Die Leistungsgrenze aus der vorigen Viertelstunde bleibt wirksam. Bei 25 von 30 Überlasten im ungesteuerten Betrieb lag die Trafoauslastung eine Viertelstunde zuvor unter 95 %. Springt die Last direkt über den Nennstrom, wirkt eine neu berechnete Begrenzung erst im nächsten Zeitschritt. Beim Regelziel von 100 % bleibt die wöchentliche Trafospitze gegenüber ungesteuertem Laden in 17 von 21 Fällen gleich, in drei Fällen sinkt sie und in einem steigt sie (auf zwei Nachkommastellen gerundet). Bei beiden Regelzielen von 100 % und 95 % beträgt das Maximum **117,66 %**. Die Überlastdauer summiert sich bei beiden Zielen über die 21 Variantenwochen auf **8,25 Stunden**. Das zusätzliche Abfahrtsdefizit überschreitet 0,5 kWh bei einem Ziel von 95 % in allen vier Varianten, bei 100 % in drei Varianten. [Vergleich der Regelziele](METHODIK.md#regelziel-bei-stellverzug)
- **Einzelner 400-kVA-Ersatz ohne Ladesteuerung.** In denselben Wochen erreicht der Trafo höchstens 72,9 %. Gegenüber dem ungesteuerten 250-kVA-Trafo steigt die niedrigste Spannung von **0,9408 auf 0,9541 pu**. Bei fester Mittelspannung von 1,025 pu bleibt die Spannung im engeren Band, mit einem Abstand von nur **0,0041 pu** zur unteren Grenze. Die unveränderten Leitungen erreichen maximal **89,8 %**. [Vergleich aller betroffenen Wochen](results/data/interventions.json)

**Wie stark hängt die Reserve von der Mittelspannung ab?** Bei **1,00 pu** Einspeisung sinkt die Mindestspannung mit demselben 400-kVA-Trafo auf **0,9271 pu**. In 20 der 21 ausgewählten Variantenwochen fällt sie zeitweise unter 0,95 pu. Das Entscheidungsband von 0,90 bis 1,10 pu und die Stromgrenzen bleiben eingehalten. Vor Ort wären der Verlauf der Mittelspannung und mögliche Trafostufen zu prüfen. Eine andere Stufe müsste auch bei hoher PV-Einspeisung genügend Abstand zur oberen Spannungsgrenze lassen. Die Stufe blieb in beiden Rechnungen gleich. [Gegenrechnung](METHODIK.md#einfluss-der-mittelspannung)

![Je Flotte und Ladeschwelle links die Mindestspannung mit dem 400-kVA-Trafo, rechts das größte zusätzliche Abfahrtsdefizit bei 15 Minuten Stellverzug am 250-kVA-Trafo.](results/figures/sensitivity_comparison.png)

*Beide Vergleiche verwenden dieselben 21 Variantenwochen ohne erneute Jahresauswahl. Links ändert sich nur die Mittelspannung. Rechts sinkt das Regelziel von 100 % auf 95 % und die Freigabeschwelle von 98 % auf 93 %. Das größte zusätzliche Abfahrtsdefizit steigt von 3,396 auf 3,466 kWh.*

Die Spannungsminima bei ungesteuertem Laden mit 250 und 400 kVA sowie bei idealer Steuerung fallen in die Woche ab **25.01.2016 / 23.01.2017**, die maximale Leitungsauslastung mit 400 kVA in die Woche ab **04.01.2016 / 02.01.2017**. Jeweils zuerst steht der Wochenbeginn des Netzprofils, danach der des Fahrzeugprofils. [Ergebnisbericht](results/reports/Netzplanung_Elektromobilitaet_Bericht_DE.pdf)

Bei 146,8 kW gleichzeitiger Ladeleistung am Zeitpunkt der höchsten Trafoauslastung im Referenz-Stressfall erreicht der Trafo schon mit 102,7 kVA Vorlast auf der Oberspannungsseite seinen Nennstrom. Der berechnete P/Q-Faktor beträgt 1,774. Diese Schwelle gilt für den untersuchten Zeitpunkt und die räumliche Lastverteilung. [Gepaarte Grenzrechnung](results/data/peak_headroom.json)

### Einfluss von Flotte und Beobachtungszeit

**Auswahl der Wochen.** In den vier Wochen der Grundstudie (Beginn 8. Februar, 18. April, 8. August und 7. November 2016) erreicht die Referenzflotte im Stressfall 93,5 %. Die Woche ab 7. März liegt außerhalb dieser Auswahl und erreicht mit derselben Flotte 117,7 %. In der Märzwoche erreicht die zweite Mobilitätsstichprobe bei sofortigem Laden nur 87,0 % Trafoauslastung. Ihr Maximum über 343 Tage liegt jedoch bei **116,4 %**, in der Januarwoche. Für die beiden synthetischen Flotten mit je zwei Laderegeln liegen die Maxima des 250-kVA-Trafos unter der erhöhten Basislast bei **113,1–117,7 %**, die Überschreitungsdauer bei **1,75–2,75 Stunden**. Eine einzelne vermeintlich kritische Woche hätte die Planungsentscheidung verändert. Das zweite Referenznetz bleibt in den zwei dort untersuchten Wochen unter 95 % Trafoauslastung. [Breite Mobilitätsscans](results/data/mobility_year.json)

### Ladegleichzeitigkeit und Feldvergleich

Unter den ursprünglichen SimBench-Lastprofilen erreicht die Referenzflotte über 343 Tage eine Ladeleistung von **147,3 kW**. Das sind **15,6 %** der installierten 946 kW (86 × 11 kW). Die Interpolation der FNN-Stützwerte ergibt 22,8 %, mit ländlichem Zuschlag 27,3 %. Am selben Basislastmaximum steigt die statisch berechnete Auslastung des 250-kVA-Trafos durch diesen Zuschlag von 122,3 % auf 140,7 %. In der Zeitreihe ist der Trafo bei maximaler EV-Leistung zu 67,0 % ausgelastet. Seine eigene Spitze von 81,4 % tritt zu einem anderen Zeitpunkt auf. [Leistungs- und Fahrzeugvergleich](results/data/charging_coincidence.json)

Im Modell laden gleichzeitig höchstens 14 von 86 Fahrzeugen. Beim freien Laden in Kusterdingen sind es höchstens 4 von 8 Fahrzeugen mit unterschiedlichen Ladeleistungen. Der Vergleich betrachtet Fahrzeugzahlen und Ladeleistung als eigene Messgrößen. [Feldmittelwerte und Quellenbeleg](data/field_reference.json)

### Thermische Einordnung

Im Reservetest mit ungesteuertem Laden am 250-kVA-Trafo erreicht die Heißpunktübertemperatur über 340 ausgewertete Tage je Variante maximal **72,8 K**. Das entspricht 92,8 °C bei konstant 20 °C Umgebung und 107,8 °C bei konstant 35 °C Umgebung. Die höchste Temperatur tritt bei Flotte B mit 85 % Ladeschwelle auf.

Im Hauptmodell reagiert die Wicklung mit einer effektiven Zeitkonstante von 8 Minuten. Mit 4 Minuten steigt das Maximum bei 35 °C Umgebung von 107,76 auf 108,13 °C. Beide Rechnungen verwenden dieselben Viertelstundenlasten und beispielhafte Trafoparameter. [Thermische Ergebnisse](results/data/thermal_year.json) · [Ergebnisbericht](results/reports/Netzplanung_Elektromobilitaet_Bericht_DE.pdf)

![In vier ausgewählten Wochen bleibt die zeitaufgelöste Trafoauslastung der Grundstudie unter der Nennlast. Der statische FNN-Vergleich überschreitet die Nennlast bei höheren Ladepunktzahlen.](results/figures/planning_comparison.png)

*Grundstudie in vier ausgewählten Wochen je Betrachtungsfall.*

## Validierung

**Vollständige lokale Neuberechnung am 12.12.2026.** In einer separaten Kopie mit leeren Rechencaches liefen alle 25 Schritte erfolgreich durch. **Alle 41 Tests bestanden.** Die 63 Fallentscheidungen und alle verglichenen technischen Kennwerte stimmten mit den gespeicherten Ergebnissen überein. Das gilt auch für beide thermischen Modellvarianten und die Vergleiche zur Mittelspannung und zum Regelziel über jeweils 21 Variantenwochen. Die [Methodik](METHODIK.md#vollständige-lokale-neuberechnung) erläutert den Vergleich. Das [Prüfprotokoll der Neuberechnung](results/data/reproduction_2026-12-12.json) enthält die Ergebnisse je Datei.

**Paketprüfung vom 29.11.2026.** Das [Prüfprotokoll](results/data/validation.json) dokumentiert die damals bestandenen 37 Tests, die Leistungs- und Energiebilanzen der Grundstudie sowie die Prüfung ausgewählter Betriebspunkte mit dem 400-kVA-Trafo. Seitdem kamen zwei Tests zur Wicklungszeitkonstante und zwei Tests zum Traforegelziel hinzu. Letztere prüfen unter anderem die Freigabeschwelle und die unveränderte Definition der Trafoüberlast.

**Früherer Vergleich der Grundstudie.** Der [Reproduktionsvergleich](results/data/reproduction_check.json) bestätigt alle 63 Fallentscheidungen (61 berechnete Fälle und zwei verworfene Eingaben). Für die dort genannten 52 Tests fehlen Ausführungsdatum, Codeversion und Testliste. Der Nachweis beschränkt sich auf die Grundstudie.

**Lokale Kurzprüfung.** `verify_delivery.py` prüft die gespeicherten Ergebnisse einschließlich der vier Stressvarianten und der 21 Variantenwochen auf Vollständigkeit und Konsistenz. Aus den vier [Trafolastreihen](data/thermal_loads.npz) berechnet es die Erwärmung neu. Am Referenzzeitpunkt prüft es die Trafoauslastung durch erneute AC-Lastflüsse ohne EV (57,00 %) und mit 146,77 kW Heimladeleistung (117,66 %).

Der [Solverabgleich](results/data/solver_verification.json) vergleicht vollständige AC-Lastflüsse mit Berechnungen, die Ergebnisse vorheriger Zeitschritte wiederverwenden. Die [Reglerprüfung](results/data/controller_verification.json) untersucht, wie die Steuerung auf gleichzeitig einsetzende Ladeanforderungen reagiert.

Für die ideale Ladesteuerung gilt am Grenzwert von 100 % eine numerische Toleranz von 0,000001 Prozentpunkten, und die getrennte Bisektionssuche nach dem Nennstrom liefert 100,0000321521 % mit einer Prüftoleranz von 0,001 Prozentpunkten. [Nennstromsuche](results/data/peak_headroom.json)

Die Zeigergleichung mit SimBench-Trafoimpedanz und Nettoleistungen am Spitzenzeitpunkt ergibt 1,005055 pu an der unterspannungsseitigen Trafoklemme. Die Abweichung vom AC-Lastfluss beträgt 0,000829 pu bei einer Prüftoleranz von 0,002 pu. Diese Gegenprobe gilt für die Klemmenspannung an einem Betriebspunkt. Die Kontrolle der Trafoauslastung verwendet Strom- und Leistungsgrößen aus demselben Lastflussmodell. [Methodik](METHODIK.md#nachrechnen)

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

Die Grafiken werden mit `.venv/bin/python scripts/plot_interventions.py`, `.venv/bin/python scripts/plot_study.py` und `.venv/bin/python scripts/plot_network_loading.py` erzeugt. Für den Ergebnisbericht und die Kurzfassung `.venv/bin/python scripts/write_report.py` bzw. `.venv/bin/python scripts/write_summary.py` ausführen. [Dokumentabhängigkeiten](requirements-docs.txt)

## Projektstruktur

```text
config/       Versuchsparameter und Prüfsummen
data/         Trafolastreihen, Ladeleistungen, Vergleichswerte und Quellenmanifeste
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

Der projekteigene Code steht unter der [MIT-Lizenz](LICENSE). Die Lastflüsse wurden mit [pandapower](https://www.pandapower.org/references/) berechnet.

Die Modellergebnisse und Abbildungen enthalten Informationen aus [SimBench](https://simbench.de/de/downloads/) und den [SimBEV-Eingangsdaten von Tim Röpcke](https://doi.org/10.5281/zenodo.7609683). Beide Datenbanken sind unter der [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) verfügbar. Soweit die Lastreihen, Tabellen oder JSON-Ergebnisse abgeleitete Datenbanken im Sinne dieser Lizenz bilden, gilt dafür ebenfalls die ODbL 1.0.

Die gesonderte Auswertung der NOW-Befragung beruht auf Daten unter [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Die [Nutzungsbedingungen der Studienergebnisse](THIRD_PARTY.md#nutzungsbedingungen-der-studienergebnisse) erläutern die Zuordnung der Dateien, die Verarbeitungsschritte und die Quellenhinweise für Grafiken und Berichte. Über die genannten Lizenzen hinaus werden keine zusätzlichen Nutzungsrechte eingeräumt.
