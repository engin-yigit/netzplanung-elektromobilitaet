# Methodik und Reproduktion

**Stand: 29. November 2026**

## Fragestellung und Versuchsplan

Wann überschreitet ein Ortsnetztransformator durch private Ladepunkte seinen Nennstrom? Unter welchen Bedingungen reicht eine Regelung, und welche Reserve schafft ein Ersatztrafo? Die Grundstudie betrachtet 86 geeignete Haushaltsknoten im SimBench-Netz `1-LV-rural2--0-sw`. Jeder belegte Knoten erhält einen Ladepunkt mit 11 kW. Das Modell rechnet symmetrische dreiphasige AC-Lastflüsse in Viertelstunden. Ein Fahrzeug hat 60 kWh Batteriekapazität. Die ursprünglichen Haushalts- und Photovoltaikprofile bleiben zeitlich aufgelöst. Im Reservetest werden ausschließlich Wirk- und Blindleistung der vorhandenen Lasten mit 2,5 multipliziert. Die Mittelspannungsquelle liegt bei 1,025 pu. Die Kriterien und die Erweiterungen des Versuchsplans sind separat dokumentiert. [Grundkonfiguration](config/study.json) · [Erweiterungen](config/study_extensions.json)

| Vergleich | Umfang und Auswertung |
|---|---|
| Statische Planung | Interpolation der veröffentlichten FNN-Stützwerte. Für 86 Ladepunkte werden der interpolierte Wert und die Variante mit 20 % ländlichem Zuschlag am selben Maximum der Grundlast verglichen. [Gleichzeitigkeit](results/data/charging_coincidence.json) |
| Vier ausgewählte Wochen | Netzwochen ab 8. Februar, 18. April, 8. August und 7. November 2016. Im Stressfall erreicht die Referenzflotte 93,5 %. Die gesonderte Märzwoche ab 7. März liegt außerhalb dieser Auswahl. |
| Zwei Netze | Für rural2 und rural3 werden die März- und Augustwochen mit zwei Flotten, zwei Startregeln und zwei Grundlaststufen untersucht. Für jede Kombination aus Netz, Woche und Laststufe gibt es eine Vergleichsrechnung ohne EV. Insgesamt 40 Wochenrechnungen. [Netzvergleich](results/data/field_study.json) |
| Breites Zeitfenster | Für rural2 umfasst jede der vier Stressvarianten 49 vollständige Wochen bzw. 343 Tage. Das Netzprofil stammt aus 2016, das Fahrzeugprofil aus der 52 Wochen später beginnenden Woche. Wochentag und Uhrzeit stimmen überein. Zwei Zeitumstellungswochen und die unvollständige Schlusswoche entfallen. [Zeitreihenvergleich](results/data/mobility_year.json) |
| Eingriffe | Betrachtet werden alle Wochen der vier Varianten mit Nennwertüberschreitung oder Spannung außerhalb 0,95–1,05 pu. Daraus ergeben sich 21 Kombinationen aus Variante und Woche. Vergleich jeweils mit identischer ungesteuerter Batterie-Anfangsladung. [Eingriffe](results/data/interventions.json) |

Die Protokollkennungen in den historischen Ergebnisdateien sind SHA-256-Werte der ursprünglichen Eingabedateien. Für die deutsche Fassung wurden ausschließlich Erläuterungen übersetzt. Nur die exakt geprüfte Übersetzung erhält dieselbe Kennung wie das archivierte Original. Jede weitere Änderung dieser beiden Protokolldateien erhält eine eigene Kennung. Die Originalbytes beider Eingaben sind für die Nachprüfung als Gzip-Dateien archiviert. Die Rechenprogramme lesen die Arbeitsparameter aus den Konfigurationsdateien. [Prüfsummen beider Fassungen](config/protokollarchiv/pruefsummen.json) · [Arbeitsparameter](config/operating_cases.json)

## Mobilität und Messgrößen

In Abbildungen und Berichten steht **Flotte A** für die Referenzflotte mit Zufallsstartwert 1042 und **Flotte B** für die zweite Flotte mit Zufallsstartwert 2042. Die Ladeschwellen 100 % und 85 % werden jeweils separat ausgewiesen. [Varianten im Jahresscan](results/data/mobility_year.json)

Die Mobilität stammt aus SimBEV mit regionalen MiD-Wahrscheinlichkeiten. Die Grundstudie variiert den Jahresfahrbedarf über die Auswahlwahrscheinlichkeiten der Weglängen. Die Orientierungswerte 6.000, 12.000 und 25.000 km/Jahr stammen aus der NOW-Befragung. Die zwei synthetischen Flotten bilden keine repräsentative Stichprobe. Bei einer Eingabevariante fiel Schnellladen mit einer Fahrt zusammen. Die betroffenen Fälle sind in der Entscheidungstabelle als verworfene Eingaben kenntlich. [Mobilitätsfälle](results/tables/mobility_cases.csv) · [Eingabeprüfung](results/data/demand_source_rejections.json) · [Quellen und Nutzungsbedingungen](THIRD_PARTY.md)

Die höchste aggregierte Ladeleistung wird auf die installierte Leistung bezogen. Separat werden die gleichzeitig ladenden Fahrzeuge gezählt. Beim Feldvergleich in Kusterdingen werden die veröffentlichte freie Ladephase und der spätere Batterietest getrennt ausgewertet. Für die Sitzungsdauer zählt jede Viertelstunde mit positiver Leistung. Die zwei Startregeln zeigen die Empfindlichkeit innerhalb der untersuchten Varianten. Eine Kalibrierung auf die Verteilung realer Ankunftszeiten würde zusätzliche Daten erfordern. [Feldreferenz](data/field_reference.json)

### Vorprüfungen

Die aggregierte NOW-Auswertung dient der Einordnung der drei Fahrbedarfsstufen von 6.000, 12.000 und 25.000 km pro Jahr. Die Stufen sind Orientierungswerte für die Szenarien. `fetch_now.py` prüft die Quelldateien, und `inspect_now.py --write-reference` erzeugt die Auswertung aus den technischen Feldern. [NOW-Aggregat](results/data/now_survey_reference.json) · [Quellenmanifest](data/now_manifest.json)

## Netzgrenzen, Regelung und Temperatur

Die elektrische Prüfung erfasst Betriebsmittel über 100 % und Spannungen außerhalb 0,90–1,10 pu. Der Leitfaden von VDE FNN und BDEW nennt für langsame Spannungsänderungen im Niederspannungsnetz 230 V ± 10 % als Wertebereich. Diese Studie verwendet daraus das Band von 0,90–1,10 pu als Screeninggrenze für Viertelstundenwerte. Das engere Band von 0,95–1,05 pu ist eine Projektannahme zur Prüfung der Spannungsreserve. Das Screening ersetzt keine Prüfung der Spannungsqualität. [VDE FNN/BDEW, Leitfaden Versorgungsqualität, S. 28, Tabelle 2](https://www.vde.com/resource/blob/2445462/cbc3eb577b35e9a75ed6b89e0cde5ab7/vde-fnn-leitfaden-versorgungsqualitaet-data.pdf#page=28) Die Regelung bestimmt mit dem aktuellen Lastfluss eine gemeinsame Leistungsobergrenze zwischen 4,2 und 11 kW für die betroffenen Ladepunkte. Im Idealfall kennt sie den aktuellen Netzzustand vollständig. Beim angenommenen Stellverzug von 15 Minuten wirkt der Sollwert des vorigen Schritts. Bewertet werden der größte zusätzliche Energiemangel **bei einer einzelnen Abfahrt** gegenüber dem ungesteuerten Fahrzeug und die zusätzliche ungedeckte Fahrenergie. Das Projekt toleriert höchstens 0,5 kWh je Abfahrt und 0,001 kWh zusätzliche ungedeckte Fahrenergie.

In den acht kritischen Wochen der **Grundstudie mit der Referenzflotte** beträgt das maximale zusätzliche Abfahrtsdefizit bei idealer Regelung 0,179 kWh. Über **21 Varianten-Wochen der vier Stressvarianten** erreicht dieselbe Größe 3,40 kWh. Der ungesteuerte Einzelersatz mit 400 kVA behält die Leitungen und die Stufenstellung bei. Die Bibliotheksdaten des Ersatztrafos bestimmen seine Verluste und Impedanz. Als weitere Vergleichsgröße enthält die Grundstudie zwei parallele 250-kVA-Trafos. [Entscheidungen der Grundstudie](results/tables/decision_table.csv) · [Einzelersatz](results/data/single400_comparison.json) · [Parallele Trafos](results/data/reinforcement_comparison.json)

Die thermische Rechnung verwendet die gespeicherten Lasten des ungesteuerten 250-kVA-Trafos. Die Öl- und Wicklungszustände werden innerhalb der drei lückenlosen Abschnitte über 11, 30 und 8 Wochen fortgeführt. Nach jeweils 24 Stunden Einschwingzeit bleiben 340 Tage pro Variante. Vereinfachtes Modell mit 180 Minuten Öl- und vier Minuten Wicklungszeitkonstante. Bei 35 °C konstanter Umgebung beträgt die maximale Heißpunkttemperatur 108,1 °C. An derselben Spitze ergeben sich bei 20 °C Umgebung 93,1 °C. Der Vergleich der momentanen Alterungsraten gilt für thermisch nicht ertüchtigtes Papier. [Thermische Ergebnisse](results/data/thermal_year.json) · [Thermisches Modell](src/emob_netz/thermal.py)

## Nachrechnen

| Eingang oder Anlass | Berechnung | Ergebnis |
|---|---|---|
| Fixierte SimBEV-Quellen und MiD-Daten | `fetch_simbev.py` prüft die Quellen. `build_study_demand.py` erzeugt Fahr- und Ladeprofile. | `data/raw/` und Nachfrageprofile unter `results/generated/` |
| Nachfrage, Netzprofile und Versuchsprotokoll | `run_study.py` und `scan_study_year.py` berechnen Zeitreihen. `summarize_study.py` sammelt die Grundfälle. | [Grundstudie](results/data/study_results.json) und [Entscheidungstabelle](results/tables/decision_table.csv) |
| Stressvarianten und ausgewählte Wochen | `field_study.py`, `scan_mobility_year.py` und `assess_interventions.py` vergleichen Lasten und Maßnahmen. | [Feldvergleich](results/data/field_study.json), [Jahresscan](results/data/mobility_year.json) und [Maßnahmen](results/data/interventions.json) |
| Gespeicherte Trafostromreihen | `screen_thermal_year.py` führt die thermischen Zustände fort. | [Temperaturauswertung](results/data/thermal_year.json) |
| Extremfälle der Einspeisung und synchrone Ladeanforderungen | `verify_study_solver.py` vergleicht vollständige und wiederverwendete Lastflüsse. `verify_study_control.py` prüft die Regelung. | [Solverabgleich](results/data/solver_verification.json) und [Reglerprüfung](results/data/controller_verification.json) |
| Ergebnisdateien und Referenzspitze | `validate_study.py` erzeugt den Prüfnachweis. `verify_delivery.py` wiederholt die Kurzprüfung. | [Validierung](results/data/validation.json) und Ausgabe der Lieferprüfung |

Der Definitionsabgleich berechnet das Verhältnis von Betriebsstrom zu Nennstrom aus primärseitiger Scheinleistung, Spannung und Nennscheinleistung. Die Eingangsgrößen und die verglichene Auslastung stammen aus demselben Lastflussmodell. [Nennstromsuche](results/data/peak_headroom.json) · [Validierung](results/data/validation.json)

Die unabhängige Vergleichsrechnung verwendet am selben Zeitindex wie die Trafospitze der Referenzflotte im Reservetest die Nettoleistungen P und Q aus den Last- und PV-Profilen und der exportierten EV-Leistung. Die SimBench-Kurzschlussdaten uₖ und uᵣ ergeben mit Zᵦ = Uₙ²/Sₙ die Serienimpedanz Z = R + jX mit R = Zᵦ · uᵣ/100 und X = Zᵦ · √(uₖ² − uᵣ²)/100. Bei neutraler Stufe wird die Speisespannung U₁ auf die Niederspannungsseite bezogen. Mit U₂ als Phasenreferenz wird die vollständige Zeigergleichung U₁ = |U₂ + Z · (P − jQ)/U₂| nach U₂ gelöst. Verwendet wird die größere positive Lösung für U₂².

Der Vergleich an der unterspannungsseitigen Trafoklemme ergibt 1,005055 pu aus der Zeigergleichung und 1,004226 pu im AC-Lastfluss. Die Abweichung von 0,000829 pu geht im Wesentlichen auf die nachgelagerten Netzverluste zurück, die in den Nettoleistungen fehlen. Die Prüftoleranz von 0,002 pu entspricht 0,8 V und beträgt rund das 2,4-Fache der beobachteten Abweichung an diesem Betriebspunkt. [Spitzenfall](results/data/no_ev_stress_comparison.json) · [Validierung](results/data/validation.json)

Die Installation für Python 3.11 und den Einstieg über Jupyter beschreibt die [Projektübersicht](README.md). Die folgenden Befehle werden im Wurzelverzeichnis ausgeführt.

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -q
.venv/bin/python scripts/verify_delivery.py
```

Die Lieferprüfung kontrolliert die Ergebnisdaten, vier thermische Spitzen samt Zeitpunkt sowie die lokalen Dokumentverweise. Anschließend löst sie den Referenzzeitpunkt ohne und mit EV neu. Für die thermische Einzelprüfung genügt `.venv/bin/python scripts/screen_thermal_year.py --check`. Die Roharchive und Ergebnis-Caches werden für den Kurzlauf nicht benötigt.

```bash
.venv/bin/python scripts/reproduce.py --workers 2
```

Der vollständige Lauf lädt bei Bedarf die fixierten SimBEV-Quellen, prüft ihre Hashwerte und erzeugt die Eingaben, Lastflüsse, Gegenproben und Ergebnisdateien. Der erste Durchlauf der Grundstudie liefert die Ausgangsfälle. Nach dem Zeitscan berechnet der zweite Durchlauf auch die ausgewählten kritischen Wochen. Die Reihenfolge steht im [Ablaufskript](scripts/reproduce.py). Für eine unabhängige Wiederholung eine frische Kopie verwenden. Der Cache erkennt geänderte Konfigurationen und Eingangsdaten, aber nicht jede Änderung am Python-Code. [Protokoll der unabhängigen Wiederholung](results/data/reproduction_check.json)

Für die beiden PDF-Berichte werden die Dokumentabhängigkeiten in derselben Umgebung installiert. Die Berichte verwenden DejaVu Sans:

```bash
.venv/bin/python -m pip install -r requirements-docs.txt
.venv/bin/python scripts/write_report.py
.venv/bin/python scripts/write_summary.py
```

Die Unterlagen liefern Ergebnisse für Referenznetze. Eine Entscheidung an einer realen Station erfordert lokale Lastmessungen, Kenntnis der Phasenaufteilung, Transformator- und Schutzdaten sowie Kosten.

