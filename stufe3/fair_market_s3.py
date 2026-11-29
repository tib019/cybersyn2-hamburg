"""
fair_market_s3.py – Fairer Marktvergleich für Stufe 3 (reine Marktlogik)
=======================================================================
Der Markt bekommt dieselbe Hardware wie der MPC:
  Speicher, Power-to-Heat (P2H), Vehicle-to-Grid (V2G), 1,5x-Notfallimport.
Jede Entscheidung folgt ausschließlich dem (verzögerten) Preis, keine Mengen-
oder Notfallregeln:
  - Import: Anteil der Fehlmenge steigt mit dem Preis (Juli-Regel),
            Notfallkapazität 1,5x nur im Winter bei Preis > 1,3
  - Speicher: laden bei Preis < 0,95, entladen bei Preis > 1,05 (wie Repo-Markt)
  - P2H: nur bei billigem Strom (Preis < 0,9)
         Variante _hp: zusätzlich, wenn der Wärmepreis über dem Strompreis liegt
  - V2G: entladen bei Preis > 1,3, laden aus Überschuss bei Preis < 0,9
  - E-Auto-Laden nachts (Niedrigtarif), wie Repo-Markt

Aufruf:  python fair_market_s3.py            (v3-Daten, Standard)
         CYBERSYN_ELEC_DATA=... python fair_market_s3.py
         python fair_market_s3.py delay      (Sensitivität Preisverzögerung)
"""
import sys, json
import numpy as np

from mpc_controller import (ELEC_STORAGE_CAP, ELEC_STORAGE_RATE, HEAT_STORAGE_CAP,
                            HEAT_STORAGE_RATE, P2H_EFFICIENCY, P2H_MAX_GWH_H,
                            V2G_CAPACITY_GWH, V2G_RATE_GWH_H, WINTER_MONTHS)
from cybersyn_hamburg_s3 import (load_all_data, apply_cold_wave, run_cybersyn_mpc,
                                 run_market_3sector)


class PureMarket3Sector:
    def __init__(self, price_delay_h=6, heat_price=False, imp_floor=0.3,
                 charge_th=0.95, dis_th=1.05, fwd=None):
        self.delay = price_delay_h
        self.imp_floor = imp_floor
        self.charge_th, self.dis_th = charge_th, dis_th   # Preisgrenzen Speicher
        self.fwd = fwd            # optional: (fwd_elec, fwd_heat) Terminpreis-Prognose
        self.heat_price = heat_price
        self.sup, self.dem, self.hs, self.hd = [], [], [], []

    def _ratio(self, t, a, b, now_a, now_b):
        td = t - self.delay
        if 0 <= td < len(a):
            return float(np.clip(b[td] / max(a[td], 1e-3), 0.2, 5.0))
        return float(np.clip(now_b / max(now_a, 1e-3), 0.2, 5.0))

    def step(self, t, month, hour, elec_prod, elec_demand, elec_storage, import_cap,
             heat_supply, heat_demand, heat_storage, ev_demand, v2g_soc):
        pr = self._ratio(t, self.sup, self.dem, elec_prod, elec_demand)
        hpr = self._ratio(t, self.hs, self.hd, heat_supply, heat_demand)
        self.sup.append(elec_prod); self.dem.append(elec_demand)
        self.hs.append(heat_supply); self.hd.append(heat_demand)

        fe = fh = None
        if self.fwd is not None:
            fe, fh = float(self.fwd[0][t]), float(self.fwd[1][t])
        ev_adj = min(ev_demand * (1.2 if (hour >= 22 or hour < 6) else 0.3), ev_demand * 1.5)
        load = elec_demand + ev_adj

        p_adj = elec_prod * float(np.clip(1.0 + 0.3 * (pr - 1.0), 0.70, 1.20))
        raw_def = max(0.0, load - p_adj)
        pr_imp = max(pr, fe) if fe is not None else pr          # Importverträge auf Terminpreis
        eff_cap = import_cap * (1.5 if (month in WINTER_MONTHS and pr_imp > 1.30) else 1.0)
        f0 = self.imp_floor   # Importanteil bei Normalpreis (Juli-Regel: 0,3)
        imp_factor = min(1.0, f0 + (pr_imp - 1.0) * 0.5) if pr_imp > 1.0 else f0
        elec_import = min(raw_def * imp_factor, eff_cap)
        if fe is not None and fe > pr * 1.05 and elec_storage < ELEC_STORAGE_CAP:
            # Arbitrage: später teurer -> jetzt zukaufen und einspeichern
            pre = min(eff_cap - elec_import, ELEC_STORAGE_RATE,
                      ELEC_STORAGE_CAP - elec_storage) * min(1.0, fe - pr)
            elec_import += max(0.0, pre)
        avail = p_adj + elec_import
        bal = avail - load

        heat_def_raw = max(0.0, heat_demand - heat_supply)
        p2h = 0.0
        if pr < 0.90 and bal > 0:
            room = HEAT_STORAGE_CAP - heat_storage + heat_def_raw
            p2h = max(0.0, min(bal, P2H_MAX_GWH_H, room / P2H_EFFICIENCY))
        elif self.heat_price and heat_def_raw > 0 and hpr > pr / P2H_EFFICIENCY:
            want = min(heat_def_raw / P2H_EFFICIENCY, P2H_MAX_GWH_H)
            extra = min(max(0.0, want - max(bal, 0.0)), max(0.0, eff_cap - elec_import))
            elec_import += extra; avail += extra; bal += extra
            p2h = min(want, max(bal, 0.0))
        if (fh is not None and fh > pr / P2H_EFFICIENCY * 1.05
                and heat_storage < HEAT_STORAGE_CAP):
            # Wärme-Arbitrage: Wärmespeicher per P2H vorfüllen
            room = min(HEAT_STORAGE_RATE, HEAT_STORAGE_CAP - heat_storage) / P2H_EFFICIENCY
            pre = min(P2H_MAX_GWH_H - p2h, room) * min(1.0, fh - pr / P2H_EFFICIENCY)
            extra = min(max(0.0, pre - max(bal - p2h, 0.0)), max(0.0, eff_cap - elec_import))
            elec_import += extra; avail += extra; bal += extra
            p2h += max(0.0, min(pre, max(bal - p2h, 0.0)))
        bal -= p2h

        v2g_used = 0.0
        if bal >= 0:
            if pr < self.charge_th or (fe is not None and fe > pr * 1.05):
                charge = min(bal, ELEC_STORAGE_RATE, ELEC_STORAGE_CAP - elec_storage)
            else:
                charge = 0.0
            elec_storage += charge
            rest = bal - charge
            if pr < 0.90 and rest > 0:                       # V2G billig laden
                v2g_c = min(rest, V2G_RATE_GWH_H, V2G_CAPACITY_GWH - v2g_soc)
                v2g_soc += v2g_c; rest -= v2g_c
            curtail = rest
            supply = load
        else:
            need = -bal
            hold = fe is not None and fe > pr * 1.10          # später teurer -> halten
            discharge = (min(need, ELEC_STORAGE_RATE, elec_storage)
                         if (pr > self.dis_th and not hold) else 0.0)
            elec_storage -= discharge
            need -= discharge
            if pr > 1.30 and need > 0:                        # V2G teuer verkaufen
                v2g_used = min(need, V2G_RATE_GWH_H, v2g_soc)
                v2g_soc -= v2g_used
            supply = avail - p2h + discharge + v2g_used
            curtail = 0.0

        heat_total = heat_supply + p2h * P2H_EFFICIENCY
        hb = heat_total - heat_demand
        if hb >= 0:
            hc = min(hb, HEAT_STORAGE_RATE, HEAT_STORAGE_CAP - heat_storage)
            heat_storage += hc; heat_out = heat_demand; h_curt = hb - hc
        else:
            hdc = min(-hb, HEAT_STORAGE_RATE, heat_storage)
            heat_storage -= hdc; heat_out = heat_total + hdc; h_curt = 0.0

        supply = min(supply, load)
        return ({'supply': supply, 'storage': elec_storage, 'deficit': max(0.0, load - supply),
                 'curtail': curtail, 'import': elec_import, 'price': pr * 100},
                {'supply': min(heat_out, heat_demand), 'storage': heat_storage,
                 'deficit': max(0.0, heat_demand - heat_out), 'curtail': h_curt},
                {'demand_adj': ev_adj, 'v2g_used': v2g_used, 'v2g_soc': v2g_soc},
                {'p2h': p2h})


def make_fwd_s3(elec, sector, H=24, seed=12, sg=0.20, sl=0.05):
    """Terminpreis-Prognose (mittleres prognostiziertes Bedarf/Angebot über 24 h),
    gleiches Fehlermodell wie mpc_lp/forecast."""
    n = len(elec); rng = np.random.default_rng(seed)
    P = elec['erzeugung_gesamt'].values.astype(float); L = elec['last'].values.astype(float)
    HS = (sector['kwk_heat'].values[:n] + sector['solar_gen'].values[:n] * 0.1).astype(float)
    HD = sector['heat_demand'].values[:n].astype(float)
    k = np.arange(1, H + 1); s_g = sg * np.sqrt(k / 24); s_l = sl * np.sqrt(k / 24)
    fe = np.ones(n); fh = np.ones(n)
    for t in range(n - 1):
        hi = min(n, t + 1 + H); m = hi - t - 1; sl_ = slice(t + 1, hi)
        g = P[sl_] * (1 + rng.normal(0, s_g[:m])); d = L[sl_] * (1 + rng.normal(0, s_l[:m]))
        a = HS[sl_] * (1 + rng.normal(0, s_l[:m])); b = HD[sl_] * (1 + rng.normal(0, s_l[:m]))
        fe[t] = np.clip(d / np.maximum(g, 1e-3), 0.2, 5.0).mean()
        fh[t] = np.clip(b / np.maximum(a, 1e-3), 0.2, 5.0).mean()
    return fe, fh


def run_pure_market(elec, sector, import_cap, delay=6, heat_price=False, imp_floor=0.3,
                    charge_th=0.95, dis_th=1.05, fwd=None):
    n = len(elec)
    mk = PureMarket3Sector(delay, heat_price, imp_floor, charge_th, dis_th, fwd)
    ed = elec['last'].values; ep = elec['erzeugung_gesamt'].values
    hd = sector['heat_demand'].values[:n]
    hs = sector['kwk_heat'].values[:n] + sector['solar_gen'].values[:n] * 0.1
    ev = sector['ev_base_demand'].values[:n]
    es, hst, v2g = ELEC_STORAGE_CAP * 0.5, HEAT_STORAGE_CAP * 0.5, V2G_CAPACITY_GWH * 0.5
    sup = np.zeros(n); hsup = np.zeros(n); defi = np.zeros(n); p2h = np.zeros(n)
    for t in range(n):
        ts = elec.index[t]
        er, hr, evr, act = mk.step(t, ts.month, ts.hour, ep[t], ed[t], es, import_cap[t],
                                   hs[t], hd[t], hst, ev[t], v2g)
        es, hst, v2g = er['storage'], hr['storage'], evr['v2g_soc']
        sup[t] = min(er['supply'], ed[t]); hsup[t] = hr['supply']; defi[t] = er['deficit']
        p2h[t] = act['p2h']
    return {'elec_sr': np.where(ed > 0, sup / ed, 1.0),
            'heat_sr': np.where(hd > 0, np.minimum(hsup, hd) / hd, 1.0),
            'elec_deficit': defi, 'p2h': p2h}


def summary(r, mask):
    return {'elec_sr': float(r['elec_sr'].mean() * 100),
            'heat_sr': float(r['heat_sr'].mean() * 100),
            'cold_elec_sr': float(r['elec_sr'][mask].mean() * 100),
            'cold_heat_sr': float(r['heat_sr'][mask].mean() * 100),
            'p2h_gwh': float(np.sum(r.get('p2h', 0)))}


if __name__ == '__main__':
    elec, sector, idx, import_cap, _ = load_all_data()
    sector, elec, mask_cold = apply_cold_wave(sector, elec)
    mask_cold = np.asarray(mask_cold)
    out = {}
    if len(sys.argv) > 1 and sys.argv[1] == 'import':
        out['cybersyn'] = summary(run_cybersyn_mpc(elec, sector, import_cap, mask_cold), mask_cold)
        for f0 in (0.3, 0.6, 1.0):
            for d in (6, 0):
                out[f'pure_hp_imp{int(f0*100)}_d{d}'] = summary(
                    run_pure_market(elec, sector, import_cap, d, True, f0), mask_cold)
    elif len(sys.argv) > 1 and sys.argv[1] == 'delay':
        out['cybersyn'] = summary(run_cybersyn_mpc(elec, sector, import_cap, mask_cold), mask_cold)
        for d in (0, 1, 3, 6, 12):
            out[f'pure_hp_delay{d}'] = summary(run_pure_market(elec, sector, import_cap, d, True), mask_cold)
    else:
        out['cybersyn'] = summary(run_cybersyn_mpc(elec, sector, import_cap, mask_cold), mask_cold)
        out['market_repo'] = summary(run_market_3sector(elec, sector, import_cap), mask_cold)
        out['pure_market'] = summary(run_pure_market(elec, sector, import_cap, 6, False), mask_cold)
        out['pure_market_hp'] = summary(run_pure_market(elec, sector, import_cap, 6, True), mask_cold)
    for k, v in out.items():
        print(f"{k:<18} Strom {v['elec_sr']:6.2f}%  Wärme {v['heat_sr']:6.2f}%  "
              f"Kältewelle Strom {v['cold_elec_sr']:6.2f}%  Wärme {v['cold_heat_sr']:6.2f}%  P2H {v['p2h_gwh']:7.1f} GWh")
    tag = sys.argv[1] if len(sys.argv) > 1 else 'fair'
    json.dump(out, open(f'metrics_s3_{tag}.json', 'w'), indent=2)
