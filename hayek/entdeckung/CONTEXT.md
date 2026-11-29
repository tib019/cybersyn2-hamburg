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

## Abweichung nach Lauf 1 (offengelegt)
Lauf 1 (`lauf1_verworfen.log`) hatte einen Modellfehler auf der Planseite. Das Planungs-LP
rechnete mit optimalem Speichereinsatz und 3-h-Mitteln, der Betrieb lief aber für beide
Seiten nach der einfachen Einsatzregel. Folge: Selbst der Planer mit wahren Kosten (Oracle)
plante zu wenig und hatte über 20 Jahre 10.270 GWh Fehlmenge. Er war damit schlechter als
der Markt, der seine Erlöse aus dem echten Betrieb ablas. Ersatz: Der Planer simuliert das
kommende Jahr mit derselben Einsatzregel und baut schrittweise (1 GW) dort, wo der Systemwert
(Schattenpreise inkl. VOLL) die erwarteten Kosten am stärksten übersteigt. Erwartungen D1–D4
und Szenarien bleiben unverändert. Außerdem zeigte Lauf 1: Im Szenario „Falle“ lohnt sich X
trotz wahrer Kosten von 400 noch, weil der Mangel so groß ist (Systemwert je GW ≈ 1.900).
Die „Falle“ ist damit keine Falle. Auch das bleibt unverändert und wird so berichtet.

## Abweichung nach Lauf 2 (offengelegt)
Lauf 2 (Planer bewertet Zubau mit Preisen als Preisnehmer) überbaute stark, Kosten 119–147 Tsd.
gegen 83–89 Tsd. beim Markt. Ursache: Die vereinfachten Preise (z. B. 0,08 bei Speichereinsatz,
0,05 bei knapper Deckung) sind keine echten Grenzkosten. Ein Planer braucht keine Preise:
Er bewertet jetzt jeden Zubau direkt über die Änderung der simulierten Systemkosten (Betrieb +
VOLL·Fehlmenge), also über seinen echten Systemwert. Der Markt bewertet weiter mit Preisen,
das ist seine Logik. Korrigiert ist außerdem der Preis, wenn X die Grenzanlage ist (vorher
0,08, jetzt X' Grenzkosten 0,02). Das betrifft beide Seiten, deshalb werden beide neu gerechnet.
