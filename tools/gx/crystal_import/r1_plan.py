"""Lot 12.4: what a map needs to know about the others (warp numbers, scene slots, gateways, script warps)."""
import re
from collections import defaultdict

from .header_v2 import CLOSED_TARGETS, GATEWAY_TARGETS, v2_warps

GATEWAY_NAMES = {("VICTORY_ROAD_GATE", 3): "GATEWAY_TO_HUB_EAST", ("VICTORY_ROAD_GATE", 7): "GATEWAY_TO_HUB_WEST",
                 ("INDIGO_PLATEAU_POKECENTER_1F", 4): "GATEWAY_TO_INDIGO_LOBBY", ("HALL_OF_FAME", 1): "GATEWAY_TO_HALL_OF_FAME",
                 ("HALL_OF_FAME", 2): "GATEWAY_TO_HALL_OF_FAME"}


class PlanMixin:
    def warp_plan(self, name):
        """(kept warps, index map old 1-based -> new 1-based or None, dead warps)."""
        c = self.c
        m = c.map(name)
        warps, dead = v2_warps(c, m)
        kept, newidx = [], {}
        for i, w in enumerate(m.warps, 1):
            if w[2] in CLOSED_TARGETS or w in dead:
                newidx[i] = None
                continue
            kept.append(w)
            newidx[i] = len(kept)
        return kept, newidx, dead

    def prepare(self):
        c = self.c
        self.plans = {n: self.warp_plan(n) for n in self.names}
        self.newidx = {n: p[1] for n, p in self.plans.items()}
        # scene slots: one per map with scene scripts, in map order (append-only once released)
        self.slots, k = {}, 0
        for n in self.names:
            if c.map(n).scenes:
                self.slots[n] = k
                k += 1
        self.arrivals = defaultdict(list)
        self.gate_targets = {}
        for n in self.names:
            for i, (x, y, dmap, dwarp) in enumerate(self.plans[n][0], 1):
                if dmap == "VICTORY_ROAD_GATE" and dwarp == 3:
                    self.gate_targets["GATEWAY_TO_ROUTE_26"] = (n, i)
                if dmap == "VICTORY_ROAD_GATE" and dwarp == 7:
                    self.gate_targets["GATEWAY_TO_ROUTE_28"] = (n, i)
        # `warp MAP, x, y` of a script: the warp of the destination that stands on (x, y), else an arrival-only entry
        for n in self.names:
            for b in self.raw[n].blocks:
                for line in b.lines:
                    s = line.split(";")[0].strip()
                    m = re.match(r"(warp|warpfacing)\s+(.*)", s)
                    if not m:
                        continue
                    a = [t.strip() for t in m.group(2).split(",")]
                    a = a[1:] if m.group(1) == "warpfacing" else a
                    if len(a) == 3 and a[0] in self.name_of_const:
                        self.warp_at(self.name_of_const[a[0]], int(a[1], 0), int(a[2], 0))

    def warp_at(self, dn, x, y):
        kept = self.plans[dn][0]
        for i, w in enumerate(kept, 1):
            if (w[0], w[1]) == (x, y):
                return i
        lst = self.arrivals[dn]
        if (x, y) not in lst:
            lst.append((x, y))
        return len(kept) + lst.index((x, y)) + 1

    def gateway_for(self, dmap, dwarp):
        if (dmap, dwarp) in GATEWAY_NAMES:
            return GATEWAY_NAMES[(dmap, dwarp)]
        raise ValueError(f"a warp to {dmap} {dwarp} has no gateway and is not closed")

    def ctx(self):
        return {"newidx": self.newidx, "slots": self.slots, "gateways": {}, "arrivals": self.arrivals,
                "gateway_for": self.gateway_for, "warp_at": self.warp_at}
