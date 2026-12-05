"""PokeAPI CSV reader (the same pin as gen_abilities.py, gen_ev_yields.py and gen_wild_items.py).

The CSV files are downloaded once into the cache folder, a second run needs no network. Everything here is what GX
already takes from PokeAPI for Kanto: abilities, EV yields, wild held items, TM / tutor compatibility, and, for the
cross-generation relatives that pokecrystal does not know, the base data, learnsets and French texts.
"""
import csv
import urllib.request
from collections import defaultdict
from pathlib import Path

POKEAPI_REF = "2829e8496ca3bb078b0b80ce1a1bdeda0792efa7"  # PokeAPI/pokeapi, 2026-07-05 (the pin of Batches 7-9)
URL = "https://raw.githubusercontent.com/PokeAPI/pokeapi/" + POKEAPI_REF + "/data/v2/csv/{}.csv"
FRENCH, ENGLISH = "5", "9"
# learnset source, most recent first (gen_mons.VERSION_GROUPS)
VERSION_GROUPS = [25, 20, 23, 18, 17, 16, 15, 14, 11, 10, 9, 8, 7, 6, 5, 4, 3]
# wild held items: FireRed / LeafGreen, then HeartGold / SoulSilver, then the later games (gen_wild_items.py)
ITEM_VERSIONS = [10, 11, 15, 16] + list(range(17, 50))
GROWTH = {1: "GROWTH_SLOW", 2: "GROWTH_MEDIUM_FAST", 3: "GROWTH_FAST", 4: "GROWTH_MEDIUM_SLOW",
          5: "GROWTH_SLOW", 6: "GROWTH_SLOW"}                      # gen_mons.GROWTH
GENDER = {-1: "GENDER_UNKNOWN", 0: "GENDER_F0", 1: "GENDER_F12_5", 2: "GENDER_F25", 4: "GENDER_F50",
          6: "GENDER_F75", 8: "GENDER_F100"}
TYPES = {1: "NORMAL", 2: "FIGHTING", 3: "FLYING", 4: "POISON", 5: "GROUND", 6: "ROCK", 7: "BUG", 8: "GHOST",
         9: "STEEL", 10: "FIRE", 11: "WATER", 12: "GRASS", 13: "ELECTRIC", 14: "PSYCHIC_TYPE", 15: "ICE",
         16: "DRAGON", 17: "DARK", 18: "FAIRY"}
EGG_GROUPS = ["EGG_MONSTER", "EGG_WATER_1", "EGG_BUG", "EGG_FLYING", "EGG_GROUND", "EGG_FAIRY", "EGG_PLANT",
              "EGG_HUMANSHAPE", "EGG_WATER_3", "EGG_MINERAL", "EGG_INDETERMINATE", "EGG_WATER_2", "EGG_DITTO",
              "EGG_DRAGON", "EGG_NONE"]                            # PokeAPI egg_group ids 1..15, GX order
# PokeAPI item identifier -> GX item constant, for the held items GX has (Batch 9 + the Gen 1-2 evolution items).
# oran / sitrus / lum are the modern names of Crystal's BERRY / GOLD_BERRY / MIRACLEBERRY (gen_wild_items.py).
GX_HELD = {"oran-berry": "BERRY", "sitrus-berry": "GOLD_BERRY", "lum-berry": "MIRACLEBERRY",
           "kings-rock": "KINGS_ROCK", "metal-coat": "METAL_COAT", "dragon-scale": "DRAGON_SCALE",
           "everstone": "EVERSTONE", "leftovers": "LEFTOVERS", "focus-band": "FOCUS_BAND",
           "quick-claw": "QUICK_CLAW", "scope-lens": "SCOPE_LENS", "bright-powder": "BRIGHTPOWDER",
           "expert-belt": "EXPERT_BELT", "life-orb": "LIFE_ORB", "shell-bell": "SHELL_BELL",
           "light-ball": "LIGHT_BALL", "lucky-punch": "LUCKY_PUNCH", "stick": "STICK",
           "thick-club": "THICK_CLUB", "metal-powder": "METAL_POWDER", "lucky-egg": "LUCKY_EGG",
           "amulet-coin": "AMULET_COIN", "smoke-ball": "SMOKE_BALL", "soothe-bell": "SOOTHE_BELL"}


class PokeAPI:
    def __init__(self, cache):
        self.cache = Path(cache).expanduser()
        self.cache.mkdir(parents=True, exist_ok=True)
        self._memo = {}
        self.species = {int(r["id"]): r for r in self.read("pokemon_species")}
        self.default = {int(r["species_id"]): r for r in self.read("pokemon") if r["is_default"] == "1"}
        self.items = {int(r["id"]): r["identifier"] for r in self.read("items")}

    def read(self, name):
        if name not in self._memo:
            path = self.cache / f"{name}.csv"
            if not path.exists() or path.stat().st_size == 0:
                path.write_bytes(urllib.request.urlopen(URL.format(name), timeout=120).read())
            self._memo[name] = list(csv.DictReader(open(path, encoding="utf-8")))
        return self._memo[name]

    def pid(self, national):
        return int(self.default[national]["id"])

    def ident(self, national):
        return self.default[national]["identifier"]

    # ------------------------------------------------------------------ base data of a species
    def stats(self, national):
        out = {}
        for r in self.read("pokemon_stats"):
            if int(r["pokemon_id"]) == self.pid(national):
                out[int(r["stat_id"])] = (int(r["base_stat"]), int(r["effort"]))
        return out

    def types(self, national):
        rows = sorted((int(r["slot"]), TYPES[int(r["type_id"])]) for r in self.read("pokemon_types")
                      if int(r["pokemon_id"]) == self.pid(national))
        t = [x for _, x in rows]
        return tuple(t * 2 if len(t) == 1 else t)

    def species_data(self, national):
        """Catch rate, base exp, growth, gender, egg cycles, egg groups, height (dm), weight (hg) of the latest games."""
        sp, pk = self.species[national], self.default[national]
        groups = [EGG_GROUPS[int(r["egg_group_id"]) - 1] for r in self.read("pokemon_egg_groups")
                  if int(r["species_id"]) == national]
        return {"catch": int(sp["capture_rate"]), "exp": min(255, int(pk["base_experience"] or 100)),
                "growth": GROWTH[int(sp["growth_rate_id"])], "gender": GENDER[int(sp["gender_rate"])],
                "cycles": int(sp["hatch_counter"]), "egg_groups": tuple(groups * 2 if len(groups) == 1 else groups),
                "height": int(pk["height"]), "weight": int(pk["weight"])}

    def evolves_from(self, national):
        v = self.species[national]["evolves_from_species_id"]
        return int(v) if v else None

    def chain_root(self, national):
        while self.evolves_from(national):
            national = self.evolves_from(national)
        return national

    # ------------------------------------------------------------------ abilities (gen_abilities.species_abilities)
    def abilities(self, national):
        ident = {int(r["id"]): r["identifier"] for r in self.read("abilities")}
        slots = {int(r["slot"]): ident[int(r["ability_id"])] for r in self.read("pokemon_abilities")
                 if int(r["pokemon_id"]) == self.pid(national)}
        got = [slots.get(s) for s in (1, 2, 3)]
        normal = list(dict.fromkeys(a for a in got[:2] if a))
        hidden = got[2] if got[2] and got[2] not in normal else None
        return normal[0], normal[1] if len(normal) > 1 else None, hidden

    # ------------------------------------------------------------------ wild held items (gen_wild_items.py rule)
    def wild_items(self, national):
        """(common 50 %, rare 5 %) as PokeAPI identifiers (None = none), from the first game with data."""
        pid = self.pid(national)
        by_version = defaultdict(list)
        for r in self.read("pokemon_items"):
            if int(r["pokemon_id"]) == pid:
                by_version[int(r["version_id"])].append((int(r["rarity"]), self.items[int(r["item_id"])]))
        for v in ITEM_VERSIONS:
            if v in by_version:
                rows = by_version[v]
                common = next((i for rar, i in rows if rar in (50, 100)), None)
                rare = next((i for rar, i in rows if rar in (5, 1)), None)
                if any(rar == 100 for rar, _ in rows):
                    rare = common
                return common, rare
        return None, None

    # ------------------------------------------------------------------ moves
    def move_ids(self):
        return {r["identifier"]: int(r["id"]) for r in self.read("moves")}

    def learns_any(self):
        """{pokemon id: {move id}}: every move the default form learns, by any method in any game (the TM and tutor rule)."""
        if "_learns" not in self._memo:
            out = defaultdict(set)
            for r in self.read("pokemon_moves"):
                out[int(r["pokemon_id"])].add(int(r["move_id"]))
            self._memo["_learns"] = out
        return self._memo["_learns"]

    def level_moves(self, national):
        """[(level, move id)] by level-up in the most recent version group that has any (gen_mons.learnset)."""
        pid = self.pid(national)
        rows = [(int(r["version_group_id"]), int(r["move_id"]), int(r["level"] or 0))
                for r in self.read("pokemon_moves") if int(r["pokemon_id"]) == pid and r["pokemon_move_method_id"] == "1"]
        groups = {g for g, _, _ in rows}
        vg = next(g for g in VERSION_GROUPS if g in groups)
        return sorted({(max(1, lvl), mid) for g, mid, lvl in rows if g == vg})

    # ------------------------------------------------------------------ names and Pokédex texts
    def name(self, national, lang):
        for r in self.read("pokemon_species_names"):
            if int(r["pokemon_species_id"]) == national and r["local_language_id"] == lang:
                return r["name"], r["genus"]
        raise KeyError(national)

    def flavor(self, national, lang):
        """Texts in a language, most recent version first."""
        rows = [(int(r["version_id"]), r["flavor_text"]) for r in self.read("pokemon_species_flavor_text")
                if int(r["species_id"]) == national and r["language_id"] == lang]
        return [t for _, t in sorted(rows, reverse=True)]

    def evolution_rows(self, national):
        """The PokeAPI evolution conditions that lead to this species."""
        return [r for r in self.read("pokemon_evolution") if int(r["evolved_species_id"]) == national]
