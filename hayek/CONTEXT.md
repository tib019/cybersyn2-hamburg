# Hayek-Test: Anreizproblem unter Planung und Markt

Eigener Zweig (`hayek-anreizproblem`), abgezweigt von `korrektur-fairer-vergleich`.
Die Ergebnisse von Stufe 1–4 bleiben dort unverändert. Alles Neue liegt in `hayek/`;
Code aus `stufe4/` wird importiert, nicht verändert.

## Frage
Hayeks Einwand: Wenn die Zuteilung von gemeldetem Bedarf abhängt, haben Akteure einen
Anreiz zu lügen. Im Markt kostet Lügen Geld. Hält der Vorsprung des Planers aus Stufe 4,
wenn Knoten strategisch melden?

## Aufbau (Stufe 4, echte Regionalprofile, Prognose-MPC gegen reinen Markt)
- Planer-Seite: strategische Knoten übertreiben ihren Bedarf (Faktor m) und
  verstecken Reserven (Anteil r), um mehr zu bekommen und der Pflichtsolidarität
  zu entgehen.
- Markt-Seite (symmetrisch, eigenes Anreizproblem): strategische Knoten halten
  Erzeugungs- und Speicherkapazität zurück, um den Preis zu treiben (Marktmacht).
- Anteil strategischer Knoten: 0, 1, 2, 3 von 3 (Raster).
- Gegenmittel des Planers (Varianten, einzeln und kombiniert):
  1. naiv: glaubt jede Meldung (Vergleichslauf)
  2. Messprüfung + Vertrauen: Zähler zeigen nachträglich die echten Flüsse,
     Abweichungen senken das Vertrauensgewicht eines Knotens
  3. Sanktion: erkannte Lügner verlieren den Anspruch auf Pflichttransfers

## Vorab festgelegte Erwartungen (vor dem ersten Lauf, nicht nachträglich ändern)
- E1: Der naive Planer verliert mit wachsendem Lügenanteil gegen den ehrlichen Markt.
- E2: Mit Messprüfung holt der Planer den Großteil des Verlusts zurück, weil Energie
  messbar ist.
- E3: Marktmacht kostet den Markt Versorgung, vor allem in Knappheit (Dunkelflaute).
Bestätigung oder Widerlegung wird so berichtet, wie sie ausfällt.

## Grenze
Energie ist ein Gut, bei dem Lügen nachträglich messbar ist. Ein positives Ergebnis
gilt für messbare Güter, nicht für Hayeks Wissensproblem bei Gütern ohne Zähler.

## Metriken
Ungedeckter Strom- und Wärmebedarf (gegen den vollen Bedarf), Verteilung der
Fehlmengen auf ehrliche und strategische Knoten, Solidaritätsindex, Anteil
aufgedeckter Lügen.
