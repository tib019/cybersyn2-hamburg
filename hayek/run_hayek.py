"""
run_hayek.py – Anreizproblem unter Planung und Markt (Stufe 4, echte Profile)
===========================================================================
Importiert die Stufe-4-Module unverändert und legt die Strategien darüber.

Planer-Seite (strategische Knoten lügen in ihren Meldungen an den Meta-Controller):
  - Bedarf übertreiben: gemeldeter Bedarf = echter Bedarf * (1 + M) + D * Last
  - Reserven verstecken: gemeldete Reserve und Speicherstand = echt * (1 - R)
  - Krisenmeldung aus dem übertriebenen Bedarf (um Pflichttransfers auszulösen)
  Gegenmittel (reine Planlogik, keine Preise):
  - naive: Meta-Controller glaubt jeder Meldung
  - audit: Zähler zeigen die echten Flüsse mit AUDIT_LAG Stunden Verzug; aus dem
           Verhältnis gemessen/gemeldet über AUDIT_WIN Stunden wird je Knoten ein
           Korrekturfaktor gebildet, mit dem Meldungen bereinigt werden; die
           Krisenfeststellung macht der Planer selbst aus bereinigten Werten
  - sanction: wie audit, zusätzlich verliert ein Knoten mit Vertrauen < TRUST_MIN
           den Anspruch auf Pflichttransfers
Markt-Seite (Marktmacht, reine Marktlogik):
  - strategische Knoten halten bei hohem Preis den Anteil K ihrer Erzeugung zurück
    und bieten nur (1 - K) ihrer Speicherreserve zum Handel an

Aufruf: python hayek/run_hayek.py [Speicherfaktoren ...]   (Standard: 0.01 0.001)
"""
import sys, json
from pathlib import Path
from collections import deque
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'stufe4'))
import _fair_market_s4 as H                                   # noqa: E402
from node_base import RegionalNode                            # noqa: E402
from meta_controller import CybersynMetaController, NODES     # noqa: E402
from forecast import make_forecasts                           # noqa: E402
from fetch_smard_regional import load_regional_data, apply_dunkelflaute  # noqa: E402

M, D, R = 0.30, 0.05, 0.50          # Lügen der Planer-Seite
K = 0.20                            # Zurückhaltung der Markt-Seite
AUDIT_LAG, AUDIT_WIN, TRUST_MIN = 24, 168, 0.85
# Knappes Netz: Importe von außerhalb der Region auf diesen Anteil senken, damit die
# Verteilung zwischen den Knoten (und damit Lügen) überhaupt ins Gewicht fällt
import os
IMPORT_FACTOR = float(os.environ.get('HAYEK_IMPORT_FACTOR', '1.0'))


# ─── Lügen ────────────────────────────────────────────────────────────────────
def lie(r, last, heat_demand):
    q = dict(r)
    q['need_elec'] = r['need_elec'] * (1 + M) + D * last
    q['need_heat'] = r['need_heat'] * (1 + M) + D * heat_demand
    q['elec_deficit'] = r['elec_deficit'] * (1 + M) + D * last
    q['heat_deficit'] = r['heat_deficit'] * (1 + M) + D * heat_demand
    for key in ('reserve_elec', 'reserve_heat', 'elec_storage', 'heat_storage',
                'elec_surplus', 'heat_surplus'):
        q[key] = r.get(key, 0.0) * (1 - R)
    q['_caps'] = {k: v * (1 - R) for k, v in r.get('_caps', {}).items()}
    ratio = (q['need_elec'] / max(last, 1e-3) * 0.6 + q['need_heat'] / max(heat_demand, 1e-3) * 0.4)
    q['in_crisis'] = ratio > 0.10
    return q


# ─── Planer mit Zählerprüfung ─────────────────────────────────────────────────
class AuditedMeta(CybersynMetaController):
    def __init__(self, sanction=False):
        super().__init__()
        self.sanction = sanction
        self.buf = {n: deque() for n in NODES}      # (gemeldet, gemessen) je Stunde
        self.trust = {n: 1.0 for n in NODES}
        self.corr = {n: {'need': 1.0, 'res': 1.0} for n in NODES}
        self.crisis_h = {n: 0 for n in NODES}
        self.detected = {n: 0 for n in NODES}

    def observe(self, n, rep, true):
        """Gemessene Werte werden erst nach AUDIT_LAG Stunden sichtbar."""
        self.buf[n].append((rep, true))
        if len(self.buf[n]) <= AUDIT_LAG:
            return
        win = list(self.buf[n])[-(AUDIT_WIN + AUDIT_LAG):-AUDIT_LAG]
        rn = sum(a['need_elec'] + a['need_heat'] for a, _ in win)
        tn = sum(b['need_elec'] + b['need_heat'] for _, b in win)
        rr = sum(a['reserve_elec'] + a['reserve_heat'] + a['elec_storage'] for a, _ in win)
        tr = sum(b['reserve_elec'] + b['reserve_heat'] + b['elec_storage'] for _, b in win)
        c_need = min(1.0, tn / rn) if rn > 1e-6 else 1.0
        c_res = max(1.0, tr / rr) if rr > 1e-6 else 1.0
        self.corr[n] = {'need': c_need, 'res': c_res}
        self.trust[n] = min(c_need, 1.0 / c_res)
        if self.trust[n] < TRUST_MIN:
            self.detected[n] += 1
        while len(self.buf[n]) > AUDIT_WIN + AUDIT_LAG:
            self.buf[n].popleft()

    def coordinate(self, ts, node_results):
        clean = {}
        for n, q in node_results.items():
            c = self.corr[n]
            z = dict(q)
            for key in ('need_elec', 'need_heat', 'elec_deficit', 'heat_deficit'):
                z[key] = q[key] * c['need']
            for key in ('reserve_elec', 'reserve_heat', 'elec_storage', 'heat_storage',
                        'elec_surplus', 'heat_surplus'):
                z[key] = q.get(key, 0.0) * c['res']
            z['_caps'] = {k: v * c['res'] for k, v in q.get('_caps', {}).items()}
            # Krisenfeststellung durch den Planer selbst (bereinigte Werte)
            ratio = (z['need_elec'] / max(q['_last'], 1e-3) * 0.6
                     + z['need_heat'] / max(q['_heat_demand'], 1e-3) * 0.4)
            self.crisis_h[n] = self.crisis_h[n] + 1 if ratio > 0.10 else 0
            z['in_crisis'] = self.crisis_h[n] >= 3
            if self.sanction and self.trust[n] < TRUST_MIN:
                z['in_crisis'] = False                     # kein Anspruch auf Pflichttransfers
            clean[n] = z
        return super().coordinate(ts, clean)


# ─── Markt mit Marktmacht ─────────────────────────────────────────────────────
class WithholdingNode(H.FairMarketNode):
    def step(self, t, ts, elec_prod, *args, **kw):
        if self.price_ratio > 1.0:                         # Knappheit: Angebot verknappen
            elec_prod = elec_prod * (1 - K)
        r = super().step(t, ts, elec_prod, *args, **kw)
        r['reserve_elec'] *= (1 - K); r['reserve_heat'] *= (1 - K)
        return r


# ─── Simulation ───────────────────────────────────────────────────────────────
def run(regions, side, strategic, variant, sf):
    cfgs = H.make_cfgs(sf)
    idx = regions['HH'].index
    T = len(idx)
    arr = {n: {c: regions[n][c].to_numpy(float)
               for c in ('erzeugung_gesamt', 'last', 'heat_supply', 'heat_demand')} for n in NODES}
    crisis = np.isin(idx.month, [11, 12, 1, 2])
    if side == 'plan':
        icap = {n: np.where(crisis, cfgs[n].import_cap_crisis, cfgs[n].import_cap_normal)
                for n in NODES}
        fc = make_forecasts(regions, cfgs, icap)
        nodes = {n: RegionalNode(cfgs[n]) for n in NODES}
        meta = CybersynMetaController() if variant == 'naive' else AuditedMeta(variant == 'sanction')
    else:
        fc = None
        nodes = {n: (WithholdingNode if n in strategic else H.FairMarketNode)(
                     cfgs[n], heat_price=True, pure=True) for n in NODES}
        if variant == 'strong':
            # stärkster Markt der Robustheitsprüfung: keine Verzögerung, Terminpreise, voller Import
            from forecast import make_price_forecasts
            fwd = make_price_forecasts(regions)
            for nd in nodes.values():
                nd.delay = 0; nd.imp_floor = 1.0
        meta = H.FairMarketMeta()
    pend = {n: {'transfer_in_elec': 0.0, 'transfer_in_heat': 0.0} for n in NODES}
    unmet_e = {n: np.zeros(T) for n in NODES}; unmet_h = {n: np.zeros(T) for n in NODES}
    for t in range(T):
        ts = idx[t]
        res = {}
        for n in NODES:
            a = arr[n]
            args = (a['erzeugung_gesamt'][t], a['last'][t], a['heat_supply'][t], a['heat_demand'][t],
                    crisis[t], pend[n]['transfer_in_elec'], pend[n]['transfer_in_heat'],
                    pend[n].get('storage_draw_elec', 0.0), pend[n].get('storage_draw_heat', 0.0))
            if side == 'plan':
                r = nodes[n].step(ts, *args, fc[n]['elec_short'][t], fc[n]['heat_short'][t])
            elif variant == 'strong':
                r = nodes[n].step(t, ts, *args, fwd[n]['fwd_elec'][t], fwd[n]['fwd_heat'][t])
            else:
                r = nodes[n].step(t, ts, *args)
            r['elec_surplus'] = nodes[n].last_elec_surplus
            r['elec_deficit'] = nodes[n].last_elec_deficit
            r['heat_surplus'] = nodes[n].last_heat_surplus
            r['heat_deficit'] = nodes[n].last_heat_deficit
            unmet_e[n][t] = r['elec_deficit'] + (a['last'][t] - r['elec_demand'])
            unmet_h[n][t] = r['heat_deficit'] + (a['heat_demand'][t] - r['heat_demand'])
            r.setdefault('need_elec', r['elec_deficit']); r.setdefault('need_heat', r['heat_deficit'])
            r.setdefault('reserve_elec', 0.0); r.setdefault('reserve_heat', 0.0)
            r['_last'], r['_heat_demand'] = a['last'][t], a['heat_demand'][t]
            q = lie(r, a['last'][t], a['heat_demand'][t]) if (side == 'plan' and n in strategic) else r
            q['_last'], q['_heat_demand'] = a['last'][t], a['heat_demand'][t]
            if isinstance(meta, AuditedMeta):
                meta.observe(n, q, r)
            res[n] = q
        if side == 'plan':
            pend, _ = meta.coordinate(ts, res)
        else:
            pend, _ = meta.coordinate(ts, res, {n: nodes[n].price_ratio for n in NODES})
    tot_e = sum(arr[n]['last'].sum() for n in NODES)
    tot_h = sum(arr[n]['heat_demand'].sum() for n in NODES)
    out = {
        'elec_sr': (1 - sum(unmet_e[n].sum() for n in NODES) / tot_e) * 100,
        'heat_sr': (1 - sum(unmet_h[n].sum() for n in NODES) / tot_h) * 100,
        'unmet_gwh': float(sum(unmet_e[n].sum() + unmet_h[n].sum() for n in NODES)),
        'unmet_by_node': {n: float(unmet_e[n].sum() + unmet_h[n].sum()) for n in NODES},
        'hourly_unmet_e': sum(unmet_e[n] for n in NODES).tolist(),
        'hourly_unmet_h': sum(unmet_h[n] for n in NODES).tolist(),
    }
    if hasattr(meta, 'solidarity_index'):
        out['solidarity_index'] = meta.solidarity_index
    if isinstance(meta, AuditedMeta):
        out['trust_final'] = {n: round(meta.trust[n], 3) for n in NODES}
        out['detected_hours'] = dict(meta.detected)
    return out


SETS = {'0': (), '1': ('HH',), '2': ('HH', 'SH'), '3': ('HH', 'SH', 'NDS')}


def load_real():
    cached = json.loads((ROOT / 'stufe4' / 'cache' / 'real_regional_2022_2023.json').read_text())
    base = {n: pd.DataFrame(d).set_index('datetime').rename(lambda x: pd.Timestamp(x), axis='index')
            for n, d in cached.items()}
    synth = load_regional_data()
    for n in NODES:
        H.IMPORT_SCALE[n] = base[n]['last'].mean() / synth[n]['last'].mean() * IMPORT_FACTOR
    return base


if __name__ == '__main__':
    sfs = [float(x) for x in sys.argv[1:]] or [0.01, 0.001]
    regions = apply_dunkelflaute(load_real())
    allres = {}
    for sf in sfs:
        for k, strat in SETS.items():
            jobs = [('plan', v) for v in ('naive', 'audit', 'sanction')] + [('market', 'power')]
            for side, variant in jobs:
                r = run(regions, side, strat, variant, sf)
                key = f'sf{sf}|lie{k}|{side}|{variant}'
                allres[key] = r
                extra = (f"  SI {r['solidarity_index']:.2f}" if 'solidarity_index' in r else '') + \
                        (f"  Vertrauen {r['trust_final']}" if 'trust_final' in r else '')
                print(f"{key:<32} Strom {r['elec_sr']:6.2f}%  Wärme {r['heat_sr']:6.2f}%  "
                      f"ungedeckt {r['unmet_gwh']:8.1f} GWh  je Knoten "
                      f"{ {n: round(v) for n, v in r['unmet_by_node'].items()} }{extra}", flush=True)
    tag = '' if IMPORT_FACTOR == 1.0 else f'_import{IMPORT_FACTOR}'
    (Path(__file__).parent / f'results_hayek{tag}.json').write_text(json.dumps(allres, indent=2))
