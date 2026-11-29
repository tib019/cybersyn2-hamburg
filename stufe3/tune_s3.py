"""
tune_s3.py – Faires Tuning Stufe 3: beide Seiten auf 2022 einstellen, auf 2023 testen
====================================================================================
Planer:  LP-MPC (mpc_lp.py), Raster über Horizont, Endziel-Gewicht, Winter-Endziel
Markt:   reiner Markt (fair_market_s3.py), Raster über Importuntergrenze,
         Lade-/Entladepreis, mit und ohne Terminpreis-Prognose
Kriterium: ungedeckte Energie (Strom + Wärme) im Trainingsjahr 2022.
Die Kältewelle (Januar 2023) liegt im Testjahr und wird beim Tuning nicht gesehen.

Aufruf: python tune_s3.py   (nutzt alle CPU-Kerne)
"""
import itertools, json, os
from multiprocessing import Pool
import numpy as np

from cybersyn_hamburg_s3 import load_all_data, apply_cold_wave
from mpc_lp import run_lp_mpc
from fair_market_s3 import run_pure_market, make_fwd_s3

_D = {}


def _data():
    if not _D:
        elec, sector, idx, icap, _ = load_all_data()
        sector, elec, mask_cold = apply_cold_wave(sector, elec)
        _D.update(elec=elec, sector=sector, icap=icap, cold=np.asarray(mask_cold),
                  y22=np.asarray(elec.index.year == 2022), y23=np.asarray(elec.index.year == 2023))
    return _D


def _score(r, D):
    n = len(D['elec'])
    load = D['elec']['last'].values + D['sector']['ev_base_demand'].values[:n]
    hd = D['sector']['heat_demand'].values[:n]
    ue = load * (1 - r['elec_sr']); uh = hd * (1 - r['heat_sr'])
    out = {}
    for nm, m in (('train', D['y22']), ('test', D['y23'])):
        out[nm] = {'unmet_gwh': float(ue[m].sum() + uh[m].sum()),
                   'elec_unmet_gwh': float(ue[m].sum()),
                   'elec_sr': float(r['elec_sr'][m].mean() * 100),
                   'heat_sr': float(r['heat_sr'][m].mean() * 100)}
    out['test']['cold_elec_sr'] = float(r['elec_sr'][D['cold']].mean() * 100)
    out['test']['cold_heat_sr'] = float(r['heat_sr'][D['cold']].mean() * 100)
    return out


def _set_storage(sf):
    """Speichergröße skalieren (Kapazität und Rate), in beiden Modellen gleich."""
    import mpc_controller, mpc_lp, fair_market_s3
    base = dict(ELEC_STORAGE_CAP=965.0, ELEC_STORAGE_RATE=96.5,
                HEAT_STORAGE_CAP=200.0, HEAT_STORAGE_RATE=20.0)
    for mod in (mpc_controller, mpc_lp, fair_market_s3):
        for k, v in base.items():
            setattr(mod, k, v * sf)


def job(spec):
    D = _data()
    kind, p = spec
    p = dict(p); sf = p.pop('sf', 1.0)
    _set_storage(sf)
    if kind == 'cs':
        r = run_lp_mpc(D['elec'], D['sector'], D['icap'], **p)
    else:
        q = dict(p); use_fwd = q.pop('fwd')
        fwd = make_fwd_s3(D['elec'], D['sector']) if use_fwd else None
        r = run_pure_market(D['elec'], D['sector'], D['icap'], heat_price=True, fwd=fwd, **q)
    p['sf'] = sf
    return kind, p, _score(r, D)


def tune(sf_list, cs_params, out_name):
    cs_grid = [('cs', dict(H=24, lam=l, target_winter=tw, sf=sf))
               for sf in sf_list for l, tw in itertools.product(*cs_params)]
    mk_grid = [('mk', dict(imp_floor=f, charge_th=c, dis_th=d, fwd=w, delay=6, sf=sf))
               for sf in sf_list
               for f, c, d, w in itertools.product((0.3, 0.6, 1.0), (0.95, 1.5, 2.0),
                                                   (1.05, 1.5, 2.5), (False, True))]
    with Pool(os.cpu_count()) as pool:
        res = pool.map(job, cs_grid + mk_grid, chunksize=1)
        summary = {}
        for sf in sf_list:
            b = {}
            for kind in ('cs', 'mk'):
                rs = [r for r in res if r[0] == kind and r[1]['sf'] == sf]
                b[kind] = min(rs, key=lambda r: r[2]['train']['unmet_gwh'])
            p0 = dict(b['mk'][1]); p0['delay'] = 0
            b['mk0'] = pool.apply(job, (('mk', p0),))
            summary[str(sf)] = {k: v[1:] for k, v in b.items()}
    json.dump({'all': [r[1:] for r in res], 'best': summary},
              open(out_name, 'w'), indent=2, default=str)
    for sf, b in summary.items():
        print(f'=== Speicher x{sf}')
        for nm, (p, sc) in b.items():
            print(nm, p)
            for part in ('train', 'test'):
                print('   ', part, {k: round(v, 2) for k, v in sc[part].items()})


if __name__ == '__main__' and os.environ.get('TUNE_STORAGE'):
    tune([float(x) for x in os.environ['TUNE_STORAGE'].split(',')],
         ((1.5, 3.0, 10.0), (0.1, 0.2, 0.4)), 'tuning_s3_storage.json')
elif __name__ == '__main__':
    cs_grid = [('cs', dict(H=H, lam=l, target_winter=tw))
               for H, l, tw in itertools.product((24, 48), (1.5, 3.0, 10.0), (0.1, 0.2, 0.4))]
    mk_grid = [('mk', dict(imp_floor=f, charge_th=c, dis_th=d, fwd=w, delay=6))
               for f, c, d, w in itertools.product((0.3, 0.6, 1.0), (0.95, 1.5, 2.0),
                                                   (1.05, 1.5, 2.5), (False, True))]
    with Pool(os.cpu_count()) as pool:
        res = pool.map(job, cs_grid + mk_grid, chunksize=1)
    best = {}
    for kind in ('cs', 'mk'):
        rs = [r for r in res if r[0] == kind]
        best[kind] = min(rs, key=lambda r: r[2]['train']['unmet_gwh'])
    # Bester Markt zusätzlich ohne Preisverzögerung (Umweltbedingung, kein Tuningparameter)
    p0 = dict(best['mk'][1]); p0['delay'] = 0
    extra = job(('mk', p0))
    out = {'cs_all': [(r[1], r[2]) for r in res if r[0] == 'cs'],
           'mk_all': [(r[1], r[2]) for r in res if r[0] == 'mk'],
           'cs_best': best['cs'][1:], 'mk_best': best['mk'][1:], 'mk_best_delay0': extra[1:]}
    json.dump(out, open('tuning_s3.json', 'w'), indent=2, default=str)
    for nm, (p, sc) in (('Planer', best['cs'][1:]), ('Markt', best['mk'][1:]),
                        ('Markt 0h', extra[1:])):
        print(nm, p)
        for part in ('train', 'test'):
            print('   ', part, {k: round(v, 2) for k, v in sc[part].items()})
