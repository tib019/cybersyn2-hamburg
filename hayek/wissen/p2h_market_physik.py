"""Letzter Test: Netz-LP mit marktgleicher P2H-Regel, stündliche Fehlmengen (ehrlich, Import x0,3)."""
import sys, os, json
from pathlib import Path
from multiprocessing import Pool
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ['HAYEK_P2H_MODE'] = 'market'


def job(sf):
    import run_hayek as RH, run_netlp
    from fetch_smard_regional import apply_dunkelflaute
    r = run_netlp.simulate(apply_dunkelflaute(RH.load_real()), (), 'naive', sf)
    print(sf, round(sum(r['hourly_unmet_e'])), round(sum(r['hourly_unmet_h'])), flush=True)
    return f'plan|sf{sf}|markt', {'e': r['hourly_unmet_e'], 'h': r['hourly_unmet_h']}


if __name__ == '__main__':
    with Pool(2) as p:
        res = dict(p.map(job, [0.001, 0.01]))
    (HERE / 'p2h_market_physik.json').write_text(json.dumps(res))
