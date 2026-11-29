# Hayek-Test 3: Investition und Entdeckungsverfahren

Ordner `hayek/entdeckung/`. Physik, Wissens- und Anreiztest bleiben unverändert.

## Frage
Hayek (1968, „Der Wettbewerb als Entdeckungsverfahren“): Welche Techniken billig sind, weiß
vorher niemand. Der Markt findet es heraus, weil viele Investoren mit verschiedenen
Erwartungen Verschiedenes ausprobieren. Ein Planer setzt alles auf seine eine Erwartung.

## Aufbau
- Gesamtsystem HH+SH+NDS, 20 Jahre. Lastprofil 2023 mit +3 %/Jahr (Elektrifizierung),
  bestehende konventionelle Erzeugung −5 %/Jahr, Import wie im knappen Netz (×0,3).
- Techniken: Wind, PV, Batterie (4 h), Langzeitspeicher (100 h), regelbares Gaskraftwerk
  (Grenzkosten 150 €/MWh) und eine neue regelbare Technik X. Bekannte Kosten für Wind, PV,
  Batterie und Gaskraftwerk; unbekannte für Langzeitspeicher und X, mit Lernkurve
  (−15 % je Verdopplung). Wahre Kosten zeigen sich erst beim Bau (±10 %).
- Gleiche Baugrenzen je Jahr für beide Seiten, gleiche Einsatzregel im Betrieb, gleicher
  Knappheitspreis (VOLL 3.000 €/MWh) in der Kostenrechnung.
- **Markt** (nur Marktlogik): 20 Investoren, eigene Kostenerwartungen (gemeinsame
  Vorab-Erwartung × lognormal σ = 0,4). Erlöse kommen aus den Preisen des Vorjahres: Bei
  Mangel gilt VOLL, sonst die Grenzkosten der letzten Einheit. Gebaut wird, wenn der
  Erlös die erwarteten Kosten übersteigt. Beobachtete Baukosten sind öffentlich.
- **Plan**: LP-Ausbauplanung über das nächste Jahr (3-h-Blöcke), Ziel Kosten + VOLL·Fehlmenge.
  - PlanMean: rechnet mit der gemeinsamen Vorab-Erwartung und lernt nur aus eigenen Bauten.
  - PlanPilot: zusätzlich 0,2 GW Pilotbau je unerprobter Technik und Jahr, bis die Kosten
    beobachtet sind; danach Thompson-Ziehung aus der Unsicherheit.
  - PlanOracle: wahre Kosten bekannt, nur als Referenz.
- Szenarien:
  - **Falle**: X wird für billig gehalten (60), ist aber teuer (400).
  - **Schatz**: Der Langzeitspeicher wird für teuer gehalten (150), ist aber billig (40).
- Kennzahl: Gesamtkosten über 20 Jahre (Investition + Betrieb + VOLL·Fehlmenge) und
  Fehlmenge. Markt und PlanPilot mit 3 Seeds.

## Vorab festgelegte Erwartungen
- **D1:** PlanMean findet den Schatz nicht: Ohne Pilotbau kommt im Szenario Schatz nie ein
  Langzeitspeicher hinzu, und die Kosten liegen über denen des Markts.
- **D2:** In der Falle baut PlanMean zu viel X und liegt bei den Kosten über dem Markt.
- **D3:** PlanPilot liegt in beiden Szenarien bei den Kosten unter dem Markt und hat weniger
  Fehlmenge.
- **D4:** Der Markt hat mehr Fehlmenge als PlanPilot, weil er auf Vorjahrespreise reagiert:
  Er baut nach, statt vorauszuplanen.

## Grenzen
Stark vereinfacht: ein Knoten, myopische Ein-Jahres-Planung, Erlöse als Preisnehmer, keine
Finanzierungskosten und kein Risiko. Die Investoren erwarten adaptiv (Vorjahr); rationale
Erwartungen wären besser für den Markt.
