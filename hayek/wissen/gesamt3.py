"""Letzter Test (W11): Gesamttest Strom + Wärme mit marktgleicher P2H-Regel des Plans."""
import sys, json
from pathlib import Path
from multiprocessing import Pool
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gesamt2 as G  # noqa: E402  (Klassen, Lasten, Kalibrierung)

import os
PHYS = dict(G.PHYS); PHYS.update(json.loads((HERE / 'p2h_market_physik.json').read_text()))
if (HERE / 'strong_physik.json').exists():
    PHYS.update(json.loads((HERE / 'strong_physik.json').read_text()))
MV = os.environ.get('W_MARKET', 'frei')   # 'frei' = Basismarkt, 'strong' = stärkster Markt
G.PHYS = PHYS
KEYS = ['plan|sf0.001|markt', 'plan|sf0.01|markt', f'market|sf0.001|{MV}', f'market|sf0.01|{MV}']

if __name__ == '__main__':
    jobs = [(k, a, sd, sec) for k in KEYS for a in (1.0, 0.3) for sd in (1, 2, 3, 4, 5) for sec in ('e', 'h')]
    with Pool(2) as p:
        res = dict(p.map(G.job, jobs, chunksize=1))
    out = {}
    for key in KEYS[:2]:
        sf = key.split('|')[1]; mk = f'market|{sf}|{MV}'
        for a in (1.0, 0.3):
            S = range(1, 6); row = {}
            for g in (0.5, 1.0, 2.0):
                row[f'g{g}'] = {'plan': float(np.mean([res[(key, a, s, 'e')]['P3b']['lost'] + g * res[(key, a, s, 'h')]['P3b']['lost'] for s in S])),
                                'markt_M=': float(np.mean([res[(mk, a, s, 'e')]['M=']['lost'] + g * res[(mk, a, s, 'h')]['M=']['lost'] for s in S]))}
            better = [float((np.array(res[(key, a, s, sec)]['P3b']['agent']) < np.array(res[(mk, a, s, sec)]['M=']['agent'])).mean())
                      for s in S for sec in ('e', 'h')]
            row['anteil_besser_unter_plan'] = float(np.mean(better))
            row['geldmass_plan'] = float(np.mean([res[(key, a, s, 'e')]['P3b']['wtp'] + res[(key, a, s, 'h')]['P3b']['wtp'] for s in S]))
            row['geldmass_markt_Mne'] = float(np.mean([res[(mk, a, s, 'e')]['Mne']['wtp'] + res[(mk, a, s, 'h')]['Mne']['wtp'] for s in S]))
            row['waerme_plan'] = float(np.mean([res[(key, a, s, 'h')]['P3b']['lost'] for s in S]))
            row['waerme_markt'] = float(np.mean([res[(mk, a, s, 'h')]['M=']['lost'] for s in S]))
            out[f'{key}|a{a}'] = row
            print(f'{key}|a{a}', json.dumps(row), flush=True)
    (HERE / ('results_gesamt3.json' if MV == 'frei' else f'results_gesamt3_{MV}.json')).write_text(json.dumps(out, indent=1))
