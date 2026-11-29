"""
forecast.py – Prognose mit realistischem Fehler für den MPC (Stufe 4)
=====================================================================
Bisher stand die 72h-Vorausschau nur als Parameter im Code. Dieses Modul
liefert dem Knotenregler eine echte Vorausschau, ohne in die wahre Zukunft
zu schauen: Jeder Prognosewert ist der spätere Istwert mal (1 + Fehler).

Fehlermodell (je Stunde t neu gezogen, Fehler wächst mit der Wurzel des Horizonts):
  sigma(k) = SIGMA_24 * sqrt(k / 24)
  Erzeugung (wind-/PV-dominiert): SIGMA_24 = 0,20
  Strom- und Wärmelast:           SIGMA_24 = 0,05
Größenordnung orientiert an typischen Day-ahead-Prognosefehlern; die Werte
sind Annahmen und lassen sich über die Konstanten variieren.

Ergebnis je Knoten und Stunde t:
  elec_short[t] = prognostizierte Strommenge, die in t+1..t+H weder Erzeugung
                  noch Import decken -> muss aus dem Speicher kommen
  heat_short[t] = dasselbe für Wärme (nach KWK und P2H-Potenzial)
"""
import numpy as np

HORIZON_H = 24
SIGMA_24_GEN = 0.20
SIGMA_24_LOAD = 0.05
SEED = 7


def _noisy_window_sum(actual_need_fn, prod, demand, hs, hd, H, rng):
    """Hilfsfunktion: liefert für jedes t die Summe der prognostizierten Lücken."""
    T = len(prod)
    k = np.arange(1, H + 1)
    s_gen = SIGMA_24_GEN * np.sqrt(k / 24.0)
    s_load = SIGMA_24_LOAD * np.sqrt(k / 24.0)
    e_short = np.zeros(T)
    h_short = np.zeros(T)
    for t in range(T - 1):
        hi = min(T, t + 1 + H)
        n = hi - (t + 1)
        if n <= 0:
            continue
        sl = slice(t + 1, hi)
        g = prod[sl] * (1 + rng.normal(0, s_gen[:n]))
        d = demand[sl] * (1 + rng.normal(0, s_load[:n]))
        hsup = hs[sl] * (1 + rng.normal(0, s_load[:n]))
        hdem = hd[sl] * (1 + rng.normal(0, s_load[:n]))
        e, h = actual_need_fn(g, d, hsup, hdem, sl)
        e_short[t] = e
        h_short[t] = h
    return e_short, h_short


def make_forecasts(regions, cfgs, import_cap_by_node, H=HORIZON_H, seed=SEED,
                   sigma_gen=None, sigma_load=None):
    """regions: {node: DataFrame}, cfgs: {node: NodeConfig},
    import_cap_by_node: {node: np.array} (Importgrenze je Stunde).
    Gibt {node: {'elec_short': arr, 'heat_short': arr}} zurück."""
    global SIGMA_24_GEN, SIGMA_24_LOAD
    old = (SIGMA_24_GEN, SIGMA_24_LOAD)
    if sigma_gen is not None:
        SIGMA_24_GEN = sigma_gen
    if sigma_load is not None:
        SIGMA_24_LOAD = sigma_load
    from node_base import P2H_MAX_GWH_H, P2H_EFFICIENCY
    rng = np.random.default_rng(seed)
    out = {}
    try:
        for n, df in regions.items():
            prod = df['erzeugung_gesamt'].to_numpy(float)
            dem = df['last'].to_numpy(float)
            hs = df['heat_supply'].to_numpy(float)
            hd = df['heat_demand'].to_numpy(float)
            icap = np.asarray(import_cap_by_node[n], float)

            def need(g, d, hsup, hdem, sl, icap=icap):
                e_gap = np.maximum(0.0, d - g * 1.20 - icap[sl]).sum()
                p2h_pot = np.minimum(P2H_MAX_GWH_H, icap[sl] * 0.3) * P2H_EFFICIENCY
                h_gap = np.maximum(0.0, hdem - hsup - p2h_pot).sum()
                return e_gap, h_gap

            e_s, h_s = _noisy_window_sum(need, prod, dem, hs, hd, H, rng)
            out[n] = {'elec_short': e_s, 'heat_short': h_s}
    finally:
        SIGMA_24_GEN, SIGMA_24_LOAD = old
    return out


def make_price_forecasts(regions, H=HORIZON_H, seed=SEED + 1):
    """Terminpreis-Prognose für den Markt: mittleres prognostiziertes Verhältnis
    Bedarf/Angebot über t+1..t+H, mit demselben Fehlermodell wie für Cybersyn.
    Gibt {node: {'fwd_elec': arr, 'fwd_heat': arr}} zurück (Preisverhältnis, 1 = Normal)."""
    rng = np.random.default_rng(seed)
    k = np.arange(1, H + 1)
    s_gen = SIGMA_24_GEN * np.sqrt(k / 24.0)
    s_load = SIGMA_24_LOAD * np.sqrt(k / 24.0)
    out = {}
    for n, df in regions.items():
        prod = df['erzeugung_gesamt'].to_numpy(float)
        dem = df['last'].to_numpy(float)
        hs = df['heat_supply'].to_numpy(float)
        hd = df['heat_demand'].to_numpy(float)
        T = len(prod)
        fe = np.ones(T); fh = np.ones(T)
        for t in range(T - 1):
            hi = min(T, t + 1 + H); m = hi - (t + 1)
            sl = slice(t + 1, hi)
            g = prod[sl] * (1 + rng.normal(0, s_gen[:m]))
            d = dem[sl] * (1 + rng.normal(0, s_load[:m]))
            hsu = hs[sl] * (1 + rng.normal(0, s_load[:m]))
            hde = hd[sl] * (1 + rng.normal(0, s_load[:m]))
            fe[t] = float(np.clip(d / np.maximum(g, 1e-3), 0.2, 5.0).mean())
            fh[t] = float(np.clip(hde / np.maximum(hsu, 1e-3), 0.2, 5.0).mean())
        out[n] = {'fwd_elec': fe, 'fwd_heat': fh}
    return out
