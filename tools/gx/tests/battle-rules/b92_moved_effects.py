"""B9.2: Whirlwind / Roar / Teleport, Mimic, Disable and Bide left the Battle Core for "Battle Effects GX"
(effects_gx.asm, reached through the rst $30 hook). They must behave exactly as in 8.0.

Golden run: every scenario runs on this build and on a build of the gx-8.0 tag (made once in
$GX_WORKDIR/old-gx-8.0, or taken from $GX_REF80_DIR; its release ROM must be 8.0's, SHA1 below).
1. The effect itself, called on a live battle: each move on both sides (hWhoseTurn 0 and 1), in a wild and
   in a trainer battle, under GEN 1 and MODERN rules, on every branch (Teleport level test passed, failed and
   after a rejected draw, trainer battles, Roar's "but it failed" with and without a hit; Mimic from the
   menu, at random, in a link battle, against an invulnerable target, missed; Disable picking a slot again
   after an empty one or one without PP, no PP left, already disabled, link; Bide 2 or 3 turns). BattleRandom
   is forced to the same draws in both builds (the hook counts them). Compared: what the call CHANGES in WRAM
   and HRAM (the delta after - before, per build: the two saved battles may differ in bytes the effect never
   touches, e.g. the GX bytes of later batches), minus the few bytes listed in VOLATILE (RNG state, saved SP,
   routine addresses, audio data, dead register copies), the text box at each wait for a button, the draws.
2. Real turns (FIGHT + move) on both builds (the wild foe pinned to the same DVs and stats), each turn starting from the same RNG state (hRandomAdd/Sub fixed,
   BattleRandom on the same sequence): the player's Teleport and Whirlwind end a wild battle, the foe's
   Roar ends it, Roar fails in a trainer battle, Bide stores then unleashes, Mimic through its menu, Disable.
   Compared: the texts of the turn, the battle state and whether the battle is over.
The four moved routines must also run (watched) in this build, through the hook.
Debugging: B92_ONLY=<text> / B92_REAL=<text> run only the effect calls / real turns whose label contains it,
B92_VERBOSE=1 prints the time and frames of each call, B92_DRAWS=1 the BattleRandom draws of each real turn."""
import fcntl, hashlib, io, os, subprocess, sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT

REF80_SHA1 = "55c93e014860b4b5cb5116065968970c7c0c9de8"  # the 8.0 release ROM (releases.json)
ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


def ref80_dir():
    """A build of the gx-8.0 tag outside the repo ($GX_REF80_DIR, else made once in $GX_WORKDIR/old-gx-8.0;
    a lock keeps parallel tests from building it twice). None when the tag cannot be had or the release ROM
    is not 8.0's."""
    repo = pathlib.Path(__file__).resolve().parents[4]
    d = pathlib.Path(os.environ.get("GX_REF80_DIR") or pathlib.Path(os.environ["GX_WORKDIR"]) / "old-gx-8.0")
    d.mkdir(parents=True, exist_ok=True)
    with open(d.parent / f".{d.name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (d / "pokered_debug.gbc").exists():
            if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", "gx-8.0^{commit}"], capture_output=True).returncode:
                return None
            tar = subprocess.Popen(["git", "-C", str(repo), "archive", "gx-8.0"], stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(d)], stdin=tar.stdout, check=True)
            tar.wait()
            if subprocess.run(["make", "-j4"], cwd=d, capture_output=True).returncode:
                return None
    if not (d / "pokered.gbc").exists() or hashlib.sha1((d / "pokered.gbc").read_bytes()).hexdigest() != REF80_SHA1:
        return None
    return d


REF = ref80_dir()
if REF is None:
    print("SKIP: no build of the gx-8.0 tag here (git tag missing, as in CI, or build failed): nothing to compare with")
    sys.exit(0)

# The bytes that may differ between the two builds even when an effect is called alike: RNG state, the saved SP
# (2 lower in this build: the hook frame), routine and bank addresses that moved, the audio engine's state (it runs during the waits), the dead
# register copies Predef keeps (read only after a predef reloaded them), the stack section.
VOLATILE = (
    "hRandomAdd", "hRandomSub", "hSPTemp", "hROMBankTemp", "wVBlankSavedROMBank",
    "wPredefHL", "wPredefDE", "wPredefBC", "wSoundOutput",
    "wPredefBank",  # the ROM bank of the predef routine last called: 12.2 (T1 code, "Move Names" out of bank $2C) moved ~770 labels to another floating bank
    "wPredefParentBank",  # B9.10: the ROM bank of the caller of a predef; a floating section can land in another bank than in the 8.0 build
    "hDivideBuffer",    # scratch of the last division (a union with hFindPathXProgress)
    "wSubAnimSubEntryAddr",  # B9.12: the ROM address of the animation being played (the animation data moved with the five new moves)
    # frame timing: one build's few extra cycles (B9.8's cache and hooks at the battle start) can land the call a frame
    # earlier or later against the VBlank, which shows in the frame counter, the VBlank copy state and a sound effect
    "hFrameCounter", "hAutoBGTransferPortion", "wCurSFX",
    # (11.4 c) wMonHIndex, the scratch of GetName / GetMonHeader: the exp bar's GetMonHeader runs in the frames of the wait, so whether the
    # snapshot before the effect has seen it (the species) or the last GetName (a move) depends on the same few cycles
    "wNameListIndex",
    # (11.5) the frames the input is ignored for count down in the waits: a few cycles more in the effect (the 9-bit move code) land the snapshot a frame later
    "wIgnoreInputCounter",
)
VOLATILE_PREFIX = ("wChannel", "wMusic", "wCurTrack", "wCurMusicByte", "wSfx", "wAudio", "wStack",
                   "wPlayTime")      # the play clock: frames of the waits


class Run:
    """One build, booted to the battle menu of a wild and a trainer battle (saved states)."""

    def __init__(self, name, rom_dir=None):
        self.rom_dir = rom_dir
        self.gx = gx = GX(name, rom_dir=rom_dir)
        gx.tick = lambda n=1: gx.pb.tick(n, False)   # nothing reads the screen image: no rendering
        self.draws = []
        self.forced = []
        self.seed = 0
        gx.boot_debug()
        gx.watch("HandleMenuInput")
        bank, addr = gx.sym["BattleRandom"]
        gx.pb.hook_register(bank, addr, self._random, None)
        self.states = {}
        for kind in ("wild", "trainer"):
            gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"), False)
            if kind == "trainer":
                gx.w8("wTrainerNo", 1)
                if self.rom_dir:  # the 8.0 build: a trainer is the class + OPP_ID_OFFSET (200) in wCurOpponent
                    gx.w8("wCurOpponent", 200 + gx.const("BROCK"))
                else:
                    gx.set_opponent_trainer("BROCK")
            else:
                gx.w8("wCurEnemyLevel", 50)
                gx.w8("wCurOpponent", gx.const("SNORLAX"))
            assert gx.battle_menu(), f"no {kind} battle"
            if kind == "wild":
                self._pin_wild_foe()
            st = io.BytesIO()
            gx.pb.save_state(st)
            self.states[kind] = st
            if kind == "wild":
                assert gx.run_away(), "could not leave the wild battle"
                gx.settle()
                gx.wait_ready(extra=20)
        self._lookup()

    def _pin_wild_foe(self):
        """The wild foe's DVs and stats come from Random at the encounter, which draws differently in each build
        (this build rolls an ability slot too): the damage of the real turns would differ. Both builds get the same foe."""
        gx = self.gx
        gx.w8("wEnemyMonNature", 0)   # (a critical hit re-reads the nature: ±10 % of a stat, 1 HP of damage)
        gx.w8("wEnemyMonDVs", 0xCD)
        gx.w8("wEnemyMonDVs", 0xDE, 1)
        for stat, val in (("MaxHP", 226), ("HP", 226), ("Attack", 127), ("Defense", 83), ("Speed", 43), ("Special", 92)):
            gx.w16("wEnemyMon" + stat, val)
            if stat != "HP":
                gx.w16("wEnemyMonUnmodified" + stat, val)
        if "wEnemyMonItem" in gx.sym:   # B9.5: the wild RONFLEX holds RESTES (this build only)
            gx.w8("wEnemyMonItem", 0)

    def _random(self, _):
        """BattleRandom: the next forced draw, then a fixed sequence (x * 73 + 41, which ends every loop:
        the damage roll wants 217 or more, a move pick a slot with a move)."""
        rf = self.gx.pb.register_file
        if self.forced:
            a = self.forced.pop(0)
        else:
            self.seed = a = (self.seed * 73 + 41) & 0xFF
        self.draws.append(a)
        rf.A = a
        sp = rf.SP
        rf.PC = self.gx.pb.memory[sp] | self.gx.pb.memory[sp + 1] << 8
        rf.SP = sp + 2

    def _lookup(self):
        names = sorted((a, n) for n, (b, a) in self.gx.sym.items()
                       if b == 0 and "." not in n and (0xC000 <= a < 0xE000 or 0xFF80 <= a < 0xFFFF))
        self.names = names
        self.skip = set()
        for i, (a, n) in enumerate(names):
            end = next((b for b, _ in names[i + 1:] if b > a), a + 1)   # unions share an address
            if n in VOLATILE or n.startswith(VOLATILE_PREFIX):
                self.skip.update(range(a, end))
        self.names_ptr = self.gx.addr("MoveNames")
        self.anim = self.gx.addr("wAnimationID")        # (wMenuItemOffset is the same byte, wram.asm)
        # gx.const() reads this tree's constants, the 8.0 build's SHOWPIC_ANIM is $C1 (NUM_ATTACKS was $C0)
        self.showpic = self.gx.const("SHOWPIC_ANIM") if self.rom_dir is None else 0xC1
        stack = self.gx.addr("wStack")      # section "Stack": $100 bytes, no label below wStack
        self.skip.update(range(stack - 0xFF, stack + 1))

    def name_of(self, addr):
        best = "?"
        for a, n in self.names:
            if a > addr:
                break
            best = f"{n}+{addr - a}" if a != addr else n
        return best

    def share_names(self, other):
        """The labels both builds have: key() names a byte from the nearest of them, so that a byte is the same byte in
        both builds when the layout moved (10.1b gathered the unnamed bytes of the WRAM section into wGXScriptState,
        which moves labels by up to 34 bytes) and a label only one build has (a 9.0 byte) cannot rename its neighbours."""
        common = set(self.gx.sym) & set(other.gx.sym)
        self.common = [(a, n) for a, n in self.names if n in common]

    def key(self, addr):
        best = "?"
        for a, n in self.common:
            if a > addr:
                break
            best = f"{n}+{addr - a}" if a != addr else n
        return best

    def load(self, kind):
        self.states[kind].seek(0)
        self.gx.pb.load_state(self.states[kind])
        self.gx.tick(2)
        # The nature bits, DVs and stats of the player's MEWTWO (and of the wild foe, _pin_wild_foe) are what Random gave them
        # when the debug party / the encounter was made: they differ with the frame timing of each build, and the damage of a
        # real turn follows them (1 HP on a critical hit). Both builds get the same Attack and the same neutral nature.
        self.gx.w16("wBattleMonAttack", 300)
        self.gx.w16("wPlayerMonUnmodifiedAttack", 300)
        self.gx.w16("wPartyMon1Attack", 300)    # (a critical hit reads the party copy)
        self.gx.w8("wPartyMon1Nature", 0)
        # the HP, the other stats and the DVs too (the map load of this build takes other cycles than 8.0's, and the debug
        # party's DVs come from Random: the HP of the MEWTWO differed by 6)
        for stat, val in (("MaxHP", 330), ("HP", 330), ("Defense", 250), ("Speed", 250), ("Special", 250)):
            self.gx.w16("wBattleMon" + stat, val)
            self.gx.w16("wPartyMon1" + stat, val)
            if stat != "HP":
                self.gx.w16("wPlayerMonUnmodified" + stat, val)
        for i in range(2):
            self.gx.w8("wBattleMonDVs", 0xFF, i)
            self.gx.w8("wPartyMon1DVs", 0xFF, i)

    def ram(self):
        m = self.gx.pb.memory
        d = {a: m[a] for a in list(range(0xC000, 0xE000)) + list(range(0xFF80, 0xFFFF)) if a not in self.skip}
        # B9.12: the animation ids from SHOWPIC_ANIM on moved up with the five new moves (8.0: $C1, 9.0: $C6): the same animation
        # is compared by its distance from SHOWPIC_ANIM (below it, a move id, the same in both builds)
        if d[self.anim] >= self.showpic:
            d[self.anim] = d[self.anim] - self.showpic + 0xC1
        # $FF95-$FF96 (hSwapTemp) keep GetName's pointer into the move-name table whenever a name was looked up: it is MoveNames
        # itself, $70DE here and $70DB in the 8.0 build (10.3 put 3 sprite palette entries ahead of it in bank $2C). No math: the
        # same name table is compared by what it is (a marker), any other value of these two bytes is still compared as it is.
        if d[0xFF95] << 8 | d[0xFF96] == self.names_ptr:  # (big-endian: the high byte is first)
            d[0xFF95] = d[0xFF96] = 0xEE
        return d

    def box(self):
        return tuple(self.gx.screen_text(0, r, 20) for r in range(12, 18))


def call_at_joypad(gx, label, on_enter=None, on_exit=None):
    """gx.call_async, entered only from Joypad, which the battle menu polls every frame. (call_async also
    hooks DelayFrame's halt, and a hook on a halt runs on every cycle of the halt: 30 times slower here.)
    Returns done(); the registers and the ROM bank are put back when the routine returns. on_enter() runs just
    before the routine, on_exit() just after it."""
    rf = gx.pb.register_file
    spot = gx.sym["Joypad"][1]
    bank, target = gx.sym[label]
    state = {"step": 0}

    def switch(b):
        gx.w8("hLoadedROMBank", b)
        gx.pb.memory[0x2000] = b

    def at_spot(_):
        if state["step"] == 0:
            state["saved"] = {r: getattr(rf, r) for r in gx.REGS}
            state["bank"] = gx.r8("hLoadedROMBank")
            if on_enter:
                on_enter()
            switch(bank)
            sp = state["saved"]["SP"] - 2
            gx.pb.memory[sp] = spot & 0xFF
            gx.pb.memory[sp + 1] = spot >> 8
            rf.SP = sp
            rf.PC = target
            state["step"] = 1
        elif state["step"] == 1 and rf.SP == state["saved"]["SP"]:
            for r in gx.REGS:
                setattr(rf, r, state["saved"][r])
            switch(state["bank"])
            if on_exit:
                on_exit()
            state["step"] = 2

    def done():
        if state["step"] == 2:      # (a hook cannot remove itself)
            gx.pb.hook_deregister(0, spot)
            state["step"] = 3
        return state["step"] == 3

    gx.pb.hook_register(0, spot, at_spot, None)
    return done


def prepare(run, sc, rules_modern):
    gx = run.gx
    C = gx.const
    gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), not rules_modern)
    for i, m in enumerate(sc.get("player_moves", ("TACKLE", "GROWL", "EMBER", "WATER_GUN"))):
        gx.w8("wBattleMonMoves", C(m) if m else 0, i)
    for i, m in enumerate(sc.get("enemy_moves", ("SCRATCH", "LEER", "BITE", "SLAM"))):
        gx.w8("wEnemyMonMoves", C(m) if m else 0, i)
    for i, pp in enumerate(sc.get("player_pp", (10, 10, 10, 10))):
        gx.w8("wBattleMonPP", pp, i)
    for i, pp in enumerate(sc.get("enemy_pp", (10, 10, 10, 10))):
        gx.w8("wEnemyMonPP", pp, i)
    gx.w8("wBattleMonLevel", sc.get("player_level", 60))
    gx.w8("wCurEnemyLevel", sc.get("enemy_level", 50))
    gx.w8("wEnemyMonLevel", sc.get("enemy_level", 50))
    for label, val in sc.get("ram", {}).items():
        gx.w8(label, C(val) if isinstance(val, str) else val)
    side = sc["side"]
    # the move data of both sides (GetCurrentMove): the foe's move (GROWL) has an effect that Bide clears
    for who, move in ((1 - side, "GROWL"), (side, sc["move"])):
        gx.w8("hWhoseTurn", who)
        gx.w8("wPlayerSelectedMove" if who == 0 else "wEnemySelectedMove", C(move))
        done = call_at_joypad(gx, "GetCurrentMove")
        while not done():
            gx.tick()
    if sc.get("link"):
        gx.w8("wLinkState", C("LINK_STATE_BATTLING"))


EFFECT = {"WHIRLWIND": "SwitchAndTeleportEffect", "ROAR": "SwitchAndTeleportEffect",
          "TELEPORT": "SwitchAndTeleportEffect", "MIMIC": "MimicEffect", "DISABLE": "DisableEffect",
          "BIDE": "BideEffect"}


def run_effect(run, sc, kind, rules_modern):
    """The effect routine (the stub in this build, the original in 8.0) on the saved battle."""
    gx = run.gx
    run.load(kind)
    prepare(run, sc, rules_modern)
    run.forced = list(sc.get("rnd", ()))
    run.seed = 0
    run.draws = []
    menu = list(sc.get("menu", ()))
    texts = []
    prompts = gx.hits[PROMPT]
    menus = gx.hits["HandleMenuInput"]
    snaps = []
    done = call_at_joypad(gx, EFFECT[sc["move"]], lambda: snaps.append(run.ram()), lambda: snaps.append(run.ram()))
    for frames in range(3000):
        if done():
            break
        if gx.hits[PROMPT] > prompts:
            prompts = gx.hits[PROMPT]
            texts.append(run.box())
            gx.press("a", after=0)
        if gx.hits["HandleMenuInput"] > menus:   # Mimic's move menu (the foe's moves)
            menus = gx.hits["HandleMenuInput"]
            gx.tick(10)
            for b in (menu or ["a"]):
                gx.press(b, after=6)
            menu = []
        gx.tick()
    else:
        return None
    gx.tick(2)
    run.frames = frames
    before, after = snaps
    delta = {run.key(k): (after[k] - before[k]) & 0xFF for k in before if after[k] != before[k]}
    return {"texts": texts, "final": run.box(), "draws": list(run.draws), "ram": delta}


def scenarios():
    gx_const = new.gx.const
    out = []

    def add(name, **kw):
        out.append(dict(name=name, **kw))
    for side in (0, 1):
        who = ("player", "enemy")[side]
        hi = dict(player_level=60, enemy_level=50) if side == 0 else dict(player_level=50, enemy_level=60)
        lo = dict(player_level=30, enemy_level=60) if side == 0 else dict(player_level=60, enemy_level=30)
        for move in ("WHIRLWIND", "ROAR", "TELEPORT"):
            add(f"{move} {who}, higher level", side=side, move=move, kinds=("wild", "trainer"), **hi)
            # lower level: 30 + 60 + 1 = 91: a draw of 91 or more is rejected; 60 / 4 = 15 decides
            add(f"{move} {who}, lower level, fails", side=side, move=move, rnd=(200, 14), kinds=("wild",), **lo)
            add(f"{move} {who}, lower level, passes", side=side, move=move, rnd=(91, 15), kinds=("wild",), **lo)
        if side == 1:   # Roar / Whirlwind of a trainer's mon: "but it failed" only if the move missed
            for hit in (0, 1):
                add(f"ROAR enemy, trainer, wMoveDidntMiss {hit}", side=1, move="ROAR", kinds=("trainer",),
                    ram={"wMoveDidntMiss": hit})
        add(f"MIMIC {who}", side=side, move="MIMIC", rnd=(0, 3, 2, 1), menu=("down", "down", "a"),
            enemy_moves=("SCRATCH", "LEER", "BITE", 0), player_moves=("TACKLE", "GROWL", 0, 0),
            ram={"wPlayerMoveListIndex": 1, "wEnemyMoveListIndex": 2})
        add(f"MIMIC {who}, target invulnerable", side=side, move="MIMIC",
            ram={"wEnemyBattleStatus1" if side == 0 else "wPlayerBattleStatus1": 1 << gx_const("INVULNERABLE")})
        add(f"MIMIC {who}, draw 255 (misses under GEN 1)", side=side, move="MIMIC", rnd=(255,))
        add(f"DISABLE {who}", side=side, move="DISABLE", rnd=(0, 3, 2, 5),
            enemy_moves=("SCRATCH", "LEER", "BITE", 0), player_moves=("TACKLE", "GROWL", "EMBER", 0))
        add(f"DISABLE {who}, a slot without PP is drawn again", side=side, move="DISABLE", rnd=(0, 1, 2, 7),
            player_pp=(10, 0, 10, 10), enemy_pp=(10, 0, 10, 10))
        add(f"DISABLE {who}, no PP left", side=side, move="DISABLE", rnd=(0, 1),
            player_pp=(0, 0, 0, 0), enemy_pp=(0, 0, 0, 0))
        add(f"DISABLE {who}, a move already disabled", side=side, move="DISABLE",
            ram={"wEnemyDisabledMove" if side == 0 else "wPlayerDisabledMove": 0x23})
        add(f"DISABLE {who}, draw 255 (misses)", side=side, move="DISABLE", rnd=(255,))
        for r in (0, 1):
            add(f"BIDE {who}, draw {r}", side=side, move="BIDE", rnd=(r,))
    # link battle: Mimic and Disable pick the foe's move at random, Disable checks its PP
    add("MIMIC player, link", side=0, move="MIMIC", link=True, rnd=(0, 3, 2), enemy_moves=("SCRATCH", "LEER", "BITE", 0))
    add("DISABLE player, link", side=0, move="DISABLE", link=True, rnd=(0, 1, 2, 4), enemy_pp=(10, 0, 10, 10))
    add("DISABLE player, link, no PP left", side=0, move="DISABLE", link=True, rnd=(0, 1), enemy_pp=(0, 0, 0, 0))
    return out


new = Run("b92_moved_effects")
old = Run("b92_ref80", rom_dir=REF)
new.share_names(old)
old.share_names(new)
new.gx.watch("BideEffect_", "SwitchAndTeleportEffect_", "MimicEffect_", "DisableEffect_", "GXHookDispatch")

n_cases = 0
fails = []
for kind in ("wild", "trainer"):
    for modern in (False, True):
        for sc in scenarios():
            if kind not in sc.get("kinds", ("wild", "trainer")):
                continue
            if sc.get("link") and kind == "trainer":
                continue
            label = f"{kind}, {'MODERN' if modern else 'GEN 1'}: {sc['name']}"
            if os.environ.get("B92_ONLY") and os.environ["B92_ONLY"] not in label:
                continue
            t0 = time.time()
            a = run_effect(new, sc, kind, modern)
            b = run_effect(old, sc, kind, modern)
            if os.environ.get("B92_VERBOSE"):
                print(f"   {time.time() - t0:5.1f}s {new.frames}+{old.frames} frames {label}: {'same' if a == b else 'DIFFERENT'}", flush=True)
            n_cases += 1
            if a is None or b is None:
                fails.append((label, "timeout", a is None, b is None))
                continue
            diff = [(k, a["ram"].get(k), b["ram"].get(k)) for k in sorted(a["ram"].keys() | b["ram"].keys())
                    if a["ram"].get(k) != b["ram"].get(k)]
            same = not diff and a["texts"] == b["texts"] and a["final"] == b["final"] and a["draws"] == b["draws"]
            if not same:
                fails.append((label, diff[:8], a["texts"], b["texts"], a["draws"], b["draws"]))
            if n_cases <= 3 or sc["name"].startswith(("MIMIC player", "TELEPORT player, higher")) and kind == "wild":
                shown = [t[2].strip("│ ") + " / " + t[4].strip("│ ") for t in a["texts"]]
                print(f"   {label}: draws {a['draws']}, texts {shown}")
report(not fails, f"{n_cases} effect runs with the same WRAM / HRAM deltas, texts and draws as the 8.0 build")
for f in fails[:8]:
    print("   ", f)
moved = {k: new.gx.hits[k] for k in ("BideEffect_", "SwitchAndTeleportEffect_", "MimicEffect_", "DisableEffect_")}
report(all(moved.values()) and new.gx.hits["GXHookDispatch"] > sum(moved.values()),
       f"the moved routines ran through the hook in this build: {moved}, dispatches {new.gx.hits['GXHookDispatch']}")


# ---------------------------------------------------------------- real turns
STATE = ("wIsInBattle", "wEscapedFromBattle", "wBattleMonMoves", "wEnemyMonMoves", "wPlayerDisabledMove",
         "wEnemyDisabledMove", "wPlayerDisabledMoveNumber", "wEnemyDisabledMoveNumber", "wPlayerBattleStatus1",
         "wEnemyBattleStatus1", "wPlayerNumAttacksLeft", "wEnemyNumAttacksLeft", "wPlayerBideAccumulatedDamage",
         "wEnemyBideAccumulatedDamage", "wBattleMonHP", "wEnemyMonHP")


def real_turns(run, kind, moves, enemy_moves, turns=1, rnd=(), menu=(), lv=(60, 50)):
    """FIGHT with `moves[0]` for `turns` turns; the lines of every text shown (a line that grows letter by
    letter counts once), the battle state after."""
    gx = run.gx
    run.load(kind)
    gx.set_bit("wOptions2", gx.const("BIT_GEN1_BATTLE_RULES"), True)
    for i, m in enumerate(moves):
        gx.w8("wBattleMonMoves", gx.const(m) if m else 0, i)
        gx.w8("wBattleMonPP", 30, i)
    for i, m in enumerate(enemy_moves):
        gx.w8("wEnemyMonMoves", gx.const(m) if m else 0, i)
        gx.w8("wEnemyMonPP", 30, i)
    gx.w8("wBattleMonLevel", lv[0])
    gx.w8("wCurEnemyLevel", lv[1])
    gx.w8("wEnemyMonLevel", lv[1])
    gx.w16("wEnemyMonHP", 999)
    gx.w16("wEnemyMonMaxHP", 999)
    gx.w8("hRandomAdd", 0x5A)    # the same RNG state at the start of the turn in both builds (Random itself)
    gx.w8("hRandomSub", 0xA5)
    run.forced = list(rnd)       # and the same BattleRandom sequence (see Run._random)
    run.seed = 0
    texts = []
    menu = list(menu)
    storing = 1 << gx.const("STORING_ENERGY")
    for _ in range(turns):
        n = gx.hits["DisplayBattleMenu"]
        gx.press("a", after=10)  # FIGHT
        if not gx.r8("wPlayerBattleStatus1") & storing:   # Bide: FIGHT plays the turn, no move menu
            gx.until_called("HandleMenuInput", None, max_frames=120)
            gx.tick(10)
            gx.press("a", after=10)  # move 1
        prompts = gx.hits[PROMPT]
        menus = gx.hits["HandleMenuInput"]   # Mimic: its move menu is the next one
        for _ in range(4000):
            if gx.hits["DisplayBattleMenu"] > n or not gx.in_battle():
                break
            box = run.box()
            shown = (box[2].strip("│ "), box[4].strip("│ "))
            if any(shown) and (not texts or shown != texts[-1]):
                last = texts[-1] if texts else None
                if last and shown[0].startswith(last[0]) and shown[1].startswith(last[1]):
                    texts[-1] = shown      # the same text, more letters
                else:
                    texts.append(shown)
            if gx.hits[PROMPT] > prompts:
                prompts = gx.hits[PROMPT]
                gx.press("a", after=0)
            if menu and gx.hits["HandleMenuInput"] > menus:
                gx.tick(10)
                for b in menu:
                    gx.press(b, after=6)
                menu = []
            gx.tick()
        if not gx.in_battle():
            break
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.tick(10)
    texts = [t for t in texts if t[0]]   # review: a scroll frame (top row blank) is sampled or not by frame timing
    state = {k: (gx.r8(k), gx.r8(k, 1)) for k in STATE}
    if os.environ.get("B92_DRAWS"):
        print("   draws", run.draws)
    return texts, state, gx.in_battle()


# The foe's four moves are the same: its choice (Random, which follows the frame timing) cannot differ.
REAL = [
    ("wild", "player TELEPORT escapes", ("TELEPORT",), ("SPLASH",) * 4, 1, (60, 50), ()),
    ("wild", "player WHIRLWIND, lower level, blows the foe away", ("WHIRLWIND",), ("SPLASH",) * 4, 1, (30, 60), ()),
    ("wild", "enemy ROAR, lower level, scares the player away", ("SPLASH",), ("ROAR",) * 4, 1, (60, 30), ()),
    ("trainer", "player WHIRLWIND in a trainer battle", ("WHIRLWIND",), ("SPLASH",) * 4, 1, (60, 50), ()),
    ("trainer", "enemy ROAR in a trainer battle", ("SPLASH",), ("ROAR",) * 4, 1, (60, 50), ()),
    ("wild", "player BIDE stores, then unleashes", ("BIDE",), ("TACKLE",) * 4, 4, (60, 50), ()),
    ("wild", "enemy BIDE stores, then unleashes", ("TACKLE",), ("BIDE",) * 4, 4, (60, 50), ()),
    ("trainer", "player MIMIC through its menu", ("MIMIC", "GROWL"), ("TACKLE",) * 4, 1, (60, 50), ("down", "a")),
    ("wild", "player DISABLE, then the foe's", ("DISABLE", "GROWL"), ("DISABLE",) * 4, 2, (60, 50), ()),
]
for kind, name, moves, emoves, turns, lv, menu in REAL:
    if os.environ.get("B92_REAL") and os.environ["B92_REAL"] not in name:
        continue
    a = real_turns(new, kind, moves, emoves, turns, menu=menu, lv=lv)
    b = real_turns(old, kind, moves, emoves, turns, menu=menu, lv=lv)
    report(a == b and a[0], f"real turn, {kind}: {name}: identical to 8.0 ({a[0]}, battle on: {a[2]})")
    if a != b:
        print("    this build:", a)
        print("    8.0:       ", b)
new.gx.pb.tick(1, True)
new.gx.snap("01_last_real_turn")
new.gx.close()
old.gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
