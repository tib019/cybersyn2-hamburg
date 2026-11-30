"""
network_lp.py – Netz-LP: gemeinsame Optimierung aller drei Knoten (reine Planlogik)
==================================================================================
Ersetzt in diesem Zweig die Regelheuristik aus Knotenregler + Meta-Controller durch
ein Receding-Horizon-LP über alle Knoten und Leitungen (wie mpc_lp.py in Stufe 3,
aber vernetzt). Jede Stunde wird über H Stunden optimiert, angewendet wird Stunde 0.

Information: Der Planer sieht nur, was die Knoten MELDEN (Bedarf, Erzeugung,
Speicherstände) – Lügen wirken also direkt auf den Plan. Stunde 0 = Meldung,
Stunden 1..H-1 = Prognose der Meldung mit Fehler (Fehlermodell wie forecast.py).
Ausgeführt wird physikalisch korrekt mit den echten Werten: Abweichungen gleicht
jeder Knoten über Speicher, freie Importkapazität und zuletzt Lastabwurf aus.

Je Knoten n und Stunde k: x, i, ie, c, d, soc, p, hc, hd, hsoc, u, uh, cur, hcur
Je gerichteter Leitung l und Stunde k: fe (Strom), fh (Wärme), fe + fh <= Kapazität
Ziel: 1000 (u + uh) + 1 i + 3 ie + 0,2 x + 0,01 (c + d + p + hc + hd) + 0,001 Flüsse
      + LAM * Unterschreitung eines weichen Speicher-Endziels je Knoten
"""
import os
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix, csr_matrix

NODES = ['HH', 'SH', 'NDS']
LINES = [('HH', 'SH'), ('SH', 'HH'), ('HH', 'NDS'), ('NDS', 'HH'), ('SH', 'NDS'), ('NDS', 'SH')]
CAP = {('HH', 'SH'): 3.5, ('SH', 'HH'): 3.5, ('HH', 'NDS'): 2.8, ('NDS', 'HH'): 2.8,
       ('SH', 'NDS'): 1.2, ('NDS', 'SH'): 1.2}
NV = ['x', 'i', 'ie', 'c', 'd', 'soc', 'p', 'hc', 'hd', 'hsoc', 'u', 'uh', 'cur', 'hcur']
WINTER = [10, 11, 12, 1, 2, 3]
ETA, P2H_MAX = 0.95, 0.5
# Robustheit: P2H wie in node_base im Defizit auf 0,3 x Importgrenze deckeln (strenger als der Markt)
P2H_STRICT = os.environ.get('HAYEK_P2H_STRICT') == '1'
# Letzter Test: marktgleiche Regel – P2H aus eigenem Überschuss (ohne Import) frei, aus Import bis 0,3 x Grenze
P2H_MARKET = os.environ.get('HAYEK_P2H_MODE') == 'market'
BIGM = 50.0
SIG_GEN, SIG_LOAD = 0.20, 0.05


class NetLP:
    def __init__(self, cfgs, H=24, lam=10.0, target_winter=0.4, target_summer=0.9, seed=21):
        self.cfg, self.H, self.lam = cfgs, H, lam
        self.tw, self.ts = target_winter, target_summer
        self.rng = np.random.default_rng(seed)
        nn, nl = len(NODES), len(LINES)
        self.per_k = nn * len(NV) + 2 * nl
        self.n = H * self.per_k + 2 * nn
        self._build()
        if P2H_MARKET:
            self._build_market()

    def v(self, k, node, name):
        return k * self.per_k + NODES.index(node) * len(NV) + NV.index(name)

    def f(self, k, line, kind):
        base = k * self.per_k + len(NODES) * len(NV)
        return base + LINES.index(line) * 2 + (0 if kind == 'e' else 1)

    def _build(self):
        H, nn = self.H, len(NODES)
        rows = 4 * nn * H
        A = lil_matrix((rows, self.n))
        for k in range(H):
            for j, n in enumerate(NODES):
                r = (k * nn + j) * 4
                for nm, s in (('x', 1), ('i', 1), ('ie', 1), ('d', 1), ('u', 1),
                              ('c', -1), ('p', -1), ('cur', -1)):
                    A[r, self.v(k, n, nm)] = s
                A[r + 1, self.v(k, n, 'p')] = ETA
                for nm, s in (('hd', 1), ('uh', 1), ('hc', -1), ('hcur', -1)):
                    A[r + 1, self.v(k, n, nm)] = s
                for line in LINES:
                    if line[1] == n:
                        A[r, self.f(k, line, 'e')] += 1; A[r + 1, self.f(k, line, 'h')] += 1
                    if line[0] == n:
                        A[r, self.f(k, line, 'e')] -= 1; A[r + 1, self.f(k, line, 'h')] -= 1
                for row, st, ch, di in ((r + 2, 'soc', 'c', 'd'), (r + 3, 'hsoc', 'hc', 'hd')):
                    A[row, self.v(k, n, st)] = 1
                    if k > 0:
                        A[row, self.v(k - 1, n, st)] = -1
                    A[row, self.v(k, n, ch)] = -1
                    A[row, self.v(k, n, di)] = 1
        self.A_eq = csr_matrix(A)
        Au = lil_matrix((len(LINES) * H + 2 * nn, self.n))
        for k in range(H):
            for li, line in enumerate(LINES):
                Au[k * len(LINES) + li, self.f(k, line, 'e')] = 1
                Au[k * len(LINES) + li, self.f(k, line, 'h')] = 1
        off = len(LINES) * H
        for j, n in enumerate(NODES):
            Au[off + 2 * j, self.v(H - 1, n, 'soc')] = -1
            Au[off + 2 * j, H * self.per_k + 2 * j] = -1
            Au[off + 2 * j + 1, self.v(H - 1, n, 'hsoc')] = -1
            Au[off + 2 * j + 1, H * self.per_k + 2 * j + 1] = -1
        self.A_ub = csr_matrix(Au)
        c = np.zeros(self.n)
        per = {'x': 0.2, 'i': 1.0, 'ie': 3.0, 'c': 0.01, 'd': 0.01, 'p': 0.01,
               'hc': 0.01, 'hd': 0.01, 'u': 1000.0, 'uh': 1000.0}
        for k in range(H):
            for n in NODES:
                for nm, cost in per.items():
                    c[self.v(k, n, nm)] = cost
            for line in LINES:
                c[self.f(k, line, 'e')] = 0.001; c[self.f(k, line, 'h')] = 0.001
        c[H * self.per_k:] = self.lam
        self.cost = c

    def _build_market(self):
        from scipy.sparse import hstack, vstack
        H, nn = self.H, len(NODES)
        self.n0 = self.n; extra = 2 * H * nn
        def sv(k, j): return self.n0 + (k * nn + j) * 2
        A = lil_matrix((3 * H * nn, self.n0 + extra))
        for k in range(H):
            for j, n in enumerate(NODES):
                r = (k * nn + j) * 3
                A[r, sv(k, j)] = 1; A[r, sv(k, j) + 1] = -P2H_MAX
                A[r + 1, sv(k, j)] = 1; A[r + 1, self.v(k, n, 'x')] = -1; A[r + 1, sv(k, j) + 1] = BIGM
                for line in LINES:
                    if line[1] == n:
                        A[r + 1, self.f(k, line, 'e')] -= 1
                    if line[0] == n:
                        A[r + 1, self.f(k, line, 'e')] += 1
                A[r + 2, self.v(k, n, 'p')] = 1; A[r + 2, sv(k, j)] = -1
        self.A_ub = vstack([hstack([self.A_ub, csr_matrix((self.A_ub.shape[0], extra))]), csr_matrix(A)]).tocsr()
        self.A_eq = hstack([self.A_eq, csr_matrix((self.A_eq.shape[0], extra))]).tocsr()
        self.cost = np.concatenate([self.cost, np.zeros(extra)])
        # Binär nur in Stunde 0 (wird ausgeführt); Stunden 1..H-1 als LP-Relaxation (Rechenzeit)
        self.integ = np.concatenate([np.zeros(self.n0), np.tile([0, 1], nn), np.zeros(2 * (H - 1) * nn)])
        self.n = self.n0 + extra

    def _fc(self, arr, t, sig):
        H = self.H
        seg = np.asarray(arr[t:t + H], float).copy()
        if len(seg) < H:
            seg = np.concatenate([seg, np.repeat(seg[-1], H - len(seg))])
        k = np.arange(1, H)
        seg[1:] *= 1 + self.rng.normal(0, sig * np.sqrt(k / 24.0))
        return np.maximum(seg, 0.0)

    def plan(self, t, months, rep, icap, soc, hsoc):
        """rep[n]: gemeldete Reihen {'P','L','HS','HD'} (ganze Zeitreihe), soc/hsoc gemeldet."""
        H, nn = self.H, len(NODES)
        b = np.zeros(4 * nn * H)
        lb = np.zeros(self.n); ub = np.full(self.n, np.inf)
        mo = np.asarray(months[t:t + H])
        if len(mo) < H:
            mo = np.concatenate([mo, np.repeat(mo[-1], H - len(mo))])
        winter = np.isin(mo, WINTER)
        b_ub = np.zeros(len(LINES) * H + 2 * nn)
        for k in range(H):
            for li, line in enumerate(LINES):
                b_ub[k * len(LINES) + li] = CAP[line]
        rhs_e, capk = {}, {}
        for j, n in enumerate(NODES):
            cfg = self.cfg[n]
            P = self._fc(rep[n]['P'], t, SIG_GEN); L = self._fc(rep[n]['L'], t, SIG_LOAD)
            rhs_e[n] = P - L
            HS = self._fc(rep[n]['HS'], t, SIG_LOAD); HD = self._fc(rep[n]['HD'], t, SIG_LOAD)
            cap = np.asarray(icap[n][t:t + H], float)
            if len(cap) < H:
                cap = np.concatenate([cap, np.repeat(cap[-1], H - len(cap))])
            capk[n] = cap
            for k in range(H):
                r = (k * nn + j) * 4
                b[r] = L[k] - P[k]; b[r + 1] = HD[k] - HS[k]
                if k == 0:
                    b[r + 2] = soc[n]; b[r + 3] = hsoc[n]
                bounds = {'x': 0.2 * P[k], 'i': cap[k], 'ie': 0.5 * cap[k] if winter[k] else 0.0,
                          'c': cfg.elec_storage_rate, 'd': cfg.elec_storage_rate,
                          'soc': cfg.elec_storage_cap,
                          'p': min(P2H_MAX, 0.3 * cap[k]) if P2H_STRICT else P2H_MAX,
                          'hc': cfg.heat_storage_rate, 'hd': cfg.heat_storage_rate,
                          'hsoc': cfg.heat_storage_cap, 'u': L[k], 'uh': HD[k]}
                for nm, hi in bounds.items():
                    ub[self.v(k, n, nm)] = hi
            frac = self.tw if mo[-1] in WINTER else self.ts
            off = len(LINES) * H
            b_ub[off + 2 * j] = -frac * cfg.elec_storage_cap
            b_ub[off + 2 * j + 1] = -frac * cfg.heat_storage_cap
        kw = {}
        if P2H_MARKET:
            extra = np.zeros(3 * H * nn)
            for k in range(H):
                for j, n in enumerate(NODES):
                    r = (k * nn + j) * 3
                    extra[r + 1] = rhs_e[n][k] + BIGM
                    extra[r + 2] = 0.3 * capk[n][k]
            b_ub = np.concatenate([b_ub, extra])
            ub[self.n0:] = np.tile([np.inf, 1.0], H * nn)
            kw['integrality'] = self.integ
        res = linprog(self.cost, A_ub=self.A_ub, b_ub=b_ub, A_eq=self.A_eq, b_eq=b,
                      bounds=np.column_stack([lb, ub]), method='highs', **kw)
        if res.status != 0:
            raise RuntimeError(f'Netz-LP t={t}: {res.message}')
        z = res.x
        out = {}
        for n in NODES:
            g = {nm: float(z[self.v(0, n, nm)]) for nm in ('x', 'i', 'ie', 'p')}
            g['in_e'] = sum(z[self.f(0, l, 'e')] for l in LINES if l[1] == n)
            g['out_e'] = sum(z[self.f(0, l, 'e')] for l in LINES if l[0] == n)
            g['in_h'] = sum(z[self.f(0, l, 'h')] for l in LINES if l[1] == n)
            g['out_h'] = sum(z[self.f(0, l, 'h')] for l in LINES if l[0] == n)
            out[n] = g
        return out


def execute(plan, n, cfg, P, L, HS, HD, cap, winter, soc, hsoc):
    """Physikalisch korrekte Ausführung von Stunde 0 mit echten Werten."""
    g = plan[n]
    x = min(g['x'], 0.2 * P)
    imp = g['i'] + g['ie']
    cap_eff = cap * (1.5 if winter else 1.0)
    bal = P + x + imp + g['in_e'] - g['out_e'] - g['p'] - L
    unmet = 0.0
    if bal >= 0:
        soc += min(bal, cfg.elec_storage_rate, cfg.elec_storage_cap - soc)
    else:
        need = -bal
        dis = min(need, cfg.elec_storage_rate, soc); soc -= dis; need -= dis
        extra = min(need, max(0.0, cap_eff - imp)); need -= extra
        unmet = need
    hbal = HS + ETA * g['p'] + g['in_h'] - g['out_h'] - HD
    hunmet = 0.0
    if hbal >= 0:
        hsoc += min(hbal, cfg.heat_storage_rate, cfg.heat_storage_cap - hsoc)
    else:
        need = -hbal
        dis = min(need, cfg.heat_storage_rate, hsoc); hsoc -= dis; need -= dis
        hunmet = need
    return soc, hsoc, unmet, hunmet
