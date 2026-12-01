#!/usr/bin/env python3
"""Regenerates the version 3 save fixture (fixtures/v3_14480da6.sav + .rtc + .json).

Commit 60ead444 (14480da6 before the history squash of 2026-12-02, same tree; the fixture
file names keep the old id as provenance) is the build of release 6.9, the last one before Batch 7 (save version 3: the
SRAM extension block with the second Day Care slot, eggs, gender; stat exp still 5 x 2 bytes per
Pokémon). The Batch 7 migration to save version 4 (docs/batch7-natures-plan.md, 5.7) is tested
on this file, next to v0 (b54ff977), v1 (crafted) and v2 (v2_205ed4d4): it is the reference of
every migration test, so it holds what the migration must cope with.

How it is made (no committed ROM; the old build is rebuilt outside the repo, like
make_v2_save.py does for 205ed4d4):
  1. `git archive 60ead444` into $GX_OLD_ROMS (default $GX_WORKDIR/old-60ead444), `make`.
  2. OLD DEBUG ROM: every Pokémon is made by the game's own routines (AddPartyMon, CreateEgg,
     MoveMon, CopyBoxToOrFromSRAM for the 12 PC boxes), then given the stat exp, DVs and OT ID
     listed here and its stored stats (CalcStats); START > SAUVER writes the .sav. The debug
     flag is cleared first (it is saved with the game).
  3. OLD RELEASE ROM: CONTINUE on that save (the clock is asked: the default answer),
     START > SAUVER again. That is the fixture.
  4. The expected values go to the JSON: raw WRAM regions read after the CONTINUE (as in the v2
     fixture) and a list of every Pokémon of the file (location, species, stat exp...) parsed
     from the .sav bytes, independently of the game.

Content (5.7 of the plan):
  - party of 6: edge stat exp, random, a Pokémon whose converted EVs exceed 510, two real eggs
    (CreateEgg) and a fainted Pokémon, all stat exp 0 in the eggs;
  - current box (box 1) with an egg and a stale copy of itself in SRAM; 11 other boxes: an empty
    one in each SRAM bank, two full ones (20), an egg in a box of bank 2 (box 3) and one in bank 3
    (box 9); a level 100 Pokémon;
  - both Day Care slots in use (slot 1 in the main data, slot 2 in the extension block), the
    breeding flags set;
  - a Hall of Fame (2 teams);
  - stat exp 0, 1, 255², 255² + 1, 252², 252² + 1, 65 535, powers of two, and random values.

usage: GX_WORKDIR=/scratch python tools/gx/tests/save-compat/make_v3_save.py --regenerate
"""

import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from harness import GX, REPO  # noqa: E402
import breeding_tools as B  # noqa: E402
import hatch_tools as H  # noqa: E402
import save_tools as S  # noqa: E402

COMMIT = "60ead444"  # release 6.9; was 14480da6 before the squash
FIXTURE_ID = "14480da6"  # fixture file names, kept as provenance
FIXTURES = Path(__file__).resolve().parent / "fixtures"
WORK = Path(os.environ["GX_WORKDIR"])
OLD = Path(os.environ.get("GX_OLD_ROMS") or WORK / f"old-{COMMIT}")

# the 5 stat exp of a Pokémon (HP, Attack, Defense, Speed, Special), by kind
EDGE = [0, 1, 63504, 63505, 65535]          # 252² = 63 504: the conversion's cap, 253..255 above it
EDGE2 = [255 * 255, 255 * 255 + 1, 63503, 64009, 4]
FILLERS = ["BULBASAUR", "CHARMANDER", "SQUIRTLE", "PIDGEY", "RATTATA", "ZUBAT", "ABRA", "MACHOP", "GEODUDE",
           "GASTLY", "ONIX", "KRABBY", "VOLTORB", "CUBONE", "MAGIKARP", "TENTACOOL", "POLIWAG", "GOLDEEN",
           "STARYU", "HORSEA", "JYNX", "CLEFAIRY", "VULPIX", "DRATINI", "LAPRAS", "MUNCHLAX", "RHYPERIOR"]
MOTHERS = ["PIKACHU", "EEVEE", "SNORLAX", "CHANSEY"]


def ev(x):
    """The EV a stat exp converts to (5.1 of the plan): min(252, ceil(sqrt(x)))."""
    r = int(x ** 0.5)
    while r * r < x:
        r += 1
    return min(252, r)


def total_evs(statexp):
    """The six EVs after conversion: the Special stat exp feeds Sp. Atk and Sp. Def."""
    return sum(ev(x) for x in statexp) + ev(statexp[4])


def build_old():
    if (OLD / "pokered.gbc").exists() and (OLD / "pokered_debug.gbc").exists():
        return
    OLD.mkdir(parents=True, exist_ok=True)
    tar = subprocess.Popen(["git", "-C", str(REPO), "archive", COMMIT], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(OLD)], stdin=tar.stdout, check=True)
    assert tar.wait() == 0
    subprocess.run(["make", "-j8"], cwd=OLD, check=True, stdout=subprocess.DEVNULL)


def charmap(src):
    table = {}
    for line in open(src / "constants/charmap.asm"):
        m = re.match(r'\s*charmap "(.)",\s*\$([0-9a-f]{2})\s', line)
        if m:
            table.setdefault(m.group(1), int(m.group(2), 16))
    return table


class Maker:
    def __init__(self, gx, chars):
        self.gx, self.chars = gx, chars
        self.C = gx.const
        self.rng = random.Random(0x69)
        self.n = 0  # Pokémon made so far: drives the stat exp kinds
        self.log = []

    # ------------------------------------------------------------------ small helpers
    def enc(self, name):
        return [self.chars[c] for c in name] + [0x50] * (11 - len(name))

    def put(self, sym, data, off=0):
        for i, b in enumerate(data):
            self.gx.w8(sym, b, off + i)

    def put16(self, base, vals):
        for i, v in enumerate(vals):
            self.gx.set_mem(base + 2 * i, v >> 8)
            self.gx.set_mem(base + 2 * i + 1, v & 0xFF)

    def kind(self, name):
        """Stat exp values of a named kind (see EDGE, EDGE2); 'rand' and 'rot' are drawn."""
        r = self.rng
        if name == "zero":
            return [0] * 5
        if name == "edge":
            return list(EDGE)
        if name == "edge2":
            return list(EDGE2)
        if name == "max":
            return [65535] * 5
        if name == "over":  # 5 x ceil(sqrt(40000)) = 200 each: 6 EVs of 200 = 1 200 > 510
            return [40000] * 5
        if name == "pow2":
            return [1 << r.randrange(0, 16) for _ in range(5)]
        if name == "small":
            return [r.randrange(0, 40) for _ in range(5)]
        if name == "rand":
            # log-uniform: most Pokémon are lightly trained, a few heavily (a flat draw would put
            # nearly all of them above 510 EVs after the conversion)
            return [r.randrange(1 << r.randrange(1, 17)) for _ in range(5)]
        raise ValueError(name)

    def rot(self):
        """Kinds in turn, so that every value of the plan appears in several places."""
        kinds = ["rand", "small", "edge", "zero", "pow2", "rand", "edge2", "rand", "small", "max"]
        self.n += 1
        return self.kind(kinds[self.n % len(kinds)])

    # ------------------------------------------------------------------ one Pokémon, in the party
    def add_party(self, species, level, statexp=None, nick=None, ot=None, own_id=True, dvs=None, hp=None):
        gx, C = self.gx, self.C
        gx.w8("wMonDataLocation", 0x40)  # player's party, no nickname prompt (debug ROM only)
        gx.w8("wCurPartySpecies", C(species))
        gx.w8("wCurEnemyLevel", level)
        gx.call("AddPartyMon")
        slot = gx.r8("wPartyCount") - 1
        gx.w8("wMonDataLocation", 0)
        base = gx.addr("wPartyMon1") + slot * 44
        r = self.rng
        statexp = statexp if statexp is not None else self.rot()
        self.put16(base + C("MON_HP_EXP"), statexp)
        d = dvs if dvs is not None else (r.randrange(256), r.randrange(256))
        gx.set_mem(base + C("MON_DVS"), d[0])
        gx.set_mem(base + C("MON_DVS") + 1, d[1])
        if not own_id:  # a traded Pokémon: another OT ID and name
            gx.set_mem(base + C("MON_OTID"), r.randrange(256))
            gx.set_mem(base + C("MON_OTID") + 1, r.randrange(256))
            ot = ot or "TRADER"
        if ot:
            self.put("wPartyMonOT", self.enc(ot), slot * 11)
        if nick:
            self.put("wPartyMonNicks", self.enc(nick), slot * 11)
        # the stored stats that go with the stat exp (what the game would have computed)
        gx.w8("wCurSpecies", C(species))
        gx.call("GetMonHeader")
        gx.call("CalcStats", regs={"HL": base + C("MON_HP_EXP") - 1, "D": (base + C("MON_MAXHP")) >> 8,
                                   "E": (base + C("MON_MAXHP")) & 0xFF, "B": 1})
        mhp = gx.mem(base + C("MON_MAXHP")) << 8 | gx.mem(base + C("MON_MAXHP") + 1)
        h = mhp if hp is None else hp
        gx.set_mem(base + C("MON_HP"), h >> 8)
        gx.set_mem(base + C("MON_HP") + 1, h & 0xFF)
        return slot

    def reset_party(self):
        self.gx.w8("wPartyCount", 0)
        self.gx.w8("wPartySpecies", 0xFF)

    def to_box(self, slot):
        gx = self.gx
        gx.w8("wWhichPokemon", slot)
        gx.w8("wMoveMonType", self.C("PARTY_TO_BOX"))
        gx.call("MoveMon")

    # ------------------------------------------------------------------ boxes
    def empty_wram_box(self):
        self.gx.w8("wBoxCount", 0)
        self.gx.w8("wBoxSpecies", 0xFF)

    def fill_box(self, count, eggs=(), over=(), level_100=None):
        """Appends `count` Pokémon to the box in WRAM; positions in `eggs` are real eggs, in
        `over` the 'over 510 EVs' kind, `level_100` one Pokémon of level 100."""
        r = self.rng
        for i in range(count):
            self.reset_party()
            if i in eggs:
                H.add_egg(self.gx, MOTHERS[i % len(MOTHERS)], cycles=r.randrange(1, 40), dvs=(r.randrange(256), r.randrange(256)))
            else:
                species = FILLERS[r.randrange(len(FILLERS))]
                level = 100 if i == level_100 else r.randrange(2, 60)
                self.add_party(species, level, statexp=self.kind("over") if i in over else None,
                               own_id=(i % 3 != 2))
            self.to_box(0)
            if i in eggs:  # the PC refuses an egg, so a box egg is injected as make_egg(where="box") does
                self.gx.w8("wBoxSpecies", self.C("EGG"), i)
        assert self.gx.r8("wBoxCount") == count, (self.gx.r8("wBoxCount"), count)

    def store_box(self, n):
        """Box n (1-12) from WRAM to SRAM by the game's routine (the one ChangeBox uses); the WRAM box is emptied."""
        gx = self.gx
        bank, a = gx.sym[f"sBox{n}"]
        gx.call("CopyBoxToOrFromSRAM", regs={"HL": gx.addr("wBoxDataStart"), "D": a >> 8, "E": a & 0xFF, "B": bank})


def stage1(gx, chars, tmp_sav):
    m = Maker(gx, chars)
    C = gx.const
    gx.boot_debug()
    gx.encounters = False
    gx.w8("wBoxCount", 0)
    gx.w8("wBoxSpecies", 0xFF)
    put = m.put
    put("wPlayerName", m.enc("ASH"))
    put("wRivalName", m.enc("GARY"))
    gx.w16("wPlayerID", 0x3A5C)

    # --- the 12 PC boxes: written to SRAM by the game's routine (as ChangeBox does), box 1 last
    gx.call("EmptyAllSRAMBoxes")
    m.empty_wram_box()
    plan = {  # box: (count, egg positions, 'over' positions, level 100 position)
        2: (0, (), (), None),
        3: (5, (2,), (), None),            # egg in a box of SRAM bank 2
        4: (20, (7, 13), (5,), None),      # full
        5: (1, (), (), None),
        6: (7, (), (3,), None),
        7: (3, (), (), None),              # first box of bank 3
        8: (0, (), (), None),
        9: (6, (4,), (), None),            # egg in a box of SRAM bank 3
        10: (20, (0, 19), (11, 12), None),  # full
        11: (2, (), (), None),
        12: (8, (), (1, 6), 3),
    }
    for n, (count, eggs, over, l100) in plan.items():
        m.fill_box(count, eggs, over, l100)
        m.store_box(n)
        m.empty_wram_box()
    # box 1: a stale copy in SRAM (2 Pokémon), then the live box in WRAM (5 Pokémon, an egg)
    m.fill_box(2)
    m.store_box(1)
    m.empty_wram_box()
    m.fill_box(5, eggs=(3,), over=(1,))
    gx.w8("wCurrentBoxNum", 0 | 1 << C("BIT_HAS_CHANGED_BOXES"))

    # --- the party: made last, CreateEgg needs the Day Care slots empty
    m.reset_party()
    m.add_party("PIKACHU", 27, statexp=list(EDGE), nick="SPARKY", dvs=(0xFE, 0x32))
    m.add_party("SALAMENCE", 55, statexp=m.kind("rand"), nick="DRAKE", own_id=False)
    m.add_party("SNORLAX", 30, statexp=m.kind("over"), dvs=(0x9B, 0x78))
    H.add_egg(gx, "PIKACHU", cycles=17, dvs=(0x35, 0xC1))
    m.add_party("MIME_JR", 9, statexp=m.kind("edge2"), nick="MIMI", hp=0)  # fainted
    H.add_egg(gx, "EEVEE", cycles=3, dvs=(0xA7, 0x5E))
    assert gx.r8("wPartyCount") == 6
    gx.w8("wMonDataLocation", 0)
    happy = [200, None, 31, None, 255, None]  # eggs keep their hatch counter in the happiness byte
    for i, h in enumerate(happy):
        if h is not None:
            gx.w8("wPartyMon1Happiness", h, i * 44)

    # --- both Day Care slots (slot 1 main data, slot 2 extension block), flags set
    def slot_raw(species, statexp, level, dvs, otid, name, ot):
        raw = bytearray(B.slot_bytes(gx, species, dvs=dvs, level=level, otid=otid, name=name, ot=ot))
        for i, v in enumerate(statexp):
            raw[23 + C("MON_HP_EXP") + 2 * i] = v >> 8
            raw[23 + C("MON_HP_EXP") + 2 * i + 1] = v & 0xFF
        return raw
    raw1 = slot_raw("EEVEE", [63505, 1, 0, 65535, 63504], 20, (0xC4, 0x7D), 0x1357, "GRANDPA", "OLDMAN")
    raw2 = slot_raw("SNORLAX", m.kind("rand"), 33, (0x58, 0xE1), 0x2468, "GRANNY", "OLDWOMAN")
    for i, b in enumerate(raw1):
        gx.set_mem(gx.addr("wDayCareInUse") + i, b)
    gx.set_sram(1, gx.addr("sGXDayCare2InUse"), bytes(raw2))
    B.set_flags(gx, egg=False, compatible=True, steps=100, compat=128)

    # --- the rest of the game state
    # a Hall of Fame: 2 teams (SRAM bank 0, no checksum), one record each of a nicknamed Pokémon
    gx.w8("wNumHoFTeams", 2)
    hof = gx.addr("sHallOfFame")
    for team, recs in enumerate([[("PIKACHU", 50, "SPARKY"), ("SNORLAX", 52, "SNORLAX"), ("SALAMENCE", 61, "DRAKE")],
                                 [("EEVEE", 40, "EEVEE")]]):
        for i, (sp, lv, nick) in enumerate(recs):
            p = hof + team * 0x60 + i * 0x10
            gx.set_sram(0, p, bytes([C(sp), lv] + m.enc(nick) + [0] * (0x10 - 2 - 11)))
        p = hof + team * 0x60 + len(recs) * 0x10
        gx.set_sram(0, p, bytes([0xFF] + [0] * 0xF))
    put("wPlayerMoney", [0x04, 0x56, 0x78])
    gx.w8("wObtainedBadges", 0b00000111)
    gx.w8("wOptions", 0x01 | 0x40)
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)
    for item, qty in [("POTION", 5), ("POKE_BALL", 12), ("REPEL", 2), ("CARBOS", 3), ("PROTEIN", 1)]:
        gx.give_item(item, qty)
    gx.set_bit("wStatusFlags6", C("BIT_DEBUG_MODE"), False)
    gx.settle(stable=20)
    assert gx.save_game("SAUVER"), "stage 1 not saved"
    gx.stop_save(tmp_sav)
    gx.close()


def parse_sav(sav, sym, c):
    """Every Pokémon of a .sav file, read from the bytes with the symbols of the build."""
    def fpos(name):
        bank, addr = sym[name]
        return S.fpos(bank, addr)

    def struct(raw, species_list, loc, idx, size, nick_raw, ot_raw):
        s = raw
        u16 = lambda o: s[o] << 8 | s[o + 1]
        names = lambda b: "".join(chr(x - 0x80 + 65) if 0x80 <= x <= 0x99 else {0xE3: "-", 0x7F: " "}.get(x, "?")
                                  for x in bytes(b).split(b"\x50")[0])
        return {
            "location": loc, "index": idx, "list_species": species_list, "species": s[c["MON_SPECIES"]],
            "is_egg": species_list == c["EGG"], "hp": u16(c["MON_HP"]), "level": s[c["MON_BOX_LEVEL"]],
            "happiness_or_hatch": s[c["MON_HAPPINESS"]], "otid": u16(c["MON_OTID"]),
            "statexp": [u16(c["MON_HP_EXP"] + 2 * i) for i in range(5)], "dvs": s[c["MON_DVS"]:c["MON_DVS"] + 2].hex(),
            "nick": names(nick_raw), "ot": names(ot_raw),
            "raw": bytes(s[:33]).hex(),
        }

    mons = []
    # party
    p = fpos("sPartyData")
    count = sav[p]
    for i in range(count):
        m = sav[p + 8 + i * 44:p + 8 + (i + 1) * 44]
        ot = sav[p + 8 + 6 * 44 + i * 11:p + 8 + 6 * 44 + (i + 1) * 11]
        nk = sav[p + 8 + 6 * 44 + 66 + i * 11:p + 8 + 6 * 44 + 66 + (i + 1) * 11]
        d = struct(m, sav[p + 1 + i], "party", i, 44, nk, ot)
        d["maxhp"] = m[c["MON_MAXHP"]] << 8 | m[c["MON_MAXHP"] + 1]
        d["stats"] = bytes(m[c["MON_MAXHP"]:c["MON_MAXHP"] + 10]).hex()
        mons.append(d)

    def box(base, loc):
        count = sav[base]
        assert count <= 20, (loc, count)
        for i in range(count):
            m = sav[base + 22 + i * 33:base + 22 + (i + 1) * 33]
            ot = sav[base + 22 + 20 * 33 + i * 11:base + 22 + 20 * 33 + (i + 1) * 11]
            nk = sav[base + 22 + 20 * 33 + 220 + i * 11:base + 22 + 20 * 33 + 220 + (i + 1) * 11]
            mons.append(struct(m, sav[base + 1 + i], loc, i, 33, nk, ot))
        return count

    box(fpos("sCurBoxData"), "curbox")
    counts = {}
    for n in range(1, 13):
        counts[n] = box(fpos(f"sBox{n}"), f"box{n}")
    # day care
    d1 = fpos("sMainData") + (sym["wDayCareInUse"][1] - sym["wMainDataStart"][1])
    for loc, base in (("daycare1", d1), ("daycare2", fpos("sGXDayCare2InUse"))):
        if sav[base]:
            m = sav[base + 23:base + 56]
            d = struct(m, m[0], loc, 0, 33, sav[base + 1:base + 12], sav[base + 12:base + 23])
            mons.append(d)
    return mons, counts


def main():
    build_old()
    chars = charmap(OLD)
    rel_sha = hashlib.sha1((OLD / "pokered.gbc").read_bytes()).hexdigest()
    dbg_work = WORK / "mk3_debug"
    rel_work = WORK / "mk3_release"
    tmp_sav = WORK / "mk3_stage1.sav"

    gx = GX("mk3_debug", debug=True, rom_dir=OLD, feature="save-compat", workdir=dbg_work)
    stage1(gx, chars, tmp_sav)
    shutil.rmtree(dbg_work, ignore_errors=True)

    gx = GX("mk3_release", debug=False, rom_dir=OLD, sav=tmp_sav, feature="save-compat", workdir=rel_work)
    assert gx.continue_game(), "CONTINUE did not reach the overworld"
    gx.encounters = False
    gx.settle(stable=20)
    assert gx.save_game("SAUVER"), "not saved"
    gx.snap("fixture_v3_release")
    assert gx.r8("wGXSaveVersion") & 0x7F == 3, gx.r8("wGXSaveVersion")

    def region(name, sym, length):
        return {"name": name, "sym": sym, "mode": "exact", "skip": [],
                "bytes": [gx.mem(gx.addr(sym) + i) for i in range(length)]}

    regions = [
        region("player name", "wPlayerName", 11),
        region("rival name", "wRivalName", 11),
        region("player id", "wPlayerID", 2),
        region("party count + species", "wPartyCount", 8),
        region("party structs", "wPartyMons", 6 * 44),
        region("party OT names", "wPartyMonOT", 66),
        region("party nicknames", "wPartyMonNicks", 66),
        region("money", "wPlayerMoney", 3),
        region("badges", "wObtainedBadges", 1),
        region("options", "wOptions", 1),
        region("bag", "wNumBagItems", 12),
        region("current box count + species", "wBoxCount", 22),
        region("current box structs", "wBoxMons", 20 * 33),
        region("current box OT names", "wBoxMonOT", 220),
        region("current box nicknames", "wBoxMonNicks", 220),
        region("day care slot 1", "wDayCareInUse", 56),
        region("Hall of Fame count", "wNumHoFTeams", 1),
    ]
    sym = {k: v for k, v in gx.sym.items()}
    cn = gx.const("MON_SPECIES", "MON_HP", "MON_BOX_LEVEL", "MON_HAPPINESS", "MON_OTID", "MON_HP_EXP", "MON_DVS",
                  "MON_MAXHP", "EGG")
    consts = dict(zip(("MON_SPECIES", "MON_HP", "MON_BOX_LEVEL", "MON_HAPPINESS", "MON_OTID", "MON_HP_EXP",
                       "MON_DVS", "MON_MAXHP", "EGG"), cn))
    pos = (gx.cur_map(), gx.r8("wXCoord"), gx.r8("wYCoord"))
    ext_play = gx.sram(1, gx.addr("sGXExtPlay"), 128)
    out_sav, out_rtc = FIXTURES / f"v3_{FIXTURE_ID}.sav", FIXTURES / f"v3_{FIXTURE_ID}.rtc"
    gx.stop_save(out_sav, out_rtc)
    gx.close()
    shutil.rmtree(rel_work, ignore_errors=True)
    tmp_sav.unlink()

    sav = out_sav.read_bytes()
    assert len(sav) == 0x8000, len(sav)
    mons, counts = parse_sav(sav, sym, consts)
    # what the plan (5.7) asks of the file
    eggs = [m for m in mons if m["is_egg"]]
    assert sum(m["location"] == "party" for m in eggs) == 2
    assert any(m["location"] in (f"box{n}",) for m in eggs for n in (1, 2, 3, 4, 5, 6))
    assert any(m["location"] in (f"box{n}",) for m in eggs for n in (7, 8, 9, 10, 11, 12))
    assert any(m["location"] == "curbox" for m in eggs)
    assert {m["location"] for m in mons} >= {"daycare1", "daycare2"}
    assert max(counts.values()) == 20 and min(counts.values()) == 0
    seen = {v for m in mons for v in m["statexp"]}
    for v in (0, 1, 252 * 252, 252 * 252 + 1, 255 * 255, 255 * 255 + 1, 65535):
        assert v in seen, f"stat exp {v} not in the file"
    over = [m for m in mons if total_evs(m["statexp"]) > 510]
    assert over, "no Pokémon above 510 EVs after conversion"

    expected = {
        "summary": {"built_from": COMMIT, "release_rom_sha1": rel_sha, "pokemon": len(mons),
                    "eggs": [(m["location"], m["index"]) for m in eggs],
                    "box counts (SRAM, 1-12)": counts, "over_510": [(m["location"], m["index"]) for m in over],
                    "day care": "slot 1 EEVEE / slot 2 SNORLAX, flags: compatible, 100 steps, compat 128",
                    "hall of fame teams": 2,
                    "stat exp edge values present": [0, 1, 63503, 63504, 63505, 65025, 65026, 65535]},
        "map": pos[0], "x": pos[1], "y": pos[2],
        "mons": mons,
        "ext_play_hex": ext_play.hex(),
        "regions": regions,
    }
    (FIXTURES / f"v3_{FIXTURE_ID}.json").write_text(json.dumps(expected, indent=1) + "\n")
    print("fixture written:", out_sav, f"map={pos[0]} pos={pos[1]},{pos[2]}", f"{len(mons)} Pokémon, {len(eggs)} eggs")


if __name__ == "__main__":
    if "--regenerate" not in sys.argv:  # run_tests.sh runs every script of the folder
        sys.exit(print("SKIP fixture generator, not a test: pass --regenerate to rebuild fixtures/"))
    FIXTURES.mkdir(parents=True, exist_ok=True)
    main()
