# Ergebnisse Hayek-Test (Stand 29.11.2026)

Stufe 4, echte Regionalprofile, Dunkelflaute, Planer = Prognose-MPC, Markt = reiner
Markt mit Wärmepreis. Werte: ungedeckter Strom + Wärme in GWh über 2022–2023,
gemessen gegen den vollen Bedarf. Lügen: Bedarf +30 % +5 % der Last, Reserven −50 %.
Marktmacht: 20 % Erzeugung zurückhalten bei hohem Preis, 20 % weniger Reserve anbieten.

## 1. Großzügige Importe (Repo-Annahme), Speicher 1 %
Lügen verändern das Ergebnis des Planers um weniger als 1 %, weil der Austausch
zwischen den Knoten hier kaum ins Gewicht fällt. Marktmacht erhöht die Fehlmenge des
Marktes um 13 % (6.319 → 7.170 GWh). Planer ehrlich: 3.197 GWh.

## 2. Knappes Netz (Importe von außen auf 30 %)

| Lügner / Marktmacht | Planer naiv | Planer Prüfung | Planer Sanktion | Markt |
|---|---|---|---|---|
| Speicher 1 % | | | | |
| keine | 5.539 | 5.539 | 5.539 | 8.069 |
| HH | 5.180 | 5.509 | 6.151 | 8.325 |
| HH + SH | 5.308 | 5.461 | 6.156 | 8.563 |
| alle | 5.344 | 5.479 | 6.358 | 9.714 |
| Speicher 0,1 % | | | | |
| keine | 11.092 | 11.092 | 11.092 | 10.013 |
| HH | 10.173 | 11.146 | 11.802 | 10.285 |
| HH + SH | 10.029 | 10.972 | 11.696 | 10.580 |
| alle | 10.307 | 10.912 | 12.164 | 12.171 |

## Abgleich mit den vorab festgelegten Erwartungen
- **E1 (naiver Planer verliert mit wachsendem Lügenanteil): nicht bestätigt.** Lügen
  senken die Gesamtfehlmenge sogar. Lügen lohnen sich aber für den Lügner: Hamburg
  senkt seine eigene Fehlmenge um 25 % (3.909 → 2.945 GWh bei 0,1 % Speicher). Das
  Anreizproblem existiert also, als Verteilungsproblem, nicht als Effizienzverlust.
- **E2 (Prüfung holt den Verlust zurück): bestätigt, als Verteilung.** Die Zählerprüfung
  nimmt dem Lügner seinen Vorteil (Hamburg wieder 3.914 GWh) und stellt das Ergebnis
  des ehrlichen Planers her. Sanktionen sind kontraproduktiv: +7 bis +15 % Fehlmenge,
  weil der Ausschluss vom Ausgleich das ganze System trifft.
- **E3 (Marktmacht kostet den Markt Versorgung): bestätigt.** +3 bis +22 % Fehlmenge.

## Nicht erwarteter Befund
Im knappen Netz mit realistischem Speicher (0,1 %) schlägt der ehrliche Markt den
ehrlichen Planer um 10 % (10.013 gegen 11.092 GWh). Dass Lügen dem Gesamtsystem helfen,
zeigt die Ursache: Die Ausgleichsregeln des Meta-Controllers teilen zu wenig (Pflicht
erst nach erklärter Krise, freiwillige Runde nur aus Überschuss). Der Meta-Controller ist
eine Regelheuristik wie früher der Stufe-3-Regler; der naheliegende nächste Schritt ist
eine echte Optimierung über alle drei Knoten (Netz-LP).

## Einordnung
Für messbare Güter wie Energie ist Hayeks Anreizproblem durch Kontrolle (Zählerprüfung)
lösbar, ohne Preise und ohne Effizienzverlust. Hayeks Wissensproblem (Präferenzen, die
nicht gemessen werden können) testet dieser Aufbau nicht.
