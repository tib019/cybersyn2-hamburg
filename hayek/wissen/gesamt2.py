"""Offene Punkte 1+2 (CONTEXT.md): Wärme im Nutzen, Maße ohne interpersonellen Vergleich."""
import sys, json
from pathlib import Path
from multiprocessing import Pool
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import run_wissen as W  # noqa: E402

ELEC_CLASSES = list(W.CLASSES)
HEAT_CLASSES = [('kritisch', 0.03, 20, 40.0, 0.5, True),
                ('industrie', 0.25, 60, 6.0, 0.6, True),
                ('gewerbe', 0.17, 60, 3.0, 0.6, True),
                ('haushalt', 0.55, 160, 4.0, 1.0, False)]
PHYS = json.loads((HERE / 'gesamt_physik.json').read_text())
idx, L, S0 = W.supply()
import run_hayek as RH                                   # noqa: E402
from fetch_smard_regional import apply_dunkelflaute    # noqa: E402
_reg = apply_dunkelflaute(RH.load_real())
LH = sum(_reg[n]['heat_demand'].to_numpy(float) for n in _reg)
CAL_E = [t for t in np.where(S0 < L - 1e-9)[0] if idx.year[t] == 2022]
# Basis-Statistik Wärme: Mangelstunden 2022 der Markt-Physik bei 0,1 % (nur falls eigene < 50)
_hb = LH - np.asarray(PHYS['market|sf0.001|frei']['h'])
CAL_H = [t for t in np.where(_hb < LH - 1e-9)[0] if idx.year[t] == 2022]


def job(a):
    key, alpha, sd, sector = a
    plan = key.startswith('plan')
    only = {'P3b'} if plan else {'M=', 'Mne'}
    if sector == 'e':
        W.CLASSES = ELEC_CLASSES; dem = L; S = L - np.asarray(PHYS[key]['e']); cal = CAL_E
    else:
        W.CLASSES = HEAT_CLASSES; dem = LH; S = LH - np.asarray(PHYS[key]['h']); cal = CAL_H
    A = W.build_agents(idx, dem, sd)
    r = W.run(A, idx, dem, S, alpha, sd, 2023, only, cal)
    ks = ['P3b'] if plan else ['M=', 'Mne']
    N = len(A['cls'])
    return (key, alpha, sd, sector), {k: {'lost': r['lost'][k] if r['eval_hours'] else 0.0,
                                          'agent': r['agent_lost'].get(k, np.zeros(N)).tolist(),
                                          'wtp': r['wtp_lost'].get(k, 0.0)} for k in ks}


if __name__ == '__main__':
    jobs = [(key, a, sd, sec) for key in PHYS for a in (1.0, 0.3) for sd in (1, 2, 3, 4, 5) for sec in ('e', 'h')]
    with Pool(2) as p:
        res = dict(p.map(job, jobs, chunksize=1))
    out = {}
    for key in [k for k in PHYS if k.startswith('plan')]:
        sf = key.split('|')[1]; mk = f'market|{sf}|frei'
        for a in (1.0, 0.3):
            row = {}
            for g in (0.5, 1.0, 2.0):
                pl = np.mean([res[(key, a, s, 'e')]['P3b']['lost'] + g * res[(key, a, s, 'h')]['P3b']['lost'] for s in range(1, 6)])
                mk_ = np.mean([res[(mk, a, s, 'e')]['M=']['lost'] + g * res[(mk, a, s, 'h')]['M=']['lost'] for s in range(1, 6)])
                row[f'g{g}'] = {'plan': pl, 'markt_M=': mk_}
            better = []
            for s in range(1, 6):
                for sec in ('e', 'h'):
                    pa = np.array(res[(key, a, s, sec)]['P3b']['agent']); ma = np.array(res[(mk, a, s, sec)]['M=']['agent'])
                    better.append(float((pa < ma).mean()))
            row['anteil_besser_unter_plan'] = float(np.mean(better))
            row['geldmass_plan'] = float(np.mean([res[(key, a, s, 'e')]['P3b']['wtp'] + res[(key, a, s, 'h')]['P3b']['wtp'] for s in range(1, 6)]))
            row['geldmass_markt_Mne'] = float(np.mean([res[(mk, a, s, 'e')]['Mne']['wtp'] + res[(mk, a, s, 'h')]['Mne']['wtp'] for s in range(1, 6)]))
            row['waerme_plan'] = float(np.mean([res[(key, a, s, 'h')]['P3b']['lost'] for s in range(1, 6)]))
            row['waerme_markt'] = float(np.mean([res[(mk, a, s, 'h')]['M=']['lost'] for s in range(1, 6)]))
            out[f'{key}|a{a}'] = row
            print(f'{key}|a{a}', json.dumps({k: (round(v) if isinstance(v, float) and v > 2 else (round(v, 3) if isinstance(v, float) else {kk: round(vv) for kk, vv in v.items()})) for k, v in row.items()}), flush=True)
    (HERE / 'results_gesamt2.json').write_text(json.dumps(out, indent=1))
