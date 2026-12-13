# Methodik und Reproduktion

**Stand: 13. Dezember 2026**

## Fragestellung und Versuchsplan

Wann überschreitet ein Ortsnetztransformator durch private Ladepunkte seinen Nennstrom? Unter welchen Bedingungen reicht eine Regelung, und welche Reserve schafft ein Ersatztrafo? Die Grundstudie betrachtet 86 geeignete Haushaltsknoten im SimBench-Netz `1-LV-rural2--0-sw`. Jeder belegte Knoten erhält einen Ladepunkt mit 11 kW. Das Modell rechnet symmetrische dreiphasige AC-Lastflüsse in Viertelstunden. Ein Fahrzeug hat 60 kWh Batteriekapazität. Die ursprünglichen Haushalts- und Photovoltaikprofile bleiben zeitlich aufgelöst. Im Reservetest werden ausschließlich Wirk- und Blindleistung der vorhandenen Lasten mit 2,5 multipliziert. Die Mittelspannungsquelle liegt bei 1,025 pu. Nur für den [Vergleich der Einspeisespannungen](#einfluss-der-mittelspannung) wird sie zusätzlich mit 1,00 pu angesetzt. Die Kriterien und die Erweiterungen des Versuchsplans sind separat dokumentiert. [Grundkonfiguration](config/study.json) · [Erweiterungen](config/study_extensions.json)

| Vergleich | Umfang und Auswertung |
|---|---|
| Statische Planung | Interpolation der veröffentlichten FNN-Stützwerte. Für 86 Ladepunkte werden der interpolierte Wert und die Variante mit 20 % ländlichem Zuschlag am selben Maximum der Grundlast verglichen. [Gleichzeitigkeit](results/data/charging_coincidence.json) |
| Vier ausgewählte Wochen | Netzwochen ab 8. Februar, 18. April, 8. August und 7. November 2016. Im Stressfall erreicht die Referenzflotte 93,5 %. Die gesonderte Märzwoche ab 7. März liegt außerhalb dieser Auswahl. |
| Zwei Netze | Für rural2 und rural3 werden die März- und Augustwochen mit zwei Flotten, zwei Startregeln und zwei Grundlaststufen untersucht. Für jede Kombination aus Netz, Woche und Laststufe gibt es eine Vergleichsrechnung ohne EV. Insgesamt 40 Wochenrechnungen. [Netzvergleich](results/data/field_study.json) |
| Breites Zeitfenster | Für rural2 umfasst jede der vier Stressvarianten 49 vollständige Wochen bzw. 343 Tage. Das Netzprofil stammt aus 2016, das Fahrzeugprofil aus der 52 Wochen später beginnenden Woche. Wochentag und Uhrzeit stimmen überein. Zwei Zeitumstellungswochen und die unvollständige Schlusswoche entfallen. [Zeitreihenvergleich](results/data/mobility_year.json) |
| Eingriffe | Eine Woche wird ausgewählt, wenn bei ungesteuertem Laden der Trafo oder eine Leitung überlastet ist oder die Spannung das Band von 0,95 bis 1,05 pu verlässt. Der Vergleich umfasst für jede Option dieselben 21 Kombinationen aus Variante und Woche, jeweils sieben Tage ohne Nachlauf. [Eingriffe](results/data/interventions.json) |

### Zuordnung der Profilwochen

Eine vollständige Woche beginnt montags um 00:00 Uhr und umfasst 672 Viertelstunden. Das Netzprofil folgt der Ortszeit in Berlin. Das Fahrzeugprofil verwendet lokale Uhrzeiten ohne Zeitzonenangabe. Für jedes Wertepaar müssen Wochentag und Uhrzeit übereinstimmen.

Die vier saisonalen Wochen der Grundstudie sind im Versuchsprotokoll einzeln festgelegt. Im Winter, Sommer und Herbst beginnt das Fahrzeugprofil 364 Tage nach dem Netzprofil. Im Frühjahr sind es **371 Tage** (18.04.2016 und 24.04.2017). Auch diese Zuordnung erhält Wochentag und Uhrzeit. Der Grund für die zusätzliche Woche ist im Protokoll nicht dokumentiert.

Die Scans über 343 Tage verwenden durchgehend **364 Tage** Abstand. Zur Netzwoche ab 18.04.2016 gehört hier die Fahrzeugwoche ab 17.04.2017. Bei einem Vergleich derselben Netzwoche ist daher zu beachten, dass die Fahrprofile aus unterschiedlichen Wochen stammen.

### Versuchsprotokoll

Die Protokollkennungen in den historischen Ergebnisdateien sind SHA-256-Werte der ursprünglichen Eingabedateien. Für die deutsche Fassung wurden ausschließlich Erläuterungen übersetzt. Nur die exakt geprüfte Übersetzung erhält dieselbe Kennung wie das archivierte Original. Jede weitere Änderung dieser beiden Protokolldateien erhält eine eigene Kennung. Die Originalbytes beider Eingaben sind für die Nachprüfung als Gzip-Dateien archiviert. Die Rechenprogramme lesen die Arbeitsparameter aus den Konfigurationsdateien. [Prüfsummen beider Fassungen](config/protokollarchiv/pruefsummen.json) · [Arbeitsparameter](config/operating_cases.json)

## Mobilität und Messgrößen

In Abbildungen und Berichten steht **Flotte A** für die Referenzflotte mit Zufallsstartwert 1042 und **Flotte B** für die zweite Flotte mit Zufallsstartwert 2042. Die Ladeschwellen 100 % und 85 % werden jeweils separat ausgewiesen. [Varianten im Jahresscan](results/data/mobility_year.json)

Die Mobilität stammt aus SimBEV mit regionalen MiD-Wahrscheinlichkeiten. Die Grundstudie variiert den Jahresfahrbedarf über die Auswahlwahrscheinlichkeiten der Weglängen. Die Orientierungswerte 6.000, 12.000 und 25.000 km/Jahr stammen aus der NOW-Befragung. Die zwei synthetischen Flotten bilden keine repräsentative Stichprobe. Bei einer Eingabevariante fiel Schnellladen mit einer Fahrt zusammen. Die betroffenen Fälle sind in der Entscheidungstabelle als verworfene Eingaben kenntlich. [Mobilitätsfälle](results/tables/mobility_cases.csv) · [Eingabeprüfung](results/data/demand_source_rejections.json) · [Quellen und Nutzungsbedingungen](THIRD_PARTY.md)

Die höchste aggregierte Ladeleistung wird auf die installierte Leistung bezogen. Separat werden die gleichzeitig ladenden Fahrzeuge gezählt. Beim Feldvergleich in Kusterdingen werden die veröffentlichte freie Ladephase und der spätere Batterietest getrennt ausgewertet. Für die Sitzungsdauer zählt jede Viertelstunde mit positiver Leistung. Die zwei Startregeln zeigen die Empfindlichkeit innerhalb der untersuchten Varianten. Eine Kalibrierung auf die Verteilung realer Ankunftszeiten würde zusätzliche Daten erfordern. [Feldreferenz](data/field_reference.json)

### Vorprüfungen

Die aggregierte NOW-Auswertung dient der Einordnung der drei Fahrbedarfsstufen von 6.000, 12.000 und 25.000 km pro Jahr. Die Stufen sind Orientierungswerte für die Szenarien. `fetch_now.py` prüft die Quelldateien, und `inspect_now.py --write-reference` erzeugt die Auswertung aus den technischen Feldern. [NOW-Aggregat](results/data/now_survey_reference.json) · [Quellenmanifest](data/now_manifest.json)

## Netzgrenzen, Regelung und Temperatur

Die elektrische Prüfung erfasst Betriebsmittel über 100 % und Spannungen außerhalb 0,90–1,10 pu. Der Leitfaden von VDE FNN und BDEW nennt für langsame Spannungsänderungen im Niederspannungsnetz 230 V ± 10 % als Wertebereich. Diese Studie verwendet daraus das Band von 0,90–1,10 pu als Screeninggrenze für Viertelstundenwerte. Das engere Band von 0,95–1,05 pu ist eine Projektannahme zur Prüfung der Spannungsreserve. Das Screening ersetzt keine Prüfung der Spannungsqualität. [VDE FNN/BDEW, Leitfaden Versorgungsqualität, S. 28, Tabelle 2](https://www.vde.com/resource/blob/2445462/cbc3eb577b35e9a75ed6b89e0cde5ab7/vde-fnn-leitfaden-versorgungsqualitaet-data.pdf#page=28) Die Regelung bestimmt mit dem aktuellen Lastfluss eine gemeinsame Leistungsobergrenze zwischen 4,2 und 11 kW für die betroffenen Ladepunkte. Im Idealfall kennt sie den aktuellen Netzzustand vollständig. Beim angenommenen Stellverzug von 15 Minuten wirkt der Sollwert des vorigen Schritts. Bewertet werden der größte zusätzliche Energiemangel **bei einer einzelnen Abfahrt** gegenüber dem ungesteuerten Fahrzeug und die zusätzliche ungedeckte Fahrenergie. Das Projekt toleriert höchstens 0,5 kWh je Abfahrt und 0,001 kWh zusätzliche ungedeckte Fahrenergie.

### Welche Abfahrten gehen in den Vergleich ein?

Jede untersuchte Woche beginnt mit den Batterieladeständen aus dem ungesteuerten Verlauf der jeweiligen Variante. Das zusätzliche Defizit gibt an, wie viel weniger Energie das Fahrzeug bei einer Abfahrt im Vergleich zum ungesteuerten Laden in der Batterie hat.

| Auswertung mit idealer Regelung | Beobachtungszeitraum | Größtes zusätzliches Defizit je Abfahrt |
|---|---|---|
| Grundstudie, Flotte A, Ladeschwelle 100 % | Acht kritische Wochen mit je 48 Stunden Nachlauf | 0,179 kWh |
| Erweiterter Reservetest, beide Flotten und Ladeschwellen | 21 Kombinationen aus Variante und Woche, ohne Nachlauf | 3,40 kWh |

In der **Grundstudie** werden Wochen mit Extremwerten und Wochen mit elektrischen Grenzverletzungen ausgewählt. Im Nachlauf setzt sich das Fahrzeugprofil fort, während sich die ersten beiden Tage der jeweiligen Netzwoche wiederholen. Die Regelung bleibt aktiv. Netzgrenzen, maximales zusätzliches Abfahrtsdefizit und zusätzliche ungedeckte Fahrenergie werden auch im Nachlauf geprüft. Die Anzahl der Abfahrten bezieht sich nur auf die acht Wochen.

Im **erweiterten Reservetest** entfallen auf Flotte A sieben Wochen je Ladeschwelle und auf Flotte B vier Wochen bei 100 % sowie drei bei 85 %. Bei Flotte A mit 100 % fehlt gegenüber den acht Wochen der Grundstudie die Woche ab 08.08.2016. Spätere Abfahrten außerhalb der ausgewählten Wochen werden hier nicht erfasst. Die beiden Maxima beziehen sich somit auf unterschiedliche Varianten und Zeitfenster.

Der ungesteuerte Einzelersatz mit 400 kVA behält die Leitungen und die Stufenstellung bei. Die Bibliotheksdaten des Ersatztrafos bestimmen seine Verluste und Impedanz. Als weitere Vergleichsgröße enthält die Grundstudie zwei parallele 250-kVA-Trafos. [Entscheidungen der Grundstudie](results/tables/decision_table.csv) · [Einzelersatz](results/data/single400_comparison.json) · [Parallele Trafos](results/data/reinforcement_comparison.json)

### Regelziel bei Stellverzug

Für den 250-kVA-Trafo wurden dieselben 21 Variantenwochen bei 1,025 pu Mittelspannung und 2,5-facher Basislast zweimal gerechnet. Die Ladeleistung wird in beiden Fällen mit 15 Minuten Verzögerung begrenzt. Die Regelung prüft die Trafoauslastung bei den aktuellen Ladeanforderungen und sucht bei Bedarf eine gemeinsame Leistungsgrenze bis hinunter zu 4,2 kW je betroffenem Ladepunkt. Beim niedrigeren Ziel greift sie bereits oberhalb von 95 % ein. Der Abstand zur Freigabe bleibt bei zwei Prozentpunkten. Die Leitungs- und Spannungsgrenzen sowie die Definition der Trafoüberlast (über 100 % des Nennstroms) bleiben gleich.

| Regelziel / Freigabe | Höchste Trafoauslastung | Summe der Überlastzeiten | Größtes zusätzliches Abfahrtsdefizit | Varianten über 0,5 kWh |
|---|---:|---:|---:|---:|
| 100 % / 98 % | 117,66 % | 8,25 h | 3,396 kWh | 3 von 4 |
| 95 % / 93 % | 117,66 % | 8,25 h | 3,466 kWh | 4 von 4 |

In allen 21 Variantenwochen trat bei beiden Zielen Überlast auf. Bei einer Ladeschwelle von 100 % verkürzte sich die Überlast mit dem niedrigeren Regelziel bei Flotte A in der Woche ab 12.12.2016 um 15 Minuten. Bei Flotte B verlängerte sie sich in der Woche ab 25.01.2016 um 15 Minuten. In den übrigen 19 Fällen blieb die Dauer gleich. Die Summe über verschiedene Varianten ist keine Jahresdauer. In beiden Rechnungen blieb die zusätzliche ungedeckte Fahrenergie bei 0 kWh. Die Auswertung erfasst nur Abfahrten innerhalb der jeweiligen Woche.

**Warum hilft das niedrigere Regelziel bei kurzen Lastspitzen wenig?** Die [gespeicherten Lastreihen](data/thermal_loads.npz) zeigen den ungesteuerten Betrieb des 250-kVA-Trafos über 343 Tage je Variante. Als ein Ereignis zählen je Variante unmittelbar aufeinanderfolgende Viertelstunden über 100 % des Nennstroms. In den vier Reihen treten zusammen 30 Ereignisse auf. Bei 25 davon lag die Auslastung in der Viertelstunde davor unter 95 %. Insgesamt dauerten 23 Ereignisse nur eine Viertelstunde. Auf 19 Ereignisse traf beides zu.

Bei einem solchen Sprung lösen weder 95 % noch 100 % in der vorherigen Viertelstunde eine neue Begrenzung wegen der Trafoauslastung aus. Ein erst bei der Spitze berechneter Stellbefehl wirkt eine Viertelstunde später. Bei einem einzelnen Lastintervall ist die Spitze dann bereits vorbei. Das erklärt, warum eine frühere Eingriffsschwelle allein wenig helfen kann. Die Ereignisse stammen aus den ungesteuerten Reihen. Die Regelung kann den weiteren Ladeverlauf verändern. Ihre Wirkung lässt sich daher nur anhand der separat berechneten 21 Variantenwochen beurteilen. Maßgeblich für die Überlastdauer ist der Nennstrom. Die beispielhafte thermische Rechnung liefert keine Freigabe für dessen Überschreitung.

### Einfluss der Mittelspannung

Für den ungesteuerten 400-kVA-Ersatz wurde ausschließlich die Spannung am vorgelagerten Netzknoten von 1,025 auf 1,00 pu geändert. Die 21 Variantenwochen aus dem ursprünglichen Reservetest, die 86 Ladepunkte, die Ladeprofile, die 2,5-fache Basislast (P und Q), die PV-Einspeisung, die Leitungen und die Trafostufe bleiben gleich. Beide Betriebspunkte wurden mit je 14.112 AC-Lastflüssen berechnet. Die Referenzwerte jeder Woche wurden mit dem ursprünglichen Trafotausch abgeglichen.

| Feste Mittelspannung | Kleinste Spannung | Höchste Trafoauslastung | Höchste Leitungsauslastung | Variantenwochen unter 0,95 pu |
|---|---:|---:|---:|---:|
| 1,025 pu | 0,9541 pu | 72,92 % | 89,82 % | 0 von 21 |
| 1,00 pu | 0,9271 pu | 74,85 % | 92,30 % | 20 von 21 |

Bei 1,00 pu unterschreitet mindestens ein Knoten in 107 Viertelstunden die Reservegrenze. Das ergibt 26,75 Stunden über alle Variantenwochen. Da sich Kalenderwochen zwischen den Varianten überschneiden, ist diese Summe keine Jahresdauer. Beide Fälle erfüllen die elektrischen Entscheidungskriterien. Die Auswahl der Wochen blieb fest. Eine erneute Jahressuche nach kritischen Wochen bei 1,00 pu war nicht Teil dieses Vergleichs.

**Option für die Standortprüfung.** Falls der Trafo eine geeignete Stufung zulässt, könnte eine andere Stufenstellung die Spannung bei hoher Last anheben. Zu prüfen wären die verfügbaren Stufen und die Spannungen an allen Netzknoten über den gemessenen Verlauf der Mittelspannung. Dabei ist auch der Abstand zur oberen Reservegrenze von 1,05 pu bei geringer Last und hoher PV-Einspeisung wichtig. Eine Stufenänderung wurde hier nicht berechnet.

### Vereinfachtes thermisches Modell

Die thermische Rechnung verwendet die gespeicherten Lasten des ungesteuerten 250-kVA-Trafos im Reservetest. Der Strom bleibt innerhalb jeder Viertelstunde konstant. Die Rechnung beginnt in jedem der drei lückenlosen Abschnitte von 11, 30 und 8 Wochen im thermischen Gleichgewicht beim ersten Lastwert. Die Zustände laufen über die Wochengrenzen hinweg weiter. Nach Abzug von je 24 Stunden Einschwingzeit bleiben 340 Tage pro Variante.

Das Modell berechnet zwei Temperaturdifferenzen im Minutentakt. Bei konstantem Nennstrom liegt im thermischen Gleichgewicht die obere Öltemperatur 55 K über der Umgebungstemperatur und der Heißpunkt 23 K über der oberen Öltemperatur. Nach einem Lastwechsel nähern sich beide Differenzen ihren neuen Zielwerten exponentiell an. Für die Zielwerte gelten ein Ölexponent von 0,8, ein Wicklungsexponent von 1,6 und ein Verhältnis von Lastverlusten bei Nennstrom zu Leerlaufverlusten von 3,75.

**Zeitkonstanten.** Für den Referenztrafo liegen keine gemessenen thermischen Zeitkonstanten vor. Das Hauptmodell orientiert sich an den Empfehlungen für kleine Transformatoren mit natürlicher Öl- und Luftkühlung (ONAN) in [IEC 60076-7:2018](https://webstore.iec.ch/en/publication/34351), Gl. (5)–(8) und Tab. 4. Mit k₁₁ = k₂₁ = 1 bleibt die Ölzeitkonstante bei 180 Minuten und der zweite Wicklungsterm entfällt. Das Modell bildet kein Überschwingen ab. Die Wicklungszeitkonstante τw beträgt 4 Minuten. Mit k₂₂ = 2 ergibt sich für die Temperaturdifferenz zwischen Heißpunkt und oberem Öl eine **effektive Zeitkonstante von 8 Minuten**.

**Sensitivität.** Für die Vergleichsrechnung wird nur k₂₂ auf 1 gesetzt. Lasten, Anfangszustände, Öltemperaturverlauf und Auswertungszeiträume bleiben gleich. Die Tabelle zeigt die höchsten Heißpunkttemperaturen bei konstant 35 °C Umgebung im Reservetest.

| Flotte und Ladeschwelle | Hauptmodell (8 min) | Sensitivität (4 min) | Zeitpunkt beider Maxima (Netzzeit 2016) |
|---|---:|---:|---|
| A · 100 % | 100,45 °C | 100,81 °C | 22.01. um 17:00 Uhr |
| A · 85 % | 101,57 °C | 102,42 °C | 24.12. um 13:45 Uhr |
| B · 100 % | 106,92 °C | 107,15 °C | 27.01. um 18:15 Uhr |
| B · 85 % | 107,76 °C | 108,13 °C | 27.01. um 18:15 Uhr |

Die höchste Übertemperatur beträgt 72,76 K im Hauptmodell und 73,13 K in der Sensitivitätsrechnung. Bei 20 °C Umgebung ergeben sich am selben Zeitpunkt 92,76 °C bzw. 93,13 °C. Die momentane relative Alterungsrate für thermisch nicht ertüchtigtes Papier beträgt bei 35 °C Umgebung 3,09 bzw. 3,22 und bei 20 °C Umgebung 0,55 bzw. 0,57 (bezogen auf 98 °C). Daraus lässt sich kein Lebensdauerverlust über den gesamten Zeitraum ableiten.

**Vergleich mit den 40 Wochenfällen.** Die März- und Augustwochen in `field_study.json` werden jeweils separat mit 24 Stunden Einschwingzeit ausgewertet. Hier ändert sich die Rangfolge. In beiden Rechnungen erreicht Flotte A im Reservetest im Netz rural2 die höchste Übertemperatur in der Woche ab 07.03.2016. Im Hauptmodell liegt das Maximum bei 85 % Ladeschwelle (61,09 K), in der Sensitivitätsrechnung bei 100 % (62,23 K). Über die 340 Tage erreicht Flotte B mit 85 % Ladeschwelle in beiden Rechnungen die höchste Temperatur.

In `thermal_year.json` enthalten `hotspot_peak` und `sensitivity_hotspot_peak` die beiden Maxima je Variante. In beiden Ergebnisdateien beschreibt `winding_model` die verwendeten Zeitkonstanten und Faktoren. [Thermische Ergebnisse](results/data/thermal_year.json) · [Thermisches Modell](src/emob_netz/thermal.py)

## Nachrechnen

| Eingang oder Anlass | Berechnung | Ergebnis |
|---|---|---|
| Fixierte SimBEV-Quellen und MiD-Daten | `fetch_simbev.py` prüft die Quellen. `build_study_demand.py` erzeugt Fahr- und Ladeprofile. | `data/raw/` und Nachfrageprofile unter `results/generated/` |
| Nachfrage, Netzprofile und Versuchsprotokoll | `run_study.py` und `scan_study_year.py` berechnen Zeitreihen. `summarize_study.py` sammelt die Grundfälle. | [Grundstudie](results/data/study_results.json) und [Entscheidungstabelle](results/tables/decision_table.csv) |
| Stressvarianten und ausgewählte Wochen | `field_study.py`, `scan_mobility_year.py` und `assess_interventions.py` vergleichen Lasten und Maßnahmen. | [Feldvergleich](results/data/field_study.json), [Jahresscan](results/data/mobility_year.json) und [Maßnahmen](results/data/interventions.json) |
| Mittelspannung beim 400-kVA-Ersatz | `check_mv_voltage.py` vergleicht dieselben Wochen bei 1,025 und 1,00 pu. | [Ergebnisse je Variantenwoche](results/data/mv_voltage_sensitivity.json) |
| Regelziel bei 15 Minuten Stellverzug | `check_delay_target.py` prüft die Referenz gegen `interventions.json` und vergleicht die Trafoziele 100 % und 95 %. | [Ergebnisse beider Regelziele](results/data/delay_target_sensitivity.json) |
| Gespeicherte Trafostromreihen | `screen_thermal_year.py` führt die thermischen Zustände fort. | [Temperaturauswertung](results/data/thermal_year.json) |
| Extremfälle der Einspeisung und synchrone Ladeanforderungen | `verify_study_solver.py` vergleicht vollständige und wiederverwendete Lastflüsse. `verify_study_control.py` prüft die Regelung. | [Solverabgleich](results/data/solver_verification.json) und [Reglerprüfung](results/data/controller_verification.json) |
| Ergebnisdateien und Referenzspitze | `validate_study.py` erzeugt den Prüfnachweis. `verify_delivery.py` wiederholt die Kurzprüfung. | [Validierung](results/data/validation.json) und Ausgabe der Lieferprüfung |

### Vollständige lokale Neuberechnung

Am 12.12.2026 lief `scripts/reproduce.py --workers 4` in einer separaten Kopie des lokalen Arbeitsstands auf Basis von `c90fa3b`. Die Rechencaches waren zu Beginn leer. Der Lauf nutzte die vorhandene Python-3.11-Umgebung und zwei lokal vorliegende SimBEV-Archive mit geprüften SHA-256-Werten. Alle 25 Schritte wurden in 36 Minuten und 7 Sekunden abgeschlossen. Alle 41 Tests bestanden. Die Prüfung erfasste 114 lokale Dokumentverweise und einen Link zwischen den PDF-Berichten.

Das [Prüfprotokoll vom 12.12.2026](results/data/reproduction_2026-12-12.json) dokumentiert den damaligen Stand einschließlich lokaler Änderungen, die Arbeitsschritte und die SHA-256-Prüfsummen der vorhandenen und der neu erzeugten Dateien. Die 114 Dokumentverweise beziehen sich auf diesen Lauf. Spätere Änderungen an den Dokumenten können die Zahl erhöhen. Die Prüfsumme `calculation_sources_sha256` bezieht sich auf die im damaligen Paket enthaltenen Dateien unter `config/`, `scripts/`, `src/` und `tests/` sowie auf `requirements.txt` und `constraints-linux-py311.txt`. Berechnet wird sie aus einer nach relativem Pfad sortierten UTF-8-Liste. Jede Zeile enthält die SHA-256-Prüfsumme der Datei, zwei Leerzeichen und den relativen Pfad, gefolgt von einem Zeilenumbruch (LF).

| Prüfbereich | Ergebnis des Vergleichs mit dem gespeicherten Arbeitsstand |
|---|---|
| Grundstudie | Alle 63 Entscheidungen stimmten überein. In 60 Fällen war keine Maßnahme nötig, in einem reichte die ideale Steuerung aus. Zwei Eingaben wurden wie erwartet verworfen. |
| Elektrische Zeitreihen | Vier Scans der Grundstudie und vier erweiterte Stressvarianten mit je 343 Tagen ergaben zusammen 263.424 Viertelstundenwerte. Extrema, Überschreitungszeiten und Auswahl der kritischen Wochen stimmten überein. |
| Wochenvergleiche | Die Dateien `field_study.json` (40 Wochenfälle) und `interventions.json` (21 Variantenwochen mit sofortiger Steuerung, verzögerter Steuerung und 400-kVA-Ersatz) waren bytegleich mit den gespeicherten Fassungen. |
| Thermik | Die vier Lastreihen und die thermischen Ergebnisse für je 340 Tage waren bytegleich. Bei 35 °C Umgebung betrug die höchste Heißpunkttemperatur 107,76 °C bei 8 Minuten und 108,13 °C bei 4 Minuten effektiver Wicklungszeitkonstante. |
| Mittelspannung und Regelziel | Beide Ergebnisdateien für jeweils 21 Variantenwochen waren bytegleich. Die Spannungsrechnung umfasste 28.224 AC-Lastflüsse, der Vergleich der Regelziele 57.624. |

Von 25 neu erzeugten und verglichenen Dateien waren 18 bytegleich, darunter beide CSV-Tabellen und alle fünf Grafiken. Die übrigen sieben Dateien unterschieden sich nur bei Datum, Laufzeiten, davon abhängigen Prüfsummen, Test- und Verweiszahlen sowie der JSON-Schreibweise des Buchstabens „ä“. Alle 24 Begründungen für ausgelassene Wochen blieben auf Deutsch. Die beiden älteren Prüfprotokolle blieben unverändert. Die Beschriftung der Sensitivitätsgrafik wurde nach diesem Lauf ergänzt. Für die Grafik gelten weiterhin dieselben Ergebnisdaten.

Der separat aus den lokalen Rohdaten erzeugte NOW-Aggregatbericht stimmte bytegenau mit der gespeicherten Fassung überein. Auch die fünf Nachfragearchive und 79 CSV-Dateien aus dem früheren vollständigen Lauf stimmten bytegenau mit der Neuberechnung überein.

### Frühere Prüfungen der Grundstudie

Die [Paketprüfung vom 29.11.2026](results/data/validation.json) weist 37 bestandene Tests aus und dokumentiert die Leistungs- und Energiebilanzen der Grundstudie sowie ausgewählte Betriebspunkte mit dem 400-kVA-Trafo. Ihre vier Scans über jeweils 343 Tage gehören zur Grundstudie (drei Fahrbedarfsstufen und ein Reservetest mit Referenzbedarf). Die vier Kombinationen aus Flotte und Ladeschwelle prüft `verify_delivery.py` gesondert anhand der gespeicherten Ergebnisse.

Bis zur Neuberechnung am 12.12.2026 kamen zwei Tests zur Wicklungszeitkonstante und zwei zum Traforegelziel hinzu. Letztere prüfen unter anderem die Freigabeschwelle und die unveränderte Definition der Trafoüberlast. Damit umfasste der Testlauf 41 Tests.

Der [Reproduktionsvergleich der Grundstudie](results/data/reproduction_check.json) dokumentiert 63 übereinstimmende Entscheidungen in einer separaten Linux-Umgebung mit leeren Rechencaches. Davon entfallen 61 auf berechnete Fälle und zwei auf verworfene Eingaben. Die Prüfsummen der beiden SimBEV-Archive stimmen mit `data/simbev_manifest.json` überein. Der Vergleich nennt 52 Tests, aber weder Ausführungsdatum noch Codeversion oder Testliste. Wie sich diese Tests von den 37 der Paketprüfung unterscheiden, lässt sich aus den Aufzeichnungen nicht bestimmen. Der Vergleich belegt keine separate Neuberechnung der erweiterten Stressvarianten, der 21 Variantenwochen oder der thermischen Ergebnisse.

### Gegenproben am Spitzenzeitpunkt

Der Definitionsabgleich prüft die Auslastung an der rechnerischen Nennstromgrenze. Dazu wird die primärseitige Scheinleistung durch das Produkt aus Nennscheinleistung und primärseitiger Spannung in pu geteilt. Die Eingangsgrößen und die verglichene Auslastung stammen aus demselben Lastflussmodell. Der Basislastfaktor beträgt hier 1,774. [Nennstromsuche](results/data/peak_headroom.json)

Die separate Spannungsrechnung betrachtet denselben Zeitindex bei **2,5-facher Basislast**. Sie prüft die Spannung an der unterspannungsseitigen Trafoklemme zum Zeitpunkt der höchsten Trafoauslastung der Referenzflotte. Die Nettoleistungen P und Q ergeben sich aus den Last- und PV-Profilen und der exportierten EV-Leistung. Die SimBench-Kurzschlussdaten uₖ und uᵣ ergeben mit Zᵦ = Uₙ²/Sₙ die Serienimpedanz Z = R + jX mit R = Zᵦ · uᵣ/100 und X = Zᵦ · √(uₖ² − uᵣ²)/100. Bei neutraler Stufe wird die Speisespannung U₁ auf die Niederspannungsseite bezogen. Mit U₂ als Phasenreferenz wird die vollständige Zeigergleichung U₁ = |U₂ + Z · (P − jQ)/U₂| nach U₂ gelöst. Verwendet wird die größere positive Lösung für U₂².

Der Vergleich an der unterspannungsseitigen Trafoklemme ergibt 1,005055 pu aus der Zeigergleichung und 1,004226 pu im AC-Lastfluss. Die Abweichung von 0,000829 pu geht im Wesentlichen auf die nachgelagerten Netzverluste zurück, die in den Nettoleistungen fehlen. Die Prüftoleranz von 0,002 pu entspricht 0,8 V und beträgt rund das 2,4-Fache der beobachteten Abweichung an diesem Betriebspunkt. [Spitzenfall](results/data/no_ev_stress_comparison.json) · [Validierung](results/data/validation.json)

### Ausführung

Die Installation für Python 3.11 und den Einstieg über Jupyter beschreibt die [Projektübersicht](README.md). Die folgenden Befehle werden im Wurzelverzeichnis ausgeführt.

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -q
.venv/bin/python scripts/verify_delivery.py
```

Die Lieferprüfung kontrolliert die Ergebnisdaten, die thermischen Spitzen beider Modelle samt Zeitpunkt für alle vier Varianten sowie die lokalen Dokumentverweise. Anschließend löst sie den Referenzzeitpunkt ohne und mit EV neu. Für die thermische Einzelprüfung genügt `.venv/bin/python scripts/screen_thermal_year.py --check`. Die Roharchive und Ergebnis-Caches werden für den Kurzlauf nicht benötigt.

```bash
.venv/bin/python scripts/reproduce.py --workers 2
```

Der vollständige Lauf lädt bei Bedarf die fixierten SimBEV-Quellen, prüft ihre Hashwerte und erzeugt die Eingaben, Lastflüsse, Gegenproben und Ergebnisdateien. Der erste Durchlauf der Grundstudie liefert die Ausgangsfälle. Nach dem Zeitscan berechnet der zweite Durchlauf auch die ausgewählten kritischen Wochen. Die Reihenfolge steht im [Ablaufskript](scripts/reproduce.py). Für eine unabhängige Wiederholung eine frische Kopie verwenden. Der Cache erkennt geänderte Konfigurationen und Eingangsdaten, aber nicht jede Änderung am Python-Code. Der Lauf erzeugt `validation.json` neu. Der separate Vergleich mit einer früheren Lieferung in `reproduction_check.json` bleibt unverändert.

Für die beiden PDF-Berichte werden die Dokumentabhängigkeiten in derselben Umgebung wie die wissenschaftlichen Pakete installiert. Beide Berichte verwenden die mit Matplotlib gelieferten Schriftschnitte DejaVu Sans und DejaVu Sans Bold.

```bash
.venv/bin/python -m pip install -r requirements-docs.txt
.venv/bin/python scripts/write_report.py
.venv/bin/python scripts/write_summary.py
```

Die Unterlagen liefern Ergebnisse für Referenznetze. Eine Entscheidung an einer realen Station erfordert lokale Lastmessungen, Kenntnis der Phasenaufteilung, Transformator- und Schutzdaten sowie Kosten.

