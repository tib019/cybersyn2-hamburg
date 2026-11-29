# Ergebnisse Hayek III: Investition und Entdeckungsverfahren

Code `run_entdeckung.py`. Gesamtkosten über 20 Jahre in Tsd. M€ (= Mrd. €), Fehlmenge in
GWh über 20 Jahre. Markt, Markt vorausschauend und PlanPilot: Mittel aus 3 Seeds.

Lauf 1 und Lauf 2 sind verworfen, die Gründe stehen in CONTEXT.md: zuerst ein Modellfehler
im Planungs-LP, dann Preise, die keine echten Grenzkosten waren. Lauf 1 ist als
`lauf1_verworfen.log` erhalten. Die Werte hier stammen aus Lauf 3.

| Szenario | Markt (Vorjahrespreise) | Markt vorausschauend* | PlanMean | PlanPilot | PlanOracle |
|---|---|---|---|---|---|
| Falle | 89,9 / 356 | 93,8 / 31 | **66,3** / 345 | 72,3 / 499 | 76,4 / 317 |
| Schatz | 73,5 / 352 | 76,9 / 28 | **63,9** / 125 | 70,4 / 524 | 63,8 / 105 |
| Schatz tief* | 75,0 / 400 | 77,7 / 27 | **66,5** / 242 | 71,7 / 567 | 63,8 / 105 |

Format: Kosten / Fehlmenge. * = nach Lauf 3 ergänzt, nicht vorab festgelegt.
„Schatz tief“: Vorab-Erwartung Langzeitspeicher 500 statt 150, damit sie wirklich abschreckt.
„Markt vorausschauend“: Die Investoren rechnen mit den Preisen des kommenden Jahres statt
mit denen des Vorjahres.

## Abgleich mit D1–D4
- **D1 (PlanMean findet den Schatz nicht): im vorab festgelegten Szenario widerlegt.** Bei
  einer Erwartung von 150 lohnt sich der Langzeitspeicher für den Planer trotzdem, er baut ihn
  und lernt dabei die wahren Kosten (40). Erst im nachträglichen Szenario „Schatz tief“ (500)
  baut PlanMean keinen Langzeitspeicher. Der Markt findet ihn dort über seine optimistischen
  Investoren, PlanPilot über Pilotbauten. Der Wert dieser Entdeckung ist aber klein: Ohne
  Schatz kommt PlanMean auf 66,5, mit Schatz auf 63,9.
- **D2 (PlanMean tappt in die Falle und ist teurer als der Markt): widerlegt.** X ist auch mit
  wahren Kosten von 400 noch lohnend, weil es teuren Import ersetzt (≈ 45 €/MWh bei Volllast
  gegen 150 €/MWh Import). Beide Seiten bauen etwa gleich viel X (10–12 GW). Die Falle war
  falsch gebaut.
- **D3 (PlanPilot billiger als der Markt und weniger Fehlmenge): halb bestätigt.** Er ist
  billiger in allen drei Szenarien (−4 bis −20 %), hat aber mehr Fehlmenge.
- **D4 (Markt hat mehr Fehlmenge als PlanPilot): widerlegt.** Der Markt hat weniger
  Fehlmenge, vorausschauend sogar 10- bis 20-mal weniger als jede Planvariante.

## Bewertung
1. **Kosten:** In allen Szenarien baut der Plan billiger als der Markt (PlanMean −12 bis −29 %).
   Der Markt baut vor allem viel mehr Speicher (16–19 GW Batterie, die der Plan gar nicht
   baut). Jeder Investor sieht den Knappheitspreis, alle bauen gleichzeitig und
   kannibalisieren sich gegenseitig. Hier ist das Modell zuungunsten des Markts vereinfacht:
   Die Investoren bewerten Speicher als Preisnehmer, mit einer groben Schätzung der
   Preisdifferenzen. Echte Investoren rechnen Kannibalisierung zumindest teilweise ein. Ein
   Teil des Kostenvorsprungs ist deshalb Modellartefakt; wie groß, ist nicht bestimmt.
2. **Versorgung:** Der Markt hat weniger Fehlmenge. Das folgt aus dem Überbau: Mehr Kapazität
   heißt weniger Mangel, kostet aber mehr, als der Mangel (bewertet mit VOLL) wert ist.
3. **Entdeckung:** Hayeks Mechanismus funktioniert im Modell. Verschiedene Erwartungen
   führen dazu, dass jemand die abschreckend eingeschätzte Technik ausprobiert. Ein Planer
   ohne Erkundung findet sie nicht. Ein Planer mit Pilotbauten findet sie auch, zahlt aber
   über die Zufallsziehung einen Preis für die Erkundung (PlanPilot ist teurer als PlanMean).
   In diesem Modell ist der Wert der Entdeckung klein (≈ 4 %) gegen den Kostenunterschied
   zwischen Plan und Markt.
4. **PlanOracle ist kein Optimum.** Der Planer baut schrittweise mit Blick auf ein Jahr; in der
   Falle liegt er mit wahren Kosten sogar über PlanMean. Die Planvarianten sind also nicht
   optimiert. Es bleibt Spielraum für eine echte Mehrjahres-Ausbauplanung.

## Grenzen
Ein Knoten, grobe Preisbildung, Investoren ohne Finanzierungsrisiko und ohne Kapitalkosten,
Baugrenzen für beide Seiten bindend, nur eine Größe für den Wert verlorener Last (VOLL).
Echte Innovation (Techniken, die es vorher nicht gab) bildet das Modell nicht ab, nur
unbekannte Kosten bekannter Techniken.
