"""Physik für den Gesamttest: stündliche Fehlmengen von Netz-LP und Markt (ehrlich, Import x0,3)."""
import sys, os, json, importlib
from pathlib import Path
from multiprocessing import Pool
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))


def job(args):
    side, sf, strict = args
    os.environ['HAYEK_P2H_STRICT'] = '1' if strict else '0'
    import run_hayek as RH
    import network_lp; importlib.reload(network_lp)
    import run_netlp; importlib.reload(run_netlp)
    from fetch_smard_regional import apply_dunkelflaute
    reg = apply_dunkelflaute(RH.load_real())
    r = run_netlp.simulate(reg, (), 'naive', sf) if side == 'plan' else RH.run(reg, 'market', (), 'power', sf)
    key = f'{side}|sf{sf}|' + ('strict' if strict else 'frei')
    print(key, round(sum(r['hourly_unmet_e'])), round(sum(r['hourly_unmet_h'])), flush=True)
    return key, {'e': r['hourly_unmet_e'], 'h': r['hourly_unmet_h']}


if __name__ == '__main__':
    jobs = [('plan', sf, st) for sf in (0.001, 0.01) for st in (False, True)] + \
           [('market', sf, False) for sf in (0.001, 0.01)]
    with Pool(2) as p:
        res = dict(p.map(job, jobs, chunksize=1))
    (HERE / 'gesamt_physik.json').write_text(json.dumps(res))
