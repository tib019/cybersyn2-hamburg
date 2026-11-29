"""
build_hamburg_hourly_v3.py – korrigierte Stundendaten für Stufe 2/3
===================================================================
Fehler in v2: fetch_smard_v2.py hat falsche SMARD-Filter-IDs benutzt.
Tatsächlicher Inhalt der v2-Spalten (geprüft an Jahressummen und Tagesgang):

  v2-Spalte      SMARD-ID  tatsächlich             Beleg
  biomasse       1223      Braunkohle              ~10 GW Mittel, 2023 deutlich niedriger
  wasserkraft    1224      Kernenergie             2022: 32,7 TWh, ab 15.04.2023 = 0
  wind_offshore  1225      Wind Offshore (korrekt) ~24 TWh/Jahr
  wind_onshore   1226      Wasserkraft             ~1,6 GW, kaum Schwankung
  solar          1227      Sonstige Konventionelle ~1,6 GW, kein Tagesgang
  sonstige_ee    1228      Sonstige EE (korrekt)
  last           410       Netzlast (korrekt)

Richtige IDs: 4066 Biomasse, 4067 Wind an Land, 4068 Photovoltaik.

v3 setzt zusammen (alles Deutschland, mal 0,026 = Hamburg-Skalierung wie v2):
  - last, wind_offshore, sonstige_ee: aus v2 (korrekt)
  - wasserkraft: v2-Spalte 'wind_onshore' (ID 1226)
  - wind_onshore: Energy-Charts Wind gesamt minus Offshore
  - solar: Energy-Charts Photovoltaik
    (Fraunhofer ISE, Abruf über github.com/farhad-saeidi/lausitz-co2-phaseout)
  - biomasse: konstant, 42,2 TWh (2022) bzw. 42,3 TWh (2023), Fraunhofer ISE
  - Konventionelle (nur informativ, nicht in erzeugung_gesamt):
    braunkohle (1223), kernenergie (1224), sonstige_konv (1227)
Wer SMARD erreichen kann, sollte fetch_smard_v2.py mit den richtigen IDs neu laufen lassen.
"""
from pathlib import Path
import pandas as pd

HERE = Path(__file__).parent
SCALE = 0.026

v2 = pd.read_csv(HERE / 'hamburg_hourly_v2.csv', index_col=0)
v2.index = pd.to_datetime(v2.index, utc=True)
v2 = v2[~v2.index.duplicated()].sort_index()

ec = pd.concat([pd.read_csv(HERE / 'quellen' / f, parse_dates=['timestamp'], index_col='timestamp')
                for f in ('energy_generation_2022.csv', 'energy_generation_2023.csv')])
ec = ec[~ec.index.duplicated()].sort_index()
ec = ec[['wind_mwh', 'solar_mwh']].resample('h').sum(min_count=4) / 1000.0   # GWh/h, DE
ec = ec.reindex(v2.index).interpolate(method='time', limit=6)

off_de = v2['wind_offshore'] / SCALE
v3 = pd.DataFrame(index=v2.index)
v3['last'] = v2['last']
bio_gw = pd.Series(42.2 / 8.760, index=v2.index)
bio_gw[v2.index.year == 2023] = 42.3 / 8.760
v3['biomasse'] = bio_gw * SCALE
v3['wasserkraft'] = v2['wind_onshore']
v3['wind_offshore'] = v2['wind_offshore']
v3['wind_onshore'] = (ec['wind_mwh'] - off_de).clip(lower=0) * SCALE
v3['solar'] = ec['solar_mwh'] * SCALE
v3['sonstige_ee'] = v2['sonstige_ee']
ee = ['biomasse', 'wasserkraft', 'wind_offshore', 'wind_onshore', 'solar', 'sonstige_ee']
v3['erzeugung_gesamt'] = v3[ee].sum(axis=1)
v3['erzeugung_ee'] = v3['erzeugung_gesamt']
v3['braunkohle'] = v2['biomasse']
v3['kernenergie'] = v2['wasserkraft']
v3['sonstige_konv'] = v2['solar']
v3.index.name = 'datetime'
v3.to_csv(HERE / 'hamburg_hourly_v3.csv')

de = v3 / SCALE
for y in (2022, 2023):
    m = de.index.year == y
    print(y, 'DE TWh:', {c: round(de.loc[m, c].sum() / 1000, 1) for c in ee + ['last', 'kernenergie', 'braunkohle']})
print('NaN:', int(v3[ee].isna().sum().sum()), '| Zeilen:', len(v3))
print('Eigenversorgung Hamburg v2 -> v3:',
      round(v2['erzeugung_gesamt'].sum() / v2['last'].sum() * 100, 1), '% ->',
      round(v3['erzeugung_gesamt'].sum() / v3['last'].sum() * 100, 1), '%')
