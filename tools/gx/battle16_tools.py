"""Helpers of the 11.4 (c) battle tests (tools/gx/tests/species16/b114g_*.py): parties of test species made by AddPartyMon, battles
started with a species word, the lookups recorded (cries, names, pictures), the clones' data read from the source."""
import re

from harness import REPO
import happiness_tools as H


class Battle16:
    def __init__(self, gx):
        self.gx = gx
        self.C = gx.const
        C = gx.const
        self.S = C("PARTYMON_STRUCT_LENGTH")
        self.HI = C("MON_SPECIES_HI")
        self.T1, self.T2, self.T3 = C("TEST_MON_1", "TEST_MON_2", "TEST_MON_3")
        self.cries, self.names, self.fronts, self.backs = [], [], [], []
        self.base = {}
        for sp, src in ((self.T1, "BULBASAUR"), (self.T2, "CHARIZARD"), (self.T3, "MEWTWO")):
            text = (REPO / f"data/pokemon/base_stats/{src.lower()}.asm").read_text()
            self.base[sp] = [int(x) for x in re.search(r"db\s+(\d+),\s+(\d+),\s+(\d+),\s+(\d+),\s+(\d+)\n", text).groups()]
            self.base[sp, "types"] = tuple(C(t if t != "PSYCHIC" else "PSYCHIC_TYPE") for t in re.search(r"db (\w+), (\w+) ; type", text).groups())
            self.base[sp, "exp"] = int(re.search(r"db (\d+) ; base exp", text).group(1))
            self.base[sp, "growth"] = re.search(r"db (GROWTH_\w+) ; growth rate", text).group(1)
        self.first_dex = C("FIRST_NEW_DEX")

    # ---- recording
    def record(self):
        gx = self.gx

        def hook(label, fn):
            bank, addr = gx.sym[label]
            gx.pb.hook_register(bank, addr, fn, None)

        hook("PlayCry", lambda _: self.cries.append((gx.pb.register_file.A, gx.r8("wCurSpeciesHi"))))
        hook("GetMonName", lambda _: self.names.append((gx.r8("wNamedObjectIndex"), gx.r8("wNamedObjectIndexHi"))))
        hook("LoadMonFrontSprite", lambda _: self.fronts.append((gx.r8("wCurPartySpecies"), gx.r8("wCurPartySpeciesHi"))))
        hook("LoadFrontSpriteByMonIndex", lambda _: self.fronts.append((gx.r8("wCurPartySpecies"), gx.r8("wCurPartySpeciesHi"))))
        hook("LoadMonBackPic", lambda _: self.backs.append((gx.r8("wBattleMonSpecies2"), gx.r8("wBattleMonSpecies2Hi"))))

    def forget(self):
        for lst in (self.cries, self.names, self.fronts, self.backs):
            lst.clear()

    # ---- species
    @staticmethod
    def lo(sp):
        return sp & 0xFF

    def word(self, lo, hi):
        return self.gx.r8(lo) | self.gx.r8(hi) << 8

    def dex_of(self, sp):
        return self.first_dex + (sp & 0xFF) - 1

    def dex_flag(self, flags, number):
        return self.gx.dex_flag(flags, number)  # (11.4 e: both ranges)

    # ---- party and battles
    def make_party(self, *mons, moves=("TACKLE",)):
        """A party made by AddPartyMon: (species word, level) each, with `moves` (so that a level-up move is always learnt)."""
        gx, C, S = self.gx, self.C, self.S
        gx.w8("wPartyCount", 0)
        gx.w8("wPartySpecies", 0xFF)
        for sp, lv in mons:
            gx.w8("wCurPartySpecies", sp & 0xFF)
            gx.w8("wCurPartySpeciesHi", sp >> 8)
            gx.w8("wCurEnemyLevel", lv)
            gx.w8("wMonDataLocation", 0x40)  # the debug party's origin: no nickname question, the default nickname is the species name
            gx.call("AddPartyMon")
            gx.w8("wMonDataLocation", 0)
            gx.w8("wCurPartySpeciesHi", 0)
        for i in range(len(mons)):
            for k in range(4):
                gx.w8("wPartyMon1Moves", C(moves[k]) if k < len(moves) else 0, i * S + k)
                gx.w8("wPartyMon1PP", 35 if k < len(moves) else 0, i * S + k)

    def start_wild(self, sp, level):
        gx = self.gx
        gx.set_bit("wStatusFlags4", self.C("BIT_NO_BATTLES"), False)
        gx.w8("wCurEnemyLevel", level)
        gx.w8("wCurOpponent", sp & 0xFF)
        gx.w8("wCurOpponentHi", sp >> 8)
        assert gx.battle_menu(), "no battle"

    def start_trainer(self, cls, no):
        gx = self.gx
        gx.set_bit("wStatusFlags4", self.C("BIT_NO_BATTLES"), False)
        gx.w8("wTrainerNo", no)
        gx.set_opponent_trainer(cls)
        assert gx.battle_menu(), "no trainer battle"

    def enemy_only(self, move):
        """The enemy knows only `move` (so its turns are known)."""
        gx = self.gx
        for i in range(4):
            gx.w8("wEnemyMonMoves", self.C(move) if i == 0 else 0, i)
        gx.w8("wEnemyMonPP", 35)

    def player_only(self, move):
        gx = self.gx
        for i in range(4):
            gx.w8("wBattleMonMoves", self.C(move) if i == 0 else 0, i)
        gx.w8("wBattleMonPP", 35)

    def exp_of(self, slot=0):
        gx = self.gx
        a = gx.mon_addr(slot) + self.C("MON_EXP")
        return gx.mem(a) << 16 | gx.mem(a + 1) << 8 | gx.mem(a + 2)

    def mash(self, cond, presses=300, gap=14):
        """A through the texts until `cond`; never B (it would cancel an evolution)."""
        return self.gx.a_until(cond, presses, gap=gap)

    def to_menu(self, count_before):
        """Until the battle menu is asked again (or the battle is over)."""
        gx = self.gx
        gx.until(lambda: gx.hits["DisplayBattleMenu"] > count_before or not gx.in_battle(), max_frames=4000)
        if gx.in_battle():
            gx.until_called("HandleMenuInput", None, max_frames=120)
            gx.tick(10)

    def switch_to(self, slot):
        """From the battle menu: PKMN, the party member `slot`, ORDRE (the switch), until the next menu."""
        gx = self.gx
        n = gx.hits["DisplayBattleMenu"]
        gx.press("right", after=10)
        gx.press("a", after=30)
        gx.tick(60)
        for _ in range(slot):
            gx.press("down", after=10)
        gx.press("a", after=30)
        gx.tick(20)
        gx.press("a", after=10)  # ORDRE
        self.to_menu(n)

    def fire_move(self):
        """From the battle menu: FIGHT, the first move (the turn is then played by the caller)."""
        gx = self.gx
        gx.press("a", after=10)
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.tick(10)
        gx.menu_select(1)  # the move menu counts from 1
        gx.press("a", after=10)

    def throw_ball(self, ball="MASTER_BALL"):
        """From the battle menu: ITEM, the first item of the bag (put `ball` first), until the battle ends or the next menu."""
        gx = self.gx
        gx.w8("wBagItems", self.C(ball), 0)
        gx.w8("wBagItems", 5, 1)
        gx.w8("wBagItems", 0xFF, 2)
        gx.w8("wNumBagItems", 1)
        gx.press("down", after=10)
        gx.press("a", after=30)
        gx.tick(20)
        gx.list_select(0)
        gx.press("a", after=20)
