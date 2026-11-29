"""
Baut Regionalprofile HH/SH/NDS 2022-2023 aus echten Zeitreihen.

Stündliche Formen (Deutschland, echt):
  - Last (SMARD 410), Wind Offshore (SMARD 1225): aus data/stufe2 (Spalten korrekt)
  - Wind gesamt, PV: Fraunhofer ISE Energy-Charts (über farhad-saeidi/lausitz-co2-phaseout)
  - Wind an Land = Wind gesamt - Wind Offshore
Regionale Anteile (Quellen siehe Bericht):
  - Wind an Land Ende 2023 (BWE/WindGuard): NDS 12.542, SH 8.549 von 61.010 MW; HH 126 MW (UBA 2024)
  - Offshore nach Anlandung Ende 2023 (BWE): NDS 4.975, SH 2.135, MV 1.354 MW
  - PV-Anteil am Stromverbrauch (BSW): SH 14 %, NDS 9 %, HH 0,5 %
  - Verbrauch: NDS 53,9 TWh (2022), HH 10,4 TWh (2022), SH 15,2 TWh (2024)
  - Gesamterzeugung: NDS 77,4 TWh (2022), SH 31,1 TWh (2024), HH 2,2 TWh (2024)
    -> Rest (Biomasse, Wasser, konventionell) als Band; Emsland-Abschaltung 15.04.2023 (-1,3 GW)
Wärme: Form aus realer Hamburger Temperatur (Stufe-3-Sektordaten), Höhe = Stufe-4-Annahmen.
"""
import pandas as pd, numpy as np, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = str(HERE.parent)

e = pd.read_csv(f'{REPO}/data/stufe2/hamburg_hourly_v2.csv', parse_dates=['datetime'], index_col='datetime') / 0.026
ec = pd.concat([pd.read_csv(f, parse_dates=['timestamp'], index_col='timestamp')
                for f in (f'{REPO}/data/stufe2/quellen/energy_generation_2022.csv',
                          f'{REPO}/data/stufe2/quellen/energy_generation_2023.csv')])
ec = ec[['wind_mwh', 'solar_mwh']].resample('h').sum(min_count=4) / 1000.0   # GWh/h
sec = pd.read_csv(f'{REPO}/data/stufe3/sector_data.csv', parse_dates=['datetime'], index_col='datetime')

e = e[~e.index.duplicated()]; ec = ec[~ec.index.duplicated()]; sec = sec[~sec.index.duplicated()]
idx = e.index.intersection(ec.dropna().index).intersection(sec.index)
e, ec, sec = e.loc[idx], ec.loc[idx], sec.loc[idx]
load_de = e['last']; off_de = e['wind_offshore']
on_de = (ec['wind_mwh'] - off_de).clip(lower=0); pv_de = ec['solar_mwh']
yrs = idx.year

def per_year_scale(series, twh_target):
    out = series.copy()
    for y in (2022, 2023):
        m = yrs == y
        out[m] = series[m] * twh_target * 1000 / series[m].sum()
    return out

ON = {'HH': 126 / 61010, 'SH': 8549 / 61010, 'NDS': 12542 / 61010}
OFF = {'HH': 0.0, 'SH': 2135 / 8464, 'NDS': 4975 / 8464}
CONS = {'HH': 10.4, 'SH': 15.2, 'NDS': 53.9}
PVSHARE = {'HH': 0.005, 'SH': 0.14, 'NDS': 0.09}
GEN = {'HH': 2.2, 'SH': 31.1, 'NDS': 77.4}
# Wärme-Mittelwerte aus Stufe 4 (Annahmen des Repos)
HEAT_D = {'HH': 0.30, 'SH': 0.38, 'NDS': 0.90}; HEAT_S = {'HH': 0.20, 'SH': 0.25, 'NDS': 0.55}

regions, report = {}, {}
for n in ('HH', 'SH', 'NDS'):
    last = per_year_scale(load_de, CONS[n])
    wind = on_de * ON[n] + off_de * OFF[n]
    solar = per_year_scale(pv_de, PVSHARE[n] * CONS[n])
    # Band: Jahres-Gesamterzeugung minus modellierte Wind/PV (Mittel beider Jahre)
    wpv_twh = (wind.sum() + solar.sum()) / 1000 / 2
    band_gw = max(0.0, (GEN[n] - wpv_twh)) * 1000 / 8760
    band = pd.Series(band_gw, index=idx)
    if n == 'NDS':
        band[idx >= pd.Timestamp('2023-04-15', tz='UTC')] -= 1.335
    band = band.clip(lower=0)
    hd = sec['heat_demand'] / sec['heat_demand'].mean() * HEAT_D[n]
    hs = sec['kwk_heat'] / sec['kwk_heat'].mean() * HEAT_S[n]
    df = pd.DataFrame({'last': last, 'erzeugung_gesamt': wind + solar + band,
                       'wind': wind, 'solar': solar, 'heat_demand': hd, 'heat_supply': hs}, index=idx)
    regions[n] = df
    report[n] = {'last_avg_gw': round(last.mean(), 3), 'gen_avg_gw': round(df['erzeugung_gesamt'].mean(), 3),
                 'wind_twh_y': round(wind.sum() / 2000, 2), 'pv_twh_y': round(solar.sum() / 2000, 2),
                 'band_gw': round(band_gw, 3),
                 'selbstversorgung_%': round(df['erzeugung_gesamt'].mean() / last.mean() * 100, 1)}

print('Stunden:', len(idx), idx[0], idx[-1])
print('DE-Kontrolle TWh/Jahr: Wind an Land', round(on_de.sum() / 2000, 1), '| Offshore', round(off_de.sum() / 2000, 1),
      '| PV', round(pv_de.sum() / 2000, 1), '| Last', round(load_de.sum() / 2000, 1))
for n, r in report.items(): print(n, r)
cache = {}
for n, df in regions.items():
    d = df.copy(); d.index = d.index.astype(str); d['datetime'] = d.index
    cache[n] = d.to_dict(orient='records')
(HERE / 'cache').mkdir(exist_ok=True)
json.dump(cache, open(HERE / 'cache' / 'real_regional_2022_2023.json', 'w'))
