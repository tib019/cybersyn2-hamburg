"""Gegenprobe W12: stündliche Fehlmengen des stärksten Markts (ehrlich, Import x0,3)."""
import sys, json
from pathlib import Path
from multiprocessing import Pool
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))


def job(sf):
    import run_hayek as RH
    from fetch_smard_regional import apply_dunkelflaute
    r = RH.run(apply_dunkelflaute(RH.load_real()), 'market', (), 'strong', sf)
    print(sf, round(sum(r['hourly_unmet_e'])), round(sum(r['hourly_unmet_h'])), flush=True)
    return f'market|sf{sf}|strong', {'e': r['hourly_unmet_e'], 'h': r['hourly_unmet_h']}


if __name__ == '__main__':
    with Pool(2) as p:
        res = dict(p.map(job, [0.001, 0.01]))
    (HERE / 'strong_physik.json').write_text(json.dumps(res))
