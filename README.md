# Elektromobilität im Niederspannungsnetz

*Modellstudie mit Python und pandapower | Ländliche SimBench-Referenznetze | Stand 13. Dezember 2026*

![Python 3.11](https://img.shields.io/badge/Python-3.11-blue) ![pandapower 3.4.0](https://img.shields.io/badge/pandapower-3.4.0-orange) ![Code unter MIT](https://img.shields.io/badge/Code-MIT-green)

## Auf einen Blick

**Reicht der 250-kVA-Ortsnetztrafo für 86 private Ladepunkte?**

Bei ursprünglicher Basislast reicht der 250-kVA-Trafo für die Referenzflotte aus. Bei sofortigem Laden erreicht er in 343 Tagen höchstens **81,4 %** Auslastung.

Im Stresstest mit 2,5-facher Basislast und 1,025 pu Mittelspannung (bezogen auf die Nennspannung) steigt die Auslastung ohne Steuerung auf **117,7 %**. Eine sofort reagierende Ladesteuerung hält den Nennstrom ein, doch bei der Abfahrt fehlen gegenüber ungesteuertem Laden bis zu **3,40 kWh**. Reagiert die Steuerung erst nach 15 Minuten, bleibt der Trafo zeitweise überlastet.

Wie viel Spannungsreserve ein größerer Trafo schafft, hängt von der Mittelspannung ab. Bei 1,025 pu hält ein einzelner 400-kVA-Trafo das engere Spannungsband von 0,950 bis 1,050 pu mit einem Minimum von **0,9541 pu** knapp ein. Bei 1,000 pu sinkt die Mindestspannung auf **0,9271 pu**.

| Stresstest bei 1,025 pu Mittelspannung | Trafo | Höchste Auslastung | Niedrigste Spannung |
| --- | ---: | ---: | ---: |
| Ungesteuertes Laden | 250 kVA | 117,7 % | 0,9408 pu |
| Ideale Steuerung | 250 kVA | 100 % | 0,9462 pu |
| Steuerung mit 15 Minuten Verzögerung | 250 kVA | 117,7 % | 0,9408 pu |
| Trafotausch ohne Steuerung | 400 kVA | 72,9 % | 0,9541 pu |

![Spitzenauslastung des Trafos bei vier Maßnahmen und vier Ladevarianten](results/figures/interventions_comparison.png)

*Jeder Punkt zeigt die höchste Trafoauslastung einer Variante in den ausgewählten Wochen. Die Ergebnisse gelten für das SimBench-Referenznetz rural2.*

[Kurzfassung (PDF)](results/reports/Netzplanung_Elektromobilitaet_Kurzfassung_DE.pdf) | [Bericht (PDF)](results/reports/Netzplanung_Elektromobilitaet_Bericht_DE.pdf) | [Methodik](METHODIK.md) | [Notebook](notebooks/Netzplanung_Elektromobilitaet_Studie.ipynb)

## Fragestellung und Vorgehen

Die Studie vergleicht eine statische Abschätzung mit symmetrischen Lastflüssen im Viertelstundentakt über 49 vollständige Wochen. Im Stresstest steigen Wirk- und Blindleistung der Basislast auf das 2,5-Fache, während Ladebedarf und Photovoltaik unverändert bleiben. [Hein et al.](https://arxiv.org/html/2610.05916v2#S3.SS1) untersuchen im selben Netz den Einfluss von Strompreisen und Wärmepumpen. Hier stehen Ladesteuerung und Trafotausch im Mittelpunkt.

## Ergebnisse

### Wann wird der Trafo zum Engpass?

Bei ursprünglicher Basislast erreichen die Ladepunkte zusammen 147 kW und damit 15,6 % der installierten 946 kW. Der Trafo ist dann zu 67,0 % ausgelastet und erreicht seine Spitze von 81,4 % zu einem anderen Zeitpunkt. Die statische Rechnung überschätzt die Auslastung, weil sie die gleichzeitige Ladeleistung beim höchsten Nettobezug der Basislast ansetzt. Sie ergibt 122,3 %, mit ländlichem Zuschlag 140,7 %. [Statische Rechnung und Feldvergleich](METHODIK.md#mobilität-und-messgrößen)

Auch die Wahl der Wochen beeinflusst die Entscheidung. In vier ausgewählten Wochen erreicht die Referenzflotte A im Stresstest nur 93,5 %, in der gesondert untersuchten Märzwoche dagegen 117,7 %. Flotte B kommt in derselben Märzwoche bei sofortigem Laden auf 87,0 %, erreicht aber im Januar 116,4 %. [Zeitreihen](results/data/mobility_year.json)

### Was leistet die Ladesteuerung?

Die Fahrzeuge beider Flotten beginnen zu laden, sobald der Ladezustand je nach Variante unter 100 % bzw. 85 % liegt. Über 343 Tage liegen die Trafospitzen dieser vier Varianten ohne Steuerung zwischen 113,1 und 117,7 %. Je Variante ist der Trafo insgesamt 1,75 bis 2,75 Stunden überlastet.

Für die Entscheidung gelten höchstens 100 % Trafo- und Leitungsauslastung und ein Spannungsband von 0,900 bis 1,100 pu. Der Vergleich umfasst alle Wochen mit Überlast oder einer Spannung außerhalb des engeren Bandes, insgesamt 21 Kombinationen aus Variante und Woche. [Maßnahmendaten](results/data/interventions.json)

Die ideale Steuerung erfüllt alle elektrischen Kriterien, obwohl die Spannung in drei der 21 Fälle für je 15 Minuten unter 0,950 pu fällt.

Für Flotte A mit 100 % Ladeschwelle umfasst die Grundstudie acht kritische Wochen mit je 48 Stunden Nachlauf. Hier fehlen bei der Abfahrt höchstens 0,179 kWh zusätzlich. Im erweiterten Vergleich überschreiten drei der vier Varianten das zulässige zusätzliche Defizit von 0,5 kWh je Abfahrt. Die zusätzliche ungedeckte Fahrenergie beträgt 0 kWh (zulässig sind 0,001 kWh). [Abfahrten und Beobachtungszeitraum](METHODIK.md#welche-abfahrten-gehen-in-den-vergleich-ein)

Bei 15 Minuten Verzögerung gilt noch die Leistungsgrenze der vorigen Viertelstunde. Steigt die Last sprunghaft, kann die Spitze schon vorbei sein, wenn die Begrenzung greift. Alle vier Varianten zeigen Überlastungen. [Regelung bei Lastsprüngen](METHODIK.md#regelziel-bei-stellverzug)

### Wie viel Reserve schafft der Trafotausch?

Mit 400 kVA steigt die niedrigste Spannung bei 1,025 pu Mittelspannung von 0,9408 auf 0,9541 pu. Bis zur unteren Grenze des engeren Bandes bleiben **0,0041 pu**. Die unveränderten Leitungen erreichen höchstens 89,8 % ihrer Nennbelastung.

Bei 1,000 pu Mittelspannung unterschreitet die Spannung in 20 der 21 Fälle zeitweise 0,950 pu. Die Stromgrenzen und das Entscheidungsband bleiben eingehalten. [Einfluss der Mittelspannung](METHODIK.md#einfluss-der-mittelspannung) | [Vorlast am Spitzenzeitpunkt](METHODIK.md#gegenproben-am-spitzenzeitpunkt)

### Thermische Einordnung

Im ungesteuerten Stresstest erreicht der Heißpunkt der Wicklung des 250-kVA-Trafos in 340 Tagen je Variante höchstens **72,8 K** über der Umgebungstemperatur. Das entspricht 92,8 °C bei 20 °C Umgebung und 107,8 °C bei 35 °C. [Thermisches Modell](METHODIK.md#vereinfachtes-thermisches-modell)

## Validierung

Die vollständige [Neuberechnung](METHODIK.md#validierung) bestätigte alle 63 Fallentscheidungen und die verglichenen technischen Kennwerte. `verify_delivery.py` prüft die gespeicherten Ergebnisse und berechnet die Trafoauslastung am Referenzzeitpunkt mit zwei neuen Lastflüssen ohne Heimladung (57,0 %) und mit Heimladung (117,7 %). Eine unabhängige Zeigerrechnung bestätigt die Spannung an der Niederspannungsklemme des Trafos. [Solverabgleich](results/data/solver_verification.json) | [Reglerprüfung](results/data/controller_verification.json)

## Grenzen

SimBench rural2 bildet keine reale Ortsnetzstation ab. Die 2,5-fache Basislast dient als Stresstest und erlaubt keine Lastprognose. Die beiden synthetischen Flotten zeigen mögliche Varianten, aus denen sich keine Eintrittswahrscheinlichkeiten ableiten lassen. Die symmetrische Rechnung liefert keine einzelnen Phasenspannungen.

Für eine Investitionsentscheidung braucht es Lastmessungen, die Phasenaufteilung, Trafodaten und eine Prüfung von Schutz und Kosten. Wie viel Betriebsreserve eine verzögerte Regelung erfordert, bleibt offen.

## Reproduktion

Unter Linux lassen sich die Ergebnisse mit Python 3.11 im Projektverzeichnis prüfen.

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -c constraints-linux-py311.txt
.venv/bin/python -m pip install -r requirements-docs.txt
.venv/bin/python scripts/verify_delivery.py
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```

Zum Öffnen des Notebooks in JupyterLab den Projektkernel registrieren.

```bash
.venv/bin/python -m pip install ipykernel jupyterlab
.venv/bin/python -m ipykernel install --user --name emob_netz --display-name "Elektromobilität im Niederspannungsnetz (pandapower 3.4.0)"
.venv/bin/python -m jupyterlab notebooks/Netzplanung_Elektromobilitaet_Studie.ipynb
```

„Run All“ wiederholt die beiden Referenzlastflüsse, prüft die Erwärmung anhand der gespeicherten Trafolasten und zeigt Tabellen und Grafiken. Die [vollständige Berechnung](METHODIK.md#ausführung) mit `.venv/bin/python scripts/reproduce.py --workers 2` lädt bei Bedarf SimBEV-Quellen herunter und überschreibt Ergebnisse.

## Projektstruktur

```text
config/         Versuchsparameter und Grenzwerte
data/           Trafolasten, Ladeleistungen und Quellen
src/emob_netz/  Rechenmodule
scripts/        Berechnung, Auswertung und Berichte
tests/          Automatisierte Tests
notebooks/      Ausführbare Studie
results/
  data/         Ergebnisse und Vergleichsrechnungen
  tables/       Tabellen
  figures/      Grafiken
  reports/      Bericht und Kurzfassung
```

Die [Entscheidungstabelle](results/tables/decision_table.csv) enthält 61 berechnete Fälle. Zwei weitere Fälle entfallen, weil sich eine Schnellladung und die nächste Fahrt zeitlich überschneiden.

## Quellen und Lizenz

Der projekteigene Code steht unter der [MIT-Lizenz](LICENSE). Die Lastflüsse wurden mit [pandapower](https://www.pandapower.org/references/) berechnet.

Die Modellergebnisse und Abbildungen enthalten Informationen aus [SimBench](https://simbench.de/de/downloads/) und den [SimBEV-Eingangsdaten von Tim Röpcke](https://doi.org/10.5281/zenodo.7609683). Beide Datenbanken sind unter der [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) verfügbar. Soweit die Lastreihen, Tabellen oder JSON-Ergebnisse abgeleitete Datenbanken im Sinne dieser Lizenz bilden, gilt dafür ebenfalls die ODbL 1.0.

Die gesonderte Auswertung der NOW-Befragung beruht auf Daten unter [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Die [Nutzungsbedingungen der Studienergebnisse](THIRD_PARTY.md#nutzungsbedingungen-der-studienergebnisse) erläutern die Zuordnung der Dateien, die Verarbeitungsschritte und die Quellenhinweise für Grafiken und Berichte. Über die genannten Lizenzen hinaus werden keine zusätzlichen Nutzungsrechte eingeräumt.

<details>
<summary>English summary</summary>

With 86 private charging points and the original base load, the 250 kVA transformer in the rural2 reference grid reaches 81.4% peak loading over 343 days for the reference fleet.

The stress test multiplies existing active and reactive loads by 2.5. At a medium-voltage supply of 1.025 pu, uncontrolled charging raises peak loading to 117.7%. Immediate control keeps current within the transformer rating, but vehicles leave with up to 3.40 kWh less energy than under uncontrolled charging. With a 15-minute delay, overloads persist in all four variants.

Across 21 combinations of fleet, charging threshold and week, minimum voltage rises from 0.9408 to 0.9541 pu with a single 400 kVA replacement. This leaves only 0.0041 pu above the reserve threshold. At a supply of 1.000 pu, minimum voltage falls to 0.9271 pu.

</details>
