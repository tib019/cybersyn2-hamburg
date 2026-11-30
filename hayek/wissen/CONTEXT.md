# Hayek-Test 2: Wissensproblem

Eigener Zweig `hayek-wissensproblem`. Original, Stufe 4 und der Anreiz-Test
(`hayek-anreizproblem`) bleiben unverändert.

## Frage
Hayek (1945): Das entscheidende Wissen ist das „Wissen um die besonderen Umstände von
Zeit und Ort“. Es liegt verstreut bei den Einzelnen, ist privat und lässt sich nicht
zentral messen. Preise bündeln es; ein Planer kann es nicht sammeln. Getestet wird: Wie
viel Nutzen verliert ein Planer, der dieses Wissen nicht hat, gegenüber einem Markt, der es
über Zahlungsbereitschaft nutzt?

## Aufbau (Physik fest, nur die Zuteilung variiert)
- Verfügbare Strommenge je Stunde: S_t = min(Last, Erzeugung + Import) über HH+SH+NDS,
  echte Daten 2022–23 mit Dunkelflaute, knappes Netz (Import ×0,3), ohne Speicher.
  Ergibt 1.084 Mangelstunden, im Mittel fehlen 14 %. Alle Mechanismen verteilen dasselbe S_t.
- 300 Verbraucher in 4 Klassen: kritisch (5 % der Last), Industrie (30 %), Gewerbe (20 %),
  Haushalte (45 %). Bedarf = Lastprofil × Anteil × kleines Rauschen.
- **Privater Nutzwert** v_i,t je Einheit: Klassenbasis × Tagesgang × individueller Schock
  (lognormal, AR(1) mit ρ = 0,9). Der Schock ist privat und nicht messbar. Gemessen wird
  der realisierte Nutzen Σ v·x in den Mangelstunden.
- Kennzahl: Wissenseffizienz = (V − V_prop) / (V_opt − V_prop). V_opt = Zuteilung mit voller
  Kenntnis aller v; V_prop = gleichmäßiges Abschalten ohne jedes Wissen. 100 % = alles
  Wissen genutzt, 0 % = nichts.

## Abgrenzung Plan / Markt (Definition, vom Nutzer festgelegt)
Punkte zählen zur Planlogik, wenn (1) der Planer die Punktwerte setzt, nicht Gebote,
(2) die Punkte nicht übertragbar sind, (3) das Signal nicht über Gewinn steuert.
Handelbare Scheine oder aus Geboten gebildete Punktwerte sind Marktlogik und ausgeschlossen.

## Varianten
- **P0** Mengenzuteilung nach Prioritätsklassen (feste Rangfolge nach Klassenbasis),
  innerhalb der Klasse proportional. Kein Budget.
- **P0L** wie P0, aber Rangfolge je Stunde aus gelernten Klassenwerten nach Tageszeit:
  messbare Klassen (kritisch, Industrie, Gewerbe) aus gemessenen Ausfallschäden mit 24 h
  Verzug; Haushalte aus einer Erhebung (Klassenmittel je Tageszeit aus 2022, ±20 % Fehler).
- **P1** gleiches, nicht übertragbares Tagesbudget an Punkten je Verbraucher (proportional
  zum mittleren Bedarf, verfällt täglich). Planer setzt den Punktwert je Mangelstunde und
  passt ihn nach Über-/Unternachfrage der Vorstunde an (Lange, mit Verzug). Variante
  **P1i**: 10 Anpassungsrunden innerhalb der Stunde (Lange ohne Verzug).
- **M** Markt: einheitlicher Preis je Stunde, sofort geräumt (Best Case für den Markt).
  Zahlungsbereitschaft = v bei Firmen; bei Haushalten v × Einkommen^1.
  **M=** gleiche Einkommen, **M≠** lognormale Einkommen (σ = 0,6, Gini ≈ 0,33).
- Sensitivität: Anteil der Haushalte, die überhaupt auf Preis bzw. Punktwert reagieren,
  α = 1 (ideal) und α = 0,3. Gilt für Markt und P1 gleich. Nicht reagierende Haushalte
  fragen immer ihren vollen Bedarf nach.

## Vorab festgelegte Erwartungen (vor dem ersten Lauf)
- **W1** M= erreicht ≥ 98 % Wissenseffizienz (Lehrbuchfall, Hayeks beste Bedingung).
- **W2** P0 bleibt deutlich darunter (60–90 %): Klassenwissen ja, Einzelwissen nein.
- **W3** P1 schließt den größten Teil der Lücke (≥ 90 %), P1 mit Verzug unter P1i.
- **W4** Bei ungleichen Einkommen fällt M≠ unter P1, weil Zahlungsbereitschaft dann
  Einkommen statt Nutzen misst.

## Grenze
Nutzen wird als vergleichbar zwischen Personen behandelt (v in gemeinsamer Einheit). Die
Hayek-Seite bestreitet genau das; bei gleichen Einkommen fällt der Einwand weg (M=), bei
ungleichen ist er die eigentliche Streitfrage. Keine Dynamik von Investition/Innovation –
das ist ein eigener Teil der Debatte (Entdeckungsverfahren), hier nicht getestet.

## Erweiterung P2: signalgesteuerte Bedarfsplanung (Vorschlag des Nutzers, vorab festgelegt)
Der Planer sendet für jede Mangelstunde ein Signal; die Verbraucher melden sofort
Dringlichkeitsstufen (0–3), der Planer plant die Stunde direkt neu (kein Verzug, wie der
sofort geräumte Markt). Planlogik nach den drei Kriterien: Kontingente vom Planer gesetzt,
nicht übertragbar, kein Gewinn.
- Kontingent je Verbraucher, gezählt über die Signalstunden der letzten 30 Tage: Stufe 3
  höchstens 10 %, Stufe ≥ 2 höchstens 30 %, Stufe ≥ 1 höchstens 60 % der Stunden. Ein
  Verbraucher meldet die Stufe, deren Schwelle (eigenes 90./70./40. Perzentil seiner
  Nutzwerte der letzten 30 Tage) sein aktueller Wert überschreitet, solange das Kontingent
  reicht. Das ist auch die beste Strategie eines eigennützigen Verbrauchers, weil das
  Kontingent knapp ist.
- Zuteilung nach geschätztem Wert je Klasse × Stufe. Der Planer passt die Schätzung laufend an:
  messbare Klassen aus gemessenen Ausfallschäden (24 h Verzug), Haushalte über die
  Erhebung je Tageszeit (wie P0L) × gelerntes Stufenverhältnis der messbaren Klassen.
- Nicht reagierende Haushalte (α) melden nichts und erhalten Stufe 1.
- **W5:** P2 erreicht bei α = 1 mindestens 90 % und liegt bei α = 0,3 über P0L und über dem
  Markt mit Verzug.

## Erweiterung P3: Verknüpfungsmechanismus nach Jackson & Sonnenschein (vorab festgelegt)
Grundlage: Jackson/Sonnenschein (2007, Econometrica 75(1)): Werden viele gleichartige
Entscheidungen verknüpft und muss jeder Teilnehmer seine Meldungen so budgetieren, dass ihre
Häufigkeit der Verteilung seiner Präferenzen entspricht, werden Anreizkosten
vernachlässigbar – ohne Geld und ohne Vergleich von Nutzen zwischen Personen.
- Jeder Verbraucher meldet je Signalstunde ein Dezil 0–9 seines eigenen Nutzwerts (bezogen
  auf seine letzten 30 Tage). Budget: Dezil ≥ k höchstens (10 − k)/10 der Signalstunden
  im 30-Tage-Fenster. Nicht reagierende Haushalte melden Dezil 4.
- Der Planer kennt die Verteilung je Klasse als Statistik (mittlerer Nutzwert je Klasse und
  Dezil aus 2022, ±20 % Fehler), nicht die einzelnen Werte. Zuteilung nach diesem Wert,
  sofort je Stunde neu geplant.
- **W6:** P3 erreicht bei α = 1 mindestens 90 %.

## Gesamttest: Koordination + Verteilung (vorab festgelegt)
Frage: Wiegt der Vorsprung des Plans bei der Koordination (weniger Mangel) seinen Rückstand
bei der Verteilung (weniger genutztes Wissen) auf?
- Physik: knappes Netz (Import ×0,3), Speicher 0,1 % und 1 %, alle ehrlich. Plan = Netz-LP
  (P2H frei und P2H streng als Schranken), Markt = reiner Markt mit Wärmepreis aus
  `run_hayek.py`. Aus jedem Lauf die stündliche Strom-Fehlmenge des Gesamtsystems;
  verfügbare Menge S_t = Last − Fehlmenge.
- Verteilung: Plan verteilt sein S_t mit P3b, der Markt sein S_t mit M= (Idealfall), M≠ und Mlag.
  Gleiche 300 Verbraucher und Nutzwerte auf beiden Seiten, 5 Seeds, α = 1 und 0,3.
- Kennzahl: verlorener Nutzen Σ v·(Bedarf − Zuteilung). Ausgewertet wird **nur 2023**; P3b
  kalibriert Budget und Klassenstatistik nur auf 2022 (eigene Mangelstunden der Planseite).
  Wärme ist nicht Teil der Nutzenrechnung, ihre Fehlmenge wird daneben berichtet.
- **W7:** Plan (Netz-LP + P3b) verliert in 2023 weniger Nutzen als Markt mit M= in allen
  Kombinationen aus Speicher × α, auch mit P2H streng.
- **W8:** Getrennt davon, P3b bei fester Physik nur auf 2023 ausgewertet: ≥ 88 % (α = 1).
- Abweichung beim Rechnen (vor Ansicht der Ergebnisse): Mit 1 % Speicher hat der Netz-LP 2022
  keine einzige Strom-Mangelstunde, P3b hätte also nichts zum Kalibrieren. Regel: Hat die
  Planseite weniger als 50 eigene Mangelstunden in 2022, kalibriert P3b auf den
  Mangelstunden 2022 der Basis-Physik (fester Test). Betroffen: Speicher 1 %.

## Offene Punkte 1 + 2 (vorab festgelegt)
**Wärme im Nutzen.** Gleiches Verfahren für Wärme: 300 Wärmeverbraucher, Bedarf nach
Wärmelastprofil, Klassen kritisch/Industrie/Gewerbe/Haushalte mit Wärme-Basiswerten
40/6/3/4 (Heizen ist für Haushalte dringender als Komfortstrom), sonst wie Strom.
Verfügbare Wärme = Wärmebedarf − Wärme-Fehlmenge der jeweiligen Physik. Plan verteilt mit P3b,
Markt mit M=. Gesamtverlust = Strom + g · Wärme, g ∈ {0,5; 1; 2}.
- **W9:** Bei g = 1 verliert der Plan in allen Kombinationen weniger als der Markt (M=), auch mit
  P2H streng. Bei g = 2, P2H streng und 1 % Speicher kann der Markt vorn liegen.

**Ohne Nutzenvergleich zwischen Personen.** Zwei Maße, die die Hayek-Seite akzeptieren muss:
(a) Jeder Verbraucher vergleicht nur seinen eigenen Verlust unter Plan und Markt; gezählt wird
der Anteil, der unter dem Plan besser fährt (keine Aufrechnung zwischen Personen). (b)
Geldmaß: Verlust in Zahlungsbereitschaft (Nutzwert × Einkommen), das Maß der Marktseite.
- **W10:** In jeder Kombination (Speicher × α × P2H, Strom und Wärme zusammen, g = 1)
  fährt eine Mehrheit der Verbraucher unter dem Plan besser, und auch im Geldmaß verliert der
  Plan weniger als M≠.

## Letzter Test: marktgleiche P2H-Regel (vorab festgelegt)
Der Netz-LP bekommt dieselbe P2H-Regel wie der Markt: P2H aus eigenem Stromüberschuss
(Erzeugung + Mehrproduktion + Zuflüsse − Abflüsse − Last, ohne Import) frei bis 0,5 GWh/h,
aus Import nur bis 0,3 × Importgrenze. Umgesetzt als gemischt-ganzzahliges Programm (eine
Binärvariable je Knoten und Stunde für „Überschuss ja/nein“), sonst unverändert. Danach
Gesamttest Strom + Wärme und die Maße ohne Nutzenvergleich wie bei W9/W10.
- **W11:** Mit der marktgleichen Regel verliert der Plan bei g = 1 in allen vier Kombinationen
  (Speicher × α) weniger Nutzen als der Markt (M=), und eine Mehrheit der Verbraucher fährt
  unter dem Plan besser.
- Umsetzung (vor den Ergebnissen festgehalten): Die Binärvariable gilt nur für die
  ausgeführte Stunde 0; für die Planstunden 1–23 wird die Regel als LP-Relaxation
  geführt. Grund: Rechenzeit (voll ganzzahlig ≈ 3 h je Lauf). Prüfung auf 400 Stunden:
  612 gegen 613 GWh Wärme-Fehlmenge, also praktisch gleich.

## Gegenprobe stärkster Markt (nach Gutachter-Hinweis, vorab festgelegt)
Alle Hayek-Läufe nutzten den reinen Basismarkt aus `run_hayek.py`: 6 h Preisverzögerung,
keine Preisprognose, Importuntergrenze 30 %. Gegenprobe mit dem stärksten Markt aus der
Robustheitsprüfung: keine Verzögerung, Terminpreis-Prognose (24 h, gleiches Fehlermodell),
voller Import (Untergrenze 100 %). Sonst wie W11 (Plan mit marktgleicher P2H-Regel, Strom +
Wärme, 2023, 5 Seeds).
- **W12:** Auch gegen den stärksten Markt verliert der Plan bei g = 1 in allen vier
  Kombinationen weniger Nutzen; der Abstand wird kleiner als gegen den Basismarkt.
