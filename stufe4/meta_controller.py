"""
meta_controller.py – Fraktaler VSM Meta-Controller für Norddeutschland
======================================================================
Koordiniert drei regionale Knoten (Hamburg, Schleswig-Holstein, Niedersachsen)
nach Stafford Beers Viable System Model:

  System 1: Knoten (Hamburg, SH, NDS) – autonome operative Einheiten
  System 2: Koordination (Überschuss-/Defizit-Ausgleich zwischen Knoten)
  System 3: Steuerung (Meta-MPC mit 168h Vorausschau)
  System 4: Intelligenz (Wetterprognosen, saisonale Planung)
  System 5: Normative Ebene (Politische Ziele: Solidaritätsindex, CO2)

Übertragungskapazitäten (Bundesnetzagentur):
  Hamburg ↔ SH:  3.5 GWh/h
  Hamburg ↔ NDS: 2.8 GWh/h
  SH ↔ NDS:      1.2 GWh/h
"""

import numpy as np
from collections import deque

# Übertragungskapazitäten (GWh/h)
CAPACITY = {
    ('HH', 'SH'):  3.5,
    ('SH', 'HH'):  3.5,
    ('HH', 'NDS'): 2.8,
    ('NDS', 'HH'): 2.8,
    ('SH', 'NDS'): 1.2,
    ('NDS', 'SH'): 1.2,
}

NODES = ['HH', 'SH', 'NDS']

# Vorausschauende Planung (Runde 0): Reichweite = Speicher / mittlerer Abfluss
PLAN_ENABLED      = True   # Runde 0 an/aus (für Vergleichsläufe)
PLAN_WINDOW_H     = 6      # Stunden für den beobachteten Speicherabfluss
PLAN_TARGET_H     = 24     # Zielreichweite jedes Knotens
PLAN_DONOR_MIN_H  = 48     # Geber nur mit mindestens dieser Reichweite ...
PLAN_DONOR_MIN_SOC = 0.40  # ... und mindestens diesem Füllstand
PLAN_SHARE        = 0.50   # max. Anteil der Geberreserve pro Stunde


class MetaAlgedonicChannel:
    """
    Meta-Algedonic Channel: Wenn ein Knoten > 3 Stunden in Krise,
    sind Nachbar-Knoten zur Solidaritäts-Abgabe verpflichtet.
    """
    def __init__(self):
        self.crisis_counters = {n: 0 for n in NODES}
        self.solidarity_active = {n: False for n in NODES}
        self.events = []

    def update(self, timestamp, node_crisis: dict):
        """
        Aktualisiert Krisenstatus aller Knoten.
        Gibt zurück: Dict {node: True wenn Solidarität erforderlich}.
        """
        for node, in_crisis in node_crisis.items():
            if in_crisis:
                self.crisis_counters[node] += 1
            else:
                self.crisis_counters[node] = 0

            was_active = self.solidarity_active[node]
            self.solidarity_active[node] = self.crisis_counters[node] >= 3

            if self.solidarity_active[node] and not was_active:
                self.events.append({
                    'time': str(timestamp),
                    'node_in_crisis': node,
                    'crisis_hours': self.crisis_counters[node],
                })

        return dict(self.solidarity_active)


class CybersynMetaController:
    """
    Kybernetischer Meta-Controller (Cybersyn-Modus).
    Transfers sind bedarfsbasiert; Solidaritätspflicht bei Krise.
    """
    def __init__(self):
        self.meta_alg         = MetaAlgedonicChannel()
        self.mandatory_transfers = []  # Für Solidaritätsindex
        self.planned_transfers   = []  # Vorausschauende Planumverteilung
        self.total_transfers     = []
        # Speicherverlauf je Knoten für die Reichweitenplanung (System 3/4)
        self.hist = {n: {'elec': deque(maxlen=PLAN_WINDOW_H + 1),
                         'heat': deque(maxlen=PLAN_WINDOW_H + 1)} for n in NODES}

    def coordinate(self, timestamp, node_results: dict):
        """
        Koordiniert Transfers zwischen Knoten.
        node_results: {node_name: step_result_dict}
        Gibt zurück: {node_name: {'transfer_in_elec': x, 'transfer_in_heat': x}}
        """
        # Krisenstatus abfragen
        node_crisis = {n: node_results[n]['in_crisis'] for n in NODES}
        solidarity_required = self.meta_alg.update(timestamp, node_crisis)

        # Surplus / Deficit für jeden Knoten
        elec_surplus = {n: node_results[n]['elec_surplus'] for n in NODES}
        elec_deficit = {n: node_results[n]['elec_deficit'] for n in NODES}
        heat_surplus = {n: node_results[n]['heat_surplus'] for n in NODES}
        heat_deficit = {n: node_results[n]['heat_deficit'] for n in NODES}

        transfers = {n: {'elec': 0.0, 'heat': 0.0, 'is_mandatory': False}
                     for n in NODES}
        line_load = {k: 0.0 for k in CAPACITY}

        # ── Runde 0: Vorausschauende Planumverteilung ───────────────────────
        # Der Plan schaut nicht in die Zukunft, sondern auf den beobachteten
        # Zustand: Wie viele Stunden reicht der Speicher jedes Knotens beim
        # aktuellen Abfluss? Knoten unter der Zielreichweite bekommen Reserven
        # von Knoten mit großer Reichweite, BEVOR eine Krise entsteht.
        reserve_elec0 = {n: node_results[n].get('reserve_elec', 0.0) for n in NODES}
        reserve_heat0 = {n: node_results[n].get('reserve_heat', 0.0) for n in NODES}
        plan_draws = {n: {'elec': 0.0, 'heat': 0.0} for n in NODES}
        cov, gap = {}, {}
        for n in NODES:
            for sec in ('elec', 'heat'):
                soc = node_results[n].get(f'{sec}_storage', 0.0)
                h = self.hist[n][sec]
                h.append(soc)
                drain = max(0.0, (h[0] - h[-1]) / max(len(h) - 1, 1)) if len(h) > 1 else 0.0
                cov[(n, sec)] = soc / drain if drain > 1e-6 else float('inf')
                gap[(n, sec)] = max(0.0, PLAN_TARGET_H * drain - soc) if drain > 1e-6 else 0.0
        caps = {n: node_results[n].get('_caps', {}) for n in NODES}
        for sec, res0 in ((('elec', reserve_elec0), ('heat', reserve_heat0)) if PLAN_ENABLED else ()):
            for r in sorted(NODES, key=lambda n: cov[(n, sec)]):
                need = gap[(r, sec)]
                if need <= 0.001 or cov[(r, sec)] >= PLAN_TARGET_H:
                    continue
                for d in sorted(NODES, key=lambda n: cov[(n, sec)], reverse=True):
                    if d == r or (d, r) not in CAPACITY:
                        continue
                    soc_ratio = caps[d].get(f'{sec}_soc_ratio', 0.0)
                    if cov[(d, sec)] < PLAN_DONOR_MIN_H or soc_ratio < PLAN_DONOR_MIN_SOC:
                        continue
                    rem = CAPACITY[(d, r)] - line_load.get((d, r), 0.0)
                    amt = min(res0[d] * PLAN_SHARE, need, rem)
                    if amt <= 0.001:
                        continue
                    transfers[r][sec] += amt
                    res0[d] -= amt
                    plan_draws[d][sec] += amt
                    line_load[(d, r)] += amt
                    need -= amt
                    self.planned_transfers.append(amt)
                    self.total_transfers.append(amt)

        # ── Runde 1: Pflicht-Solidarität (Krisenpflichtig) ──────────────────
        # Bedarf = Restdefizit + abgeworfene Last (need_*). Geber geben aus
        # Überschuss UND aus ihrer Speicherreserve (über 20 % Füllstand).
        # Vorher nur aus Überschuss nach vollem Speicher – der ist in einer
        # Krise fast immer null, deshalb blieb der Index bei 0.
        reserve_elec = dict(reserve_elec0)
        reserve_heat = dict(reserve_heat0)
        draws = plan_draws
        for deficit_node in NODES:
            if not solidarity_required[deficit_node]:
                continue
            ed = node_results[deficit_node].get('need_elec', elec_deficit[deficit_node])
            hd = node_results[deficit_node].get('need_heat', heat_deficit[deficit_node])
            if ed <= 0.001 and hd <= 0.001:
                continue

            for surplus_node in NODES:
                if surplus_node == deficit_node or solidarity_required[surplus_node]:
                    continue          # Knoten in eigener Krise geben nichts ab
                cap_key = (surplus_node, deficit_node)
                if cap_key not in CAPACITY:
                    continue
                remaining_cap = CAPACITY[cap_key] - line_load.get(cap_key, 0.0)
                if remaining_cap <= 0.001:
                    continue

                # Obligatorischer Transfer: bis zu 80 % von Überschuss + Reserve
                e_from_sur = min(elec_surplus[surplus_node] * 0.80, ed, remaining_cap)
                e_from_res = min(reserve_elec[surplus_node] * 0.80, ed - e_from_sur,
                                 remaining_cap - e_from_sur)
                elec_share = e_from_sur + e_from_res
                rc = remaining_cap - elec_share
                h_from_sur = min(heat_surplus[surplus_node] * 0.80, hd, rc)
                h_from_res = min(reserve_heat[surplus_node] * 0.80, hd - h_from_sur,
                                 rc - h_from_sur)
                heat_share = h_from_sur + h_from_res

                if elec_share > 0.001 or heat_share > 0.001:
                    transfers[deficit_node]['elec']         += elec_share
                    transfers[deficit_node]['heat']         += heat_share
                    transfers[deficit_node]['is_mandatory']  = True
                    elec_surplus[surplus_node] -= e_from_sur
                    heat_surplus[surplus_node] -= h_from_sur
                    reserve_elec[surplus_node] -= e_from_res
                    reserve_heat[surplus_node] -= h_from_res
                    draws[surplus_node]['elec'] += e_from_res
                    draws[surplus_node]['heat'] += h_from_res
                    line_load[cap_key]         += elec_share + heat_share
                    ed -= elec_share
                    hd -= heat_share

                    self.mandatory_transfers.append(elec_share + heat_share)
                    self.total_transfers.append(elec_share + heat_share)

        # ── Runde 2: Freiwillige Bedarfs-Transfers (kein Krisenstatus nötig) ─
        for deficit_node in NODES:
            ed = max(0.0, elec_deficit[deficit_node] - transfers[deficit_node]['elec'])
            hd = max(0.0, heat_deficit[deficit_node] - transfers[deficit_node]['heat'])
            if ed <= 0.001 and hd <= 0.001:
                continue

            for surplus_node in sorted(NODES,
                                       key=lambda n: elec_surplus[n] + heat_surplus[n],
                                       reverse=True):
                if surplus_node == deficit_node:
                    continue
                cap_key = (surplus_node, deficit_node)
                if cap_key not in CAPACITY:
                    continue
                remaining_cap = CAPACITY[cap_key] - line_load.get(cap_key, 0.0)
                if remaining_cap <= 0.001:
                    continue

                elec_share = min(elec_surplus[surplus_node] * 0.50, ed, remaining_cap)
                heat_share = min(heat_surplus[surplus_node] * 0.50, hd,
                                 remaining_cap - elec_share)

                if elec_share > 0.001 or heat_share > 0.001:
                    transfers[deficit_node]['elec'] += elec_share
                    transfers[deficit_node]['heat'] += heat_share
                    elec_surplus[surplus_node] -= elec_share
                    heat_surplus[surplus_node] -= heat_share
                    line_load[cap_key]         += elec_share + heat_share
                    ed -= elec_share
                    hd -= heat_share
                    self.total_transfers.append(elec_share + heat_share)

        return {n: {'transfer_in_elec': transfers[n]['elec'],
                    'transfer_in_heat': transfers[n]['heat'],
                    'storage_draw_elec': draws[n]['elec'],
                    'storage_draw_heat': draws[n]['heat']}
                for n in NODES}, line_load

    @property
    def planning_share(self):
        """Anteil vorausschauend geplanter Transfers an allen Transfers."""
        total = sum(self.total_transfers)
        return sum(self.planned_transfers) / total if total > 0.001 else 0.0

    @property
    def solidarity_index(self):
        """Anteil Pflicht-Transfers an Gesamt-Transfers (nur Cybersyn)."""
        total = sum(self.total_transfers)
        if total < 0.001:
            return 0.0
        return sum(self.mandatory_transfers) / total


class MarketMetaController:
    """
    Markt-Koordinator.
    Transfers nur bei positivem Preisspreiz (> 10 EUR/MWh Schwelle).
    Keine Solidaritätspflicht.
    """
    def __init__(self, spread_threshold=0.01):
        """spread_threshold in GWh-Äquivalent (0.01 = 10 EUR/MWh)."""
        self.spread_threshold = spread_threshold
        self.total_transfers  = []

    def coordinate(self, timestamp, node_results: dict):
        """
        Koordiniert marktbasierte Transfers.
        Kein Zwang – nur wenn Preisspreiz vorhanden und Surplus verfügbar.
        """
        elec_surplus = {n: node_results[n]['elec_surplus'] for n in NODES}
        elec_deficit = {n: node_results[n]['elec_deficit'] for n in NODES}
        heat_surplus = {n: node_results[n]['heat_surplus'] for n in NODES}
        heat_deficit = {n: node_results[n]['heat_deficit'] for n in NODES}

        transfers = {n: {'elec': 0.0, 'heat': 0.0} for n in NODES}
        line_load = {k: 0.0 for k in CAPACITY}

        for deficit_node in NODES:
            ed = elec_deficit[deficit_node]
            hd = heat_deficit[deficit_node]
            if ed <= self.spread_threshold and hd <= self.spread_threshold:
                continue  # Kein signifikanter Bedarf → kein Marktanreiz

            for surplus_node in NODES:
                if surplus_node == deficit_node:
                    continue
                cap_key = (surplus_node, deficit_node)
                if cap_key not in CAPACITY:
                    continue
                remaining_cap = CAPACITY[cap_key] - line_load.get(cap_key, 0.0)
                if remaining_cap <= 0.001:
                    continue

                # Markt: max 40% des Surplus (Rest für eigene Preisoptimierung)
                elec_share = min(elec_surplus[surplus_node] * 0.40, ed, remaining_cap)
                heat_share = min(heat_surplus[surplus_node] * 0.40, hd,
                                 remaining_cap - elec_share)

                if elec_share > 0.001 or heat_share > 0.001:
                    transfers[deficit_node]['elec'] += elec_share
                    transfers[deficit_node]['heat'] += heat_share
                    elec_surplus[surplus_node] -= elec_share
                    heat_surplus[surplus_node] -= heat_share
                    line_load[cap_key]         += elec_share + heat_share
                    ed -= elec_share
                    hd -= heat_share
                    self.total_transfers.append(elec_share + heat_share)

        return {n: {'transfer_in_elec': transfers[n]['elec'],
                    'transfer_in_heat': transfers[n]['heat']}
                for n in NODES}, line_load
