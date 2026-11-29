"""
run_netlp.py – Hayek-Test mit dem Netz-LP als Planer
====================================================
Planer = network_lp.NetLP auf gemeldeten Daten. Strategische Knoten melden
Strom- und Wärmebedarf um den Faktor (1 + M + D) zu hoch und ihre Speicherstände
um R zu niedrig (wie run_hayek.py). Varianten:
  naive : Planer rechnet mit den Meldungen
  audit : Zähler zeigen mit AUDIT_LAG Stunden Verzug die echten Werte; aus dem
          Verhältnis gemessen/gemeldet über AUDIT_WIN Stunden bereinigt der Planer
          die Meldungen jedes Knotens
Markt-Ergebnisse stammen aus run_hayek.py (unverändert).

Aufruf: HAYEK_IMPORT_FACTOR=0.3 python hayek/run_netlp.py SF LIE VARIANT [SF LIE VARIANT ...]
        z. B. 0.001 0 naive 0.001 1 naive 0.001 1 audit
"""
import sys, os, json
from pathlib import Path
from collections import deque
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_hayek as RH                                   # noqa: E402  (setzt Pfade, lädt Stufe 4)
from network_lp import NetLP, execute, NODES, WINTER    # noqa: E402
from fetch_smard_regional import apply_dunkelflaute    # noqa: E402

M, D, R = RH.M, RH.D, RH.R
AUDIT_LAG, AUDIT_WIN = RH.AUDIT_LAG, RH.AUDIT_WIN


def simulate(regions, strategic, variant, sf, H=24):
    cfgs = RH.H.make_cfgs(sf)
    idx = regions['HH'].index; T = len(idx)
    months = idx.month.values
    crisis = np.isin(months, [11, 12, 1, 2]); winter = np.isin(months, WINTER)
    act = {n: {'P': regions[n]['erzeugung_gesamt'].to_numpy(float),
               'L': regions[n]['last'].to_numpy(float),
               'HS': regions[n]['heat_supply'].to_numpy(float),
               'HD': regions[n]['heat_demand'].to_numpy(float)} for n in NODES}
    lie = {n: (1 + M + D) if n in strategic else 1.0 for n in NODES}
    rep = {n: {'P': act[n]['P'], 'L': act[n]['L'] * lie[n], 'HS': act[n]['HS'],
               'HD': act[n]['HD'] * lie[n]} for n in NODES}
    icap = {n: np.where(crisis, cfgs[n].import_cap_crisis, cfgs[n].import_cap_normal) for n in NODES}
    lp = NetLP(cfgs, H=H)
    soc = {n: cfgs[n].elec_storage_cap * 0.5 for n in NODES}
    hsoc = {n: cfgs[n].heat_storage_cap * 0.5 for n in NODES}
    hist = {n: deque() for n in NODES}
    corr = {n: {'dem': 1.0, 'soc': 1.0} for n in NODES}
    unmet = {n: np.zeros(T) for n in NODES}; ue_h = np.zeros(T); uh_h = np.zeros(T)
    for t in range(T):
        rep_soc = {n: soc[n] * ((1 - R) if n in strategic else 1.0) for n in NODES}
        rep_hsoc = {n: hsoc[n] * ((1 - R) if n in strategic else 1.0) for n in NODES}
        if variant == 'audit':
            for n in NODES:
                hist[n].append((rep[n]['L'][t] + rep[n]['HD'][t], act[n]['L'][t] + act[n]['HD'][t],
                                rep_soc[n] + rep_hsoc[n], soc[n] + hsoc[n]))
                if len(hist[n]) > AUDIT_LAG:
                    win = list(hist[n])[-(AUDIT_WIN + AUDIT_LAG):-AUDIT_LAG]
                    rd = sum(w[0] for w in win); td = sum(w[1] for w in win)
                    rs = sum(w[2] for w in win); ts_ = sum(w[3] for w in win)
                    corr[n] = {'dem': td / rd if rd > 1e-9 else 1.0,
                               'soc': ts_ / rs if rs > 1e-9 else 1.0}
                while len(hist[n]) > AUDIT_WIN + AUDIT_LAG:
                    hist[n].popleft()
            use = {n: {'P': rep[n]['P'], 'L': rep[n]['L'] * corr[n]['dem'], 'HS': rep[n]['HS'],
                       'HD': rep[n]['HD'] * corr[n]['dem']} for n in NODES}
            s_in = {n: min(rep_soc[n] * corr[n]['soc'], cfgs[n].elec_storage_cap) for n in NODES}
            h_in = {n: min(rep_hsoc[n] * corr[n]['soc'], cfgs[n].heat_storage_cap) for n in NODES}
        else:
            use, s_in, h_in = rep, rep_soc, rep_hsoc
        plan = lp.plan(t, months, use, icap, s_in, h_in)
        for n in NODES:
            a = act[n]
            soc[n], hsoc[n], ue, uh = execute(plan, n, cfgs[n], a['P'][t], a['L'][t], a['HS'][t],
                                              a['HD'][t], icap[n][t], winter[t], soc[n], hsoc[n])
            unmet[n][t] = ue + uh; ue_h[t] += ue; uh_h[t] += uh
    return {'unmet_gwh': float(sum(unmet[n].sum() for n in NODES)),
            'unmet_by_node': {n: float(unmet[n].sum()) for n in NODES},
            'hourly_unmet_e': ue_h.tolist(), 'hourly_unmet_h': uh_h.tolist(),
            'elec_heat_demand_gwh': float(sum(act[n]['L'].sum() + act[n]['HD'].sum() for n in NODES))}


if __name__ == '__main__':
    a = sys.argv[1:]
    regions = apply_dunkelflaute(RH.load_real())
    out_path = HERE / f'results_netlp_import{RH.IMPORT_FACTOR}{os.environ.get("HAYEK_OUT", "")}.json'
    allres = json.loads(out_path.read_text()) if out_path.exists() else {}
    for i in range(0, len(a), 3):
        sf, lie, variant = float(a[i]), a[i + 1], a[i + 2]
        r = simulate(regions, RH.SETS[lie], variant, sf)
        key = f'sf{sf}|lie{lie}|netlp|{variant}'
        allres[key] = r
        print(key, round(r['unmet_gwh'], 1), {n: round(v) for n, v in r['unmet_by_node'].items()}, flush=True)
        out_path.write_text(json.dumps(allres, indent=2))
