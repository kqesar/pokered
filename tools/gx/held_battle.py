"""Scripted battles for the held-item tests (B9.5, docs/held-items.md): one build, booted to the battle menu of a
wild and of a trainer battle (saved states), then turns played with both sides' items, moves, HP and BattleRandom
draws set by the test.

BattleRandom is hooked: the draws the held-item routines make (HeldSurvive_, the King's Rock roll, the Quick Claw
roll: recognised by the site that called them, in the "Held Items" section) come from `held_rnd`; every other
draw (accuracy, critical hit, damage roll, the foe's move) follows a fixed sequence that ends every loop of the
game (x * 73 + 41), so a turn is the same with and without an item."""
import io
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from harness import GX, PROMPT


class BattleRun:
    def __init__(self, name, rom_dir=None):
        self.gx = gx = GX(name, rom_dir=rom_dir)
        gx.tick = lambda n=1: gx.pb.tick(n, False)   # nothing reads the screen image
        self.C = gx.const
        self.held_rnd = []
        self.held_draws = []
        self.core_draws = []
        self.seed = 0
        gx.boot_debug()
        gx.watch("HandleMenuInput")
        if "JohtoEscape" in gx.sym:
            # Lot 13c base d3bb49ee: JohtoEscape (HOOK_J_ESCAPE) returns whatever carry the core had when nothing holds the
            # player (its `bit` leaves the carry alone, set by TryRunningFromBattle's `cp LINK_STATE_BATTLING`), so no wild
            # battle can be left. Clear the carry on entry, as the fixed routine does, so that the scripted battles can run.
            bank, addr = gx.sym["JohtoEscape"]
            gx.pb.hook_register(bank, addr, lambda _: setattr(gx.pb.register_file, "F", gx.pb.register_file.F & 0xE0), None)
        bank, addr = gx.sym["BattleRandom"]
        gx.pb.hook_register(bank, addr, self._random, None)
        self.dispatch_return = gx.sym["GXHookDispatch"][1] + 4   # after `push af` + `call .dispatch`
        self.held_bank, self.held_lo = gx.sym["HeldItemsActive"]
        self.side_lo = gx.sym["AbilitySideRandom"][1]   # B9.10: the draw of a side effect (SERENITE) is a core draw
        # B9.8: the section grew to start the bank, so its sites are told from the other sections' by bank and address
        self.held_hi = self._section_end(rom_dir) or 0x8000
        # B9.14: "Abilities IV" (attract.asm, abilities_iv.asm) draws like the item and ability routines: held_rnd
        self.sites = [(self.held_bank, self.held_lo, self.held_hi)]
        if "InfatuationCheck" in gx.sym:
            bank, lo = gx.sym["AbilityCuteCharm"][0], gx.sym["IvAbilityOfSide"][1]
            self.sites.append((bank, lo, self._section_end(rom_dir, "Abilities IV") or 0x8000))
        self.states = {}
        for kind in ("wild", "trainer"):
            gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"), False)
            if kind == "trainer":
                gx.w8("wTrainerNo", 1)
                gx.set_opponent_trainer("BROCK")
            else:
                gx.w8("wCurEnemyLevel", 50)
                gx.w8("wCurOpponent", gx.const("SNORLAX"))
            assert gx.battle_menu(), f"no {kind} battle"
            st = io.BytesIO()
            gx.pb.save_state(st)
            self.states[kind] = st
            if kind == "wild":
                assert gx.run_away(), "could not leave the wild battle"
                gx.settle()
                gx.wait_ready(extra=20)

    @staticmethod
    def _section_end(rom_dir, name="Held Items"):
        """The last address of the section `name`, from the link map of the build (None without the map)."""
        import re
        from harness import REPO
        for name in ("pokered_debug.map", "pokered.map"):
            path = pathlib.Path(rom_dir or REPO) / name
            if path.exists():
                m = re.search(r'SECTION: \$[0-9a-f]+-\$([0-9a-f]+) \(.*\["%s"\]' % name, path.read_text())
                if m:
                    return int(m.group(1), 16)
        return None

    def _random(self, _):
        gx = self.gx
        rf = gx.pb.register_file
        m = gx.pb.memory
        sp = rf.SP
        ret = m[sp] | m[sp + 1] << 8
        site = m[sp + 4] | m[sp + 5] << 8
        if ret == self.dispatch_return and any(m[sp + 3] == b and lo <= site <= hi for b, lo, hi in self.sites) \
                and not self.side_lo <= site <= self.side_lo + 4:
            a = self.held_rnd.pop(0) if self.held_rnd else 255
            self.held_draws.append(a)
        else:
            self.seed = a = (self.seed * 73 + 41) & 0xFF
            self.core_draws.append(a)
        rf.A = a
        rf.PC = ret
        rf.SP = sp + 2

    # ------------------------------------------------------------------ the battle
    def load(self, kind):
        self.states[kind].seek(0)
        self.gx.pb.load_state(self.states[kind])
        self.gx.tick(2)

    def box(self):
        gx = self.gx
        return " / ".join(gx.screen_text(1, r, 18).strip() for r in (14, 16))

    def setup(self, kind, modern, p_item=0, e_item=0, p_moves=("SPLASH",), e_moves=("SPLASH",), p_level=50,
              e_level=50, p_hp=None, e_hp=None, p_max=300, e_max=300, p_species=None, e_species=None,
              p_speed=100, e_speed=50, p_types=None, e_types=None, p_status=0, e_status=0, p_attack=100,
              e_attack=100, p_special=100, e_special=100):
        """Load the battle menu of `kind` and overwrite the two active Pokémon."""
        gx = self.gx
        C = self.C
        self.load(kind)
        gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), not modern)
        for side, (item, moves, level, hp, mx, species, speed, types, status, atk, spc) in enumerate((
                (p_item, p_moves, p_level, p_hp, p_max, p_species, p_speed, p_types, p_status, p_attack, p_special),
                (e_item, e_moves, e_level, e_hp, e_max, e_species, e_speed, e_types, e_status, e_attack, e_special))):
            pre = "wBattleMon" if side == 0 else "wEnemyMon"
            gx.w8(pre + "Item", C(item) if isinstance(item, str) else item)
            for i in range(4):
                m = moves[i] if i < len(moves) else 0
                gx.w8(pre + "Moves", C(m) if m else 0, i)
                gx.w8(pre + "PP", 30 if m else 0, i)
            gx.w8(pre + "Level", level)
            gx.w16(pre + "MaxHP", mx)
            gx.w16(pre + "HP", mx if hp is None else hp)
            gx.w8(pre + "Status", status)
            gx.w16(pre + "Speed", speed)
            gx.w16(pre + "Attack", atk)
            gx.w16(pre + "Defense", 100)
            gx.w16(pre + "Special", spc)
            gx.w16(pre + "SpDef", 100)   # the MODERN rules have their own Special Defense
            if species:
                gx.w8(pre + "Species", C(species))
            if types:
                gx.w8(pre + "Type1", C(types[0]))
                gx.w8(pre + "Type2", C(types[-1]))
        gx.w8("wCurEnemyLevel", e_level)
        if kind == "wild":   # (a caught wild Pokémon is the foe's slot 0: not used)
            pass
        # the party mirror of the player's item (HeldEatItem clears it)
        gx.w8("wPartyMon1Item", C(p_item) if isinstance(p_item, str) else p_item)
        if kind == "trainer":
            gx.w8("wEnemyMon1Item", C(e_item) if isinstance(e_item, str) else e_item)

    def turn(self, slot=0, held_rnd=(), max_frames=4000, stop_on_faint=False, seed=0, end_on_switch=False):
        """FIGHT with `slot`: play to the next battle menu or the end of the battle. Returns the texts shown and
        whether the battle goes on. `end_on_switch`: return at the "switch Pokémon?" prompt after a faint (the KO reactions
        of the abilities have played by then); by default the turn goes on and times out there, as it always did."""
        gx = self.gx
        self.held_rnd = list(held_rnd)
        self.held_draws = []
        self.core_draws = []
        self.seed = seed
        n = gx.hits["DisplayBattleMenu"]
        gx.press("a", after=10)  # FIGHT
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.tick(10)
        gx.menu_select(slot)
        prompts = gx.hits[PROMPT]
        gx.press("a", after=2)
        texts = []
        for _ in range(max_frames):
            if gx.hits["DisplayBattleMenu"] > n or not gx.in_battle():
                break
            if stop_on_faint and (self.hp(0) == 0 or self.hp(1) == 0):
                return texts, True
            box = self.box()
            if end_on_switch and (box.startswith(("Appeler un autre", "Faire combattre")) or "va-t-il" in box):
                return texts, True  # a mon fainted: the switch prompt ends the turn
            if box.strip(" /") and (not texts or box != texts[-1]):
                if texts and box.startswith(texts[-1]):
                    texts[-1] = box
                else:
                    texts.append(box)
            if gx.hits[PROMPT] > prompts:
                prompts = gx.hits[PROMPT]
                gx.press("a", after=0)
            gx.tick()
        else:
            raise TimeoutError(f"the turn did not end: {texts} hp {self.hp(0)} {self.hp(1)} {self.box()}")
        if gx.in_battle():
            gx.until_called("HandleMenuInput", None, max_frames=120)
            gx.tick(10)
        return texts, gx.in_battle()

    # ------------------------------------------------------------------ reads
    def hp(self, side):
        return self.gx.r16("wBattleMonHP" if side == 0 else "wEnemyMonHP")

    def item(self, side):
        return self.gx.r8("wBattleMonItem" if side == 0 else "wEnemyMonItem")
