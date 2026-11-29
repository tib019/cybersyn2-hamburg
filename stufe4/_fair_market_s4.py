"""
_fair_market_s4.py – Fairer Marktvergleich für Stufe 4 (Norddeutschland)
=======================================================================
Gleiche Hardware wie Cybersyn (Speicher, P2H, 1,5x-Notfallimport,
Leitungskapazitäten, gleicher Transferanteil), aber preisgesteuert.
Unterschied zu Cybersyn ist AUSSCHLIESSLICH die Steuerungslogik.

Befund aus dem Original-Harness: Im Repo-Marktmodus laufen die Knoten mit
dem Cybersyn-Knotenregler (RegionalNode). Nur der Meta-Controller ist
"Markt". Dieser Harness ersetzt deshalb beide Ebenen:

  FairMarketNode – Preis mit 6h Verzögerung (wie Stufe 3)
    - Erzeugung: preisreaktiv, gleiche Obergrenze wie MPC (x1,20)
    - Import: deckt Fehlmengen bis zur Normal-Kapazität (Regelenergie);
              Modus pure_*: nur preisgetrieben (Juli-Regel), ohne Mengenregel,
              1,5x-Notfallkapazität nur preisgetriggert (Winter, Preis > 1,3)
    - P2H: läuft nur bei niedrigem Strompreis (< 0,9)
    - Speicher: lädt bei Überschuss, entlädt bei hohem Preis (> 1,0)
                oder bei akuter Knappheit (> 30 % Fehlmenge)
    - keine saisonale Reserve, kein Algedonic-Lastabwurf
  FairMarketMeta – Transfer, wenn der (verzögerte) Preis im Defizitknoten
    über dem des Überschussknotens liegt; bis 80 % des Überschusses
    (= Cybersyn-Pflichtanteil), gleiche Leitungskapazitäten.

Zusätzlich wird die Versorgungsrate gegen die ROHE Last gerechnet
(abgeworfene Last zählt als Defizit), weil das Original-Metrik den
Algedonic-Lastabwurf aus dem Nenner herausrechnet.
"""
import sys, json
import numpy as np
import pandas as pd

import node_base, meta_controller
node_base.NODES = meta_controller.NODES          # fehlender Export im Repo
from node_base import (RegionalNode, NodeConfig, P2H_EFFICIENCY, P2H_MAX_GWH_H,
                       WINTER_MONTHS)
from meta_controller import (CybersynMetaController, MarketMetaController,
                             CAPACITY, NODES)
from fetch_smard_regional import (load_regional_data, apply_dunkelflaute,
                                  apply_node_collapse, apply_sturmproduktion)

PRICE_DELAY = 6


# ─── Fairer Marktknoten ──────────────────────────────────────────────────────
class FairMarketNode:
    def __init__(self, cfg: NodeConfig, heat_price=False, pure=False):
        self.cfg = cfg
        # pure=True: ausschließlich Preislogik, keine Notfallregeln
        #   (kein mengengesteuerter Import, keine Knappheits-Entladung)
        self.pure = pure
        self.delay = PRICE_DELAY
        self.imp_floor = 0.3
        self.heat_price = heat_price
        self.hist_hs, self.hist_hd = [], []
        self.elec_storage = cfg.elec_storage_cap * 0.50
        self.heat_storage = cfg.heat_storage_cap * 0.50
        self.hist_supply, self.hist_demand = [], []
        self.price_ratio = 1.0
        self.last_elec_surplus = self.last_elec_deficit = 0.0
        self.last_heat_surplus = self.last_heat_deficit = 0.0
        self.in_crisis = False

    def _price(self, t, prod, demand):
        td = t - self.delay
        if 0 <= td < len(self.hist_supply):
            ps, pd_ = self.hist_supply[td], self.hist_demand[td]
        else:
            ps, pd_ = prod, demand
        return float(np.clip(pd_ / max(ps, 1e-3), 0.2, 5.0))

    def step(self, t, ts, elec_prod, elec_demand, heat_supply, heat_demand,
             is_crisis_period, transfer_in_elec=0.0, transfer_in_heat=0.0,
             storage_draw_elec=0.0, storage_draw_heat=0.0, fwd_elec=None, fwd_heat=None):
        cfg = self.cfg
        # fwd_*: Terminpreis-Prognose (Mittel über die nächsten 24 h), gleiche Prognose-
        # qualität wie Cybersyn, aber nur als Preis nutzbar (Day-ahead-Logik)
        has_fwd = fwd_elec is not None
        self.elec_storage -= min(storage_draw_elec, self.elec_storage)   # verkaufte Speicherenergie
        self.heat_storage -= min(storage_draw_heat, self.heat_storage)
        month = ts.month
        pr = self._price(t, elec_prod, elec_demand)
        self.price_ratio = pr
        self.hist_supply.append(elec_prod); self.hist_demand.append(elec_demand)
        td = t - self.delay
        hpr = (float(np.clip(self.hist_hd[td] / max(self.hist_hs[td], 1e-3), 0.2, 5.0))
               if 0 <= td < len(self.hist_hd) else heat_demand / max(heat_supply, 1e-3))
        self.hist_hs.append(heat_supply); self.hist_hd.append(heat_demand)

        import_cap = cfg.import_cap_crisis if is_crisis_period else cfg.import_cap_normal

        # Erzeugung: preisreaktiv, gleiche Obergrenze wie MPC
        p_adj = elec_prod * float(np.clip(1.0 + 0.3 * (pr - 1.0), 0.70, 1.20))

        # Import: Regelenergie bis Normalkapazität, Notfall nur preisgetriggert
        raw_def = max(0.0, elec_demand - p_adj - transfer_in_elec)
        pr_imp = max(pr, fwd_elec) if has_fwd else pr     # Importverträge auf Terminpreis
        eff_cap = import_cap * (1.5 if (month in WINTER_MONTHS and pr_imp > 1.30) else 1.0)
        if self.pure:
            # Import nur nach Preis; Untergrenze imp_floor (Standard 0,3 wie Juli-Harness)
            f0 = self.imp_floor
            imp_factor = min(1.0, f0 + (pr_imp - 1.0) * 0.5) if pr_imp > 1.0 else f0
            elec_import = min(raw_def * imp_factor, eff_cap)
        else:
            elec_import = min(raw_def, eff_cap)
        if has_fwd and fwd_elec > pr * 1.05 and self.elec_storage < cfg.elec_storage_cap:
            # Arbitrage: Terminpreis über aktuellem Preis -> jetzt zukaufen und einspeichern
            spread = min(1.0, fwd_elec - pr)
            pre = min(eff_cap - elec_import, cfg.elec_storage_rate,
                      cfg.elec_storage_cap - self.elec_storage) * spread
            elec_import += max(0.0, pre)
        elec_avail = p_adj + elec_import + transfer_in_elec

        # P2H: nur bei billigem Strom
        elec_bal = elec_avail - elec_demand
        heat_def_raw = max(0.0, heat_demand - heat_supply - transfer_in_heat)
        p2h = 0.0
        if pr < 0.90 and elec_bal > 0:
            room = cfg.heat_storage_cap - self.heat_storage + heat_def_raw
            p2h = max(0.0, min(elec_bal, P2H_MAX_GWH_H, room / P2H_EFFICIENCY))
        elif self.heat_price and hpr > pr / P2H_EFFICIENCY and heat_def_raw > 0:
            # Wärmepreis (verzögert) über Strompreis: P2H kauft Strom zu,
            # auch aus Import, bis zur gleichen Grenze wie der MPC (import_cap*0.3)
            p2h = min(heat_def_raw / P2H_EFFICIENCY, P2H_MAX_GWH_H,
                      max(elec_bal, 0.0) + max(0.0, eff_cap - elec_import) * 0.3
                      if elec_bal <= 0 else max(elec_bal, 0.0) + import_cap * 0.3)
            extra = max(0.0, p2h - max(elec_bal, 0.0))
            extra = min(extra, max(0.0, eff_cap - elec_import))
            elec_import += extra; elec_avail += extra; elec_bal += extra
            p2h = min(p2h, max(elec_bal, 0.0))
        if (has_fwd and fwd_heat is not None and fwd_heat > pr / P2H_EFFICIENCY * 1.05
                and self.heat_storage < cfg.heat_storage_cap):
            # Wärme-Arbitrage: erwarteter Wärmepreis über Strompreis -> P2H füllt Wärmespeicher
            spread = min(1.0, fwd_heat - pr / P2H_EFFICIENCY)
            room = min(cfg.heat_storage_rate, cfg.heat_storage_cap - self.heat_storage) / P2H_EFFICIENCY
            p2h_pre = min(P2H_MAX_GWH_H - p2h, room) * spread
            extra = min(max(0.0, p2h_pre - max(elec_bal - p2h, 0.0)), max(0.0, eff_cap - elec_import))
            elec_import += extra; elec_avail += extra; elec_bal += extra
            p2h += max(0.0, min(p2h_pre, max(elec_bal - p2h, 0.0)))
        elec_bal -= p2h

        # Stromspeicher
        if elec_bal >= 0:
            charge = min(elec_bal, cfg.elec_storage_rate,
                         cfg.elec_storage_cap - self.elec_storage)
            self.elec_storage += charge
            elec_curtail = elec_bal - charge
            elec_supply = elec_demand
            elec_surplus = elec_curtail
        else:
            need = -elec_bal
            scarcity = need / max(elec_demand, 1e-3)
            hold = has_fwd and fwd_elec > pr * 1.10       # später teurer -> Speicher halten
            if (pr > 1.0 and not hold) or (scarcity > 0.30 and not self.pure):
                discharge = min(need, cfg.elec_storage_rate, self.elec_storage)
            else:
                discharge = 0.0
            self.elec_storage -= discharge
            elec_supply = elec_avail - p2h + discharge
            elec_curtail = 0.0
            elec_surplus = 0.0
        elec_deficit = max(0.0, elec_demand - elec_supply)

        # Wärme
        heat_total = heat_supply + p2h * P2H_EFFICIENCY + transfer_in_heat
        hb = heat_total - heat_demand
        if hb >= 0:
            hc = min(hb, cfg.heat_storage_rate, cfg.heat_storage_cap - self.heat_storage)
            self.heat_storage += hc
            heat_curtail = hb - hc
            heat_out = heat_demand
            heat_surplus = heat_curtail
        else:
            hd = min(-hb, cfg.heat_storage_rate, self.heat_storage)
            self.heat_storage -= hd
            heat_out = heat_total + hd
            heat_curtail = heat_surplus = 0.0
        heat_deficit = max(0.0, heat_demand - heat_out)

        self.last_elec_surplus, self.last_elec_deficit = elec_surplus, elec_deficit
        self.last_heat_surplus, self.last_heat_deficit = heat_surplus, heat_deficit
        return {
            'elec_supply': elec_supply, 'elec_demand': elec_demand,
            'elec_deficit': elec_deficit, 'elec_curtail': elec_curtail,
            'elec_import': elec_import, 'elec_surplus': elec_surplus,
            'elec_storage': self.elec_storage,
            'heat_supply': heat_out, 'heat_demand': heat_demand,
            'heat_deficit': heat_deficit, 'heat_curtail': heat_curtail,
            'heat_surplus': heat_surplus, 'heat_storage': self.heat_storage,
            'p2h': p2h, 'alg_active': False, 'in_crisis': False,
            'need_elec': elec_deficit, 'need_heat': heat_deficit,
            'reserve_elec': max(0.0, min(cfg.elec_storage_rate,
                                         self.elec_storage - 0.20 * cfg.elec_storage_cap)),
            'reserve_heat': max(0.0, min(cfg.heat_storage_rate,
                                         self.heat_storage - 0.20 * cfg.heat_storage_cap)),
        }


# ─── Variante: Cybersyn mit korrigiertem Algedonic-Check ─────────────────────
# Im Original prüft der Algedonic Channel das Wärmedefizit, ohne die eigene
# P2H-Kapazität mitzuzählen, und wirft deshalb Wärmelast ab, die P2H decken könnte.
import inspect, textwrap
_src = textwrap.dedent(inspect.getsource(RegionalNode.step))
_old = "heat_max = heat_supply + self.heat_storage * 0.1 + transfer_in_heat"
if _old in _src:   # nur nötig, solange node_base.py den Fix noch nicht enthält
    _src = _src.replace(_old, "heat_max = heat_supply + self.heat_storage * 0.1 + transfer_in_heat + "
                    "min(P2H_MAX_GWH_H, import_cap * 0.3) * P2H_EFFICIENCY")
_ns = dict(vars(node_base))
exec(_src, _ns)
class RegionalNodeFixed(RegionalNode):
    step = _ns['step']


# ─── Fairer Markt-Meta-Controller ────────────────────────────────────────────
class FairMarketMeta:
    """Handel bei Preisspreizung, aus Überschuss UND Speicherreserve (wie die
    Cybersyn-Pflichtrunde), bis 80 %, gleiche Leitungen – nur preisgesteuert."""
    def __init__(self, share=0.80, spread=0.05):
        self.share, self.spread = share, spread
        self.total_transfers = []

    def coordinate(self, ts, res, prices):
        es = {n: res[n]['elec_surplus'] for n in NODES}
        hs = {n: res[n]['heat_surplus'] for n in NODES}
        re_ = {n: res[n].get('reserve_elec', 0.0) for n in NODES}
        rh = {n: res[n].get('reserve_heat', 0.0) for n in NODES}
        ed = {n: res[n]['elec_deficit'] for n in NODES}
        hdf = {n: res[n]['heat_deficit'] for n in NODES}
        tr = {n: {'elec': 0.0, 'heat': 0.0} for n in NODES}
        dr = {n: {'elec': 0.0, 'heat': 0.0} for n in NODES}
        load = {k: 0.0 for k in CAPACITY}
        for d in sorted(NODES, key=lambda n: prices[n], reverse=True):
            e_need, h_need = ed[d], hdf[d]
            if e_need <= 1e-3 and h_need <= 1e-3:
                continue
            for s_ in sorted(NODES, key=lambda n: prices[n]):
                if s_ == d or (s_, d) not in CAPACITY:
                    continue
                if prices[d] - prices[s_] < self.spread:      # kein Preisanreiz
                    continue
                rem = CAPACITY[(s_, d)] - load[(s_, d)]
                if rem <= 1e-3:
                    continue
                e1 = min(es[s_] * self.share, e_need, rem)
                e2 = min(re_[s_] * self.share, e_need - e1, rem - e1)
                rc = rem - e1 - e2
                h1 = min(hs[s_] * self.share, h_need, rc)
                h2 = min(rh[s_] * self.share, h_need - h1, rc - h1)
                e, h = e1 + e2, h1 + h2
                if e > 1e-3 or h > 1e-3:
                    tr[d]['elec'] += e; tr[d]['heat'] += h
                    es[s_] -= e1; hs[s_] -= h1; re_[s_] -= e2; rh[s_] -= h2
                    dr[s_]['elec'] += e2; dr[s_]['heat'] += h2
                    load[(s_, d)] += e + h
                    e_need -= e; h_need -= h
                    self.total_transfers.append(e + h)
        return ({n: {'transfer_in_elec': tr[n]['elec'], 'transfer_in_heat': tr[n]['heat'],
                     'storage_draw_elec': dr[n]['elec'], 'storage_draw_heat': dr[n]['heat']}
                 for n in NODES}, load)


# ─── Knoten bauen (Speicher skalierbar für Sensitivität) ─────────────────────
IMPORT_SCALE = {'HH': 1.0, 'SH': 1.0, 'NDS': 1.0}

def make_cfgs(storage_factor=1.0):
    base = {
        'HH':  dict(name='Hamburg', elec_storage_cap=965.0, elec_storage_rate=96.5,
                    heat_storage_cap=200.0, heat_storage_rate=20.0,
                    import_cap_normal=1.0, import_cap_crisis=0.4,
                    scale_factor=0.026, has_ev=True, ev_capacity_gwh=0.270),
        'SH':  dict(name='Schleswig-Holstein', elec_storage_cap=1200.0, elec_storage_rate=120.0,
                    heat_storage_cap=280.0, heat_storage_rate=28.0,
                    import_cap_normal=0.8, import_cap_crisis=0.3, scale_factor=0.125),
        'NDS': dict(name='Niedersachsen', elec_storage_cap=2000.0, elec_storage_rate=200.0,
                    heat_storage_cap=450.0, heat_storage_rate=45.0,
                    import_cap_normal=1.5, import_cap_crisis=0.6, scale_factor=0.118),
    }
    out = {}
    for n, c in base.items():
        c = dict(c)
        for k in ('elec_storage_cap', 'elec_storage_rate',
                  'heat_storage_cap', 'heat_storage_rate'):
            c[k] *= storage_factor
        c['import_cap_normal'] *= IMPORT_SCALE[n]
        c['import_cap_crisis'] *= IMPORT_SCALE[n]
        out[n] = NodeConfig(**c)
    return out


# ─── Simulation ──────────────────────────────────────────────────────────────
def run(regions, mode, storage_factor=1.0):
    cfgs = make_cfgs(storage_factor)
    fc = None
    fwd = None
    if mode.startswith('cybersyn_fc'):
        from forecast import make_forecasts
        crisis_ = np.isin(regions['HH'].index.month, [11, 12, 1, 2])
        icap = {n: np.where(crisis_, cfgs[n].import_cap_crisis, cfgs[n].import_cap_normal)
                for n in NODES}
        sg = 0.40 if mode.endswith('_x2') else None
        sl = 0.10 if mode.endswith('_x2') else None
        fc = make_forecasts(regions, cfgs, icap, sigma_gen=sg, sigma_load=sl)
        nodes = {n: RegionalNode(cfgs[n]) for n in NODES}
        meta = CybersynMetaController()
    elif mode == 'cybersyn':
        nodes = {n: RegionalNode(cfgs[n]) for n in NODES}
        meta = CybersynMetaController()
    elif mode == 'cybersyn_fix':
        nodes = {n: RegionalNodeFixed(cfgs[n]) for n in NODES}
        meta = CybersynMetaController()
    elif mode == 'market_orig':            # Repo-Markt: Cybersyn-Knoten + 40%-Meta
        nodes = {n: RegionalNode(cfgs[n]) for n in NODES}
        meta = MarketMetaController()
    else:                                  # fairer Markt
        nodes = {n: FairMarketNode(cfgs[n], heat_price='_hp' in mode,
                                   pure=mode.startswith('pure'))
                 for n in NODES}
        for part in mode.split('_'):
            if part.startswith('d') and part[1:].isdigit():      # _d3 = 3 h Preisverzögerung
                for nd in nodes.values():
                    nd.delay = int(part[1:])
            if part.startswith('imp') and part[3:].isdigit():    # _imp60 = Importuntergrenze 0,6
                for nd in nodes.values():
                    nd.imp_floor = int(part[3:]) / 100
        if '_fc' in mode:
            from forecast import make_price_forecasts
            fwd = make_price_forecasts(regions)
        meta = FairMarketMeta()

    idx = regions['HH'].index
    arr = {n: {c: regions[n][c].to_numpy(float)
               for c in ('erzeugung_gesamt', 'last', 'heat_supply', 'heat_demand')}
           for n in NODES}
    crisis = np.isin(idx.month, [11, 12, 1, 2])
    pend = {n: {'transfer_in_elec': 0.0, 'transfer_in_heat': 0.0} for n in NODES}
    T = len(idx)
    out = {n: {k: np.zeros(T) for k in ('ed_raw', 'ed', 'edef', 'hd_raw', 'hd', 'hdef')}
           for n in NODES}
    for t in range(T):
        ts = idx[t]
        res = {}
        for n in NODES:
            a = arr[n]
            args = (a['erzeugung_gesamt'][t], a['last'][t], a['heat_supply'][t],
                    a['heat_demand'][t], crisis[t],
                    pend[n]['transfer_in_elec'], pend[n]['transfer_in_heat'],
                    pend[n].get('storage_draw_elec', 0.0), pend[n].get('storage_draw_heat', 0.0))
            if fc is not None:
                r = nodes[n].step(ts, *args, fc[n]['elec_short'][t], fc[n]['heat_short'][t])
            elif isinstance(nodes[n], RegionalNode):
                r = nodes[n].step(ts, *args)
            elif fwd is not None:
                r = nodes[n].step(t, ts, *args, fwd[n]['fwd_elec'][t], fwd[n]['fwd_heat'][t])
            else:
                r = nodes[n].step(t, ts, *args)
            r['elec_surplus'] = nodes[n].last_elec_surplus
            r['elec_deficit'] = nodes[n].last_elec_deficit
            r['heat_surplus'] = nodes[n].last_heat_surplus
            r['heat_deficit'] = nodes[n].last_heat_deficit
            res[n] = r
            o = out[n]
            o['ed_raw'][t] = a['last'][t]; o['ed'][t] = r['elec_demand']
            o['edef'][t] = r['elec_deficit']
            o['hd_raw'][t] = a['heat_demand'][t]; o['hd'][t] = r['heat_demand']
            o['hdef'][t] = r['heat_deficit']
        if not isinstance(meta, (CybersynMetaController, MarketMetaController)):
            pend, _ = meta.coordinate(ts, res, {n: nodes[n].price_ratio for n in NODES})
        else:
            pend, _ = meta.coordinate(ts, res)
    return out, meta


def metrics(out, meta, mask):
    def sr(dem, dfc, m=None):
        D = sum((out[n][dem] if m is None else out[n][dem][m]).sum() for n in NODES)
        F = sum((out[n][dfc] if m is None else out[n][dfc][m]).sum() for n in NODES)
        return (1 - F / max(D, 1e-9)) * 100

    def sr_raw(dem_raw, dem, dfc, m=None):
        # Defizit gegen Rohlast: Fehlmenge + abgeworfene Last
        sel = (lambda x: x) if m is None else (lambda x: x[m])
        D = sum(sel(out[n][dem_raw]).sum() for n in NODES)
        F = sum((sel(out[n][dfc]) + sel(out[n][dem_raw]) - sel(out[n][dem])).sum()
                for n in NODES)
        return (1 - F / max(D, 1e-9)) * 100

    res = {
        'elec_sr_raw': sr_raw('ed_raw', 'ed', 'edef'),
        'heat_sr_raw': sr_raw('hd_raw', 'hd', 'hdef'),
        'stress_elec_sr_raw': sr_raw('ed_raw', 'ed', 'edef', mask),
        'stress_heat_sr_raw': sr_raw('hd_raw', 'hd', 'hdef', mask),
        'elec_sr_repo_metric': sr('ed', 'edef'),
        'elec_def_gwh': sum(out[n]['edef'].sum() for n in NODES),
        'elec_shed_gwh': sum((out[n]['ed_raw'] - out[n]['ed']).sum() for n in NODES),
        'heat_shed_gwh': sum((out[n]['hd_raw'] - out[n]['hd']).sum() for n in NODES),
        'heat_def_gwh': sum(out[n]['hdef'].sum() for n in NODES),
        'heat_sr_repo_metric': sr('hd', 'hdef'),
        'transfers_gwh': float(sum(meta.total_transfers)),
    }
    if hasattr(meta, 'solidarity_index'):
        res['solidarity_index'] = meta.solidarity_index
        res['mandatory_gwh'] = float(sum(meta.mandatory_transfers))
        res['crisis_events'] = len(meta.meta_alg.events)
        res['planning_share'] = meta.planning_share
    return res


MODES = ('cybersyn', 'cybersyn_fc', 'cybersyn_fc_x2', 'pure_market_hp')
FC_MODES = ('cybersyn_fc', 'pure_market_hp', 'pure_market_hp_fc', 'pure_market_hp_fc_d0',
            'pure_market_hp_imp60', 'pure_market_hp_imp100', 'pure_market_hp_fc_imp100')
DELAY_MODES = ('cybersyn_fc', 'pure_market_hp_d0', 'pure_market_hp_d1', 'pure_market_hp_d3',
               'pure_market_hp_d6', 'pure_market_hp_d12')

SCENARIOS = {
    'A_dunkelflaute':  (apply_dunkelflaute,  '2022-11-14', '2022-11-28'),
    'B_knotenausfall': (lambda r: apply_node_collapse(r, node='SH'), '2022-08-10', '2022-08-12'),
    'C_sturm':         (apply_sturmproduktion, '2023-02-18', '2023-02-20'),
}

if __name__ == '__main__':
    args = sys.argv[1:]
    modes = MODES
    if args and args[0] == 'delay':
        modes, args = DELAY_MODES, args[1:]
    elif args and args[0] == 'fc':
        modes, args = FC_MODES, args[1:]
    real = bool(args) and args[0] == 'real'
    if real:
        args = args[1:]
        from pathlib import Path
        cached = json.loads((Path(__file__).parent / 'cache' / 'real_regional_2022_2023.json').read_text())
        base = {n: pd.DataFrame(d).set_index('datetime').rename(lambda x: pd.Timestamp(x), axis='index')
                for n, d in cached.items()}
        # Importkapazitäten mit dem Verhältnis echte/synthetische Durchschnittslast skalieren
        synth = load_regional_data()
        for n in NODES:
            IMPORT_SCALE[n] = base[n]['last'].mean() / synth[n]['last'].mean()
        print('Echte Profile | Import-Skalierung', {k: round(v, 2) for k, v in IMPORT_SCALE.items()})
    else:
        base = load_regional_data()
    factors = [float(x) for x in args] or [1.0]
    idx = base['HH'].index
    allres = {}
    for f in factors:
        for sc, (fn, a, b) in SCENARIOS.items():
            reg = fn(base)
            mask = (idx >= pd.Timestamp(a, tz='UTC')) & (idx < pd.Timestamp(b, tz='UTC'))
            for mode in modes:
                out, meta = run(reg, mode, f)
                m = metrics(out, meta, mask)
                allres[f'{f}|{sc}|{mode}'] = m
                print(f"f={f:<5} {sc:<16} {mode:<12} "
                      f"Strom {m['elec_sr_raw']:6.2f}%  Wärme {m['heat_sr_raw']:6.2f}%  "
                      f"Stress-Strom {m['stress_elec_sr_raw']:6.2f}%  "
                      f"Defizit {m['elec_def_gwh']:8.1f}  Abwurf {m['elec_shed_gwh']:7.1f}  "
                      f"Transfer {m['transfers_gwh']:7.1f}  W-Abwurf {m['heat_shed_gwh']:7.1f}  W-Repo {m['heat_sr_repo_metric']:6.2f}%"
                      + (f"  SI {m['solidarity_index']:.2f} Plan {m['planning_share']:.2f} Pflicht {m['mandatory_gwh']:.1f} GWh Krisen {m['crisis_events']}" if 'solidarity_index' in m else ''),
                      flush=True)
    tag = ({id(DELAY_MODES): '_delay', id(FC_MODES): '_fcmarket'}.get(id(modes), '')
           + ('_real' if real else ''))
    with open(f'metrics_s4_fair{tag}.json', 'w') as fh:
        json.dump(allres, fh, indent=2)
