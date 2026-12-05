"""Builds one record per species: every field, and where it was lifted from.

The 78 Gen 2 species that GX lacks come from pokecrystal (what the user asked to lift) and its French twin; the
GX-specific fields (abilities, EV yields, wild items, TM and tutor compatibility, types) come from PokeAPI at the pin
GX already uses for Kanto. The 16 cross-generation relatives of the plan come from PokeAPI entirely (the games after
Gen 2 are not in pokecrystal), with the pictures of Polished Crystal and the French texts of PokeAPI.
"""
import re
import unicodedata

from .crystal import Crystal
from .gx import GX, width
from .pokeapi import GX_HELD, PokeAPI

STAT_IDS = [1, 2, 3, 6, 4, 5]          # HP, Atk, Def, Spe, SpA, SpD (gen_ev_yields.py)

# The 16 relatives: GX adds "every evolution and pre-evolution", except the ones that only exist as a regional form.
# const -> (national dex number, PokeAPI identifier, Polished Crystal picture folder or None, Pokeemerald-expansion folder)
RELATIVES = {
    "AZURILL": (298, "azurill"), "WYNAUT": (360, "wynaut"), "AMBIPOM": (424, "ambipom"),
    "MISMAGIUS": (429, "mismagius"), "HONCHKROW": (430, "honchkrow"), "BONSLY": (438, "bonsly"),
    "MANTYKE": (458, "mantyke"), "WEAVILE": (461, "weavile"), "TOGEKISS": (468, "togekiss"),
    "YANMEGA": (469, "yanmega"), "GLISCOR": (472, "gliscor"), "MAMOSWINE": (473, "mamoswine"),
    "WYRDEER": (899, "wyrdeer"), "URSALUNA": (901, "ursaluna"), "FARIGIRAF": (981, "farigiraf"),
    "DUDUNSPARCE": (982, "dudunsparce"),
}
EXCLUDED_REGIONAL = ["cursola (Galarian Corsola)", "sneasler (Hisuian Sneasel)", "overqwil (Hisuian Qwilfish)",
                     "clodsire (Paldean Wooper)"]
POLISHED_FOLDER = {"DUDUNSPARCE": "dudunsparce_two_segment"}     # the others: the constant in lower case

# Evolution of a Johto species into a relative, or of a baby into its Gen 2 species. GX's engine has no "holds an item
# at night", "knows a move" or "with a party member" condition, so, like Tangrowth (level 33) and Annihilape
# (level 35) before them, the modern conditions are simplified: an item when the item is the condition, the level at
# which the species learns the required move when the move is, a fixed level otherwise. A proposal, not a decision.
# parent const -> (kind, value, target, fallback level, what the games ask)
RELATIVE_EVOS = {
    "AZURILL": [("HAPPINESS", "TR_ANYTIME", "MARILL", None, "happiness")],
    "WYNAUT": [("LEVEL", 15, "WOBBUFFET", None, "level 15")],
    "BONSLY": [("MOVE", "mimic", "SUDOWOODO", 17, "level up knowing Mimic")],
    "MANTYKE": [("LEVEL", 32, "MANTINE", None, "level up with a Remoraid in the party")],
    "SNEASEL": [("ITEM", "RAZOR_CLAW", "WEAVILE", None, "level up holding a Razor Claw at night")],
    "PILOSWINE": [("MOVE", "ancient-power", "MAMOSWINE", 33, "level up knowing Ancient Power")],
    "YANMA": [("MOVE", "ancient-power", "YANMEGA", 33, "level up knowing Ancient Power")],
    "MURKROW": [("ITEM", "DUSK_STONE", "HONCHKROW", None, "Dusk Stone")],
    "MISDREAVUS": [("ITEM", "DUSK_STONE", "MISMAGIUS", None, "Dusk Stone")],
    "TOGETIC": [("ITEM", "SHINY_STONE", "TOGEKISS", None, "Shiny Stone")],
    "GLIGAR": [("ITEM", "RAZOR_FANG", "GLISCOR", None, "level up holding a Razor Fang at night")],
    "AIPOM": [("MOVE", "double-hit", "AMBIPOM", 32, "level up knowing Double Hit")],
    "URSARING": [("ITEM", "PEAT_BLOCK", "URSALUNA", None, "Peat Block at full moon")],
    "STANTLER": [("LEVEL", 36, "WYRDEER", None, "Psyshield Bash used 20 times")],
    "DUNSPARCE": [("MOVE", "hyper-drill", "DUDUNSPARCE", 32, "level up knowing Hyper Drill")],
    "GIRAFARIG": [("MOVE", "twin-beam", "FARIGIRAF", 32, "level up knowing Twin Beam")],
}

# Cries of the relatives: the cry header of the related Johto species (a base cry of Crystal, which GX has) with the
# evolution convention of pokecrystal16 ("evolution: pitch goes down, length goes up"; a baby is higher and shorter):
# const -> (Johto species whose header is the base, pitch change, length change). Provisional: the memory rule says to
# verify cries by ear, which a data import cannot do.
RELATIVE_CRIES = {
    "AZURILL": ("MARILL", 64, -48), "WYNAUT": ("WOBBUFFET", 64, -48), "AMBIPOM": ("AIPOM", -48, 64),
    "MISMAGIUS": ("MISDREAVUS", -48, 64), "HONCHKROW": ("MURKROW", -48, 64), "BONSLY": ("SUDOWOODO", 64, -48),
    "MANTYKE": ("MANTINE", 64, -48), "WEAVILE": ("SNEASEL", -48, 64), "TOGEKISS": ("TOGETIC", -48, 64),
    "YANMEGA": ("YANMA", -48, 64), "GLISCOR": ("GLIGAR", -48, 64), "MAMOSWINE": ("PILOSWINE", -48, 64),
    "WYRDEER": ("STANTLER", -48, 64), "URSALUNA": ("URSARING", -48, 64), "FARIGIRAF": ("GIRAFARIG", -48, 64),
    "DUDUNSPARCE": ("DUNSPARCE", -48, 64),
}

# Pokédex categories over 10 tiles, shortened by hand
CATEGORY_FIX = {"AZURILL": "POLKA", "TOGEKISS": "FETE", "MAMOSWINE": "DEUDEFENSE"}

# PokeAPI has no French Pokédex text yet for the four newest relatives: short hand translations of its English
# text (like the B5.3 texts of the earlier extras), to be reviewed by a native reader before release.
HAND_FRENCH = {
    "WYRDEER": "Ses sphères noires brillent quand il dresse des barrières invisibles. Le poil de sa barbe garde bien la chaleur.",
    "URSALUNA": "Les marais de Hisui lui ont donné sa corpulence et son pouvoir sur la tourbe.",
    "FARIGIRAF": "Ses deux têtes sont synchronisées : son pouvoir psy est 10 fois celui de Girafarig.",
    "DUDUNSPARCE": "Il creuse son nid dans la roche, à des kilomètres de profondeur, avec sa queue dure.",
}

# Names over the 10 tiles of the name field and Pokédex categories over 10: shortened by hand (listed in the report)
NAME_FIX = {"DUDUNSPARCE": "DUDUNSPARC", "DEUSOLOURDO": "DEUSOLOURD"}
# Move level of a Johto evolution target that PokeAPI does not list by level-up: none needed today.

# Items that PokeAPI's evolutions need and that GX lacks are reported as missing, not invented.
FRENCH_FOLD = {"œ": "oe", "Œ": "OE", "ü": "u", "ö": "o", "É": "E", "È": "E", "À": "A", "Ê": "E", "Ç": "C", "’": "'",
               "‘": "'", "«": "", "»": "", " ": " ", " ": " ", "—": "-", "–": "-"}


def upper_ascii(s):
    s = "".join(FRENCH_FOLD.get(c, c) for c in s)
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).upper()


def fold_text(text, gx):
    """A French Pokédex text cleaned for the GX charmap: Pokémon -> #MON, typographic marks folded, what GX cannot
    print removed of its accent."""
    t = " ".join(text.replace("\f", " ").replace("\n", " ").replace("­", "").split())
    t = re.sub(r"POK[ÉéE]MON|Pok[ée]mon", "#MON", t)
    out = []
    for ch in t:
        ch = FRENCH_FOLD.get(ch, ch)
        if gx.unsupported_chars(ch):
            ch = "".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))
        out.append(ch)
    return "".join(out)


def wrap(text, limit=18):
    """Greedy wrap to `limit` tiles ('#' counts 4, like check_text.width). None when a word is too wide."""
    lines, cur = [], ""
    for w in text.split():
        cand = f"{cur} {w}" if cur else w
        if width(cand) <= limit:
            cur = cand
        elif width(w) > limit:
            return None
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def pick_french(texts, gx):
    """The most recent French text that fits 6 lines of 18 tiles; else the longest run of its first sentences."""
    for raw in texts:
        lines = wrap(fold_text(raw, gx))
        if lines and len(lines) <= 6:
            return lines, "whole"
    sentences = re.split(r"(?<=[.!?]) ", fold_text(texts[0], gx))
    while sentences:
        lines = wrap(" ".join(sentences))
        if lines and len(lines) <= 6:
            return lines, "first sentences"
        sentences.pop()
    raise ValueError(texts[0])


def pages(lines):
    """Lines of a Pokédex text as GX text commands: 3 lines per page ('text', 'next', 'next', 'page'...)."""
    out = []
    for i, line in enumerate(lines):
        out.append(("text" if i == 0 else "page" if i == 3 else "next", line))
    return out


def const_of(identifier):
    return identifier.upper().replace("-", "_")


class Import:
    """Everything the importer knows after a run."""

    def __init__(self, crystal_dir, french_dir, csv_dir, stats_from="crystal"):
        self.c, self.f = Crystal(crystal_dir), Crystal(french_dir)
        self.api = PokeAPI(csv_dir)
        self.gx = GX()
        self.stats_from = stats_from
        self.species = []                                # records, in national dex order
        self.missing = {"moves": {}, "items": {}, "abilities": {}, "cries": {}}
        self.notes = {"conflicts": [], "dropped_moves": {}, "dropped_items": {}, "name_fixes": [], "diffs": {}}
        self.evos_extra = {}                             # parent const -> [evolution tuples added by a relative]

    # ------------------------------------------------------------------ the list
    def johto_consts(self):
        """The Gen 2 species GX lacks, in national order."""
        have = set(self.gx.species)
        return [c for c in self.c.order[151:251] if c not in have]

    def missing_add(self, kind, name, who):
        self.missing[kind].setdefault(name, []).append(who)

    # ------------------------------------------------------------------ one species
    def common(self, const, nat, origin):
        api, gx = self.api, self.gx
        rec = {"const": const, "key": const.lower(), "national": nat, "origin": origin, "src": {}}
        stats = api.stats(nat)
        rec["ev"] = tuple(stats[s][1] for s in STAT_IDS)
        assert all(0 <= v <= 3 for v in rec["ev"]) and sum(rec["ev"]) >= 1, (const, rec["ev"])
        rec["src"]["ev"] = "PokeAPI pokemon_stats.csv (effort), the rule of gen_ev_yields.py"
        a = api.abilities(nat)
        rec["abilities"] = tuple(const_of(x) if x else "NONE" for x in a)
        for x in a:
            if x and const_of(x) not in gx.abilities:
                self.missing_add("abilities", const_of(x), const)
        rec["src"]["abilities"] = "PokeAPI pokemon_abilities.csv, the rule of gen_abilities.py (slot 1, slot 2, hidden)"
        common, rare = api.wild_items(nat)
        held = []
        for it in (common, rare):
            if it and it not in GX_HELD:
                self.notes["dropped_items"].setdefault(it, []).append(const)
            held.append(GX_HELD.get(it, 0) if it else 0)
        rec["wild"] = tuple(held)
        rec["src"]["wild"] = "PokeAPI pokemon_items.csv, the rule of gen_wild_items.py (HGSS, then later games), GX items only"
        pid = api.pid(nat)
        learns = api.learns_any()[pid]
        mid = api.move_ids()
        rec["tm"] = [t for t in gx.tm_moves if gx.moves[t] in learns]
        tutor = []
        for t in gx.tutor_moves:
            ident = gx.new_moves[t]
            ids = [mid[ident]] + ([mid["hail"]] if ident == "snowscape" else [])
            if any(i in learns for i in ids):
                tutor.append(t)
        rec["tutor"] = tutor
        rec["src"]["tm"] = "PokeAPI pokemon_moves.csv, any method in any game: the rule of the TM flags and gen_tutor.py"
        return rec

    def johto_record(self, const):
        c, f, api, gx = self.c, self.f, self.api, self.gx
        nat = c.id[const]
        rec = self.common(const, nat, "crystal")
        bs = c.base_stats(const)
        hp, atk, df, spd, sat, sdf = bs["stats"]
        modern = self.stats_from == "modern"
        ps = api.stats(nat)
        ms = (ps[1][0], ps[2][0], ps[3][0], ps[6][0], ps[4][0], ps[5][0])
        if (hp, atk, df, spd, sat, sdf) != ms:
            self.notes["diffs"].setdefault("stats", []).append((const, (hp, atk, df, spd, sat, sdf), ms))
        if modern:
            hp, atk, df, spd, sat, sdf = ms
        rec["stats"] = (hp, atk, df, spd, sat)          # GX: the Special of Gen 1 is the Sp. Atk
        rec["spdef"] = sdf
        rec["src"]["stats"] = ("pokecrystal base_stats (hp atk def spd sat sdf); Sp. Atk is GX's Special, Sp. Def goes to "
                               "BaseSpecialDefense") if not modern else "PokeAPI (--stats modern)"
        sd = api.species_data(nat)
        crystal_types = tuple(t.replace("PSYCHIC", "PSYCHIC_TYPE") if t == "PSYCHIC" else t for t in bs["types"])
        rec["types"] = api.types(nat)
        if rec["types"] != crystal_types:
            self.notes["diffs"].setdefault("types", []).append((const, crystal_types, rec["types"]))
        rec["crystal_types"] = crystal_types
        rec["src"]["types"] = "PokeAPI latest (GX's type chart is the modern one and every species added after Kanto has its modern types)"
        for key in ("catch", "exp", "growth", "gender", "cycles", "egg_groups"):
            rec[key] = sd[key] if modern else bs[key]
            if bs[key] != sd[key]:
                self.notes["diffs"].setdefault(key, []).append((const, bs[key], sd[key]))
        rec["src"]["catch"] = rec["src"]["exp"] = rec["src"]["growth"] = rec["src"]["gender"] = \
            rec["src"]["cycles"] = rec["src"]["egg_groups"] = "pokecrystal base_stats" if not modern else "PokeAPI"
        rec["crystal_items"] = bs["items"]
        # names, Pokédex
        rec["name_en"] = c.names()[const]
        rec["name_fr"] = f.names()[const]
        fe = f.dex_entry(const)
        rec["category"], rec["height"], rec["weight"] = fe["category"], fe["height"], fe["weight"]
        rec["dex"] = fe["lines"]
        rec["src"]["names"] = "pokecrystal names.asm (English) and pokecrystal-mobile-fra names.asm (French)"
        rec["src"]["dex"] = "pokecrystal-mobile-fra dex_entries (French text, category, height in dm, weight in hg)"
        # evolutions, learnset
        evos, learn = c.evos_attacks()[const]
        rec["evos"] = [self.gx_evo(e) for e in evos] + self.relative_evos(const, [])
        rec["learn"] = learn
        rec["egg_moves"] = c.egg_moves()[const]
        rec["src"]["evos"] = "pokecrystal evos_attacks.asm"
        rec["src"]["learn"] = "pokecrystal evos_attacks.asm (level-up), egg_moves.asm"
        # cry, palettes
        cry = c.cries()[const]
        rec["cry"] = cry
        if cry[0] not in gx.cries:
            self.missing_add("cries", cry[0], const)
        rec["src"]["cry"] = "pokecrystal cries.asm (a header: the base cries are in GX since crysaudio)"
        rec["pal"] = (c.png_colors(const), c.shiny(const))
        rec["src"]["pal"] = "pokecrystal front.png palette (the normal.gbcpal source) and shiny.pal"
        rec["pic_src"] = c.pic_dir(const)
        rec["pic_kind"] = "pokecrystal"
        rec["icon_src"] = f"polishedcrystal gfx/icons/{const.lower()}.png"
        rec["icon_type"] = c.icon_name(const)
        return rec

    def relative_record(self, const):
        api, gx = self.api, self.gx
        nat, ident = RELATIVES[const]
        rec = self.common(const, nat, "relative")
        st = api.stats(nat)
        rec["stats"] = (st[1][0], st[2][0], st[3][0], st[6][0], st[4][0])
        rec["spdef"] = st[5][0]
        rec["types"] = api.types(nat)
        sd = api.species_data(nat)
        for key in ("catch", "exp", "growth", "gender", "cycles", "egg_groups"):
            rec[key] = sd[key]
        rec["src"]["stats"] = rec["src"]["types"] = rec["src"]["catch"] = "PokeAPI (latest games, as gen_mons.py did for the 42 earlier extras)"
        en, _ = api.name(nat, "9")
        fr, genus = api.name(nat, "5")
        rec["name_en"] = NAME_FIX.get(upper_ascii(en), upper_ascii(en))
        rec["name_fr"] = NAME_FIX.get(upper_ascii(fr), upper_ascii(fr))
        for want, got in ((upper_ascii(en), rec["name_en"]), (upper_ascii(fr), rec["name_fr"])):
            if want != got:
                self.notes["name_fixes"].append((const, want, got))
        cat = upper_ascii(re.sub(r"^Pok[ée]mon\s+", "", genus))
        rec["category"] = CATEGORY_FIX.get(const, cat)
        assert len(rec["category"]) <= 10, (const, cat)
        if rec["category"] != cat:
            self.notes["name_fixes"].append((const, "category " + cat, rec["category"]))
        rec["height"], rec["weight"] = sd["height"], sd["weight"]
        texts = api.flavor(nat, "5")
        if texts:
            lines, how = pick_french(texts, gx)
        else:
            lines, how = pick_french([HAND_FRENCH[const]], gx)[0], "hand translation of the English text"
        rec["dex"] = pages(lines)
        rec["dex_how"] = how
        rec["src"]["names"] = "PokeAPI pokemon_species_names.csv (French, English)"
        rec["src"]["dex"] = (f"PokeAPI pokemon_species_flavor_text.csv, French, {how} (the most recent text that fits 6 lines of 18 tiles)"
                             if texts else "hand French translation of PokeAPI's English text (no French text there yet)")
        # learnset: the moves GX has (like gen_mons.py); the others are counted
        lv, dropped = [], []
        crystal_moves = self.c.moves()
        for level, mid in api.level_moves(nat):
            ident_m = next(r["identifier"] for r in api.read("moves") if int(r["id"]) == mid)
            const_m = gx.move_const_from_pokeapi(mid, ident_m)
            # a Gen 2 move GX lacks is kept by name (it arrives in step 11.5); a later one is dropped, as gen_mons.py did
            const_m = const_m or crystal_moves.get(mid)
            (lv if const_m else dropped).append((level, const_m or const_of(ident_m)))
        # a Gen 1 style level 1 learnset holds 4 moves: the others are dropped, as gen_mons.py did
        ones = [x for x in lv if x[0] == 1]
        dropped += [(1, m) for _, m in ones[4:]]
        lv = [x for x in lv if x[0] > 1] + ones[:4]
        lv.sort()
        rec["learn"] = lv
        self.notes["dropped_moves"][const] = dropped
        rec["src"]["learn"] = "PokeAPI pokemon_moves.csv (level-up, latest game): GX moves, and Gen 2 moves GX lacks by name; later moves dropped"
        rec["evos"] = []
        rec["egg_moves"] = []
        base, dpitch, dlength = RELATIVE_CRIES[const]
        parent = self.c.cries()[base]
        rec["cry"] = (parent[0], parent[1] + dpitch, parent[2] + dlength)
        if rec["cry"][0] not in gx.cries:
            self.missing_add("cries", rec["cry"][0], const)
        rec["src"]["cry"] = f"the header of {base} (Crystal) with the pitch / length convention of pokecrystal16 (provisional, audition it)"
        rec["pic_kind"] = "polished"
        rec["icon_src"] = f"polishedcrystal gfx/icons/{const.lower()}.png"
        return rec

    # ------------------------------------------------------------------ evolutions
    def gx_evo(self, e):
        """A pokecrystal evolution as a GX one (docs/evolution.md): EVOLVE_ITEM carries the min level 1, EVOLVE_TRADE too."""
        kind = e[0]
        if kind == "ITEM":
            self.check_item(e[1], e[2])
        if kind == "TRADE":
            return ("TRADE", 1, e[2], e[1])
        return e

    def check_item(self, item, who):
        if item not in self.gx.items:
            self.missing_add("items", item, who)

    def relative_evos(self, parent, _):
        out = []
        for kind, val, target, fallback, _why in RELATIVE_EVOS.get(parent, []):
            if kind == "MOVE":
                level = self.move_level(parent, val)
                out.append(("LEVEL", level or fallback, target))
            else:
                out.append((kind, val, target))
                if kind == "ITEM":
                    self.check_item(val, target)
        return out

    def move_level(self, parent, identifier):
        api = self.api
        nat = self.c.id.get(parent) or RELATIVES[parent][0]
        mid = api.move_ids()[identifier]
        levels = [lvl for lvl, m in api.level_moves(nat) if m == mid and lvl > 1]   # level 1 = "knows it from the start"
        return min(levels) if levels else None

    # ------------------------------------------------------------------ the whole import
    def run(self):
        recs = [self.johto_record(c) for c in self.johto_consts()]
        recs += [self.relative_record(c) for c in RELATIVES]
        recs.sort(key=lambda r: r["national"])
        self.species = recs
        by_const = {r["const"]: r for r in recs}
        # a relative's evolution lives in its parent: a baby's own list is built above, the others get theirs here
        for r in recs:
            if r["origin"] == "relative" and r["const"] in RELATIVE_EVOS:
                r["evos"] = self.relative_evos(r["const"], [])
        # the relatives that evolve from a Johto species: already added to the Johto record by johto_record
        self.egg(by_const)
        self.moves_check()
        self.conflicts()
        return self

    def egg(self, by_const):
        """EggSpecies: the lowest stage of the chain, 0 for the undiscovered group (gen_breeding.py's rule); egg moves
        stay on that lowest stage (a baby inherits the list of its first evolution, which is where Crystal wrote it)."""
        api = self.api
        nat_to_const = {r["national"]: r["const"] for r in self.species}
        for r in self.species:
            root = api.chain_root(r["national"])
            if "EGG_NONE" in r["egg_groups"]:
                r["egg_species"] = None
            else:
                r["egg_species"] = nat_to_const.get(root) or const_of(api.ident(root))
        for r in self.species:
            if r["origin"] == "relative" and not api.evolves_from(r["national"]):
                # a baby: take the egg moves of the species that evolves from it
                child = next((x for x in self.species if api.evolves_from(x["national"]) == r["national"]), None)
                if child and child["egg_moves"]:
                    r["egg_moves"] = list(child["egg_moves"])
                    child["egg_moves"] = []

    def moves_check(self):
        gx = self.gx
        for r in self.species:
            used = [m for _, m in r["learn"]] + list(r["egg_moves"])
            for m in used:
                if m not in gx.moves:
                    self.missing_add("moves", m, r["const"])

    def conflicts(self):
        gx, f = self.gx, self.f
        # French names of the 22 Gen 2 species GX already has: does mobile-fra agree?
        gx_names = {c: n for c, n in zip(sorted(gx.species, key=gx.species.get), gx.names)}
        for const in self.c.order[151:251]:
            if const in gx.species:
                fr = f.names()[const]
                have = gx.names[gx.species[const] - 1]
                if fr != have:
                    self.notes["conflicts"].append((const, have, fr))
