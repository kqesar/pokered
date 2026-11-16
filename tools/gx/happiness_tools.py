"""Helpers shared by the tests of tools/gx/tests/happiness/ (docs/happiness.md).

HAPPINESS is an independent copy of Crystal's data/events/happiness_changes.asm (the
game's table is checked against it, not read back from the ROM); `expected()` applies
it with the thresholds < 100, < 200 and the saturation at 0 and 255.
"""

PARTY_STRUCT = 44
BOX_STRUCT = 33

# event -> (delta if < 100, delta if < 200, delta otherwise), Crystal's order
HAPPINESS = {
    "HAPPINESS_GAINLEVEL": (+5, +3, +2),
    "HAPPINESS_USEDITEM": (+5, +3, +2),          # vitamins
    "HAPPINESS_USEDXITEM": (+1, +1, +0),
    "HAPPINESS_GYMBATTLE": (+3, +2, +1),
    "HAPPINESS_LEARNMOVE": (+1, +1, +0),
    "HAPPINESS_FAINTED": (-1, -1, -1),
    "HAPPINESS_POISONFAINT": (-5, -5, -10),
    "HAPPINESS_BEATENBYSTRONGFOE": (-5, -5, -10),
    "HAPPINESS_OLDERCUT1": (+1, +1, +1),
    "HAPPINESS_OLDERCUT2": (+3, +3, +1),
    "HAPPINESS_OLDERCUT3": (+5, +5, +2),
    "HAPPINESS_YOUNGCUT1": (+1, +1, +1),
    "HAPPINESS_YOUNGCUT2": (+3, +3, +1),
    "HAPPINESS_YOUNGCUT3": (+10, +10, +4),
    "HAPPINESS_GROOMING": (+3, +3, +1),
}
BANDS = (50, 150, 220)  # one value per column of the table


def expected(event, value):
    d = HAPPINESS[event]
    delta = d[0] if value < 100 else d[1] if value < 200 else d[2]
    return max(0, min(255, value + delta))


def happy(gx, i):
    return gx.r8("wPartyMon1Happiness", i * PARTY_STRUCT)


def set_happy(gx, i, v):
    gx.w8("wPartyMon1Happiness", v, i * PARTY_STRUCT)


def set_all_happy(gx, v):
    for i in range(gx.r8("wPartyCount")):
        set_happy(gx, i, v)


def all_happy(gx):
    return [happy(gx, i) for i in range(gx.r8("wPartyCount"))]


def change(gx, i, event):
    """Run the game's ChangeHappiness for party mon i."""
    gx.call("ChangeHappiness", {"D": i, "E": gx.const(event)})


def checker():
    """(check, ok) helpers: check(name, cond, detail) prints OK / FAIL and keeps a
    running verdict in ok()."""
    state = {"ok": True, "n": 0}

    def check(name, cond, detail=""):
        state["ok"] &= bool(cond)
        state["n"] += 1
        print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")

    def verdict():
        print(f"{state['n']} checks")
        print("ALL OK" if state["ok"] else "FAILURES")
        return state["ok"]
    return check, verdict


def swap_party(gx, a, b):
    """Swap party slots a and b (species, struct, OT, nickname)."""
    def swap(label, size):
        base = gx.addr(label)
        x = [gx.mem(base + a * size + k) for k in range(size)]
        y = [gx.mem(base + b * size + k) for k in range(size)]
        for k in range(size):
            gx.set_mem(base + a * size + k, y[k])
            gx.set_mem(base + b * size + k, x[k])
    swap("wPartySpecies", 1)
    swap("wPartyMon1", PARTY_STRUCT)
    swap("wPartyMonOT", 11)
    swap("wPartyMonNicks", 11)


def start_wild(gx, mon, level):
    """A wild battle against `mon` at `level`, up to its menu."""
    gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", level)
    gx.w8("wCurOpponent", gx.const(mon))
    assert gx.battle_menu(), "no battle"


def enemy_always_hits(gx, move="SWIFT"):
    """The wild mon only knows `move` (SWIFT never misses)."""
    gx.w8("wEnemyMonMoves", gx.const(move))
    for i in (1, 2, 3):
        gx.w8("wEnemyMonMoves", 0, i)
    gx.w8("wEnemyMonPP", 20)


def exp_for(level, growth="medium_slow"):
    """Experience of a level (Gen 1 formulas)."""
    n = level
    if growth == "medium_slow":
        return max(0, int(6 * n ** 3 // 5 - 15 * n ** 2 + 100 * n - 140))
    if growth == "medium_fast":
        return n ** 3
    raise ValueError(growth)


def set_exp(gx, i, value):
    for k in range(3):
        gx.w8("wPartyMon1Exp", value >> (16 - 8 * k) & 0xFF, i * PARTY_STRUCT + k)


def save_party(gx):
    """The whole party data (count, species, structs, OT, nicknames)."""
    a, b = gx.addr("wPartyDataStart"), gx.addr("wPartyDataEnd")
    return [gx.mem(x) for x in range(a, b)]


def restore_party(gx, data):
    a = gx.addr("wPartyDataStart")
    for i, v in enumerate(data):
        gx.set_mem(a + i, v)


def catch_rate(species_name):
    """Base catch rate of a species (data/pokemon/base_stats/<species>.asm)."""
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    text = (root / f"data/pokemon/base_stats/{species_name.lower().replace('_', '')}.asm").read_text()
    return int(re.search(r"db\s+(\d+)\s*; catch rate", text).group(1))


def quit_with_save(gx):
    """Stop the emulator and keep the cartridge RAM (<ROM>.ram in the work dir)."""
    gx.pb.stop(save=True)


def load_save(gx):
    """Load the cartridge save the way CONTINUE does: the debug ROM starts a debug
    new game on START (no main menu), so the game's own TryLoadSaveFile (what
    MainMenu runs, migration included) is called once the debug game is up."""
    gx.boot_debug()
    gx.w8("wSaveFileStatus", 1)
    gx.call("TryLoadSaveFile")
    gx.tick(30)
    return gx.r8("wSaveFileStatus") == 2


def sram_box_address(gx, n):
    """(bank, address) of PC box n (0-based, the 12 boxes of banks 2 and 3)."""
    size = gx.addr("wBoxDataEnd") - gx.addr("wBoxDataStart")
    return (2 if n < 6 else 3), gx.addr("sBox1") + (n % 6) * size


def read_sram_box(gx, n):
    bank, addr = sram_box_address(gx, n)
    size = gx.addr("wBoxDataEnd") - gx.addr("wBoxDataStart")
    return [gx.pb.memory[bank, addr + i] for i in range(size)]


def box_checksum(data):
    """The game's CalcCheckSum: the complement of the sum of the bytes."""
    return (~sum(data)) & 0xFF


def sram_checksums_ok(gx):
    """Individual and per-bank checksums of the 12 SRAM boxes, as the game stores them."""
    size = gx.addr("wBoxDataEnd") - gx.addr("wBoxDataStart")
    ok = True
    for bank in (2, 3):
        first = gx.addr("sBox1")
        all_end = gx.addr("sBank2AllBoxesChecksum")
        data = [gx.pb.memory[bank, first + i] for i in range(all_end - first)]
        ok &= box_checksum(data) == gx.pb.memory[bank, all_end]
        for k in range(6):
            ok &= box_checksum(data[k * size:(k + 1) * size]) == gx.pb.memory[bank, gx.addr("sBank2IndividualBoxChecksums") + k]
    return ok


# ---------------------------------------------------------------- B5.11: NPC dialogues

TEXT_ROW = (14, 16)  # the two text rows of a text box


def page(gx):
    """The two lines of the text box, as they read on screen."""
    return " / ".join(gx.screen_text(1, r, 18).strip() for r in TEXT_ROW)


class Dialog:
    """Drives one NPC dialogue: presses A at every text that waits for a button and
    answers the menus it meets in order from `answers`: "y" / "n" for a YES / NO box,
    an int (party slot) or None (B: cancel) for a party menu. Collects every page.

        d = Dialog(gx, ["y", 2]); d.run(); d.pages, d.menus, d.money
    """
    YESNO, PARTY = "DisplayTwoOptionMenu", "DisplayPartyMenu"

    def __init__(self, gx, answers=(), snap=None):
        self.gx, self.answers, self.snap = gx, list(answers), snap
        self.pages, self.menus, self.shots = [], [], 0
        gx.watch(self.YESNO, self.PARTY)

    def run(self, max_frames=9000, snap_prefix=None):
        gx = self.gx
        n_yn, n_party = gx.hits[self.YESNO], gx.hits[self.PARTY]
        calm = 0
        for _ in range(max_frames):
            if gx.hits[self.YESNO] > n_yn:
                n_yn = gx.hits[self.YESNO]
                gx.tick(25)
                ans = self.answers.pop(0)
                self.menus.append(("yesno", ans))
                self._shot(snap_prefix, "yesno")
                if ans == "n":
                    gx.press("down", after=4)
                gx.press("a", after=10)
                calm = 0
            elif gx.hits[self.PARTY] > n_party:
                n_party = gx.hits[self.PARTY]
                gx.tick(40)
                ans = self.answers.pop(0)
                self.menus.append(("party", ans))
                self._shot(snap_prefix, "party")
                if ans is None:
                    gx.press("b", after=20)
                else:
                    gx.menu_select(ans)
                    gx.press("a", after=20)
                calm = 0
            elif gx.hits[gx_prompt()] > gx._prompts_done:
                gx.tick(8)
                self.pages.append(page(gx))
                self._shot(snap_prefix, "text")
                gx.press("a", after=0)
                calm = 0
            elif gx.ready():
                calm += 1
                if calm > 40:
                    return self
                gx.tick()
            else:
                calm = 0
                gx.tick()
        raise TimeoutError(f"dialogue not finished: {self.pages[-3:]}")

    def _shot(self, prefix, kind):
        if prefix:
            self.shots += 1
            self.gx.snap(f"{prefix}_{self.shots:02d}_{kind}")

    @property
    def text(self):
        return " | ".join(self.pages)


def gx_prompt():
    from harness import PROMPT
    return PROMPT


def money(gx):
    """The player's money as an integer (3 BCD bytes)."""
    v = 0
    for i in range(3):
        b = gx.r8("wPlayerMoney", i)
        v = v * 100 + (b >> 4) * 10 + (b & 15)
    return v


def set_money(gx, v):
    for i, shift in enumerate((10000, 100, 1)):
        d = v // shift % 100
        gx.w8("wPlayerMoney", (d // 10) << 4 | d % 10, i)


def enter(gx, dest_map, dest_warp=1, town="VERMILION_CITY", warp_index=0):
    """Fly to `town`, point one of its doors at warp `dest_warp` of `dest_map`
    (harness warp_door) and walk through: any map is one door away."""
    gx.fly_to(town)
    x, y = gx.warp_door(warp_index, dest_map, dest_warp)
    gx.walk_to(x, y)
    gx.wait_ready(extra=40)
    return gx.cur_map() == gx.const(dest_map)


def daily(gx):
    """(wDailyFlags, wDailyFlagsDay)."""
    return gx.r8("wDailyFlags"), gx.r8("wDailyFlagsDay")
