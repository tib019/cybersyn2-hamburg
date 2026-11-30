# Ergebnisse Wissensproblem

Code `run_wissen.py`, Rohdaten `results_wissen.json`. 1.084 Mangelstunden 2022–23, 300
Verbraucher, 5 Seeds (Streuung ≤ 1,6 Punkte). Wissenseffizienz: 0 % = gleichmäßiges
Abschalten ohne Wissen, 100 % = Zuteilung mit voller Kenntnis aller privaten Nutzwerte.

| Mechanismus | α = 1 (alle reagieren) | α = 0,3 (30 % der Haushalte reagieren) |
|---|---|---|
| P0 feste Prioritätsklassen | 59,0 | 59,0 |
| P0L Klassen + Lernen aus Schäden/Erhebung | 65,6 | 65,6 |
| P1 Punkte wie vorab festgelegt (Budget ~ Bedarf, Tagesverfall) | −10,6 | −8,8 |
| P1u Punkte, Quartalskonto, ungewichtet | 42,4 | 25,8 |
| P1w Punkte, Quartalskonto, nach Klassenpriorität gewichtet, Verzug | 59,6 | 43,2 |
| P1wi wie P1w, ohne Verzug (10 Lange-Runden je Stunde) | 83,9 | 57,8 |
| **P2 signalgesteuerte Bedarfsplanung, sofort neu geplant** | **80,1** | **71,3** |
| P3 Verknüpfungsmechanismus (Jackson/Sonnenschein), vorab festgelegt | 81,6 | 71,1 |
| **P3b wie P3, Budget kalibriert auf Signalstunden (nachträglich)** | **90,8** | **77,5** |
| Mlag Markt, Preis mit gleichem Verzug wie P1w | 65,8 | 56,2 |
| M= Markt, sofort geräumt, gleiche Einkommen | 100,0 | 84,1 |
| M≠ Markt, sofort geräumt, ungleiche Einkommen | 96,8 | 82,3 |

Verteilung (α = 1): Das ärmste Fünftel der Haushalte bekommt in Mangelstunden 73,7 % seines
Bedarfs unter M= und 74,8 % unter P1w, aber nur 50,5 % unter M≠.

## Offenlegung: nachträgliche Änderungen
Die vorab festgelegte P1 (Budget ~ Bedarf, Tagesverfall) war schlechter als gleichmäßiges
Abschalten. Zwei Ursachen: (a) Ein Budget nur nach Bedarf löscht die Klassenprioritäten, eine
Krankenhaus-Einheit kostet so viele Punkte wie eine Komfort-Einheit; (b) mehrtägige
Dunkelflauten leeren Tagesbudgets in den ersten Stunden. P1u/P1w/P1wi sind **nach** dem ersten
Lauf hinzugekommen: zulaufendes Konto, Gewichtung mit der Klassenpriorität, die auch P0 kennt.
Kontolänge und Lerngeschwindigkeit der Verbraucher wurden an Seed 1 gewählt (Spanne P1w
44,6–59,9, P1wi 67,3–83,7; gewählt wurde jeweils der beste Wert, 90 Tage / 0,01). Mlag kam zur
gleichen Zeit hinzu, als symmetrischer Vergleich für den Verzug. Das ist ein Forscher-
Freiheitsgrad zugunsten der Planseite und so zu lesen.

## Abgleich mit den vorab festgelegten Erwartungen
- **W1 bestätigt.** M= erreicht 100 %. Das ist allerdings fast tautologisch: Wer exakt seinen
  Nutzwert bietet, dessen Gebote sortieren genau nach Nutzen.
- **W2 bestätigt** (59 %, knapp am unteren Rand von 60–90 %).
- **W3 nicht bestätigt.** Die vorab festgelegte P1 scheitert. Auch die nachträglich
  verbesserte Variante erreicht ohne Verzug 84 % und mit Verzug 60 %, also nicht mehr
  als P0L.
- **W4 nicht bestätigt.** Ungleiche Einkommen kosten den Markt nur 3 Punkte Effizienz, weil die
  Klassenunterschiede (Krankenhaus vs. Komfort) viel größer sind als die Einkommensunterschiede.
  Der Preis wird bei der Verteilung bezahlt: Das ärmste Fünftel verliert ein Drittel
  seiner Versorgung.

## Bewertung
1. **In seiner Idealform hält Hayeks Wissensargument in diesem Modell.** Ein sofort geräumter
   Markt mit reagierenden Verbrauchern nutzt das verstreute Wissen vollständig. Keine
   Planvariante kommt heran (beste: 84 %).
2. **Der größte Teil dieses Vorsprungs kommt aus der Geschwindigkeit, nicht aus den Preisen.**
   Bei gleichem Verzug liegt der Markt bei 66 %, P0L (ohne Budget, nur Klassen und Lernen)
   bei 66 %, P1w bei 60 %. Das trifft genau Hayeks Einwand gegen Lange („zu langsam, zu grob“).
   Ob ein realer Strommarkt die Geschwindigkeit von M= erreicht, ist die empirische Frage: Heute
   reagiert nur ein kleiner Teil der Haushalte auf Stundenpreise.
3. **Bei geringer Reaktionsfähigkeit (α = 0,3) gewinnt die einfache Hierarchie mit Lernen
   (P0L 66 %) gegen den Markt mit Verzug (56 %).** Gegen den sofort geräumten Markt (84 %)
   verliert sie.
4. **Punktebudgets haben einen eigenen Nachteil gegenüber Geld.** Ein zweckgebundenes Budget
   zwingt jeden Verbraucher, den Wert seiner Punkte erst zu lernen. Geld ist universell, dort
   ist dieser Wert stabil. Die Lücke P1wi (84 %) gegen M= (100 %) ist genau dieser Lernaufwand.
5. **Verteilung:** Bei ungleichen Einkommen ist der Markt kaum ineffizient, aber deutlich
   ungleicher. Das ist ein Argument über Gerechtigkeit, nicht über Wissen.

## Grenzen
Nutzwerte zwischen Personen vergleichbar (bei M≠ die eigentliche Streitfrage). Ein Gut, ein
Netzknoten, ohne Speicher, nur 6 % Mangelstunden. Die Verbraucher kennen ihren eigenen Nutzwert
exakt und bieten ihn ehrlich (Best Case für den Markt). Keine Investitionen und keine
Innovation (Entdeckungsverfahren).

## Nachtrag: P2 signalgesteuerte Bedarfsplanung (vorab festgelegt, nicht nachjustiert)
Signal je Mangelstunde, Verbraucher melden sofort Dringlichkeitsstufen innerhalb eines
nicht übertragbaren Kontingents, der Planer plant die Stunde direkt neu und lernt laufend
den Wert je Klasse und Stufe.

- **W5 teilweise bestätigt.** Bei α = 1 erreicht P2 80 % statt der erwarteten ≥ 90 %, liegt
  aber weit über P0L (66), dem Markt mit Verzug (66) und P1w (60). Nur die Punktevariante ohne
  Verzug (84) und der sofort geräumte Markt (100) liegen darüber.
- Bei α = 0,3 ist P2 mit 71 % die beste Planvariante, vor P0L (66) und dem Markt mit Verzug (56).
  Der sofort geräumte Markt liegt mit 84 % darüber.
- Asymmetrie, offen benannt: Haushalte, die nicht reagieren, bekommen bei P2 die Stufe 1 und
  können abgeschaltet werden. Im Markt gelten sie als Festtarif und werden zuerst versorgt.
  Beides folgt der jeweiligen Logik, begünstigt aber P2 bei α = 0,3.
- Die verbleibende Lücke zum Markt hat zwei wahrscheinliche Ursachen: vier grobe Stufen statt
  eines stetigen Werts, und der Planer lernt nur dort, wo er abschaltet (hohe Stufen werden
  selten abgeschaltet, ihr Wert bleibt beim Vorabwert). Nicht getestet, weil das eine
  nachträgliche Änderung wäre.

Bewertung: Wenn der Planer so schnell plant wie der Markt räumt, schrumpft der Abstand von
34 Punkten (gleicher Verzug: 66 gegen 100) auf 20 Punkte. Die Reaktionszeit war damit der
größere Teil von Hayeks Vorsprung, aber nicht der ganze.

## Nachtrag: P3 Verknüpfungsmechanismus (Jackson/Sonnenschein 2007)
Jeder Verbraucher meldet je Signalstunde ein Dezil seines eigenen Nutzwerts und muss seine
Meldungen budgetieren. Der Planer kennt nur die Klassenstatistik (Wert je Klasse und Dezil).

- **W6 (≥ 90 %) mit der vorab festgelegten Fassung nicht erreicht: 81,6 %.**
- Diagnose (Seed 1, nur zur Ursachensuche): Ohne Budget, also mit ehrlichen Meldungen,
  erreicht dieselbe Zuteilung 98,8 %, mit fehlerfreier Statistik 99,4 %. Dezilmeldung plus
  Klassenstatistik trägt also fast das ganze Wissen. Verloren geht es am Budget: Es war auf
  alle Stunden kalibriert, Mangelstunden sind aber nicht repräsentativ (Winterabende), also
  werden Verbraucher genau dann heruntergestuft, wenn ihr Wert hoch ist. Jackson/Sonnenschein
  verlangen ein Budget, das der Verteilung **in den verknüpften Entscheidungen** entspricht.
- **P3b (nachträglich, theoretisch begründet):** Budget je Klasse = Häufigkeit der Dezile in
  den Signalstunden 2022. Ergebnis 90,8 % (α = 1) und 77,5 % (α = 0,3). Einschränkung: Die
  Kalibrierung nutzt 2022, die Auswertung umfasst 2022 und 2023, ist also für 2022 nicht
  außerhalb der Stichprobe.
- P2-Werte haben sich in diesem Lauf leicht verschoben (78–82 statt 78–81), weil die neue
  Statistik Zufallszahlen aus demselben Generator zieht. Der Mittelwert bleibt bei etwa 80.

Bewertung: Ein reiner Planmechanismus ohne Geld, ohne handelbare Einheit und ohne
interpersonellen Nutzenvergleich nutzt 91 % des verstreuten Wissens, das der ideale Markt
nutzt. Der ideale Markt setzt voraus, dass alle Verbraucher stündlich und exakt ihren Wert
bieten. Bei realistischer Reaktion (α = 0,3) liegt der Markt mit 84 % vorn, P3b bei 78 %.
Hayeks Argument wird damit nicht widerlegt, aber auf einen kleinen Rest eingegrenzt. Diese
Möglichkeit kannte er 1945 nicht, weil die Mechanismus-Theorie, die sie liefert, erst später entstand.

## W8: P3b sauber außerhalb der Stichprobe (fest Physik, Auswertung nur 2023, Kalibrierung 2022)
`results_wissen_2023.json`, 552 Mangelstunden, 5 Seeds.

| | α = 1 | α = 0,3 |
|---|---|---|
| P0L | 67,0 | 67,0 |
| P2 | 80,3 | 72,4 |
| **P3b** | **91,4** | **78,8** |
| Markt mit Verzug | 64,1 | 55,4 |
| M= Markt sofort geräumt | 100,0 | 82,8 |
| M≠ | 96,9 | 81,1 |

**W8 bestätigt** (≥ 88 %). Der Wert aus der Gesamtauswertung (90,8 %) war also kein
Kalibrierungsartefakt.

## Gesamttest: Koordination + Verteilung (W7)
Physik `gesamt_physik.json`, Verteilung `results_gesamt.json`. Strom-Fehlmenge 2022–23:

| Physik | Strom ungedeckt | Wärme ungedeckt |
|---|---|---|
| Netz-LP, Speicher 0,1 %, P2H frei / streng | 214 GWh | 2.773 / 6.179 GWh |
| Markt, Speicher 0,1 % | 3.575 GWh | 6.438 GWh |
| Netz-LP, Speicher 1 %, P2H frei / streng | 45 GWh | 1.963 / 5.897 GWh |
| Markt, Speicher 1 % | 2.422 GWh | 5.646 GWh |

Verlorener Nutzen 2023 (Nutzeneinheiten, Mittel über 5 Seeds). Die P2H-Variante ändert nur
die Wärme, der Strom-Nutzen ist in beiden Varianten gleich:

| | Plan: Netz-LP + P3b | Markt + M= (ideal) | Markt + M≠ | Markt + Verzug | Markt-Physik, perfekte Verteilung |
|---|---|---|---|---|---|
| 0,1 %, α = 1 | **254** | 1.182 | 1.535 | 8.041 | 1.182 |
| 0,1 %, α = 0,3 | **364** | 2.154 | 2.406 | 7.904 | 1.182 |
| 1 %, α = 1 | **102** | 607 | 813 | 5.151 | 607 |
| 1 %, α = 0,3 | **115** | 1.104 | 1.270 | 4.979 | 607 |

- **W7 bestätigt, in allen Kombinationen.** Der Plan verliert 4,7- bis 9,6-mal weniger Nutzen
  als der ideale Markt. Er liegt auch klar vor einem Markt, der seinen Mangel mit
  vollkommenem Wissen verteilen würde (254 gegen 1.182 bzw. 102 gegen 607).
- Grund: Der Markt hat 17- bis 54-mal so viel Strommangel (über 4.000 Mangelstunden pro Jahr
  gegen 132 bzw. 39). Der Vorteil beim Verteilen kann das nicht ausgleichen.
- Für die Wärme gilt das nicht ohne Weiteres: Mit strenger P2H-Grenze und 1 % Speicher
  fehlt dem Plan mehr Wärme als dem Markt (5.897 gegen 5.646 GWh). Wärme ist in der
  Nutzenrechnung nicht enthalten.
- Abweichung: Bei 1 % Speicher kalibriert P3b mangels eigener Mangelstunden 2022 auf der
  Basis-Physik (in CONTEXT.md vor der Auswertung festgehalten).

## Gesamtfazit Hayek-Tests
Das Wissensproblem existiert: Beim reinen Verteilen nutzt der beste Planmechanismus 91 % (bei
realistischer Reaktion 79 % gegen 83 %) dessen, was ein idealer Markt nutzt. Es ist aber
klein gegen das Koordinationsproblem, bei dem der Markt verliert. Im Gesamttest verliert ein
Plan, der weniger Wissen nutzt, trotzdem nur ein Fünftel bis ein Zehntel des Nutzens. Grenzen:
Strom-Nutzen ohne Wärme, ein Gut, drei Knoten, Nutzen zwischen Personen vergleichbar, keine
Investitionen und keine Innovation.

## Offene Punkte 1 + 2: Wärme im Nutzen, Maße ohne interpersonellen Vergleich (W9, W10)
`gesamt2.py`, `results_gesamt2.json`. Auswertung 2023, 5 Seeds. Verlorener Nutzen Strom +
g · Wärme. „Besser unter Plan“ = Anteil der Verbraucher (je 300 für Strom und Wärme), deren
eigener Verlust unter dem Plan kleiner ist als unter dem Markt. Geldmaß = Verlust in
Zahlungsbereitschaft (Plan P3b gegen Markt M≠).

| Physik | α | Wärme Plan / Markt | g = 1: Plan / Markt | besser unter Plan | Geldmaß Plan / Markt |
|---|---|---|---|---|---|
| 0,1 %, P2H frei | 1 | 2.826 / 4.678 | **3.080** / 5.860 | 91 % | **3.103** / 4.975 |
| 0,1 %, P2H frei | 0,3 | 4.075 / 9.640 | **4.439** / 11.793 | 59 % | **4.446** / 11.453 |
| 0,1 %, P2H streng | 1 | 6.227 / 4.678 | 6.482 / **5.860** | 52 % | 6.559 / **4.975** |
| 0,1 %, P2H streng | 0,3 | 9.404 / 9.640 | **9.768** / 11.793 | 59 % | **9.776** / 11.453 |
| 1 %, P2H frei | 1 | 2.130 / 4.126 | **2.232** / 4.733 | 89 % | **2.251** / 4.053 |
| 1 %, P2H frei | 0,3 | 3.012 / 8.634 | **3.127** / 9.738 | 59 % | **3.141** / 9.495 |
| 1 %, P2H streng | 1 | 5.917 / 4.126 | 6.019 / **4.733** | 47 % | 6.088 / **4.053** |
| 1 %, P2H streng | 0,3 | 9.033 / 8.634 | **9.149** / 9.738 | 59 % | **9.152** / 9.495 |

- **W9 nicht bestätigt.** Bei g = 1 verliert der Plan mit P2H frei überall weniger (−47 bis −68 %).
  Mit P2H streng und α = 1 verliert er mehr als der Markt (+11 % bzw. +27 %); bei 1 % Speicher
  sogar schon bei g = 0,5. Mit α = 0,3 liegt der Plan auch mit P2H streng vorn.
- **W10 nicht bestätigt, aber knapp.** Die Mehrheit fährt unter dem Plan besser in 7 von 8
  Fällen (47–91 %). Im Geldmaß liegt der Plan in 6 von 8 Fällen vorn. Ausnahmen sind dieselben
  beiden Fälle: P2H streng, α = 1.
- Die Ergebnisse hängen also an einer Annahme zur Wärmeseite: Wie frei darf der Plan
  Power-to-Heat fahren? „Frei“ ist großzügiger als die Marktregel, „streng“ ist strenger.
  Die marktgleiche Regel liegt dazwischen und ist nicht gerechnet. Beim Strom gewinnt der Plan
  robust, bei der Wärme nicht.
- Die Maße ohne interpersonellen Vergleich ändern das Bild nicht: Sie zeigen dieselbe
  Richtung wie die Nutzensumme. Der Einwand der Hayek-Seite trifft dieses Ergebnis also nicht.

## Letzter Test: marktgleiche P2H-Regel (W11)
`p2h_market_physik.json`, `results_gesamt3.json`. Die Marktwerte sind identisch mit dem
vorigen Lauf (gleiche Seeds), nur die Planseite ist neu gerechnet.

Physik 2022–23 (ungedeckt): Plan 0,1 % Speicher Wärme 3.006 GWh, Strom 213 GWh; 1 % Speicher
Wärme 2.279 GWh, Strom 45 GWh. Zum Vergleich P2H frei 2.773/1.963, P2H streng 6.179/5.897,
Markt 6.438/5.646.

| Speicher, α | Wärme Plan / Markt | g = 1: Plan / Markt | g = 2: Plan / Markt | besser unter Plan | Geldmaß Plan / Markt M≠ |
|---|---|---|---|---|---|
| 0,1 %, 1 | 3.045 / 4.678 | **3.299** / 5.860 | **6.344** / 10.538 | 90 % | **3.324** / 4.975 |
| 0,1 %, 0,3 | 4.440 / 9.640 | **4.804** / 11.793 | **9.244** / 21.433 | 59 % | **4.808** / 11.453 |
| 1 %, 1 | 2.415 / 4.126 | **2.510** / 4.733 | **4.925** / 8.859 | 88 % | **2.528** / 4.053 |
| 1 %, 0,3 | 3.511 / 8.634 | **3.625** / 9.738 | **7.137** / 18.373 | 59 % | **3.631** / 9.495 |

**W11 bestätigt.** Mit der Regel, die genau der des Markts entspricht, verliert der Plan bei
g = 1 in allen vier Fällen 44–63 % weniger Nutzen als der ideale Markt, auch bei g = 2 und im
Geldmaß. Die Mehrheit der Verbraucher (59–90 %) fährt unter dem Plan besser. Die
Wärmeschwäche aus W9 kam also aus der strengen Gegenprobe, die strenger war als der Markt.
Bei α = 0,3 liegt der Anteil bei 59 %, weil Haushalte, die nicht reagieren, im Markt als
Festtarif zuerst versorgt werden und deshalb dort selbst keinen Verlust haben.

## Gegenprobe stärkster Markt (W12)
`strong_physik.json`, `results_gesamt3_strong.json`. Stärkster Markt: keine Preisverzögerung,
Terminpreis-Prognose, voller Import. Physik 2022–23: Strom 1.493 / 1.124 GWh, Wärme 5.698 /
4.725 GWh (Basismarkt 3.575 / 2.422 und 6.438 / 5.646; Plan 213 / 45 und 3.006 / 2.279).

| Speicher, α | g = 1: Plan / Markt | g = 2: Plan / Markt | besser unter Plan | Geldmaß Plan / Markt M≠ |
|---|---|---|---|---|
| 0,1 %, 1 | **3.299** / 4.386 | **6.344** / 8.433 | 71 % | **3.324** / 3.747 |
| 0,1 %, 0,3 | **4.804** / 8.799 | **9.244** / 16.939 | 58 % | **4.808** / 8.563 |
| 1 %, 1 | **2.510** / 3.497 | **4.925** / 6.799 | 73 % | **2.528** / 2.993 |
| 1 %, 0,3 | **3.625** / 6.938 | **7.137** / 13.522 | 57 % | **3.631** / 6.746 |

**W12 bestätigt.** Auch gegen den stärksten Markt verliert der Plan in allen vier Fällen weniger
Nutzen (−25 bis −48 % bei g = 1), auch im Geldmaß, und die Mehrheit fährt unter ihm besser. Der
Abstand ist kleiner als gegen den Basismarkt (−44 bis −63 %).
