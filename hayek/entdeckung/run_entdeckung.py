"""
run_entdeckung.py – Hayek III: Investition und Entdeckungsverfahren (Design: CONTEXT.md)
=======================================================================================
Gesamtsystem HH+SH+NDS, 20 Jahre, Lastprofil 2023 mit +3 %/Jahr, bestehende konventionelle
Erzeugung −5 %/Jahr. Beide Seiten bauen aus denselben Techniken mit denselben Baugrenzen;
der Betrieb folgt für beide derselben Einsatzregel. Verschieden ist nur, WER WAS baut:
  Markt: 20 Investoren mit eigenen Kostenerwartungen, bauen, wenn der Erlös des Vorjahres
         (Preise aus dem Betrieb, Knappheitspreis = VOLL) ihre erwarteten Kosten übersteigt.
  Plan:  LP-Ausbauplanung über das nächste Jahr (3-h-Blöcke) mit Kostenerwartung des Planers.
         PlanMean = Mittelwert-Erwartung; PlanPilot = zusätzlich Pilotprojekte für unerprobte
         Techniken (bis 0,2 GW/Jahr, bis Kosten beobachtet sind) und Thompson-Ziehung.
         PlanOracle = wahre Kosten bekannt (Referenz).
Einheiten: GW, GWh, M€. Kosten je GW und Jahr (annualisiert), Grenzkosten in M€/GWh.
"""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
YEARS = 20; LOAD_G = 0.03; CONV_D = 0.05
VOLL = 3.0; MC_IMP = 0.15; P_OTHER = 0.05
TECH = ['wind', 'pv', 'bat', 'ldes', 'firm', 'X']
RATE = dict(wind=3.0, pv=4.0, bat=2.0, ldes=2.0, firm=2.0, X=2.0)        # GW/Jahr Baugrenze
MC = dict(wind=0, pv=0, bat=0, ldes=0, firm=0.15, X=0.02)
ETA = dict(bat=0.85, ldes=0.5); HRS = dict(bat=4, ldes=100)
LEARN = 0.15                                                                # je Verdopplung
SCEN = {
    # wahre Kosten (M€/GW·a) und gemeinsame Vorab-Erwartung
    'falle':  dict(true=dict(wind=120, pv=55, bat=70, ldes=150, firm=90, X=400),
                   prior=dict(wind=120, pv=55, bat=70, ldes=150, firm=90, X=60)),
    # nachträglich (nach Lauf 3, offengelegt): Vorab-Erwartung so hoch, dass sie abschreckt
    'schatz_tief': dict(true=dict(wind=120, pv=55, bat=70, ldes=40, firm=90, X=400),
                        prior=dict(wind=120, pv=55, bat=70, ldes=500, firm=90, X=400)),
    'schatz': dict(true=dict(wind=120, pv=55, bat=70, ldes=40, firm=90, X=400),
                   prior=dict(wind=120, pv=55, bat=70, ldes=150, firm=90, X=400)),
}
KNOWN = {'wind', 'pv', 'bat', 'firm'}


def load_profiles():
    d = json.loads((ROOT / 'stufe4' / 'cache' / 'real_regional_2022_2023.json').read_text())
    import pandas as pd
    df = {n: pd.DataFrame(v).set_index('datetime') for n, v in d.items()}
    idx = pd.to_datetime(df['HH'].index)
    m = idx.year == 2023
    L = sum(df[n]['last'].to_numpy(float) for n in df)[m]
    W = sum(df[n]['wind'].to_numpy(float) for n in df)[m]
    S = sum(df[n]['solar'].to_numpy(float) for n in df)[m]
    G = sum(df[n]['erzeugung_gesamt'].to_numpy(float) for n in df)[m]
    other = np.maximum(G - W - S, 0)
    Kw0 = W.mean() / 0.22; Kp0 = S.mean() / 0.11
    cfw = np.clip(W / Kw0, 0, 1); cfp = np.clip(S / Kp0, 0, 1)
    sys.path.insert(0, str(ROOT / 'hayek'))
    os.environ.setdefault('HAYEK_IMPORT_FACTOR', '0.3')
    import run_hayek as RH
    RH.load_real(); cfg = RH.H.make_cfgs(0.001)
    cr = np.isin(idx[m].month, [11, 12, 1, 2])
    I = sum(np.where(cr, cfg[n].import_cap_crisis, cfg[n].import_cap_normal) for n in cfg)
    return dict(L=L, cfw=cfw, cfp=cfp, other=other, I=np.asarray(I, float), Kw0=Kw0, Kp0=Kp0)


def true_cost(sc, j, cum):
    c0 = SCEN[sc]['true'][j]
    if j in KNOWN:
        return c0
    return c0 * (max(cum, 1.0)) ** np.log2(1 - LEARN)          # Lernkurve ab 1 GW


from numba import njit


@njit(cache=True)
def _core(L, ren, I, kb, kl, kf, kx, eb, el, hb, hl, voll, mci, mcf, mcx, pother):
    T = L.shape[0]; price = np.zeros(T); sh = np.zeros(T)
    sb = 0.5 * hb * kb; sl = 0.5 * hl * kl; op = 0.0
    for t in range(T):
        bal = ren[t] - L[t]
        if bal >= 0:
            c = min(bal, kb, (hb * kb - sb) / eb); sb += c * eb; bal -= c
            c = min(bal, kl, (hl * kl - sl) / el); sl += c * el; bal -= c
            price[t] = 0.0 if bal > 1e-9 else pother
            continue
        need = -bal
        gx = min(need, kx); need -= gx; op += gx * mcx
        q = min(need, kb, sb); sb -= q; need -= q
        q2 = min(need, kl, sl); sl -= q2; need -= q2
        gf = min(need, kf); need -= gf; op += gf * mcf
        im = min(need, I[t]); need -= im; op += im * mci
        sh[t] = need
        if need > 1e-9:
            price[t] = voll
        elif im > 0 or gf > 0:
            price[t] = mci if im > 0 else mcf
        elif q > 0 or q2 > 0:
            price[t] = 0.08
        else:
            price[t] = mcx if gx > 0 else pother
    return sh, price, op


def dispatch(P, y, K):
    """Gemeinsame Einsatzregel (stündlich, gierig), für beide Seiten gleich."""
    L = P['L'] * (1 + LOAD_G) ** y; oth = P['other'] * (1 - CONV_D) ** y
    ren = (P['Kw0'] + K['wind']) * P['cfw'] + (P['Kp0'] + K['pv']) * P['cfp'] + oth
    sh, price, op = _core(L, ren, P['I'], K['bat'], K['ldes'], K['firm'], K['X'], ETA['bat'], ETA['ldes'],
                          HRS['bat'], HRS['ldes'], VOLL, MC_IMP, MC['firm'], MC['X'], P_OTHER)
    return dict(short=float(sh.sum()), op=float(op), price=price)


def revenue_per_gw(P, y, price):
    """Erlös je GW im Vorjahr (Preisnehmer): das, was ein Investor beobachten kann."""
    T = len(price); out = {}
    out['wind'] = float((price * P['cfw']).sum()); out['pv'] = float((price * P['cfp']).sum())
    out['firm'] = float(np.maximum(price - MC['firm'], 0).sum())
    out['X'] = float(np.maximum(price - MC['X'], 0).sum())
    for s, win in (('bat', 24), ('ldes', 24 * 14)):
        r = 0.0; h = HRS[s]
        for a in range(0, T, win):
            p = np.sort(price[a:a + win])
            k = min(h, len(p) // 2)
            r += max(0.0, p[-k:].sum() - p[:k].sum() / ETA[s]) if k else 0.0
        out[s] = r
    return out


def plan_lp(P, y, K, cost):
    """Ausbau für Jahr y: min Σ cost·Δ + Betrieb + VOLL·Fehlmenge, 3-h-Blöcke."""
    B = 3
    def blk(a): n = len(a) // B * B; return a[:n].reshape(-1, B).mean(1)
    L = blk(P['L'] * (1 + LOAD_G) ** y); oth = blk(P['other'] * (1 - CONV_D) ** y)
    cfw, cfp, I = blk(P['cfw']), blk(P['cfp']), blk(P['I'])
    T = len(L)
    hv = ['gf', 'gx', 'imp', 'sh', 'cur', 'cb', 'db', 'sb', 'cl', 'dl', 'sl']
    nh = len(hv); nT = len(TECH)
    def vi(t, n): return nT + t * nh + hv.index(n)
    nv = nT + T * nh
    c = np.zeros(nv)
    for j, tj in enumerate(TECH):
        c[j] = cost[tj]
    for t in range(T):
        c[vi(t, 'gf')] = MC['firm'] * B; c[vi(t, 'gx')] = MC['X'] * B
        c[vi(t, 'imp')] = MC_IMP * B; c[vi(t, 'sh')] = VOLL * B
    R, C, V, beq = [], [], [], []
    Ru, Cu, Vu, bub = [], [], [], []
    def eq(row, col, val): R.append(row); C.append(col); V.append(val)
    def ub(row, col, val): Ru.append(row); Cu.append(col); Vu.append(val)
    r = 0; ru = 0
    for t in range(T):
        # Bilanz (GW-Mittel im Block)
        eq(r, TECH.index('wind'), cfw[t]); eq(r, TECH.index('pv'), cfp[t])
        for n, s in (('gf', 1), ('gx', 1), ('imp', 1), ('sh', 1), ('db', 1), ('dl', 1),
                     ('cur', -1), ('cb', -1), ('cl', -1)):
            eq(r, vi(t, n), s)
        beq.append(L[t] - oth[t] - (P['Kw0'] + K['wind']) * cfw[t] - (P['Kp0'] + K['pv']) * cfp[t]); r += 1
        for (cn, dn, sn, tj) in (('cb', 'db', 'sb', 'bat'), ('cl', 'dl', 'sl', 'ldes')):
            eq(r, vi(t, sn), 1); eq(r, vi(t, cn), -ETA[tj] * B); eq(r, vi(t, dn), B)
            if t > 0:
                eq(r, vi(t - 1, sn), -1); beq.append(0.0)
            else:
                beq.append(0.5 * HRS[tj] * K[tj])
            r += 1
            for n, mult in ((cn, 1), (dn, 1), (sn, HRS[tj])):
                ub(ru, vi(t, n), 1); ub(ru, TECH.index(tj), -mult); bub.append(mult * K[tj]); ru += 1
        for n, tj in (('gf', 'firm'), ('gx', 'X')):
            ub(ru, vi(t, n), 1); ub(ru, TECH.index(tj), -1); bub.append(K[tj]); ru += 1
    Aeq = coo_matrix((V, (R, C)), shape=(r, nv)).tocsr()
    Aub = coo_matrix((Vu, (Ru, Cu)), shape=(ru, nv)).tocsr()
    lb = np.zeros(nv); ubv = np.full(nv, np.inf)
    for j, tj in enumerate(TECH):
        ubv[j] = RATE[tj] if np.isfinite(cost[tj]) else 0.0
    for t in range(T):
        ubv[vi(t, 'imp')] = I[t]
    res = linprog(c, A_ub=Aub, b_ub=bub, A_eq=Aeq, b_eq=beq, bounds=np.column_stack([lb, ubv]), method='highs')
    if res.status != 0:
        raise RuntimeError(res.message)
    return {tj: float(res.x[j]) for j, tj in enumerate(TECH)}


def plan_iter(P, y, K, cost, step=1.0, max_steps=14):
    """Planer mit demselben Betriebsmodell, das auch tatsächlich läuft: Er simuliert das kommende
    Jahr und baut schrittweise (1 GW) die Technik, deren Zubau die Systemkosten (Betrieb +
    VOLL·Fehlmenge) im Verhältnis zu ihren erwarteten Kosten am stärksten senkt."""
    add = {tj: 0.0 for tj in TECH}
    def sysc(Kt):
        r = dispatch(P, y, Kt); return r['op'] + VOLL * r['short']
    for _ in range(max_steps):
        Kt = {tj: K[tj] + add[tj] for tj in TECH}; base = sysc(Kt)
        best, score = None, 0.0
        for tj in TECH:
            if add[tj] + 1e-9 >= RATE[tj] or not np.isfinite(cost[tj]):
                continue
            stp = min(step, RATE[tj] - add[tj])
            K2 = dict(Kt); K2[tj] += stp
            sc_ = ((base - sysc(K2)) / stp - cost[tj]) / cost[tj]
            if sc_ > score:
                best, score = tj, sc_
        if best is None:
            break
        add[best] = min(RATE[best], add[best] + step)
    return add


def simulate(P, sc, side, seed):
    rng = np.random.default_rng(seed)
    K = {tj: 0.0 for tj in TECH}; cum = {tj: 0.0 for tj in TECH}
    built_cost = []                      # (jährliche Kosten je Bau)
    prior = SCEN[sc]['prior']
    nI = 20
    beliefs = {tj: prior[tj] * np.exp(rng.normal(0, 0.4, nI)) for tj in TECH}  # Investoren
    pbelief = {tj: float(prior[tj]) for tj in TECH}                          # Planer
    pvar = {tj: (0.0 if tj in KNOWN else 0.4 ** 2) for tj in TECH}
    observed = {tj: tj in KNOWN for tj in TECH}
    tot = dict(inv=0.0, op=0.0, short=0.0, voll=0.0); hist = []
    last_price = dispatch(P, 0, K)['price']
    for y in range(1, YEARS + 1):
        if side in ('market', 'market_fwd'):
            # market_fwd (Sensitivität): Investoren erwarten die Preise des kommenden Jahres
            # (bekanntes Lastwachstum, heutiger Bestand) statt der Vorjahrespreise
            rev = revenue_per_gw(P, y - 1, last_price if side == 'market' else dispatch(P, y, K)['price'])
            add = {tj: 0.0 for tj in TECH}
            for tj in TECH:
                prof = rev[tj] - beliefs[tj]
                x = np.where(prof > 0, 0.15 * np.minimum(1.0, prof / beliefs[tj]), 0.0)
                add[tj] = float(x.sum())
            for tj in TECH:
                add[tj] = min(add[tj], RATE[tj])
        else:
            if side == 'oracle':
                cost = {tj: true_cost(sc, tj, cum[tj] + 0.5) for tj in TECH}
            elif side == 'pilot':
                cost = {tj: pbelief[tj] * float(np.exp(rng.normal(0, np.sqrt(pvar[tj])))) for tj in TECH}
            else:
                cost = dict(pbelief)
            add = plan_iter(P, y, K, cost)
            if side == 'pilot':
                for tj in TECH:
                    if not observed[tj]:
                        add[tj] = max(min(add[tj], 0.2), 0.2)   # Pilot: genau 0,2 GW bis Kosten bekannt
        # Bauen, wahre Kosten zahlen, Kosten beobachten
        for tj in TECH:
            if add[tj] > 1e-6:
                cum[tj] += add[tj]; K[tj] += add[tj]
                tc = true_cost(sc, tj, cum[tj])
                obs = tc * (1 + 0.1 * rng.standard_normal())
                built_cost.append(tc * add[tj])
                observed[tj] = True
                beliefs[tj] = 0.5 * beliefs[tj] + 0.5 * obs
                pbelief[tj] = 0.5 * pbelief[tj] + 0.5 * obs if pvar[tj] > 0 else pbelief[tj]
                pvar[tj] *= 0.25
        r = dispatch(P, y, K)
        inv = float(sum(built_cost))
        tot['inv'] += inv; tot['op'] += r['op']; tot['short'] += r['short']; tot['voll'] += VOLL * r['short']
        hist.append({'y': y, 'K': dict(K), 'short': r['short'], 'inv': inv})
        last_price = r['price']
    tot['total'] = tot['inv'] + tot['op'] + tot['voll']
    return tot, hist


if __name__ == '__main__':
    P = load_profiles()
    seeds = [int(s) for s in sys.argv[1:]] or [1, 2, 3]
    out = {}
    sides = os.environ.get('E_SIDES', 'market,mean,pilot,oracle').split(',')
    for sc in os.environ.get('E_SCEN', ','.join(SCEN)).split(','):
        for side in sides:
            for sd in (seeds if side in ('market', 'market_fwd', 'pilot') else seeds[:1]):
                tot, hist = simulate(P, sc, side, sd)
                out[f'{sc}|{side}|s{sd}'] = {'tot': tot, 'hist': hist}
                print(sc, side, sd, {k: round(v) for k, v in tot.items()},
                      'Endbestand', {k: round(v, 1) for k, v in hist[-1]['K'].items()}, flush=True)
    (HERE / f"results_entdeckung_{os.environ.get('E_TAG', 'alle')}.json").write_text(json.dumps(out, indent=1))
