"""Helpers of the 11.4 (d) evolution tests (tools/gx/tests/species16/b114i_*.py): a party member of any species word made by
AddPartyMon, the evolution flows through the real menus (Rare Candy, stones, a battle), the debug chain of
data/pokemon/evos_moves_test.asm written again here independently of the game's code, and the learnsets read from the source."""
import re

from harness import REPO
import evolution_tools as E
import happiness_tools as H

S = 44  # PARTYMON_STRUCT_LENGTH
HI = 26  # MON_SPECIES_HI

# The debug chain (species name -> (method, args..., target)), as data/pokemon/evos_moves_test.asm says it
# (HAPP = EVOLVE_HAPPINESS: time condition; STAT: level, comparison). Written here by hand: a test that read the rows back from the
# ROM would agree with a wrong row.
CHAIN = {
    "FARFETCHD": [("LEVEL", 13, "TEST_MON_1"), ("ITEM", "WATER_STONE", "TEST_MON_2"), ("HAPP", "NITE", "TEST_MON_3"),
                  ("ITEM", "CABLE_LINK", "TEST_MON_1"), ("STAT", 5, "LT", "TEST_MON_2")],
    "TEST_MON_1": [("LEVEL", 15, "TEST_MON_2"), ("ITEM", "LEAF_STONE", "IVYSAUR"), ("ITEM", "THUNDER_STONE", "TEST_MON_3"),
                   ("HAPP", "ANYTIME", "VENUSAUR")],
    "TEST_MON_2": [("LEVEL", 36, "CHARIZARD"), ("ITEM", "MOON_STONE", "TEST_MON_3"), ("ITEM", "CABLE_LINK", "ALAKAZAM"),
                   ("TRADE", 1, "TEST_MON_3"), ("HAPP", "NITE", "TEST_MON_3")],
    "TEST_MON_3": [("STAT", 20, "EQ", "TEST_MON_1"), ("STAT", 20, "LT", "IVYSAUR"), ("STAT", 20, "GT", "TEST_MON_2")],
}
# the species whose learnset a test species has (11.4 a)
CLONE = {"TEST_MON_1": "BULBASAUR", "TEST_MON_2": "CHARIZARD", "TEST_MON_3": "MEWTWO"}
DISPLAY = {"TEST_MON_1": "ESSAI1", "TEST_MON_2": "ESSAI2", "TEST_MON_3": "ESSAI3"}


def learnset(species):
    """[(level, move)] of a species or a test species (the clone's)."""
    return E.source_evos()[CLONE.get(species, species)][1]


def moves_at(species, level):
    """The moves learnt exactly at `level`."""
    return [m for lv, m in learnset(species) if lv == level]


class Evo16:
    def __init__(self, gx, battle16):
        self.gx, self.b = gx, battle16
        self.C = gx.const

    def word(self, species):
        """A species name -> its word (Kanto and GX species: the id, test species: $0101...)."""
        return self.C(species)

    def name_of(self, word):
        for n in ("TEST_MON_1", "TEST_MON_2", "TEST_MON_3"):
            if self.C(n) == word:
                return n
        return self.gx.species.get(word, f"?{word:#x}")

    def party_word(self, slot):
        gx = self.gx
        return gx.r8("wPartySpecies", slot) | gx.r8("wPartyMon1", slot * S + HI) << 8

    def struct_word(self, slot):
        gx = self.gx
        return gx.r8("wPartyMon1", slot * S) | gx.r8("wPartyMon1", slot * S + HI) << 8

    def species(self, slot=0):
        """The species name of a party member, checking that the list, the struct and byte 26 agree."""
        w = self.party_word(slot)
        assert w == self.struct_word(slot), (hex(w), hex(self.struct_word(slot)))
        return self.name_of(w)

    def level(self, slot=0):
        return self.gx.r8("wPartyMon1Level", slot * S)

    def nick(self, slot=0):
        gx = self.gx
        out = ""
        base = gx.addr("wPartyMonNicks") + slot * 11
        for i in range(11):
            b = gx.mem(base + i)
            if b == 0x50:
                break
            out += chr(b - 0x80 + 65) if 0x80 <= b <= 0x99 else chr(b - 0xF6 + 48) if 0xF6 <= b <= 0xFF else {0x7F: " "}.get(b, f"<{b:02x}>")
        return out

    def set_nick(self, slot, text):
        gx = self.gx
        for i, b in enumerate(E._name_bytes(text)):
            gx.w8("wPartyMonNicks", b, slot * 11 + i)

    def moves(self, slot=0):
        gx = self.gx
        names = {gx.const(m): m for _, (_, learn) in E.source_evos().items() for _, m in learn}
        names[gx.const("TACKLE")] = "TACKLE"
        return [names.get(v, v) for v in (gx.r8("wPartyMon1Moves", slot * S + i) for i in range(4)) if v]

    def make(self, mons, moves=("TACKLE",), happy=0, dvs=(0x88, 0x88), time=None):
        """A party of `mons` ((species name or word, level) each) by AddPartyMon, with `moves`, happiness `happy`, the DVs `dvs`, a neutral nature
        (HARDY), the stats recalculated from them (RecalcPartyStats), the HP full, the default nickname, the experience of the level."""
        gx, C = self.gx, self.C
        words = [(self.word(sp) if isinstance(sp, str) else sp, lv) for sp, lv in mons]
        self.b.make_party(*words, moves=moves)
        for i in range(len(words)):
            H.set_happy(gx, i, happy)
            a = gx.mon_addr(i)
            gx.set_mem(a + C("MON_DVS"), dvs[0])
            gx.set_mem(a + C("MON_DVS") + 1, dvs[1])
            nat = a + C("MON_NATURE")
            gx.set_mem(nat, gx.mem(nat) & ~C("NATURE_MASK"))  # HARDY: no stat is raised or lowered
        gx.call("RecalcPartyStats")
        for i in range(len(words)):
            a = gx.mon_addr(i)
            for k in range(2):  # HP = max HP
                gx.set_mem(a + C("MON_HP") + k, gx.mem(a + C("MON_MAXHP") + k))
        if time is not None:
            E.at_time(gx, time)

    def set_stats(self, slot, attack, defense):
        """Write Attack and Defense of the struct (what TryEvolvingMon reads for an EVOLVE_STAT entry)."""
        gx = self.gx
        a = gx.mon_addr(slot) + gx.const("MON_ATK")
        gx.set_mem(a, attack >> 8)
        gx.set_mem(a + 1, attack & 0xFF)
        d = gx.mon_addr(slot) + gx.const("MON_DEF")
        gx.set_mem(d, defense >> 8)
        gx.set_mem(d + 1, defense & 0xFF)

    def try_evolving(self, slot=0, item=0, force=False, trading=False, max_frames=4000):
        """TryEvolvingMon of party member `slot` as the game calls it (item: wCurItem; force: wForceEvolution; trading: a trade evolution),
        the screens answered with A (never B: it would cancel)."""
        gx = self.gx
        gx.w8("wWhichPokemon", slot)
        gx.w8("wCurItem", item)
        gx.w8("wForceEvolution", 1 if force else 0)
        gx.w8("wEvolutionOccurred", 0)
        gx.w8("wLinkState", gx.const("LINK_STATE_TRADING") if trading else 0)
        gx.call("TryEvolvingMon", max_frames=max_frames, button="a")
        gx.w8("wLinkState", 0)
        gx.w8("wForceEvolution", 0)
        return gx.r8("wEvolutionOccurred")
