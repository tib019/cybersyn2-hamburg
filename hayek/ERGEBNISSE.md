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

## Nachtrag: Netz-LP statt Regel-Meta-Controller
Code: `hayek/network_lp.py`, `hayek/run_netlp.py`. Planer = Receding-Horizon-LP über alle
drei Knoten und alle Leitungen (24 h, HiGHS), auf **gemeldeten** Daten: Stunde 0 aus der
Meldung, Stunden 1–23 als Prognose mit dem bekannten Fehlermodell. Ausgeführt wird mit
den echten Werten; Abweichungen fängt jeder Knoten lokal ab (Speicher, freier Import,
sonst ungedeckt). Lügner melden Bedarf ×1,35 und Speicher ×0,5 wie oben. Die Zählerprüfung
bereinigt die Meldungen mit dem Verhältnis gemessen/gemeldet (24 h Verzug, 168 h Fenster).
Gleiche Hardware wie Markt und Regelplaner (Mehrproduktion bis 20 %, Notfallimport ×1,5
im Winter, P2H bis 0,5 GWh/h). Knappes Netz, Import ×0,3. Ungedeckt in GWh, 2022–23:

| Lügner | Netz-LP naiv | Netz-LP Prüfung | alter Regelplaner naiv | Markt |
|---|---|---|---|---|
| Speicher 0,1 % | | | | |
| keine | 2.987 | 2.987 | 11.092 | 10.013 |
| HH | 3.520 | 2.987 | 10.173 | 10.285 |
| HH + SH | 4.135 | 2.988 | 10.029 | 10.580 |
| alle | 5.411 | 2.988 | 10.307 | 12.171 |
| Speicher 1 % | | | | |
| keine | 2.008 | 2.008 | 5.539 | 8.069 |
| HH | 2.539 | 2.008 | 5.180 | 8.325 |
| alle | 4.069 | 2.006 | 5.344 | 9.714 |

**Fairness-Check P2H.** Der LP darf P2H frei bis 0,5 GWh/h fahren. Der Markt darf das nur
aus eigenem Überschuss, aus Import nur bis 0,3 × Importgrenze. Gegenprobe mit einer
strengeren Grenze für den LP, nämlich immer höchstens 0,3 × Importgrenze, auch bei
Überschuss: ehrlich 6.393 GWh (0,1 %) bzw. 5.942 GWh (1 %). Die
marktgleiche Regel liegt zwischen beiden Varianten, ist aber nicht linear und deshalb nicht
gerechnet. Ein großer Teil des LP-Vorsprungs kommt also aus der Wärmeseite (P2H).

### Bewertung
- **Gegen den Markt hält das Ergebnis in beiden Schranken:** Netz-LP 2.987–6.393 GWh
  gegen 10.013 (0,1 %) und 2.008–5.942 gegen 8.069 (1 %). Der Befund „ehrlicher Markt
  schlägt ehrlichen Planer“ war ein Artefakt des Regel-Meta-Controllers.
- **Gegen den alten Regelplaner** ist der LP bei 0,1 % in beiden Schranken besser. Bei 1 %
  ist er in der strengen Schranke etwas schlechter (5.942 gegen 5.539). Dieser Vergleich
  ist also nicht eindeutig.
- **E1 ist mit dem Netz-LP bestätigt:** Der naive Planer verliert mit wachsendem
  Lügenanteil (+18 %, +38 %, +81 % bei 0,1 %). Das frühere „Lügen hilft“ lag daran,
  dass der Meta-Controller zu wenig teilte.
- **E2 bestätigt, und zwar vollständig:** Die Zählerprüfung stellt in allen Fällen das
  ehrliche Ergebnis her (Abweichung < 0,1 %).
- Auch der lügende Netz-LP bleibt deutlich vor dem ehrlichen Markt (5.411 gegen 10.013).

Grenze unverändert: messbare Güter. Das Wissensproblem ist ein eigener Test.
