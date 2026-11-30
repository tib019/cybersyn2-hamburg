"""
run_wissen.py – Hayek-Test 2: Wissensproblem (Design siehe CONTEXT.md)
=====================================================================
Physik fest (S_t aus echten Daten), nur die Zuteilung an 300 Verbraucher variiert.
Aufruf: HAYEK_IMPORT_FACTOR=0.3 python hayek/wissen/run_wissen.py [SEEDS]
"""
import sys, json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run_hayek as RH                                   # noqa: E402
from fetch_smard_regional import apply_dunkelflaute    # noqa: E402

# Klasse: Lastanteil, Anzahl, Basiswert, Streuung des privaten Schocks, messbar
CLASSES = [('kritisch', 0.05, 20, 40.0, 0.5, True),
           ('industrie', 0.30, 60, 8.0, 0.6, True),
           ('gewerbe', 0.20, 60, 4.0, 0.6, True),
           ('haushalt', 0.45, 160, 2.5, 1.0, False)]


def tod_factor(cls, h):
    if cls == 'industrie':
        return np.where((h >= 6) & (h < 22), 1.0, 0.6)
    if cls == 'gewerbe':
        return np.where((h >= 8) & (h < 19), 1.3, 0.3)
    if cls == 'haushalt':
        return np.select([(h >= 17) & (h < 22), (h >= 6) & (h < 8), (h < 6) | (h >= 23)],
                         [2.2, 1.4, 0.5], 1.0)
    return np.ones_like(h, dtype=float)


def supply():
    reg = apply_dunkelflaute(RH.load_real()); cfg = RH.H.make_cfgs(0.001)
    idx = reg['HH'].index; cr = np.isin(idx.month, [11, 12, 1, 2])
    L = sum(reg[n]['last'].to_numpy(float) for n in reg)
    P = sum(reg[n]['erzeugung_gesamt'].to_numpy(float) for n in reg)
    I = sum(np.where(cr, cfg[n].import_cap_crisis, cfg[n].import_cap_normal) for n in reg)
    return idx, L, np.minimum(L, P + I)


def build_agents(idx, L, seed):
    rng = np.random.default_rng(seed)
    T = len(idx); hod = idx.hour.values
    cls, w, base, sig, meas = [], [], [], [], []
    for j, (name, share, n, b, s, m) in enumerate(CLASSES):
        size = rng.lognormal(0, 0.5, n); size = size / size.sum() * share
        cls += [j] * n; w += list(size); base += [b] * n; sig += [s] * n; meas += [m] * n
    cls = np.array(cls); w = np.array(w); base = np.array(base); sig = np.array(sig)
    N = len(cls)
    d = L[:, None] * w[None, :] * (1 + 0.05 * rng.standard_normal((T, N)))
    d = np.maximum(d, 0)
    z = np.zeros((T, N)); e = rng.standard_normal((T, N)); rho = 0.9
    z[0] = e[0]
    for t in range(1, T):
        z[t] = rho * z[t - 1] + np.sqrt(1 - rho ** 2) * e[t]
    tod = np.stack([tod_factor(CLASSES[c][0], hod) for c in range(len(CLASSES))], axis=1)[:, cls]
    v = base[None, :] * tod * np.exp(sig[None, :] * z - sig[None, :] ** 2 / 2)
    inc = np.ones(N)
    hh = cls == 3
    m = rng.lognormal(0, 0.6, hh.sum()); inc[hh] = m / m.mean()
    resp_draw = rng.random(N)
    return dict(cls=cls, d=d, v=v, inc=inc, hh=hh, resp_draw=resp_draw, base=base, rng=rng)


def fill_by_key(key, d, S):
    """Höchster Schlüssel zuerst; Gleichstand (z. B. inf) proportional."""
    x = np.zeros_like(d)
    for k in np.unique(key)[::-1]:
        g = key == k; need = d[g].sum()
        if need <= S:
            x[g] = d[g]; S -= need
        else:
            x[g] = d[g] * (S / need) if need > 0 else 0; break
    return x


def fill_sorted(key, d, S):
    """Schneller Pfad für kontinuierliche Schlüssel (inf-Gruppe zuerst proportional)."""
    x = np.zeros_like(d)
    inf = np.isinf(key)
    if inf.any():
        need = d[inf].sum()
        if need >= S:
            x[inf] = d[inf] * (S / need); return x
        x[inf] = d[inf]; S -= need
    o = np.argsort(-np.where(inf, -np.inf, key))
    o = o[~inf[o]]
    cum = np.cumsum(d[o]); k = np.searchsorted(cum, S)
    x[o[:k]] = d[o[:k]]
    if k < len(o):
        x[o[k]] = S - (cum[k - 1] if k > 0 else 0.0)
    return x


def run(A, idx, L, S, alpha, seed, eval_year=None, ONLY=None, calib_hours=None):
    D = A['d'].sum(1); Sx = np.where(S < L - 1e-9, S / L * D, D)
    scarce = np.where(S < L - 1e-9)[0]
    cls, v, d, hh = A['cls'], A['v'], A['d'], A['hh']
    resp = ~hh | (A['resp_draw'] < alpha)
    rng = np.random.default_rng(seed + 1000)
    hod = idx.hour.values; day = (idx.normalize().asi8 // 86_400_000_000_000)
    year = idx.year.values
    nC = len(CLASSES)
    # P0L: Erhebung Haushalte (Klassenmittel je Tageszeit aus 2022, ±20 %)
    survey = np.array([v[(year == 2022) & (hod == h)][:, cls == 3].mean() for h in range(24)])
    survey *= 1 + 0.2 * rng.standard_normal(24)
    est = np.array([[CLASSES[c][3]] * 24 for c in range(nC)], float); est[3] = survey
    pending = []
    import os
    # P1: Punkte. Zuteilung läuft stündlich zu (Rate b_i), Guthaben gedeckelt auf 48 h.
    # P1  (wie vorab festgelegt, Budget ~ Bedarf, Tagesverfall) -> siehe points_daily
    # P1w (nachträglich): Budget ~ Bedarf x Klassenpriorität, gleiches Wissen wie P0
    rate_u = d.mean(0) / 24 * 5.0
    rate_w = rate_u * A['base'] / A['base'].mean()
    out = {k: 0.0 for k in ('opt', 'prop', 'P0', 'P0L', 'P1', 'P1u', 'P1w', 'P1wi', 'P2', 'P3', 'P3b', 'M=', 'Mne', 'Mlag')}
    hh_share = {k: 0.0 for k in out}; poor_share = {'M=': 0.0, 'Mne': 0.0, 'P1w': 0.0, 'P2': 0.0, 'P3': 0.0, 'P3b': 0.0, 'opt': 0.0}
    poor = hh & (A['inc'] < np.quantile(A['inc'][hh], 0.2))
    budget = d.mean(0) * 5.0
    st1 = dict(lam=np.ones(len(cls)), pi=3.0, bal=budget.copy(), spent=np.zeros(len(cls)), day=None)

    def points_daily(t):
        st = st1
        if st['day'] != day[t]:
            if st['day'] is not None and st['spent'].sum() > 0:
                st['lam'] = np.clip(st['lam'] * np.exp(0.5 * (st['spent'] / budget - 0.9)), 0.01, 100)
            st['bal'] = budget.copy(); st['spent'] = np.zeros(len(cls)); st['day'] = day[t]
        q = np.where(np.where(resp, v[t] >= st['pi'] * st['lam'], True),
                     np.minimum(d[t], st['bal'] / st['pi']), 0.0)
        x = settle(q, t)
        pay = st['pi'] * np.minimum(x, q); st['bal'] -= pay; st['spent'] += pay
        st['pi'] = float(np.clip(st['pi'] * (q.sum() / Sx[t]) ** 0.7, 1e-3, 1e4))
        return x

    def settle(q, t):
        if q.sum() > Sx[t]:
            return q * Sx[t] / q.sum()
        rest = d[t] - q
        return q + (rest * (Sx[t] - q.sum()) / rest.sum() if rest.sum() > 0 else 0)

    import os
    CAPH = float(os.environ.get('W_CAPH', 2160)); KAP = float(os.environ.get('W_KAP', 0.01))
    acc = {k: dict(rate=r, bal=r * CAPH, cap=r * CAPH, lam=np.ones(len(cls)), pi=1.0, last=-1)
           for k, r in (('P1u', rate_u), ('P1w', rate_w), ('P1wi', rate_w))}

    def points_acc(k, t, iters):
        st = acc[k]
        st['bal'] = np.minimum(st['bal'] + st['rate'] * (t - st['last'] if st['last'] >= 0 else 0), st['cap'])
        st['last'] = t
        def demand(pi):
            want = np.where(resp, v[t] >= pi * st['lam'], True)
            return np.where(want, np.minimum(d[t], st['bal'] / pi), 0.0)
        pi = st['pi']
        for _ in range(iters):
            pi = float(np.clip(pi * (demand(pi).sum() / Sx[t]) ** 0.7, 1e-4, 1e5))
        q = demand(pi); x = settle(q, t)
        st['bal'] = st['bal'] - pi * np.minimum(x, q)
        # sparsamer Verbraucher: wenig Guthaben -> höhere Schwelle, viel -> niedrigere
        st['lam'] = np.clip(st['lam'] * np.exp(KAP * (0.5 - st['bal'] / st['cap'])), 1e-3, 1e3)
        st['pi'] = pi if iters else float(np.clip(pi * (q.sum() / Sx[t]) ** 0.7, 1e-4, 1e5))
        return x

    # P2: signalgesteuerte Bedarfsplanung (CONTEXT.md, Erweiterung P2)
    prior = np.array([0.4, 0.8, 1.5, 2.5])
    bases = np.array([c[3] for c in CLASSES])
    est2 = bases[:, None] * prior[None, :]
    pend2 = []; hist_t = []; hist_tier = []
    quota = {3: 0.10, 2: 0.30, 1: 0.60}

    def plan_signal(t):
        lo = max(0, t - 720)
        thr = np.percentile(v[lo:t] if t - lo >= 24 else v[:24], [40, 70, 90], axis=0)
        want = (v[t] > thr[0]).astype(int) + (v[t] > thr[1]) + (v[t] > thr[2])
        recent = [k for k, tt in enumerate(hist_t) if tt >= t - 720]
        n = len(recent) + 1
        tier = np.zeros(len(cls), int)
        for lvl in (3, 2, 1):
            used = sum((hist_tier[k] >= lvl) for k in recent) if recent else np.zeros(len(cls))
            ok = (used + 1) <= quota[lvl] * max(n, 10)
            tier = np.where((tier == 0) & (want >= lvl) & ok, lvl, tier)
        tier = np.where(resp, tier, 1)
        hist_t.append(t); hist_tier.append(tier)
        ratio = np.mean([est2[c] / bases[c] for c in range(3)], axis=0)
        sc = est2.copy(); sc[3] = survey[hod[t]] * ratio
        x = fill_by_key(sc[cls, tier], d[t], Sx[t])
        sh = d[t] - x
        for c in range(3):
            for k in range(4):
                g = (cls == c) & (tier == k); s_ = sh[g].sum()
                if s_ > 1e-9:
                    pend2.append((t + 24, c, k, (v[t][g] * sh[g]).sum() / s_ * (1 + 0.1 * rng.standard_normal())))
        return x

    NEED3 = ONLY is None or bool({'P3', 'P3b'} & set(ONLY))
    if not NEED3:
        val3 = None; qcls = None; h3_t = []; h3_lvl = []; h3b_t = []; h3b_lvl = []
    # P3: Verknüpfungsmechanismus (Jackson/Sonnenschein), Dezile mit Budget
    yr = year == 2022
    q22 = np.percentile(v[yr], np.arange(10, 100, 10), axis=0)          # (9, N)
    dec22 = (v[yr][:, None, :] > q22[None, :, :]).sum(1)                 # (T22, N)
    val3 = np.zeros((nC, 10))
    for c in range(nC):
        g = cls == c
        for k in range(10):
            m_ = dec22[:, g] == k
            val3[c, k] = v[yr][:, g][m_].mean()
    _e = rng.standard_normal(val3.shape)
    if os.environ.get('W_DIAG_NOERR') != '1':
        val3 *= 1 + 0.2 * _e
    def want_dec(t):
        lo = max(0, t - 720)
        thr = np.percentile(v[lo:t] if t - lo >= 24 else v[:24], np.arange(10, 100, 10), axis=0)
        return (v[t][None, :] > thr).sum(0)

    # P3b (nachträglich): Budget je Klasse = Häufigkeit der Dezile in den Signalstunden 2022
    sc22 = [t for t in scarce if year[t] == 2022]
    if calib_hours is not None and len(sc22) < 50:
        sc22 = list(calib_hours)   # zu wenige eigene Mangelstunden 2022: Basis-Statistik
    W22 = np.array([want_dec(t) for t in sc22]) if NEED3 else np.zeros((1, len(cls)))
    qcls = np.array([[(W22[:, cls == c] >= L_).mean() for L_ in range(10)] for c in range(nC)])
    h3_t = []; h3_lvl = []; h3b_t = []; h3b_lvl = []

    def plan_link_b(t):
        want = want_dec(t)
        recent = [k for k, tt in enumerate(h3b_t) if tt >= t - 720]
        n = max(len(recent) + 1, 10)
        lvl = np.full(len(cls), -1)
        for L_ in range(9, 0, -1):
            used = sum((h3b_lvl[k] >= L_) for k in recent) if recent else np.zeros(len(cls))
            ok = (used + 1) <= qcls[cls, L_] * n
            lvl = np.where((lvl < 0) & (want >= L_) & ok, L_, lvl)
        lvl = np.where(lvl < 0, 0, lvl)
        lvl = np.where(resp, lvl, 4)
        h3b_t.append(t); h3b_lvl.append(lvl)
        return fill_by_key(val3[cls, lvl], d[t], Sx[t])

    def plan_link(t):
        lo = max(0, t - 720)
        thr = np.percentile(v[lo:t] if t - lo >= 24 else v[:24], np.arange(10, 100, 10), axis=0)
        want = (v[t][None, :] > thr).sum(0)
        recent = [k for k, tt in enumerate(h3_t) if tt >= t - 720]
        n = max(len(recent) + 1, 10)
        lvl = np.full(len(cls), -1)
        for L_ in range(9, 0, -1):
            used = sum((h3_lvl[k] >= L_) for k in recent) if recent else np.zeros(len(cls))
            ok = (used + 1) <= (10 - L_) / 10 * n
            if os.environ.get('W_DIAG_NOQUOTA') == '1':
                ok = True
            lvl = np.where((lvl < 0) & (want >= L_) & ok, L_, lvl)
        lvl = np.where(lvl < 0, 0, lvl)
        lvl = np.where(resp, lvl, 4)
        h3_t.append(t); h3_lvl.append(lvl)
        return fill_by_key(val3[cls, lvl], d[t], Sx[t])

    mlag = dict(pi=3.0)

    def market_lag(t):
        # Preis wird aus der Über-/Unternachfrage der Vorstunde gesetzt (gleicher Verzug wie P1)
        q = np.where(np.where(resp, v[t] >= mlag['pi'], True), d[t], 0.0)
        x = settle(q, t)
        mlag['pi'] = float(np.clip(mlag['pi'] * (q.sum() / Sx[t]) ** 0.7, 1e-4, 1e5))
        return x

    n_eval = 0; full = 0.0
    ag_lost = {}; wtp_lost = {}
    for t in scarce:
        while pending and pending[0][0] <= t:
            _, c, h, val = pending.pop(0); est[c, h] = 0.8 * est[c, h] + 0.2 * val
        h = hod[t]
        while pend2 and pend2[0][0] <= t:
            _, c, k, val = pend2.pop(0); est2[c, k] = 0.8 * est2[c, k] + 0.2 * val
        fns = {'opt': lambda: fill_sorted(v[t], d[t], Sx[t]),
               'prop': lambda: d[t] * Sx[t] / d[t].sum(),
               'P0': lambda: fill_by_key(A['base'], d[t], Sx[t]),
               'P0L': lambda: fill_by_key(est[cls, h], d[t], Sx[t]),
               'P1': lambda: points_daily(t), 'P1u': lambda: points_acc('P1u', t, 0),
               'P1w': lambda: points_acc('P1w', t, 0), 'P1wi': lambda: points_acc('P1wi', t, 10),
               'M=': lambda: fill_sorted(np.where(resp, v[t], np.inf), d[t], Sx[t]),
               'Mlag': lambda: market_lag(t), 'P2': lambda: plan_signal(t), 'P3': lambda: plan_link(t),
               'P3b': lambda: plan_link_b(t),
               'Mne': lambda: fill_sorted(np.where(resp, v[t] * A['inc'], np.inf), d[t], Sx[t])}
        alloc = {k: f() for k, f in fns.items() if ONLY is None or k in ONLY or k in ('opt', 'prop', 'P0L')}
        # P0L: gemessene Ausfallschäden der messbaren Klassen, 24 h Verzug, 10 % Messfehler
        shed = d[t] - alloc['P0L']
        for c in range(3):
            g = cls == c; s = shed[g].sum()
            if s > 1e-9:
                pending.append((t + 24, c, h, (v[t][g] * shed[g]).sum() / s * (1 + 0.1 * rng.standard_normal())))
        if eval_year is not None and year[t] != eval_year:
            continue
        n_eval += 1; full += float((v[t] * d[t]).sum())
        for k, x in alloc.items():
            out[k] += float((v[t] * x).sum())
            ag_lost[k] = ag_lost.get(k, 0.0) + v[t] * (d[t] - x)
            wtp_lost[k] = wtp_lost.get(k, 0.0) + float((v[t] * A['inc'] * (d[t] - x)).sum())
            hh_share[k] += float(x[hh].sum() / d[t][hh].sum())
            if k in poor_share:
                poor_share[k] += float(x[poor].sum() / d[t][poor].sum())
        for k in [k for k in out if k not in alloc]:
            out[k] = float('nan')
    den = out['opt'] - out['prop']
    eff = {k: ((out[k] - out['prop']) / den * 100 if abs(den) > 1e-12 else float('nan')) for k in out}
    hh_share = {k: x / max(n_eval, 1) for k, x in hh_share.items()}
    poor_share = {k: x / max(n_eval, 1) for k, x in poor_share.items()}
    return dict(efficiency=eff, value=out, lost={k: full - x for k, x in out.items()},
                agent_lost={k: np.asarray(x, float) if not np.isscalar(x) else np.zeros(len(cls)) for k, x in ag_lost.items()},
                wtp_lost=wtp_lost,
                hh_served=hh_share, poor_served=poor_share, scarce_hours=int(len(scarce)),
                eval_hours=n_eval)


if __name__ == '__main__':
    seeds = [int(s) for s in sys.argv[1:]] or [1, 2, 3, 4, 5]
    import os
    EY = int(os.environ['W_EVAL_YEAR']) if os.environ.get('W_EVAL_YEAR') else None
    idx, L, S = supply()
    res = {}
    for alpha in (1.0, 0.3):
        for sd in seeds:
            A = build_agents(idx, L, sd)
            r = run(A, idx, L, S, alpha, sd, EY)
            res[f'a{alpha}|s{sd}'] = r
            print(f'alpha {alpha} seed {sd}', {k: round(x, 1) for k, x in r['efficiency'].items()}, flush=True)
    (HERE / (f'results_wissen_{EY}.json' if EY else 'results_wissen.json')).write_text(json.dumps(res, indent=2))
