"""Gesamttest (CONTEXT.md): Plan = Netz-LP-Physik + P3b, Markt = Markt-Physik + M=/M≠/Mlag.
Verlorener Nutzen nur 2023; P3b kalibriert auf 2022."""
import sys, json
from pathlib import Path
from multiprocessing import Pool
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_wissen as W  # noqa: E402

PHYS = json.loads((HERE / 'gesamt_physik.json').read_text())
idx, L, S0 = W.supply()
CAL = [t for t in np.where(S0 < L - 1e-9)[0] if idx.year[t] == 2022]


def job(a):
    key, alpha, sd, only = a
    S = L - np.asarray(PHYS[key]['e'])
    A = W.build_agents(idx, L, sd)
    r = W.run(A, idx, L, S, alpha, sd, 2023, only, CAL)
    return f'{key}|a{alpha}|s{sd}', {'lost': r['lost'], 'eff': r['efficiency'], 'eval_hours': r['eval_hours'],
                                     'poor': r['poor_served']}


if __name__ == '__main__':
    jobs = []
    for key in PHYS:
        only = {'P3b'} if key.startswith('plan') else {'M=', 'Mne', 'Mlag'}
        for alpha in (1.0, 0.3):
            for sd in (1, 2, 3, 4, 5):
                jobs.append((key, alpha, sd, only))
    with Pool(2) as p:
        res = dict(p.map(job, jobs, chunksize=1))
    (HERE / 'results_gesamt.json').write_text(json.dumps(res, indent=1))
    for key in PHYS:
        for alpha in (1.0, 0.3):
            ks = [k for k in res if k.startswith(f'{key}|a{alpha}|')]
            m = {mm: np.mean([res[k]['lost'][mm] for k in ks]) for mm in ('opt', 'P3b', 'M=', 'Mne', 'Mlag')}
            print(key, alpha, {k: round(v) for k, v in m.items() if v == v},
                  'Stunden', res[ks[0]]['eval_hours'])
