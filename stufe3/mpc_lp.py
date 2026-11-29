"""
mpc_lp.py – Echter MPC für Stufe 3 (lineare Optimierung mit Prognose)
=====================================================================
Ersetzt die Heuristik in mpc_controller.py durch das im Paper beschriebene
Receding-Horizon-Problem. Jede Stunde wird über H Stunden optimiert, angewendet
wird nur die erste Stunde.

Information: Stunde 0 ist bekannt (Istwerte), Stunden 1..H-1 sind Prognosen
mit Fehler (gleiches Fehlermodell wie stufe4/forecast.py).

Je Stunde k Entscheidungen (alle >= 0):
  x   Mehrproduktion (bis 20 % der Erzeugung, wie bisher prod_boost 1,2)
  i   Import bis zur Normal-/Krisengrenze
  ie  Notfallimport (+50 % im Winter, wie bisher 1,5x)
  c,d Laden/Entladen Stromspeicher       soc  Füllstand Strom
  vc,v V2G laden/entladen                 vsoc Füllstand V2G
  p   Power-to-Heat (Strom)               hc,hd,hsoc Wärmespeicher
  u,uh ungedeckter Strom/Wärme (= Lastabwurf, Kosten 1000)
  cur,hcur Abregelung
Zielfunktion: 1000(u+uh) + 1 i + 3 ie + 0,2 x + 0,01(c+d+vc+v+p+hc+hd)
              + lam * Unterschreitung eines weichen Endziels für die Speicher
Das Endziel ersetzt die harte 20-%-Winterreserve: Es darf jederzeit
unterschritten werden, wenn sonst Bedarf ungedeckt bliebe.
"""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix, csr_matrix

from mpc_controller import (ELEC_STORAGE_CAP, ELEC_STORAGE_RATE, HEAT_STORAGE_CAP,
                            HEAT_STORAGE_RATE, P2H_EFFICIENCY, P2H_MAX_GWH_H,
                            V2G_CAPACITY_GWH, V2G_RATE_GWH_H, WINTER_MONTHS)

VARS = ['x', 'i', 'ie', 'c', 'd', 'soc', 'vc', 'v', 'vsoc', 'p', 'hc', 'hd', 'hsoc',
        'u', 'uh', 'cur', 'hcur']
NV = len(VARS)
IX = {n: j for j, n in enumerate(VARS)}
SIGMA_24_GEN, SIGMA_24_LOAD = 0.20, 0.05


class LPMPC:
    def __init__(self, H=24, lam=3.0, target_winter=0.2, target_summer=0.9, seed=11):
        self.H, self.lam = H, lam
        self.tw, self.ts = target_winter, target_summer
        self.rng = np.random.default_rng(seed)
        self._build()

    def _v(self, k, name):
        return k * NV + IX[name]

    def _build(self):
        H = self.H
        n = H * NV + 2                      # + 2 Schlupfvariablen fürs Endziel
        self.n = n
        A = lil_matrix((5 * H, n))
        for k in range(H):
            r = 5 * k
            # Strom: x+i+ie+d+v+u - c - vc - p - cur = last - erzeugung
            for nm, s in (('x', 1), ('i', 1), ('ie', 1), ('d', 1), ('v', 1), ('u', 1),
                          ('c', -1), ('vc', -1), ('p', -1), ('cur', -1)):
                A[r, self._v(k, nm)] = s
            # Wärme: eta*p + hd + uh - hc - hcur = wärmebedarf - wärmeangebot
            A[r + 1, self._v(k, 'p')] = P2H_EFFICIENCY
            for nm, s in (('hd', 1), ('uh', 1), ('hc', -1), ('hcur', -1)):
                A[r + 1, self._v(k, nm)] = s
            # Speicherbilanzen: soc_k - soc_{k-1} - c + d = 0 (k=0: rechte Seite soc0)
            for row, st, ch, dis in ((r + 2, 'soc', 'c', 'd'), (r + 3, 'hsoc', 'hc', 'hd'),
                                     (r + 4, 'vsoc', 'vc', 'v')):
                A[row, self._v(k, st)] = 1
                if k > 0:
                    A[row, self._v(k - 1, st)] = -1
                A[row, self._v(k, ch)] = -1
                A[row, self._v(k, dis)] = 1
        self.A_eq = csr_matrix(A)
        # Endziel: soc_H + s_e >= Ziel  ->  -soc_H - s_e <= -Ziel
        Au = lil_matrix((2, n))
        Au[0, self._v(H - 1, 'soc')] = -1; Au[0, H * NV] = -1
        Au[1, self._v(H - 1, 'hsoc')] = -1; Au[1, H * NV + 1] = -1
        self.A_ub = csr_matrix(Au)
        cost = np.zeros(n)
        per = {'x': 0.2, 'i': 1.0, 'ie': 3.0, 'c': 0.01, 'd': 0.01, 'vc': 0.01, 'v': 0.01,
               'p': 0.01, 'hc': 0.01, 'hd': 0.01, 'u': 1000.0, 'uh': 1000.0}
        for k in range(H):
            for nm, cst in per.items():
                cost[self._v(k, nm)] = cst
        cost[H * NV] = self.lam
        cost[H * NV + 1] = self.lam
        self.cost = cost

    def _forecast(self, arr, t, sigma24):
        H = self.H
        seg = arr[t:t + H].astype(float).copy()
        if len(seg) < H:
            seg = np.concatenate([seg, np.repeat(seg[-1], H - len(seg))])
        k = np.arange(H)
        sd = sigma24 * np.sqrt(np.maximum(k, 0) / 24.0)
        seg[1:] *= 1 + self.rng.normal(0, sd[1:])
        return np.maximum(seg, 0.0)

    def step(self, t, months, prod, load, hs, hd, icap, soc, hsoc, vsoc):
        H = self.H
        P = self._forecast(prod, t, SIGMA_24_GEN)
        L = self._forecast(load, t, SIGMA_24_LOAD)
        HS = self._forecast(hs, t, SIGMA_24_LOAD)
        HD = self._forecast(hd, t, SIGMA_24_LOAD)
        cap = np.asarray(icap[t:t + H], float)
        mo = np.asarray(months[t:t + H])
        if len(cap) < H:
            cap = np.concatenate([cap, np.repeat(cap[-1], H - len(cap))])
            mo = np.concatenate([mo, np.repeat(mo[-1], H - len(mo))])
        winter = np.isin(mo, WINTER_MONTHS)

        b = np.zeros(5 * H)
        b[0::5] = L - P
        b[1::5] = HD - HS
        b[2] = soc; b[3] = hsoc; b[4] = vsoc

        lb = np.zeros(self.n); ub = np.full(self.n, np.inf)
        def setb(name, lo, hi):
            idx = np.arange(H) * NV + IX[name]
            lb[idx] = lo; ub[idx] = hi
        setb('x', 0, 0.2 * P)
        setb('i', 0, cap)
        setb('ie', 0, np.where(winter, 0.5 * cap, 0.0))
        setb('c', 0, ELEC_STORAGE_RATE); setb('d', 0, ELEC_STORAGE_RATE)
        setb('soc', 0, ELEC_STORAGE_CAP)
        setb('vc', 0, V2G_RATE_GWH_H); setb('v', 0, V2G_RATE_GWH_H)
        setb('vsoc', 0, V2G_CAPACITY_GWH)
        setb('p', 0, P2H_MAX_GWH_H)
        setb('hc', 0, HEAT_STORAGE_RATE); setb('hd', 0, HEAT_STORAGE_RATE)
        setb('hsoc', 0, HEAT_STORAGE_CAP)
        setb('u', 0, L); setb('uh', 0, HD)
        frac = self.tw if mo[-1] in WINTER_MONTHS else self.ts
        b_ub = np.array([-frac * ELEC_STORAGE_CAP, -frac * HEAT_STORAGE_CAP])

        res = linprog(self.cost, A_ub=self.A_ub, b_ub=b_ub, A_eq=self.A_eq, b_eq=b,
                      bounds=list(zip(lb, ub)), method='highs')
        if res.status != 0:
            raise RuntimeError(f'LP t={t}: {res.message}')
        x0 = res.x[:NV]
        g = lambda nm: float(x0[IX[nm]])
        return {'u': g('u'), 'uh': g('uh'), 'soc': g('soc'), 'hsoc': g('hsoc'),
                'vsoc': g('vsoc'), 'import': g('i') + g('ie'), 'p2h': g('p'), 'v2g': g('v')}


def run_lp_mpc(elec, sector, import_cap, H=24, lam=3.0, target_winter=0.2,
               target_summer=0.9, t_range=None, seed=11):
    """Simulation über alle (oder die gegebenen) Stunden. Rückgabe wie run_pure_market."""
    n = len(elec)
    ed = elec['last'].values.astype(float)
    ev = sector['ev_base_demand'].values[:n].astype(float)
    load = ed + ev
    prod = elec['erzeugung_gesamt'].values.astype(float)
    hd = sector['heat_demand'].values[:n].astype(float)
    hs = (sector['kwk_heat'].values[:n] + sector['solar_gen'].values[:n] * 0.1).astype(float)
    months = elec.index.month.values
    icap = np.asarray(import_cap, float)
    mpc = LPMPC(H, lam, target_winter, target_summer, seed)
    soc, hsoc, vsoc = ELEC_STORAGE_CAP * 0.5, HEAT_STORAGE_CAP * 0.5, V2G_CAPACITY_GWH * 0.5
    rng = range(n) if t_range is None else t_range
    esr = np.ones(n); hsr = np.ones(n); p2h = np.zeros(n); imp = np.zeros(n)
    for t in rng:
        r = mpc.step(t, months, prod, load, hs, hd, icap, soc, hsoc, vsoc)
        soc, hsoc, vsoc = r['soc'], r['hsoc'], r['vsoc']
        esr[t] = 1 - r['u'] / load[t] if load[t] > 0 else 1.0
        hsr[t] = 1 - r['uh'] / hd[t] if hd[t] > 0 else 1.0
        p2h[t] = r['p2h']; imp[t] = r['import']
    return {'elec_sr': esr, 'heat_sr': hsr, 'p2h': p2h, 'import': imp, 'load': load}
