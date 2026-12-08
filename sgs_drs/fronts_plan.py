"""Two-front mine plan: the contact from Ref04 Fig. 15, the oxide/sulphide split from Fig. 19a.

With the ore type set by location (oxide above the contact, sulphide below it), one top-down
front feeds almost no sulphide until it reaches the contact and then almost only sulphide
(at the Fig. 15 contact the legacy plan gives 0% sulphide in P1-P26 and 47% in P27-P50).
Ref04 Fig. 19a has 26.6% sulphide in P1-P26 and 38.6% in P27-P50, so its mine works above
and below the contact at once; the paper does not show where (the Fig. 18b panel starts at
P19). This plan does the same with two fronts:

* oxide front: the blocks above the contact, in the legacy order (mine_plan.build_mining_sequence)
* sulphide front: the blocks below it, in the same order

Each period plans ``capacity`` t of ore (ref04_plan.period_capacity: nameplate rate x campaign
days, or the Fig. 19a totals), of which the Fig. 19a sulphide share comes from the sulphide
front. Inside a period the fronts alternate block by block (the front further behind its
target goes next), so each ~2 kt parcel carries about the period's share. If a front runs out
of ore, the other supplies the rest of the plan. After P50 the share is the P27-P50 share of
Fig. 19a. Development waste travels with its front. The timing is a calibration to Fig. 19a,
not a published plan.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .mine_plan import MiningSequence

OXIDE_FRONT, SULPHIDE_FRONT = 0, 1


@dataclass
class FrontsPlan:
    """The plan block by block in delivery order (the legacy blocks, reordered)."""

    nodes: np.ndarray            # flat node indices, delivery order
    is_ore: np.ndarray
    is_drift: np.ndarray
    tonnes: np.ndarray
    au: np.ndarray               # diluted g/t
    ag: np.ndarray
    period: np.ndarray           # planned period (1 = P1)
    front: np.ndarray            # OXIDE_FRONT or SULPHIDE_FRONT
    capacity: np.ndarray         # planned ore per period (index 0 = P1), t
    share: np.ndarray            # planned sulphide share of the ore per period (index 0 = P1)
    share_after: float           # planned sulphide share after the last listed period
    delivery_order: str = "round_robin"   # for ref04_plan.build_plan_parcels

    def sequence(self, parcel_tonnes: float) -> MiningSequence:
        """As a MiningSequence: parcels of about ``parcel_tonnes`` t of ore that never span two
        periods; waste blocks get parcel -1 (mine_plan.build_parcels puts them with the next
        parcel)."""
        pid = np.full(len(self.nodes), -1)
        n = 0
        for k in np.unique(self.period):
            idx = np.flatnonzero((self.period == k) & self.is_ore)
            if not len(idx):
                continue
            before = np.cumsum(self.tonnes[idx]) - self.tonnes[idx]
            pid[idx] = n + (before // parcel_tonnes).astype(int)
            n = int(pid[idx].max()) + 1
        return MiningSequence(self.nodes, self.is_ore, self.is_drift, self.tonnes, self.au, self.ag, pid, n)


def build_fronts_plan(seq: MiningSequence, sulphide_node: np.ndarray, capacity: np.ndarray,
                      share: np.ndarray, share_after: float) -> FrontsPlan:
    """Reorder ``seq`` into two fronts split by ``sulphide_node`` (bool per grid node).

    ``capacity`` and ``share`` give the planned ore (t) and sulphide share of each period
    (index 0 = P1); past their end the last capacity and ``share_after`` are used.
    """
    side = np.asarray(sulphide_node)[seq.nodes]
    queues = [np.flatnonzero(~side), np.flatnonzero(side)]
    ore, t = seq.is_ore, seq.tonnes
    # Position (in each queue) of its last ore block: past it a front has only waste left
    last_ore = [int(np.flatnonzero(ore[q])[-1]) if ore[q].any() else -1 for q in queues]
    ptr = [0, 0]
    order: list[int] = []
    period: list[int] = []
    k = 0
    while ptr[0] < len(queues[0]) or ptr[1] < len(queues[1]):
        cap = float(capacity[k]) if k < len(capacity) else float(capacity[-1])
        s = float(share[k]) if k < len(share) else float(share_after)
        target = np.array([(1.0 - s) * cap, s * cap])
        got = np.zeros(2)
        while got.sum() < cap:
            has_ore = [ptr[j] <= last_ore[j] for j in (0, 1)]
            if not any(has_ore):
                for j in (0, 1):                     # only waste left: append it, then stop
                    rest = queues[j][ptr[j]:]
                    order += rest.tolist()
                    period += [k + 1] * len(rest)
                    ptr[j] = len(queues[j])
                break
            if all(has_ore):
                behind = [got[j] / target[j] if target[j] > 0 else np.inf for j in (0, 1)]
                j = int(np.argmin(behind))
            else:
                j = 0 if has_ore[0] else 1
            while True:                              # take blocks up to the front's next ore block
                i = int(queues[j][ptr[j]])
                ptr[j] += 1
                order.append(i)
                period.append(k + 1)
                if ore[i]:
                    got[j] += t[i]
                    break
        k += 1
    o = np.asarray(order, int)
    return FrontsPlan(seq.nodes[o], seq.is_ore[o], seq.is_drift[o], seq.tonnes[o], seq.au[o], seq.ag[o],
                      np.asarray(period, int), side[o].astype(int), np.asarray(capacity, float),
                      np.asarray(share, float), float(share_after))
