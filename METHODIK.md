# Methodik und Reproduktion

**Stand: 13. Dezember 2026**

## Fragestellung und Versuchsplan

Wann überschreitet ein Ortsnetztransformator durch private Ladepunkte seinen Nennstrom? Unter welchen Bedingungen reicht eine Regelung, und welche Reserve schafft ein Ersatztrafo?

Die Grundstudie betrachtet 86 geeignete Haushaltsknoten im SimBench-Netz `1-LV-rural2--0-sw`. An jedem belegten Knoten lädt ein Fahrzeug mit 60 kWh Batteriekapazität an einem Ladepunkt mit 11 kW. Symmetrische dreiphasige Wechselstromlastflüsse erfassen die Haushaltslasten, die Photovoltaik und die Heimladung im Viertelstundentakt.

Im Reservetest steigen nur die Wirkleistung P und die Blindleistung Q der vorhandenen Lasten auf das 2,5-Fache. Die Mittelspannung beträgt 1,025 pu, wobei 1,000 pu der Nennspannung entspricht. Nur der [Vergleich der Einspeisespannungen](#einfluss-der-mittelspannung) umfasst auch 1,000 pu. [Grundkonfiguration](config/study.json) | [Erweiterungen](config/study_extensions.json)

| Vergleich | Umfang und Auswertung |
|---|---|
| Statische Planung | Die Gleichzeitigkeitsfaktoren stammen aus der Studie des Forums Netztechnik/Netzbetrieb im VDE (FNN). Für 86 Ladepunkte werden der interpolierte Wert und die Variante mit 20 % ländlichem Zuschlag am selben Maximum der Grundlast verglichen. [Gleichzeitigkeit](results/data/charging_coincidence.json) |
| Vier ausgewählte Wochen | Netzwochen ab 8. Februar, 18. April, 8. August und 7. November 2016. Im Stressfall erreicht die Referenzflotte 93,5 %. Die gesonderte Märzwoche ab 7. März liegt außerhalb dieser Auswahl. Hier erreicht Flotte A bei sofortigem Laden 117,7 %, Flotte B dagegen 87,0 %. Deren Spitze von 116,4 % fällt in den Januar. |
| Zwei Netze | Für rural2 und rural3 werden die März- und Augustwochen mit zwei Flotten, zwei Startregeln und zwei Grundlaststufen untersucht. Für jede Kombination aus Netz, Woche und Laststufe gibt es eine Vergleichsrechnung ohne Elektrofahrzeuge. So ergeben sich 40 Wochenrechnungen. In rural3 liegt die Trafoauslastung in beiden Wochen unter 95 %. [Netzvergleich](results/data/field_study.json) |
| Breites Zeitfenster | Für rural2 umfasst jede der vier Stressvarianten 49 vollständige Wochen bzw. 343 Tage. Das Netzprofil stammt aus 2016, das Fahrzeugprofil aus der 52 Wochen später beginnenden Woche. Wochentag und Uhrzeit stimmen überein. Zwei Zeitumstellungswochen und die unvollständige Schlusswoche entfallen. [Zeitreihenvergleich](results/data/mobility_year.json) |
| Eingriffe | Eine Woche wird ausgewählt, wenn bei ungesteuertem Laden der Trafo oder eine Leitung überlastet ist oder die Spannung das Band von 0,950 bis 1,050 pu verlässt. Der Vergleich umfasst für jede Option dieselben 21 Kombinationen aus Variante und Woche, jeweils sieben Tage ohne anschließende Beobachtung (Nachlauf). [Eingriffe](results/data/interventions.json) |

### Zuordnung der Profilwochen

Eine vollständige Woche beginnt montags um 00:00 Uhr und umfasst 672 Viertelstunden. Das Netzprofil folgt der Ortszeit in Berlin. Das Fahrzeugprofil verwendet lokale Uhrzeiten ohne Zeitzonenangabe. Für jedes Wertepaar müssen Wochentag und Uhrzeit übereinstimmen.

Das Versuchsprotokoll legt die vier saisonalen Wochen der Grundstudie einzeln fest. Im Winter, Sommer und Herbst beginnt das Fahrzeugprofil 364 Tage nach dem Netzprofil. Im Frühjahr sind es **371 Tage** (18.04.2016 und 24.04.2017). Auch diese Zuordnung erhält Wochentag und Uhrzeit.

Die Scans über 343 Tage verwenden durchgehend **364 Tage** Abstand. Zur Netzwoche ab 18.04.2016 gehört hier die Fahrzeugwoche ab 17.04.2017. Bei einem Vergleich derselben Netzwoche ist daher zu beachten, dass die Fahrprofile aus unterschiedlichen Wochen stammen.

### Versuchsprotokoll

Das [Protokollarchiv](config/protokollarchiv/) enthält die ursprünglichen Eingabedateien in komprimierter Form. Unter `config/` finden sich dieselben Parameter mit deutschen Erläuterungen sowie die [gemeinsamen Betriebsbedingungen](config/operating_cases.json), die die Programme für die Berechnung einlesen.

## Mobilität und Messgrößen

In Abbildungen und Berichten steht **Flotte A** für die Referenzflotte mit Zufallsstartwert 1042 und **Flotte B** für die zweite Flotte mit Zufallsstartwert 2042. Ein Fahrzeug beginnt zu Hause zu laden, sobald der Ladezustand unter der jeweiligen Schwelle von 100 % oder 85 % liegt. [Varianten im Jahresscan](results/data/mobility_year.json)

SimBEV erzeugt die Fahrprofile anhand regionaler Wahrscheinlichkeiten aus der Erhebung „Mobilität in Deutschland“ (MiD). Die Grundstudie variiert den Jahresfahrbedarf über die Auswahlwahrscheinlichkeiten der Weglängen. Die Orientierungswerte 6.000, 12.000 und 25.000 km/Jahr stammen aus der NOW-Befragung. In zwei Fällen überschneidet sich eine Schnellladung mit der nächsten Fahrt. Die Entscheidungstabelle kennzeichnet diese Eingaben als ungültig. [Mobilitätsfälle](results/tables/mobility_cases.csv) | [Eingabeprüfung](results/data/demand_source_rejections.json) | [Quellen und Nutzungsbedingungen](THIRD_PARTY.md)

Bei ursprünglicher Basislast erreicht Flotte A mit sofortigem Ladebeginn über 343 Tage höchstens 147 kW. Das sind 15,6 % der installierten Leistung von 946 kW (86 × 11 kW). Der Trafo ist dann zu 67,0 % ausgelastet und erreicht seine Spitze von 81,4 % zu einem anderen Zeitpunkt. Die lineare Interpolation der FNN-Stützwerte ergibt einen Gleichzeitigkeitsfaktor von 22,8 %, mit ländlichem Zuschlag 27,3 %. Am selben Maximum des Nettobezugs der Basislast steigt die statische Trafoauslastung dadurch von 122,3 auf 140,7 %. [Leistungsdaten](results/data/charging_coincidence.json)

Wie viele Fahrzeuge gleichzeitig laden, hängt auch von den einzelnen Ladeleistungen ab. Im Modell laden höchstens 14 von 86 Fahrzeugen gleichzeitig, beim freien Laden in Kusterdingen waren es 4 von 8 mit unterschiedlichen Ladeleistungen. Der spätere Batterietest wird getrennt ausgewertet. Zur Ladedauer zählt jede Viertelstunde mit positiver Leistung. Für eine Kalibrierung der beiden Startregeln fehlen Daten zur Verteilung der Ankunftszeiten. [Feldreferenz](data/field_reference.json)

### Einordnung des Fahrbedarfs

Die [NOW-Auswertung](results/data/now_survey_reference.json) ordnet die drei Fahrbedarfsstufen ein. `fetch_now.py` prüft die [Quelldateien](data/now_manifest.json), aus deren technischen Feldern `inspect_now.py --write-reference` die Auswertung erzeugt.

## Netzgrenzen, Regelung und Temperatur

Für Trafo und Leitungen gilt eine Auslastungsgrenze von 100 %. Der Leitfaden von VDE FNN und BDEW nennt für langsame Spannungsänderungen im Niederspannungsnetz 230 V ± 10 % als Wertebereich. Diese Studie verwendet daraus das Band von 0,900 bis 1,100 pu als Entscheidungskriterium für Viertelstundenwerte. Das engere Band von 0,950 bis 1,050 pu ist eine Projektannahme zur Prüfung der Spannungsreserve. Diese Auswertung ersetzt keine Prüfung der Spannungsqualität. [VDE FNN/BDEW, Leitfaden Versorgungsqualität, S. 28, Tabelle 2](https://www.vde.com/resource/blob/2445462/cbc3eb577b35e9a75ed6b89e0cde5ab7/vde-fnn-leitfaden-versorgungsqualitaet-data.pdf#page=28)

Die Regelung bestimmt mit dem aktuellen Lastfluss eine gemeinsame Leistungsobergrenze zwischen 4,20 und 11 kW für die betroffenen Ladepunkte. Im Idealfall kennt sie den aktuellen Netzzustand vollständig. Beim angenommenen Stellverzug von 15 Minuten wirkt der Sollwert des vorigen Schritts. Gegenüber ungesteuertem Laden dürfen bei einer Abfahrt höchstens 0,5 kWh zusätzlich in der Batterie fehlen. Für die zusätzliche ungedeckte Fahrenergie gilt eine Grenze von 0,001 kWh.

### Welche Abfahrten gehen in den Vergleich ein?

Jede untersuchte Woche beginnt mit den Batterieladeständen aus dem ungesteuerten Verlauf der jeweiligen Variante. Als zusätzliches Defizit zählt die Energiedifferenz bei derselben Abfahrt mit und ohne Regelung.

| Auswertung mit idealer Regelung | Beobachtungszeitraum | Größtes zusätzliches Defizit je Abfahrt |
|---|---|---|
| Grundstudie, Flotte A, Ladeschwelle 100 % | Acht kritische Wochen mit je 48 Stunden Nachlauf | 0,179 kWh |
| Erweiterter Reservetest, beide Flotten und Ladeschwellen | 21 Kombinationen aus Variante und Woche, ohne Nachlauf | 3,40 kWh |

In der **Grundstudie** werden Wochen mit Extremwerten und Wochen mit elektrischen Grenzverletzungen ausgewählt. Im Nachlauf setzt sich das Fahrzeugprofil fort, während sich die ersten beiden Tage der jeweiligen Netzwoche wiederholen. Die Regelung bleibt aktiv. Netzgrenzen, maximales zusätzliches Abfahrtsdefizit und zusätzliche ungedeckte Fahrenergie werden auch im Nachlauf geprüft. Die Anzahl der Abfahrten bezieht sich nur auf die acht Wochen.

Im **erweiterten Reservetest** entfallen auf Flotte A sieben Wochen je Ladeschwelle und auf Flotte B vier Wochen bei 100 % sowie drei bei 85 %. Bei Flotte A mit 100 % fehlt gegenüber den acht Wochen der Grundstudie die Woche ab 08.08.2016. Spätere Abfahrten außerhalb der ausgewählten Wochen werden hier nicht erfasst. Die beiden Maxima beziehen sich somit auf unterschiedliche Varianten und Zeitfenster.

Beim Wechsel auf einen einzelnen 400-kVA-Trafo ohne Ladesteuerung bleiben Leitungen und Stufenstellung unverändert. Die Bibliotheksdaten des Ersatztrafos bestimmen seine Verluste und Impedanz. Als weitere Vergleichsgröße enthält die Grundstudie zwei parallele 250-kVA-Trafos. [Entscheidungen der Grundstudie](results/tables/decision_table.csv) | [Einzelersatz](results/data/single400_comparison.json) | [Parallele Trafos](results/data/reinforcement_comparison.json)

### Regelziel bei Stellverzug

Für den 250-kVA-Trafo wurden dieselben 21 Variantenwochen bei 1,025 pu Mittelspannung und 2,5-facher Basislast zweimal gerechnet. Die Ladeleistung wird in beiden Fällen mit 15 Minuten Verzögerung begrenzt. Das Regelziel legt fest, oberhalb welcher Trafoauslastung die Regelung die Ladeleistung begrenzt. Bei gleichem Ladebedarf greift die Regelung im zweiten Fall bereits oberhalb von 95 % ein. Die Freigabeschwelle, unterhalb derer die Begrenzung wieder aufgehoben werden kann, liegt jeweils zwei Prozentpunkte unter dem Regelziel. Die Leitungs- und Spannungsgrenzen sowie die Definition der Trafoüberlast (über 100 % des Nennstroms) bleiben gleich.

| Regelziel / Freigabe | Höchste Trafoauslastung | Summe der Überlastzeiten | Größtes zusätzliches Abfahrtsdefizit | Varianten über 0,5 kWh |
|---|---:|---:|---:|---:|
| 100 % / 98 % | 117,7 % | 8,25 h | 3,40 kWh | 3 von 4 |
| 95 % / 93 % | 117,7 % | 8,25 h | 3,47 kWh | 4 von 4 |

Bei 100 % Regelziel bleibt die wöchentliche Trafospitze gegenüber ungesteuertem Laden in 17 von 21 Fällen gleich, in drei Fällen sinkt sie und in einem steigt sie. Für diese Zählung wurden die Prozentwerte auf zwei Nachkommastellen gerundet.

In allen 21 Variantenwochen trat bei beiden Zielen Überlast auf. Bei einer Ladeschwelle von 100 % verkürzte sich die Überlast mit dem niedrigeren Regelziel bei Flotte A in der Woche ab 12.12.2016 um 15 Minuten. Bei Flotte B verlängerte sie sich in der Woche ab 25.01.2016 um 15 Minuten. In den übrigen 19 Fällen blieb die Dauer gleich. Die Summe über verschiedene Varianten ist keine Jahresdauer. In beiden Rechnungen blieb die zusätzliche ungedeckte Fahrenergie bei 0 kWh. Die Auswertung erfasst nur Abfahrten innerhalb der jeweiligen Woche. [Daten](results/data/delay_target_sensitivity.json)

#### Warum hilft das niedrigere Regelziel bei kurzen Lastspitzen wenig?

Die [gespeicherten Lastreihen](data/thermal_loads.npz) zeigen den ungesteuerten Betrieb des 250-kVA-Trafos über 343 Tage je Variante. Ein Ereignis umfasst eine oder mehrere aufeinanderfolgende Viertelstunden über 100 % des Nennstroms. In den vier Reihen treten zusammen 30 Ereignisse auf. Bei 25 davon lag die Auslastung in der Viertelstunde davor unter 95 %. Insgesamt dauerten 23 Ereignisse nur eine Viertelstunde. Auf 19 Ereignisse traf beides zu.

Bei solchen Lastsprüngen löst keines der beiden Regelziele in der vorigen Viertelstunde eine neue Begrenzung wegen der Trafoauslastung aus. Dauert die Spitze nur eine Viertelstunde, ist sie bereits vorbei, wenn der Stellbefehl wirkt. Da die Regelung den weiteren Ladeverlauf verändert, lässt sich ihre Wirkung nur anhand der 21 eigens dafür berechneten Variantenwochen beurteilen. Für die Überlastdauer zählt allein die Überschreitung des Nennstroms, unabhängig von der thermischen Rechnung.

### Einfluss der Mittelspannung

Für den ungesteuerten 400-kVA-Ersatz wurde ausschließlich die Spannung am vorgelagerten Netzknoten von 1,025 auf 1,000 pu geändert. Die 21 Variantenwochen aus dem ursprünglichen Reservetest, die 86 Ladepunkte, die Ladeprofile, die 2,5-fache Basislast (P und Q), die Photovoltaikeinspeisung, die Leitungen und die Trafostufe bleiben gleich. Beide Betriebspunkte wurden mit je 14.112 Lastflüssen berechnet. Die Referenzwerte jeder Woche wurden mit dem ursprünglichen Trafotausch abgeglichen.

| Feste Mittelspannung | Kleinste Spannung | Höchste Trafoauslastung | Höchste Leitungsauslastung | Variantenwochen unter 0,950 pu |
|---|---:|---:|---:|---:|
| 1,025 pu | 0,9541 pu | 72,9 % | 89,8 % | 0 von 21 |
| 1,000 pu | 0,9271 pu | 74,9 % | 92,3 % | 20 von 21 |

Bei 1,000 pu unterschreitet mindestens ein Knoten in 107 Viertelstunden die Reservegrenze. Das ergibt 26,75 Stunden über alle Variantenwochen. Da sich Kalenderwochen zwischen den Varianten überschneiden, ist diese Summe keine Jahresdauer. Beide Fälle erfüllen die elektrischen Entscheidungskriterien. Die Wochen wurden für 1,000 pu nicht neu ausgewählt. [Spannungsdaten](results/data/mv_voltage_sensitivity.json)

Die niedrigsten Spannungen bei ungesteuertem Laden mit 250 und 400 kVA sowie bei idealer Steuerung fallen in die Woche ab 25.01.2016 / 23.01.2017. Die höchste Leitungsauslastung mit 400 kVA tritt in der Woche ab 04.01.2016 / 02.01.2017 auf. Das erste Datum bezeichnet jeweils den Beginn des Netzprofils, das zweite den des Fahrzeugprofils. Diese Werte beziehen sich auf die Auswahl bei 1,025 pu.

Falls der Trafo eine geeignete Stufung zulässt, könnte eine andere Stufenstellung die Spannung bei hoher Last anheben. Zu prüfen wären die verfügbaren Stufen und die Spannungen an allen Netzknoten über den gemessenen Verlauf der Mittelspannung. Dabei ist auch der Abstand zur oberen Reservegrenze von 1,050 pu bei geringer Last und hoher Photovoltaikeinspeisung wichtig. Eine Stufenänderung wurde hier nicht berechnet.

### Vereinfachtes thermisches Modell

Der Heißpunkt ist die wärmste Stelle der Wicklung. Die thermische Rechnung verwendet die gespeicherten Lasten des ungesteuerten 250-kVA-Trafos im Reservetest. Der Strom bleibt innerhalb jeder Viertelstunde konstant. Die Rechnung beginnt in jedem der drei lückenlosen Abschnitte von 11, 30 und 8 Wochen im thermischen Gleichgewicht beim ersten Lastwert. Die Zustände laufen über die Wochengrenzen hinweg weiter. Nach Abzug von je 24 Stunden Einschwingzeit bleiben 340 Tage pro Variante.

Das Modell berechnet zwei Temperaturdifferenzen im Minutentakt. Bei konstantem Nennstrom liegt im thermischen Gleichgewicht die obere Öltemperatur 55 K über der Umgebungstemperatur und der Heißpunkt 23 K über der oberen Öltemperatur. Nach einem Lastwechsel nähern sich beide Differenzen ihren neuen Zielwerten exponentiell an. Für die Zielwerte gelten ein Ölexponent von 0,8, ein Wicklungsexponent von 1,6 und ein Verhältnis von Lastverlusten bei Nennstrom zu Leerlaufverlusten von 3,75.

Für den Referenztrafo liegen keine gemessenen thermischen Zeitkonstanten vor. Das Hauptmodell orientiert sich an den Empfehlungen für kleine Transformatoren mit natürlicher Öl- und Luftkühlung (ONAN) in [IEC 60076-7:2018](https://webstore.iec.ch/en/publication/34351), Gl. (5)–(8) und Tab. 4. Mit k₁₁ = k₂₁ = 1 bleibt die Ölzeitkonstante bei 180 Minuten und der zweite Wicklungsterm entfällt. Das Modell bildet kein Überschwingen ab. Die Wicklungszeitkonstante τw beträgt 4 Minuten. Mit k₂₂ = 2 ergibt sich für die Temperaturdifferenz zwischen Heißpunkt und oberem Öl eine **effektive Zeitkonstante von 8 Minuten**.

Für die Vergleichsrechnung wird nur k₂₂ auf 1 gesetzt. Lasten, Anfangszustände, Öltemperaturverlauf und Auswertungszeiträume bleiben gleich. Die Tabelle zeigt die höchsten Heißpunkttemperaturen bei konstant 35 °C Umgebung im Reservetest.

| Flotte und Ladeschwelle | Hauptmodell (8 min) | Sensitivität (4 min) | Zeitpunkt beider Maxima (Netzzeit 2016) |
|---|---:|---:|---|
| A, 100 % | 100,4 °C | 100,8 °C | 22.01. um 17:00 Uhr |
| A, 85 % | 101,6 °C | 102,4 °C | 24.12. um 13:45 Uhr |
| B, 100 % | 106,9 °C | 107,2 °C | 27.01. um 18:15 Uhr |
| B, 85 % | 107,8 °C | 108,1 °C | 27.01. um 18:15 Uhr |

Die höchste Übertemperatur beträgt 72,8 K im Hauptmodell und 73,1 K in der Sensitivitätsrechnung. Bei 20 °C Umgebung ergeben sich am selben Zeitpunkt 92,8 °C bzw. 93,1 °C. Die momentane relative Alterungsrate für thermisch nicht ertüchtigtes Papier beträgt bei 35 °C Umgebung 3,09 bzw. 3,22 und bei 20 °C Umgebung 0,55 bzw. 0,57 (bezogen auf 98 °C). Daraus lässt sich kein Lebensdauerverlust über den gesamten Zeitraum ableiten.

Die März- und Augustwochen der [40 Wochenfälle](results/data/field_study.json) werden jeweils separat mit 24 Stunden Einschwingzeit ausgewertet. Hier ändert sich die Rangfolge. In beiden Rechnungen erreicht Flotte A im Reservetest im Netz rural2 die höchste Übertemperatur in der Woche ab 07.03.2016. Im Hauptmodell liegt das Maximum bei 85 % Ladeschwelle (61,1 K), in der Sensitivitätsrechnung bei 100 % (62,2 K). Über die 340 Tage erreicht Flotte B mit 85 % Ladeschwelle in beiden Rechnungen die höchste Temperatur.

In den [thermischen Ergebnissen](results/data/thermal_year.json) stehen unter `hotspot_peak` und `sensitivity_hotspot_peak` die beiden Maxima je Variante. In beiden Ergebnisdateien beschreibt `winding_model` die verwendeten Zeitkonstanten und Faktoren. [Thermisches Modell](src/emob_netz/thermal.py)

## Nachrechnen

| Eingang oder Anlass | Berechnung | Ergebnis |
|---|---|---|
| Fixierte SimBEV-Quellen und MiD-Daten | `fetch_simbev.py` prüft die Quellen. `build_study_demand.py` erzeugt Fahr- und Ladeprofile. | `data/raw/` und Nachfrageprofile unter `results/generated/` |
| Nachfrage, Netzprofile und Versuchsprotokoll | `run_study.py` und `scan_study_year.py` berechnen Zeitreihen. `summarize_study.py` sammelt die Grundfälle. | [Grundstudie](results/data/study_results.json) und [Entscheidungstabelle](results/tables/decision_table.csv) |
| Stressvarianten und ausgewählte Wochen | `field_study.py`, `scan_mobility_year.py` und `assess_interventions.py` vergleichen Lasten und Maßnahmen. | [Feldvergleich](results/data/field_study.json), [Jahresscan](results/data/mobility_year.json) und [Maßnahmen](results/data/interventions.json) |
| Mittelspannung beim 400-kVA-Ersatz | `check_mv_voltage.py` vergleicht dieselben Wochen bei 1,025 und 1,000 pu. | [Ergebnisse je Variantenwoche](results/data/mv_voltage_sensitivity.json) |
| Regelziel bei 15 Minuten Stellverzug | `check_delay_target.py` prüft die Referenz anhand der Maßnahmendaten und vergleicht die Trafoziele 100 % und 95 %. | [Ergebnisse beider Regelziele](results/data/delay_target_sensitivity.json) |
| Gespeicherte Trafostromreihen | `screen_thermal_year.py` führt die thermischen Zustände fort. | [Temperaturauswertung](results/data/thermal_year.json) |
| Extremfälle der Einspeisung und synchrone Ladeanforderungen | `verify_study_solver.py` vergleicht vollständige und wiederverwendete Lastflüsse. `verify_study_control.py` prüft die Regelung. | [Solverabgleich](results/data/solver_verification.json) und [Reglerprüfung](results/data/controller_verification.json) |
| Ergebnisdateien und Referenzspitze | `validate_study.py` prüft die Grundstudie. `verify_delivery.py` kontrolliert die Ergebnisse und berechnet die Referenzlastflüsse neu. | [Validierungsdaten](results/data/validation.json) |

### Validierung

Die vollständige Neuberechnung bestätigte alle [63 Entscheidungen der Grundstudie](results/data/reproduction_check.json). In 60 Fällen war kein Eingriff nötig, in einem reichte die ideale Steuerung aus. Zwei Eingaben entfielen wegen überlappender Fahr- und Ladezeiten.

Für die vier Zeitreihen der Grundstudie und die vier erweiterten Stressvarianten stimmten Extremwerte, Überschreitungszeiten und Wochenauswahl über insgesamt 263.424 Viertelstunden überein. Das gilt auch für die technischen Kennwerte der 40 Wochenfälle, die Maßnahmen in 21 Variantenwochen und beide thermischen Modelle über je 340 Tage. Der Vergleich der Mittelspannungen umfasste 28.224 Lastflüsse, der Vergleich der Regelziele 57.624.

`verify_delivery.py` prüft die gespeicherten Ergebnisse, berechnet die Erwärmung aus vier Lastreihen neu und bestätigt am Referenzzeitpunkt die Trafoauslastung ohne Heimladung (57,0 %) und mit Heimladung (117,7 %).

### Gegenproben am Spitzenzeitpunkt

Bei 147 kW gleichzeitiger Heimladung erreicht der Trafo im untersuchten Spitzenintervall seinen Nennstrom bereits bei 103 kVA Vorlast auf der Oberspannungsseite. Das entspricht einem Faktor von 1,774 für P und Q. Die Schwelle gilt für diesen Zeitpunkt und die räumliche Lastverteilung. Zur Kontrolle wird die primärseitige Scheinleistung durch das Produkt aus Nennscheinleistung und primärseitiger Spannung in pu geteilt. Diese Stromauslastung und der Vergleichswert aus der Nennstromsuche beruhen auf demselben Lastflussmodell. [Nennstromsuche](results/data/peak_headroom.json)

Die separate Spannungsrechnung betrachtet denselben Zeitindex bei **2,5-facher Basislast**. Sie prüft die Spannung an der unterspannungsseitigen Trafoklemme zum Zeitpunkt der höchsten Trafoauslastung der Referenzflotte. Die Nettoleistungen P und Q ergeben sich aus den Last- und Photovoltaikprofilen und der gespeicherten Ladeleistung.

Aus Nennspannung Uₙ und Nennscheinleistung Sₙ folgt die Bezugsimpedanz Zᵦ = Uₙ²/Sₙ. SimBench gibt die Kurzschlussspannung uₖ und ihren Wirkanteil uᵣ in Prozent an. Für die Serienimpedanz Z = R + jX ergeben sich damit der Widerstand R = Zᵦ × uᵣ/100 und die Reaktanz X = Zᵦ × √(uₖ² − uᵣ²)/100.

Bei neutraler Stufe wird die Speisespannung U₁ auf die Niederspannungsseite bezogen. Mit der Klemmenspannung U₂ als Phasenreferenz wird die vollständige Zeigergleichung U₁ = |U₂ + Z × (P − jQ)/U₂| nach U₂ gelöst. Verwendet wird die größere positive Lösung für U₂².

An der Niederspannungsklemme ergibt die unabhängige Zeigerrechnung 1,0051 pu, der Lastfluss 1,0042 pu. Die geringe Abweichung erklärt sich vor allem durch die nachgelagerten Netzverluste, die in den Nettoleistungen fehlen. [Spitzenfall](results/data/no_ev_stress_comparison.json) | [Validierungsdaten](results/data/validation.json)

### Ausführung

Die Installation für Python 3.11 und den Einstieg über Jupyter beschreibt die [Projektübersicht](README.md). Die folgenden Befehle werden im Wurzelverzeichnis ausgeführt.

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -q
.venv/bin/python scripts/verify_delivery.py
```

Für die thermische Einzelprüfung genügt `.venv/bin/python scripts/screen_thermal_year.py --check`. Die Prüfung der gespeicherten Ergebnisse und Dokumentverweise benötigt weder Roharchive noch Zwischenergebnisse.

```bash
.venv/bin/python scripts/reproduce.py --workers 2
```

Die [vollständige Berechnung](scripts/reproduce.py) lädt bei Bedarf die festgelegten SimBEV-Quellen und erzeugt Eingaben, Lastflüsse und Gegenproben. Nach der Auswertung der Zeitreihen ergänzt ein zweiter Durchlauf die kritischen Wochen der Grundstudie. Für eine unabhängige Wiederholung empfiehlt sich ein neues Projektverzeichnis, weil die Wiederverwendung von Zwischenergebnissen Änderungen an Eingaben und Konfiguration erkennt, aber nicht jede Änderung am Programmcode. Die [Validierungsdaten](results/data/validation.json) werden neu erzeugt, der [Vergleich der Grundstudie](results/data/reproduction_check.json) bleibt erhalten.

Für die beiden PDF-Berichte werden die Dokumentabhängigkeiten in derselben Umgebung wie die wissenschaftlichen Pakete installiert. Beide Berichte verwenden die mit Matplotlib gelieferten Schriftschnitte DejaVu Sans und DejaVu Sans Bold.

```bash
.venv/bin/python -m pip install -r requirements-docs.txt
.venv/bin/python scripts/write_report.py
.venv/bin/python scripts/write_summary.py
```

## Grenzen

SimBench rural2 ist ein Referenznetz und bildet keine konkrete Station ab. Die 2,5-fache Basislast dient als Stresstest und erlaubt keine Lastprognose. Die beiden synthetischen Flotten zeigen Varianten, denen sich keine Eintrittswahrscheinlichkeiten zuordnen lassen. Die symmetrische Rechnung liefert keine einzelnen Phasenspannungen.

Für eine Investitionsentscheidung sind Lastmessungen, die Phasenaufteilung, Trafodaten und eine Prüfung von Schutz und Kosten erforderlich. Wie viel Betriebsreserve die verzögerte Regelung benötigt, bleibt offen.
