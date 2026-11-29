# Cybersyn 2.0 – Kybernetisches Energiesteuerungsmodell Hamburg

> *"Informatik ist das Werkzeug zur Konstruktion einer klassenlosen Gesellschaft."*  
> Inspiriert von Stafford Beer, *Brain of the Firm* (1972)

Ein laufendes kybernetisches Modell, das beweist: **Bedarf + Kapazität schlagen Preis + Profit** – auf jeder Skalierungsebene.

---

## Das Argument

Ungedeckter Bedarf, gemessen gegen den vollen Bedarf (abgeworfene Last zählt als ungedeckt).
Stufe 3–4: Der Markt hat dieselbe Hardware wie Cybersyn und handelt nur nach Preisen.

| Stufe | Daten | Methode | Cybersyn | Markt | Reduktion |
|---|---|---|---|---|---|
| **1** | Eurostat Jahreswerte 1990–2024 | PI-Regler | 2.563 GWh | 6.411 GWh | **–60%** |
| **2** | SMARD + Energy-Charts 2022–2023 (korrigiert) | PI + Algedonic Channel | 676 GWh | 1.000 GWh | **–32%** |
| **3** | wie Stufe 2 + Wetter | Sektorkopplung, fairer Markt | 410 GWh | 2.252 GWh | **–82%** |
| **4** | Regionalprofile HH/SH/NDS | Prognose-MPC + Solidarität | Wärme 93,7 % | Wärme 89,3 % | Strom 100 % vs. 99,5 % |

Kältewelle-Stresstest (Stufe 3): Cybersyn 88,5 % vs. fairer Markt 87,9 %; ein Markt mit
höchstens 3 h Preisverzögerung liegt hier knapp vorn. Details und alle Korrekturen: `paper/main.tex`.

Robustheit (Paper, Abschnitt 4.6): Gegen einen Markt mit derselben Prognose und vollem Import
schrumpft der Vorsprung auf 24–32 % weniger ungedeckten Bedarf (Stufe 3) bzw. 0,1–3,3 Punkte
Wärme (Stufe 4). In der Kältewelle ist ein Markt mit mindestens 60 % Import 4–6 Punkte besser.
Mit echtem LP-MPC (`stufe3/mpc_lp.py`) und fairem Tuning beider Seiten (2022 eingestellt, 2023 getestet,
`stufe3/tune_s3.py`) zieht Cybersyn in der Kältewelle mit einem sofort reagierenden Markt gleich und lässt
7–8 % weniger Bedarf ungedeckt als ein Markt mit 6 h Preisverzögerung.

> **Korrektur (Nov. 2026):** `fetch_smard_v2.py` nutzte falsche SMARD-IDs; in `hamburg_hourly_v2.csv`
> fehlen Wind an Land und PV (die Spalten enthalten Braunkohle, Kernenergie, Wasserkraft und
> sonstige Konventionelle). Stufe 2/3 nutzen jetzt `data/stufe2/hamburg_hourly_v3.csv`
> (Aufbau: `data/stufe2/build_hamburg_hourly_v3.py`). Richtige IDs: 4066 Biomasse,
> 4067 Wind an Land, 4068 Photovoltaik.

---

## Projektstruktur

```
cybersyn2-hamburg/
├── stufe1/              # Jahreswerte, PI-Regler, Stabilitätsanalyse
│   ├── cybersyn_hamburg.py
│   ├── stability_analysis.py
│   └── BERICHT_STUFE1.pdf
├── stufe2/              # Stundenwerte, Algedonic Channel
│   ├── cybersyn_stufe2.py
│   ├── fetch_smard_v2.py
│   ├── visualize_stufe2.py
│   └── BERICHT_STUFE2.pdf
├── stufe3/              # Sektorkopplung: Strom + Wärme + Verkehr
│   ├── cybersyn_hamburg_s3.py   # Hauptsimulation
│   ├── mpc_controller.py        # Regler mit saisonalen Speicherzielen (ohne Prognose)
│   ├── fair_market_s3.py        # fairer Marktvergleich + Preisverzögerung
│   ├── sector_coupling.py       # Algedonic Channel + Marktmodell
│   ├── weather_api.py           # Open-Meteo Wetterdaten
│   ├── visualize_stufe3.py      # Visualisierungen
│   └── BERICHT_STUFE3.pdf
└── data/
    ├── hamburg_electricity_data.csv   # Eurostat (Stufe 1)
    ├── stufe2/hamburg_hourly_v2.csv   # SMARD stündlich (Stufe 2+3)
    └── stufe3/sector_data.csv         # Wetter + Sektordaten
```

---

## Schnellstart

```bash
# Abhängigkeiten
pip install pandas numpy matplotlib plotly requests

# Stufe 1 ausführen
python stufe1/cybersyn_hamburg.py

# Stufe 2: SMARD-Daten laden (dauert ~5 Min)
python stufe2/fetch_smard_v2.py
python stufe2/cybersyn_stufe2.py

# Stufe 3: Vollständige Simulation
python stufe3/cybersyn_hamburg_s3.py
python stufe3/visualize_stufe3.py
```

---

## Theoretische Grundlage

Das Modell basiert auf Stafford Beers **Viable System Model (VSM)** und dem **Algedonic Channel** – einem Notfallsignal, das bei kritischem Systemversagen eine Prioritätshierarchie aktiviert:

1. Kritische Infrastruktur (Strom) → nie abgeworfen
2. Wärme Haushalte → Winterschutz
3. Strom Haushalte
4. E-Auto Laden → erste Lastreduktion
5. Wärme KMU → Wärme Industrie → Strom Industrie

---

## Skalierungspfad

```
Stufe 1: Hamburg, Strom, Jahreswerte          ✅
Stufe 2: Hamburg, Strom, Stundenwerte         ✅
         + Algedonic Channel
Stufe 3: Hamburg, Sektorkopplung              ✅
         (Strom + Wärme + Verkehr) + MPC 72h
Stufe 4: Norddeutschland (HH/SH/NDS), Prognose-MPC, fairer Markt  ✅
         Viable System Model: Hamburg + SH + NDS
```

---

## Datenquellen

- **Eurostat** `nrg_bal_c` – Energiebilanz Deutschland 1990–2024
- **SMARD API** (Bundesnetzagentur) – Stündliche Erzeugung & Last 2022–2023
- **Open-Meteo Historical API** – Stündliche Wetterdaten Hamburg 2022–2023

---

## Referenzen

- Beer, S. (1972). *Brain of the Firm*. Herder and Herder.
- Beer, S. (1979). *The Heart of Enterprise*. Wiley.
- Medina, E. (2011). *Cybernetic Revolutionaries*. MIT Press.
