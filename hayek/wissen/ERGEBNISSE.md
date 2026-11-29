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
