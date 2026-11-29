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
