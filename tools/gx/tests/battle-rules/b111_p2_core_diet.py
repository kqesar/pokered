"""B11.1 (P2): the move menu (MoveSelectionMenu and what it calls) and the experience bar (PrintEXPBar,
CalcEXPBarPixelLength) left the Battle Core for the floating section "Move Menu" (engine/battle/move_menu.asm,
engine/battle/exp_bar.asm). They must behave exactly as before.

Golden run: every scenario runs on this build and on a build of the commit just before the move (REF_SHA below, made
once in $GX_WORKDIR/p2-before from `git archive`, or taken from $GX_REF_P2_DIR: a directory with that build's
pokered_debug.gbc and pokered_debug.sym).
1. The menu routine itself, called on a live battle menu and driven by button presses (the regular FIGHT menu on both
   rule sets, the Mimic menu and the move reminder's menu, full / empty / disabled / unequal PP, one to four moves,
   every key: A, B, UP, DOWN, SELECT swaps, START, the no-PP and disabled texts, Struggle, the effectiveness marks
   against several foes). Compared: the whole tile map at every wait for a key and at every text wait, what the call
   CHANGES in WRAM and HRAM (the delta after - before, minus RNG state, audio state and the like), the flags it returns
   (Z, C: MainInBattleLoop reads Z, a is not read: callfar overwrites it) and its a on a direct call.
2. The experience bar: PrintEXPBar and CalcEXPBarPixelLength on a set of experience values (the tile row and
   hQuotient / wEXPBar* deltas), the transformed branch, the "keep full" flag, and DrawPlayerHUDAndHPBar, whose
   PrintEXPBarAt1711 stub is now a far jump.
3. Real turns (FIGHT + move) on both builds from the same RNG state: back out of FIGHT, a move without PP, Struggle,
   a swap, then a normal move; the texts of the turn and the battle state must be identical.
4. The stack: the deepest point of the same real turns, this build against the build before (the battle stack has
   ~65 B of margin: the new far calls may add 6 bytes to a path, never more than 12 to the deepest one).
Debugging: P2_ONLY=<text> runs only the scenarios whose label contains it, P2_VERBOSE=1 prints each one."""
import fcntl, io, os, subprocess, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT

REF_SHA = "eb8d6773c39656fcf7f7bb7d187498585e65724f"  # the commit just before the P2 move
ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


def ref_dir():
    """A debug build of REF_SHA outside the repo; None when the commit cannot be had (CI clones may not have it)."""
    repo = pathlib.Path(__file__).resolve().parents[4]
    d = pathlib.Path(os.environ.get("GX_REF_P2_DIR") or pathlib.Path(os.environ["GX_WORKDIR"]) / "p2-before")
    d.mkdir(parents=True, exist_ok=True)
    with open(d.parent / f".{d.name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (d / "pokered_debug.gbc").exists():
            if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", REF_SHA + "^{commit}"],
                              capture_output=True).returncode:
                return None
            tar = subprocess.Popen(["git", "-C", str(repo), "archive", REF_SHA], stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(d)], stdin=tar.stdout, check=True)
            tar.wait()
            if subprocess.run(["make", "-j4", "pokered_debug.gbc"], cwd=d, capture_output=True).returncode:
                return None
    return d if (d / "pokered_debug.gbc").exists() else None


REF = ref_dir()
if REF is None:
    print("SKIP: no build of the commit before the P2 move here (commit missing, as in CI, or build failed)")
    sys.exit(0)

# what may differ between two builds even when a routine is called alike: RNG state, the saved SP, the ROM bank scratch,
# the audio engine (it runs during the waits), the dead register copies Predef keeps, the stack section
VOLATILE = (
    "hRandomAdd", "hRandomSub", "hSPTemp", "hROMBankTemp", "wVBlankSavedROMBank",
    "wPredefHL", "wPredefDE", "wPredefBC", "wSoundOutput", "wPredefParentBank",
    "wPredefBank",  # the ROM bank of the predef routine last called: 12.2 moved ~770 labels to another floating bank
    "hDivideBuffer", "hFrameCounter",
    # the blinking down arrow of HandleMenuInput (cell 18, 11, whose tile IS compared): its two counters step once a frame while a
    # menu waits for a key, and where they stand when the routine returns is a frame count (the 11.5 menu is a few frames away from
    # the build before), like hFrameCounter. setup() zeroes both, so that the arrow's phase on the captured screens is the same.
    "hDownArrowBlinkCount1", "hDownArrowBlinkCount2",
    # wIgnoreInputCounter counts down once a frame (CountDownIgnoreInputBitReset, from VBlank): the same frame count, one frame
    # apart in the MODERN one-move menu run (the screens and texts are identical; 11.5 reads the high move bits in the menu)
    "wIgnoreInputCounter", "hAutoBGTransferPortion", "wCurSFX",
    "wBankswitchHomeTemp", "wBankswitchHomeSavedROMBank",
    # 11.2: the two bytes of the old wUnusedNamePointer are wTrainerMonNature / wTrainerMonItem now; the build before wrote
    # them through GetName (a name pointer nobody read), this one no longer does: not a P2 difference
    "wUnusedNamePointer", "wTrainerMonNature", "wTrainerMonItem",
    # the union scratch at $ff95: GetMonName / GetName keep a ROM name pointer in hSwapTemp(+1), so the bytes depend on where
    # the name tables sit in the build (11.2 and 11.3 moved them); hExperience and hSwapItem* are the same union
    "hSwapItemID", "hSwapItemQuantity", "hExperience",
)
VOLATILE_PREFIX = ("wChannel", "wMusic", "wCurTrack", "wCurMusicByte", "wSfx", "wAudio", "wStack", "wPlayTime")
STACK_FLOOR_FREE = 32


class Run:
    """One build, booted to the battle menu of a wild battle (saved state)."""

    def __init__(self, name, rom_dir=None):
        self.gx = gx = GX(name, rom_dir=rom_dir)
        gx.tick = lambda n=1: gx.pb.tick(n, False)   # nothing reads the screen image: no rendering
        self.forced = []
        self.seed = 0
        gx.boot_debug()
        gx.watch("HandleMenuInput")
        bank, addr = gx.sym["BattleRandom"]
        gx.pb.hook_register(bank, addr, self._random, None)
        # the debug party's stats and DVs come from Random (frame timing, which a save routine of the build changes by a few
        # frames): pinned before the battle, so that the HUD the saved state holds is the same in both builds
        gx.w8("wPartyMon1Nature", 0)
        for stat in ("MaxHP", "HP", "Attack", "Defense", "Speed", "Special"):
            gx.w16("wPartyMon1" + stat, 330 if stat in ("MaxHP", "HP") else 300 if stat == "Attack" else 250)
        for i in range(2):
            gx.w8("wPartyMon1DVs", 0xFF, i)
        gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"), False)
        gx.w8("wCurEnemyLevel", 50)
        gx.w8("wCurOpponent", gx.const("SNORLAX"))
        # the foe's DVs come from Random too (frame timing), and its HUD (a male or female sign by them) is drawn, and saved in
        # the screen buffers that a closing text box restores, when the battle starts: pinned where they are rolled, as load()
        # pins them after a load
        if "RollWildMonDVs" in gx.sym:
            bank, addr = gx.sym["RollWildMonDVs"]
            gx.pb.hook_register(bank, addr, self._foe_dvs, None)
        assert gx.battle_menu(), "no wild battle"
        self.state = io.BytesIO()
        gx.pb.save_state(self.state)
        self._lookup()

    def _foe_dvs(self, _):
        gx = self.gx
        gx.w8("wEnemyMonDVs", 0xCD)
        gx.w8("wEnemyMonDVs", 0xDE, 1)
        rf = gx.pb.register_file  # and RollWildMonDVs returns at once
        sp = rf.SP
        rf.PC = gx.pb.memory[sp] | gx.pb.memory[sp + 1] << 8
        rf.SP = sp + 2

    def _random(self, _):
        rf = self.gx.pb.register_file
        if self.forced:
            a = self.forced.pop(0)
        else:
            self.seed = a = (self.seed * 73 + 41) & 0xFF
        rf.A = a
        sp = rf.SP
        rf.PC = self.gx.pb.memory[sp] | self.gx.pb.memory[sp + 1] << 8
        rf.SP = sp + 2

    def _lookup(self):
        gx = self.gx
        names = sorted((a, n) for n, (b, a) in gx.sym.items()
                       if b == 0 and "." not in n and (0xC000 <= a < 0xE000 or 0xFF80 <= a < 0xFFFF))
        self.names = names
        self.skip = set()
        for i, (a, n) in enumerate(names):
            end = next((b for b, _ in names[i + 1:] if b > a), a + 1)
            if n in VOLATILE or n.startswith(VOLATILE_PREFIX):
                self.skip.update(range(a, end))
        stack = gx.addr("wStack")
        self.skip.update(range(stack - 0xFF, stack + 1))
        self.tilemap = gx.addr("wTileMap")

    def share_names(self, other):
        common = set(self.gx.sym) & set(other.gx.sym)
        self.common = [(a, n) for a, n in self.names if n in common]

    def key(self, addr):
        best = "?"
        for a, n in self.common:
            if a > addr:
                break
            best = f"{n}+{addr - a}" if a != addr else n
        return best

    def load(self):
        gx = self.gx
        self.state.seek(0)
        gx.pb.load_state(self.state)
        gx.tick(2)
        # the stats and DVs come from Random (frame timing): both builds get the same ones
        gx.w8("wBattleMonNature", 0) if "wBattleMonNature" in gx.sym else None
        gx.w8("wPartyMon1Nature", 0)
        for stat, val in (("MaxHP", 330), ("HP", 330), ("Attack", 300), ("Defense", 250), ("Speed", 250), ("Special", 250)):
            gx.w16("wBattleMon" + stat, val)
            gx.w16("wPartyMon1" + stat, val)
            if stat not in ("HP", "MaxHP"):
                gx.w16("wPlayerMonUnmodified" + stat, val)
        for i in range(2):
            gx.w8("wBattleMonDVs", 0xFF, i)
            gx.w8("wPartyMon1DVs", 0xFF, i)
        gx.w8("wEnemyMonNature", 0)
        gx.w8("wEnemyMonDVs", 0xCD)
        gx.w8("wEnemyMonDVs", 0xDE, 1)
        for stat, val in (("MaxHP", 226), ("HP", 226), ("Attack", 127), ("Defense", 83), ("Speed", 43), ("Special", 92)):
            gx.w16("wEnemyMon" + stat, val)
            if stat != "HP":
                gx.w16("wEnemyMonUnmodified" + stat, val)
        if "wEnemyMonItem" in gx.sym:
            gx.w8("wEnemyMonItem", 0)

    def ram(self):
        m = self.gx.pb.memory
        return {a: m[a] for a in list(range(0xC000, 0xE000)) + list(range(0xFF80, 0xFFFF)) if a not in self.skip}

    def screen(self):
        m = self.gx.pb.memory
        return bytes(m[self.tilemap + i] for i in range(360))

    def box(self):
        return tuple(self.gx.screen_text(0, r, 20) for r in range(12, 18))


def call_at_joypad(gx, label, regs=None, on_enter=None):
    """gx.call_async, entered only from Joypad, which the battle menu polls every frame. Returns (done, ret): done()
    is True once the routine returned, ret holds its registers at the return (before they are put back)."""
    rf = gx.pb.register_file
    spot = gx.sym["Joypad"][1]
    bank, target = gx.sym[label]
    state = {"step": 0}
    ret = {}

    def switch(b):
        gx.w8("hLoadedROMBank", b)
        gx.pb.memory[0x2000] = b

    def at_spot(_):
        if state["step"] == 0:
            state["saved"] = {r: getattr(rf, r) for r in gx.REGS}
            state["bank"] = gx.r8("hLoadedROMBank")
            if on_enter:
                on_enter()
            for r, v in (regs or {}).items():
                setattr(rf, r, v)
            switch(bank)
            sp = state["saved"]["SP"] - 2
            gx.pb.memory[sp] = spot & 0xFF
            gx.pb.memory[sp + 1] = spot >> 8
            rf.SP = sp
            rf.PC = target
            state["step"] = 1
        elif state["step"] == 1 and rf.SP == state["saved"]["SP"]:
            ret.update({r: getattr(rf, r) for r in gx.REGS})
            for r in gx.REGS:
                setattr(rf, r, state["saved"][r])
            switch(state["bank"])
            state["step"] = 2

    def done():
        if state["step"] == 2:
            gx.pb.hook_deregister(0, spot)
            state["step"] = 3
        return state["step"] == 3

    def cancel():
        if state["step"] < 3:
            gx.pb.hook_deregister(0, spot)
            state["step"] = 3

    done.cancel = cancel
    gx.pb.hook_register(0, spot, at_spot, None)
    return done, ret


def setup(run, sc):
    gx = run.gx
    C = gx.const
    gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), not sc.get("modern"))
    for i, m in enumerate(sc.get("moves", ("TACKLE", "GROWL", "EMBER", "WATER_GUN"))):
        gx.w8("wBattleMonMoves", C(m) if m else 0, i)
        gx.w8("wPartyMon1Moves", C(m) if m else 0, i)
    for i, m in enumerate(sc.get("enemy_moves", ("SCRATCH", "LEER", "BITE", "SLAM"))):
        gx.w8("wEnemyMonMoves", C(m) if m else 0, i)
    for i, pp in enumerate(sc.get("pp", (10, 10, 10, 10))):
        gx.w8("wBattleMonPP", pp, i)
        gx.w8("wPartyMon1PP", pp, i)
    gx.w8("wBattleMonLevel", sc.get("level", 60))
    types = sc.get("foe_types")
    if types:
        gx.w8("wEnemyMonType1", C(types[0]))
        gx.w8("wEnemyMonType2", C(types[1]))
    gx.w8("wMoveMenuType", sc.get("menu_type", 0))
    gx.w8("wPlayerMoveListIndex", sc.get("list_index", 0))
    gx.w8("wPlayerMonNumber", 0)
    gx.w8("wMenuItemToSwap", 0)
    gx.w8("wWhichPokemon", 0)
    # the blinking down arrow of HandleMenuInput (cell 18, 11) steps once a frame from these counters: the phase at a capture would
    # be whatever the saved state of each build happens to hold (the boot of two builds is a few frames apart)
    gx.w8("hDownArrowBlinkCount1", 0)
    gx.w8("hDownArrowBlinkCount2", 0)
    gx.w8("wPlayerDisabledMove", sc.get("disabled", 0))
    if sc.get("transformed"):
        gx.w8("wPlayerBattleStatus3", 1 << C("TRANSFORMED"))
    for label, val in sc.get("ram", {}).items():
        gx.w8(label, C(val) if isinstance(val, str) else val)


def run_menu(run, sc):
    """MoveSelectionMenu (or `sc["label"]`) on the saved battle menu, with the key presses of sc["keys"], one per wait."""
    gx = run.gx
    run.load()
    setup(run, sc)
    run.forced = list(sc.get("rnd", ()))
    run.seed = 0
    keys = list(sc["keys"])
    screens, texts = [], []
    prompts = gx.hits[PROMPT]
    menus = gx.hits["HandleMenuInput"]
    before = []
    done, ret = call_at_joypad(gx, sc.get("label", "MoveSelectionMenu"), sc.get("regs"), lambda: before.append(run.ram()))
    gx.stack_paint()
    for _ in range(3000):
        if done():
            break
        if gx.hits[PROMPT] > prompts:
            prompts = gx.hits[PROMPT]
            texts.append((run.box(), run.screen()))
            gx.press("a", after=0)
        if gx.hits["HandleMenuInput"] > menus:
            menus = gx.hits["HandleMenuInput"]
            gx.tick(10)
            screens.append(run.screen())
            gx.press(keys.pop(0) if keys else "a", after=6)
        gx.tick()
    else:
        done.cancel()
        return None
    # the "after" RAM is read at the next entry of Joypad, the very spot where "before" was read: a fixed point of the frame in both builds.
    # (A frame boundary lands inside the VBlank handler, where the audio engine runs and a build that is a few cycles slower or faster
    # stops at another place: hLoadedROMBank and wCurChannel then differ, which has nothing to do with the routine under test.)
    spot, grabbed = gx.sym["Joypad"][1], []
    gx.pb.hook_register(0, spot, lambda _: grabbed or grabbed.append(run.ram()), None)
    for _ in range(10):
        gx.tick()
        if grabbed:
            break
    gx.pb.hook_deregister(0, spot)
    assert grabbed, "Joypad is not polled again after the routine"
    after = grabbed[0]
    delta = {run.key(k): (after[k] - before[0][k]) & 0xFF for k in before[0] if after[k] != before[0][k]}
    return {"screens": screens, "texts": texts, "final": run.screen(), "ram": delta,
            "z": bool(ret["F"] & 0x80), "c": bool(ret["F"] & 0x10), "a": ret["A"], "keys_left": len(keys),
            "_depth": gx.stack_depth()}


FOES = {
    "fire": ("FIRE", "FIRE"), "water": ("WATER", "WATER"), "ghost": ("GHOST", "NORMAL"),
    "grass": ("GRASS", "POISON"), "mixed": ("ROCK", "GROUND"),
}
MOVES = {
    "std": ("TACKLE", "GROWL", "EMBER", "WATER_GUN"),
    "special": ("SEISMIC_TOSS", "BIDE", "SUPER_FANG", "HYPER_BEAM"),
    "two": ("THUNDERBOLT", "SPLASH", 0, 0),
    "one": ("SURF", 0, 0, 0),
    "hp": ("HIDDEN_POWER", "PSYCHIC_M", "DRAGON_RAGE", "NIGHT_SHADE"),
}


def scenarios(has):
    out = []

    def add(name, **kw):
        out.append(dict(name=name, **kw))
    for modern in (False, True):
        r = "MODERN" if modern else "GEN 1"
        for mk, foe in (("std", "fire"), ("std", "water"), ("std", "ghost"), ("special", "mixed"), ("hp", "grass"),
                        ("two", "fire"), ("one", "water")):
            add(f"{r} regular {mk} vs {foe}: A", modern=modern, moves=MOVES[mk], foe_types=FOES[foe], keys=["a"])
        add(f"{r} regular: down, down, down, A", modern=modern, keys=["down", "down", "down", "a"])
        add(f"{r} regular: UP wraps, A", modern=modern, keys=["up", "a"])
        add(f"{r} regular: DOWN wraps (two moves), A", modern=modern, moves=MOVES["two"], keys=["down", "down", "a"])
        add(f"{r} regular: B", modern=modern, keys=["b"])
        add(f"{r} regular: START (mega toggle), A", modern=modern, keys=["start", "a"])
        add(f"{r} regular: SELECT, down, SELECT (swap), A", modern=modern, keys=["select", "down", "select", "a"],
            rnd=())
        add(f"{r} regular: swap with a disabled move", modern=modern, disabled=0x11,
            keys=["select", "down", "select", "down", "down", "a"])
        add(f"{r} regular: slot 1 without PP, then slot 2", modern=modern, pp=(0, 10, 10, 10), keys=["a", "down", "a"])
        add(f"{r} regular: disabled move picked, then slot 3", modern=modern, disabled=0x11, keys=["a", "down", "down", "a"])
        add(f"{r} regular: the disabled move shown", modern=modern, disabled=0x31, keys=["down", "down", "b"])
        add(f"{r} regular: no PP anywhere (Struggle)", modern=modern, pp=(0, 0, 0, 0), keys=["a"])
        add(f"{r} regular: all disabled-or-empty", modern=modern, pp=(0, 10, 0, 0), disabled=0x21, keys=["a"])
        add(f"{r} regular: transformed", modern=modern, transformed=True, keys=["down", "a"])
        add(f"{r} regular: low PP shown", modern=modern, pp=(1, 5, 0x40 | 7, 30), keys=["down", "down", "down", "b"])
        add(f"{r} regular: wPlayerMoveListIndex 2", modern=modern, list_index=2, keys=["a"])
    add("Mimic menu: down, A", menu_type=1, keys=["down", "a"])
    add("Mimic menu: A", menu_type=1, keys=["a"])
    add("Mimic menu: up wraps, A", menu_type=1, keys=["up", "a"])
    add("Mimic menu, three foe moves: down, down, A", menu_type=1, enemy_moves=("SCRATCH", "LEER", "BITE", 0),
        keys=["down", "down", "a"])
    add("move reminder menu: down, A", menu_type=2, keys=["down", "a"])
    add("move reminder menu: B", menu_type=2, keys=["b"])
    add("move reminder menu, two moves", menu_type=2, moves=MOVES["two"], keys=["down", "a"])
    for i in range(1, 6):
        add(f"AnyMoveToSelect with {i} PP pattern", label="AnyMoveToSelect", keys=[],
            pp=((0, 0, 0, 0), (0, 0, 0, 3), (1, 0, 0, 0), (0, 0x41, 0, 0), (0, 0, 0, 0))[i - 1],
            disabled=(0, 0x41, 0, 0x21, 0x11)[i - 1])
    return out


def exp_scenarios():
    out = []
    for level in (5, 50, 100):
        for d in ((0, 1, 8, 20, 35) if level == 5 else (0, 1, 40, 300, 1200, 3000)):
            out.append(dict(name=f"PrintEXPBar level {level} exp base+{d}", level=level, plus=d))
    out.append(dict(name="PrintEXPBar, transformed", level=40, plus=500, transformed=True))
    out.append(dict(name="PrintEXPBar, keep full", level=40, plus=500, keep=True))
    out.append(dict(name="PrintEXPBar, status screen branch", level=40, plus=500, status=True))
    out.append(dict(name="CalcEXPBarPixelLength level 70", level=70, plus=2000, label="CalcEXPBarPixelLength"))
    out.append(dict(name="DrawPlayerHUDAndHPBar (PrintEXPBarAt1711)", level=30, plus=77, label="DrawPlayerHUDAndHPBar"))
    out.append(dict(name="DrawPlayerHUDAndHPBar, keep full", level=30, plus=77, label="DrawPlayerHUDAndHPBar", keep=True))
    return out


def run_exp(run, sc, bases):
    gx = run.gx
    run.load()
    gx.w8("wBattleMonLevel", sc["level"])
    gx.w8("wPlayerMonNumber", 0)
    gx.w8("wPlayerBattleStatus3", (1 << gx.const("TRANSFORMED")) if sc.get("transformed") else 0)
    gx.w8("wEXPBarKeepFullFlag", 1 if sc.get("keep") else 0)
    if sc.get("status"):
        gx.set_bit("wStatusFlags2", gx.const("BIT_NO_AUDIO_FADE_OUT"), True)
        gx.w8("wLoadedMonSpecies", gx.r8("wBattleMonSpecies"))
        gx.w8("wLoadedMonLevel", sc["level"])
    exp = bases[sc["level"]] + sc["plus"]
    for i in range(3):
        gx.w8("wPartyMon1Exp", (exp >> (16 - 8 * i)) & 0xFF, i)
        gx.w8("wLoadedMonExp", (exp >> (16 - 8 * i)) & 0xFF, i)
    label = sc.get("label", "PrintEXPBar")
    de = run.tilemap + 11 * 20 + 17
    done, ret = call_at_joypad(gx, label, {"D": de >> 8, "E": de & 0xFF} if label == "PrintEXPBar" else None, None)
    before = run.ram()
    gx.stack_paint()
    for _ in range(600):
        if done():
            break
        gx.tick()
    else:
        done.cancel()
        return None
    # the "after" RAM is read at the next entry of Joypad, the very spot where "before" was read: a fixed point of the frame in both builds.
    # (A frame boundary lands inside the VBlank handler, where the audio engine runs and a build that is a few cycles slower or faster
    # stops at another place: hLoadedROMBank and wCurChannel then differ, which has nothing to do with the routine under test.)
    spot, grabbed = gx.sym["Joypad"][1], []
    gx.pb.hook_register(0, spot, lambda _: grabbed or grabbed.append(run.ram()), None)
    for _ in range(10):
        gx.tick()
        if grabbed:
            break
    gx.pb.hook_deregister(0, spot)
    assert grabbed, "Joypad is not polled again after the routine"
    after = grabbed[0]
    delta = {run.key(k): (after[k] - before[k]) & 0xFF for k in before if after[k] != before[k]}
    return {"screen": run.screen(), "ram": delta, "keep": gx.r8("wEXPBarKeepFullFlag"), "len": gx.r8("wEXPBarPixelLength"),
            "_depth": gx.stack_depth()}


def base_exps(run):
    """EXP of each level for the player's species, read from the game: CalcExperience(level) on this build."""
    gx = run.gx
    run.load()
    out = {}
    for level in (5, 50, 100, 70, 40, 30):
        gx.w8("wBattleMonLevel", level)
        gx.w8("wPlayerBattleStatus3", 0)
        gx.w8("wEXPBarKeepFullFlag", 0)
        done, ret = call_at_joypad(gx, "CalcEXPBarPixelLength")
        for _ in range(300):
            if done():
                break
            gx.tick()
        base = [gx.r8("wEXPBarBaseEXP", i) for i in range(3)]
        out[level] = base[0] << 16 | base[1] << 8 | base[2]
    return out


STATE = ("wIsInBattle", "wBattleMonMoves", "wBattleMonPP", "wEnemyMonMoves", "wPlayerDisabledMove", "wBattleMonHP",
         "wEnemyMonHP", "wPlayerSelectedMove", "wPlayerMoveListIndex", "wCurrentMenuItem", "wMenuItemToSwap")


def real_turns(run, name, script, moves=("TACKLE", "GROWL", "EMBER", "WATER_GUN"), pp=(30, 30, 30, 30), turns=1):
    """From the battle menu: `script` = key presses for the first FIGHT menu, then the turn is played (texts answered
    with A); `turns` turns in all. Returns the lines of every text shown, the battle state and the deepest stack."""
    gx = run.gx
    run.load()
    gx.set_bit("wOptions2", gx.const("BIT_GEN1_BATTLE_RULES"), True)
    for i, m in enumerate(moves):
        gx.w8("wBattleMonMoves", gx.const(m) if m else 0, i)
        gx.w8("wBattleMonPP", pp[i], i)
    for i, m in enumerate(("SPLASH",) * 4):
        gx.w8("wEnemyMonMoves", gx.const(m), i)
        gx.w8("wEnemyMonPP", 30, i)
    gx.w8("wBattleMonLevel", 60)
    gx.w16("wEnemyMonHP", 999)
    gx.w16("wEnemyMonMaxHP", 999)
    gx.w8("hRandomAdd", 0x5A)
    gx.w8("hRandomSub", 0xA5)
    run.forced = []
    run.seed = 0
    texts = []
    keys = list(script)
    gx.stack_paint()
    for t in range(turns):
        n = gx.hits["DisplayBattleMenu"]
        gx.press("a", after=10)  # FIGHT
        prompts = gx.hits[PROMPT]
        menus = gx.hits["HandleMenuInput"]
        for _ in range(4000):
            if gx.hits["DisplayBattleMenu"] > n or not gx.in_battle():
                break
            box = run.box()
            shown = (box[2].strip("│ "), box[4].strip("│ "))
            if any(shown) and (not texts or shown != texts[-1]):
                last = texts[-1] if texts else None
                if last and shown[0].startswith(last[0]) and shown[1].startswith(last[1]):
                    texts[-1] = shown
                else:
                    texts.append(shown)
            if gx.hits[PROMPT] > prompts:
                prompts = gx.hits[PROMPT]
                gx.press("a", after=0)
            if gx.hits["HandleMenuInput"] > menus:
                menus = gx.hits["HandleMenuInput"]
                gx.tick(10)
                gx.press(keys.pop(0) if keys else "a", after=6)
            gx.tick()
        if not gx.in_battle():
            break
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.tick(10)
    texts = [t for t in texts if t[0]]
    state = {k: (gx.r8(k), gx.r8(k, 1)) for k in STATE}
    return texts, state, gx.in_battle(), gx.stack_depth()


REAL = [
    ("back out of FIGHT, then FIGHT again, slot 3", ["b"], ("TACKLE", "GROWL", "EMBER", "WATER_GUN"), (30,) * 4, 1),
    ("a move without PP, then slot 2", ["a", "down", "a"], ("TACKLE", "GROWL", "EMBER", "WATER_GUN"), (0, 30, 30, 30), 1),
    ("Struggle", ["a"], ("TACKLE", "GROWL", "EMBER", "WATER_GUN"), (0, 0, 0, 0), 1),
    ("swap two moves, then slot 1", ["select", "down", "select", "a"], ("TACKLE", "GROWL", "EMBER", "WATER_GUN"), (30,) * 4, 1),
    ("three turns, slot 4 (a hit on the foe redraws the HUDs)", ["down", "down", "down", "a"],
     ("TACKLE", "GROWL", "EMBER", "WATER_GUN"), (30,) * 4, 3),
]

new = Run("b111_p2_core_diet")
old = Run("b111_p2_before", rom_dir=REF)
new.share_names(old)
old.share_names(new)
assert new.gx.sym["MoveSelectionMenu"][0] != new.gx.sym["MainInBattleLoop"][0], "MoveSelectionMenu is still in the Battle Core"
assert old.gx.sym["MoveSelectionMenu"][0] == old.gx.sym["MainInBattleLoop"][0]

only = os.environ.get("P2_ONLY")
verbose = os.environ.get("P2_VERBOSE")


def compare(a, b):
    if a is None or b is None:
        return "timeout"
    for k in a:
        if not k.startswith("_") and a[k] != b[k]:
            if k == "ram":
                diff = [(kk, a[k].get(kk), b[k].get(kk)) for kk in sorted(a[k].keys() | b[k].keys()) if a[k].get(kk) != b[k].get(kk)]
                return f"ram {diff[:8]}"
            if k in ("screens", "texts"):
                bad = [i for i, (x, y) in enumerate(zip(a[k], b[k])) if x != y]
                where = ""
                if bad and isinstance(a[k][bad[0]], bytes) and len(a[k][bad[0]]) == 360:  # the first differing tiles: (row, col, new, old)
                    where = " first differing tiles " + str([(i // 20, i % 20, x, y) for i, (x, y) in
                                                             enumerate(zip(a[k][bad[0]], b[k][bad[0]])) if x != y][:6])
                return f"{k}: {len(a[k])} vs {len(b[k])} {bad[:5]}{where}"
            return f"{k}: {a[k]!r} vs {b[k]!r}"
    return None


fails = []
n = 0
asked = 0
menu_depth = [0, 0]
for sc in scenarios(None):
    if only and only not in sc["name"]:
        continue
    a = run_menu(new, sc)
    b = run_menu(old, sc)
    n += 1
    why = compare(a, b)
    if a and b:
        menu_depth = [max(menu_depth[0], a["_depth"]), max(menu_depth[1], b["_depth"])]
    if verbose:
        print(f"   {sc['name']}: {why or 'same'}", flush=True)
    if why:
        fails.append((sc["name"], why))
    elif a and "z" in a:
        asked += len(a["screens"]) + len(a["texts"])
report(not fails, f"{n} move menu runs identical to the build before ({asked} screens and texts compared)")
for f in fails[:10]:
    print("   ", f)
report(menu_depth[0] <= menu_depth[1] + 12, f"stack: the menu routine goes {menu_depth[0]} B deep (before: {menu_depth[1]} B; "
       "MainInBattleLoop's callfar adds 6 more than the old call)")

bases = base_exps(new)
bases_old = base_exps(old)
report(bases == bases_old, f"CalcExperience bases agree {bases}")
fails = []
n = 0
exp_depth = [0, 0]
for sc in exp_scenarios():
    if only and only not in sc["name"]:
        continue
    a = run_exp(new, sc, bases)
    b = run_exp(old, sc, bases)
    n += 1
    why = compare(a, b)
    if a and b:
        exp_depth = [max(exp_depth[0], a["_depth"]), max(exp_depth[1], b["_depth"])]
    if verbose:
        print(f"   {sc['name']}: {why or 'same'} (len {a and a['len']})", flush=True)
    if why:
        fails.append((sc["name"], why))
report(not fails, f"{n} experience bar runs identical to the build before")
for f in fails[:10]:
    print("   ", f)

report(exp_depth[0] <= exp_depth[1] + 8, f"stack: the experience bar goes {exp_depth[0]} B deep (before: {exp_depth[1]} B)")

# the bar must really draw something different at different experience values (the comparison is not of blank screens)
lens = {sc["name"]: run_exp(new, sc, bases)["len"] for sc in exp_scenarios() if sc["name"].startswith("PrintEXPBar level 50")}
report(len(set(lens.values())) >= 4, f"the bar length follows the experience: {lens}")

fails = []
depths = {}
for label, script, moves, pp, turns in REAL:
    if only and only not in label:
        continue
    a = real_turns(new, label, script, moves, pp, turns)
    b = real_turns(old, label, script, moves, pp, turns)
    depths[label] = (a[3], b[3])
    if a[:3] != b[:3] or not a[0]:
        fails.append((label, a[:3], b[:3]))
    if verbose:
        print(f"   real turn {label}: {'same' if a[:3] == b[:3] else 'DIFFERENT'}, texts {a[0]}, stack {a[3]} vs {b[3]}", flush=True)
report(not fails, f"{len(REAL)} real turns identical to the build before (texts, battle state, battle on)")
for f in fails[:5]:
    print("   ", f)
worst_new = max([v[0] for v in depths.values()] or [0])
worst_old = max([v[1] for v in depths.values()] or [0])
report(worst_new <= worst_old + 12, f"stack: deepest real turn {worst_new} B (before: {worst_old} B)")
report(256 - worst_new >= STACK_FLOOR_FREE, f"at least {STACK_FLOOR_FREE} B of stack stay free in these turns ({256 - worst_new})")
new.gx.close()
old.gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
