"""I2 of the 10.0 review: two EMULATED Game Boys on the cable, no model: each build runs its own code (this tree's 10.0 against
a 10.0, the real 9.0.1, 9.0, 8.0 and 7.0 release builds, and pret's Red), and the serial layer is replaced at the game's own
exchange points, which meet like a cable would (as b9-final's link_pair.py did for 9.0 and 8.0):
  - Serial_ExchangeBytes (random list 17, player block 424, patch list 200): each side gets the other's bytes, one byte
    late as on the wire (first byte $FD);
  - Serial_SyncAndExchangeNybble: each side gets the other's wSerialExchangeNybbleSendData (the trade menu's choices);
  - LinkBattleExchangeData.syncLoop1 (the move / switch choice of each turn): the same, then the routine returns.
A side that arrives first parks on a `jr @` of the ROM until the other is there. Two sessions per pair:
  - the Colosseum: both parties dressed with the types their own build gives them (10.0: modern, the others: Gen 1), a battle of
    several turns; at each turn's meeting point the two views (HP, status, stat stages, battle status, used moves, the link RNG
    index) must mirror each other; at the start the types in RAM are the ones the shared data level says: modern on both sides
    of a 10.0 pair (own party, partner's party, the loaded battle mons), Gen 1 on a 10.0 side against an older partner;
  - the Trade Center: each side trades one Pokemon; the one received has this build's types for its species (and, on a
    10.0, the stats of the new base data); everything else of both parties is as it was.
  - the sweep (`GX_PAIR_ONLY=sweep`, optional `GX_SWEEP=id,id,...`): a Colosseum battle of one turn per move of Red in which both sides use
    every move once (a different one each turn) on fresh Pokemon, the two views mirroring each other every turn, at the meeting AND after the turn itself, before the reset (post_turn_check: HP,
    status and stat stages of a turn's real result, counted so that a check that never sees damage fails): the audit that
    nothing else in the battle engine, move effects included, differs between this build and its partner (docs/battle-rules.md).
Needs the old builds (link_tools.ref*_dir, built from the tags outside the repo) and pret's Red (link_tools.red_pret_dir):
a pair whose build cannot be had is skipped. usage: python b106c_link_pair.py [pair ...], pairs 10-10 10-901 10-90 10-80 10-70 10-red."""
import os
import faulthandler
faulthandler.dump_traceback_later(int(os.environ.get("GX_DUMP", "1500")), repeat=True)
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT  # noqa: E402
import link_tools as L  # noqa: E402

ok = True
S = 44
RANDOM_LIST = bytes([94, 181, 14, 104, 196, 34, 130, 228, 72, 174])
FEATURE = "b106c"


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}", flush=True)


# type ids (the same in every build; the two new ones only exist in 10.0)
T = dict(NORMAL=0, FIGHTING=1, FLYING=2, POISON=3, GROUND=4, ROCK=5, BUG=7, GHOST=8, FIRE=20, WATER=21, GRASS=22, ELECTRIC=23, PSYCHIC=24, ICE=25,
         DRAGON=26, STEEL=9, FAIRY=28)
MODERN = {"CLEFAIRY": ("FAIRY", "FAIRY"), "MAGNEMITE": ("ELECTRIC", "STEEL"), "MR_MIME": ("PSYCHIC", "FAIRY"),
          "MACHAMP": ("FIGHTING", "FIGHTING"), "PIDGEOT": ("NORMAL", "FLYING"), "JIGGLYPUFF": ("NORMAL", "FAIRY"), "GENGAR": ("GHOST", "POISON")}
GEN1 = {**MODERN, "CLEFAIRY": ("NORMAL", "NORMAL"), "MAGNEMITE": ("ELECTRIC", "ELECTRIC"), "MR_MIME": ("PSYCHIC", "PSYCHIC"),
        "JIGGLYPUFF": ("NORMAL", "NORMAL")}
ROMS = {}


class Side:
    def __init__(self, label, build, left):
        self.label, self.build, self.left = label, build, left
        self.gx = gx = GX(f"pair_{label}", rom_dir=ROMS[build], video=False, feature=FEATURE, own_consts=build == "red")
        self.C = gx.const
        gx.boot_debug()
        gx.encounters = False
        self.is_gx = build != "red"
        self.table = MODERN if build == "10" else GEN1  # the types this build gives a species
        self.pending = self.ready = self.other = None
        self.turn_views, self.log, self.plan = [], [], []
        self.sweep = False  # the sweep scenario: wait at the menu until the other side is there too (run), then pick the planned move
        self.at_menu = self.go = False
        self.count = 0
        # a side that arrives first parks on a `jr @` written in the free tail of the overworld map blocks (the exchanges run
        # with only the serial interrupt on, so DelayFrame's halt would never end); once the other side has delivered, the spin
        # becomes `jp <meeting point>` (an interrupt may be running on top of the spin: the PC is not touched)
        self.spin = gx.addr("wOverworldMap") + 1200
        self.parked = None
        for name, kind in (("Serial_ExchangeBytes", "bytes"), ("Serial_SyncAndExchangeNybble", "nybble"),
                           ("LinkBattleExchangeData.syncLoop1", "battle")):
            b, a = gx.sym[name]
            gx.pb.hook_register(b, a, self._meet, (kind, a))

    # ---------------------------------------------------------------- the cable
    def _sent(self, kind):
        gx, rf = self.gx, self.gx.pb.register_file
        if kind == "bytes":
            n = rf.B << 8 | rf.C
            return n, bytes(gx.mem(rf.HL + i) for i in range(n))
        return 1, bytes([gx.r8("wSerialExchangeNybbleSendData")])

    def _ret(self):
        rf, m = self.gx.pb.register_file, self.gx.pb.memory
        sp = rf.SP
        rf.PC = m[sp] | m[sp + 1] << 8
        rf.SP = sp + 2

    def _deliver(self, kind, data):
        gx, rf = self.gx, self.gx.pb.register_file
        if kind == "bytes":
            hl, de, n = rf.HL, rf.D << 8 | rf.E, rf.B << 8 | rf.C
            for i, b in enumerate(data):
                gx.set_mem(de + i, b)
            end = de + n
            rf.D, rf.E = end >> 8, end & 255
            rf.B = rf.C = 0
            rf.HL = (hl + n) & 0xFFFF
        else:
            gx.w8("wSerialExchangeNybbleReceiveData", data[0])
            if kind == "nybble":
                gx.w8("wSerialSyncAndExchangeNybbleReceiveData", data[0])
        self._ret()

    def _meet(self, ctx):
        kind, addr = ctx
        if self.ready is not None:
            k, data = self.ready
            self.ready = None
            self._deliver(kind, data)
            return
        n, sent = self._sent(kind)
        if kind == "bytes" and n == 17:
            # the random list (7 preamble bytes, 10 numbers below $FD from Random): fixed, so that the battle's draws do not depend on the
            # exact frame the game asks for them (a build that is a few cycles off would play another battle: a faint or a status that
            # ends it before the sixth meeting). Both sides send the same list, whichever of them is the master.
            sent = sent[:7] + RANDOM_LIST
            for i, b in enumerate(RANDOM_LIST):  # the master plays the list it generated: its own copy is replaced too
                self.gx.set_mem(self.gx.pb.register_file.HL + 7 + i, b)
        self.pending = (kind, n, sent)
        o = self.other
        if o.pending and o.pending[:2] == (kind, n):
            if kind == "battle":
                compare(self, o)
            fix = (lambda d: L.shifted(d, 1)) if kind == "bytes" else (lambda d: d)
            o.ready = (kind, fix(sent))
            mine = fix(o.pending[2])
            self.log.append((kind, n))
            o.log.append((kind, n))
            self.pending = o.pending = None
            self._deliver(kind, mine)
            return
        self.parked = addr
        self.gx.set_mem(self.spin, 0x18)
        self.gx.set_mem(self.spin + 1, 0xFE)
        self.gx.pb.register_file.PC = self.spin

    # ---------------------------------------------------------------- the party
    def party(self, mons, hp=180):
        """mons: [(species, level, moves, speed, nature)] written as this build's own party (its own types for the species)."""
        gx, C = self.gx, self.C
        self.count = len(mons)
        base = gx.addr("wPartyMons")
        gx.w8("wPartyCount", len(mons))
        for i, (sp, lvl, moves, speed, nat) in enumerate(mons):
            raw = bytearray(S)
            raw[0] = C(sp)
            raw[1:3] = bytes([hp >> 8, hp & 255])
            raw[3] = lvl
            t1, t2 = self.table[sp]
            raw[5], raw[6] = (C("PSYCHIC_TYPE" if t == "PSYCHIC" else t) for t in (t1, t2))  # this build's own ids (GHOST is $08 in Red, $1B in GX)
            raw[7] = 70
            for k in range(4):
                mv = moves[k] if k < len(moves) else None
                raw[8 + k] = C(mv) if mv else 0
                raw[29 + k] = 25 if mv else 0
            raw[12:14] = bytes([0x12, 0x34])
            raw[14:17] = bytes([0x01, 0x00, 0x00])
            if self.is_gx:
                raw[23] = 0x80 | nat  # nature byte of save v4/v5; the EVs (17-22) stay 0
            raw[27:29] = bytes([0x98, 0x88])
            raw[33] = lvl
            raw[34:36] = bytes([hp >> 8, hp & 255])
            for k, v in enumerate((100, 100, speed, 100)):
                raw[36 + 2 * k:38 + 2 * k] = bytes([v >> 8, v & 255])
            for k, b in enumerate(raw):
                gx.set_mem(base + i * S + k, b)
            gx.w8("wPartySpecies", C(sp), i)
            for k in range(11):
                gx.set_mem(gx.addr("wPartyMonOT") + i * 11 + k, 0x80 + i if k == 0 else 0x50)
                gx.set_mem(gx.addr("wPartyMonNicks") + i * 11 + k, 0x80 + ord(sp[0]) - ord("A") if k == 0 else 0x50)
        gx.w8("wPartySpecies", 0xFF, len(mons))

    def mon(self, who, i):
        """(species, type1, type2) of struct i of our party ('me') or the partner's ('foe') as held in RAM."""
        gx = self.gx
        a = gx.addr("wPartyMons" if who == "me" else "wEnemyMons") + i * S
        return gx.mem(a), gx.mem(a + 5), gx.mem(a + 6)

    def battle_types(self):
        gx = self.gx
        return ((gx.r8("wBattleMonType1"), gx.r8("wBattleMonType2")), (gx.r8("wEnemyMonType1"), gx.r8("wEnemyMonType2")))

    # ---------------------------------------------------------------- the player
    def view(self):
        gx = self.gx
        v = {}
        for who, pre, st in (("me", "wBattleMon", "Player"), ("foe", "wEnemyMon", "Enemy")):
            v[who] = {"hp": gx.r16(pre + "HP"), "status": gx.r8(pre + "Status"), "species": gx.r8(pre + "Species"),
                      "bs": [gx.r8(f"w{st}BattleStatus{i}") for i in (1, 2, 3)],
                      "mods": [gx.r8(f"w{st}Mon{x}Mod") for x in ("Attack", "Defense", "Speed", "Special", "Accuracy", "Evasion")],
                      "used": gx.r8(f"w{st}UsedMove")}
        v["rng"] = gx.r8("wLinkBattleRandomNumberListIndex")
        return v


def compare(a, b):
    va, vb = a.view(), b.view()
    a.turn_views.append(va)
    b.turn_views.append(vb)
    if 0 in (va["me"]["hp"], va["foe"]["hp"], vb["me"]["hp"], vb["foe"]["hp"]):
        # a Pokemon fainted: the two Game Boys are in different phases of the switch (status and used move are cleared on one
        # side first), so only the HP, the species being out and the RNG index must agree
        same = (va["me"]["hp"], va["foe"]["hp"], va["rng"]) == (vb["foe"]["hp"], vb["me"]["hp"], vb["rng"])
        check(f"meeting {len(a.turn_views)} (a faint): {a.label} and {b.label} agree on both HP", same, (va["me"]["hp"], va["foe"]["hp"], vb["me"]["hp"], vb["foe"]["hp"]))
        return
    same = va["me"] == vb["foe"] and va["foe"] == vb["me"] and va["rng"] == vb["rng"]
    check(f"meeting {len(a.turn_views)}: {a.label} and {b.label} mirror each other", same,
          f"{a.label} me {va['me']['hp']} foe {va['foe']['hp']} st {va['me']['status']}/{va['foe']['status']} | "
          f"{b.label} me {vb['me']['hp']} foe {vb['foe']['hp']} st {vb['me']['status']}/{vb['foe']['status']}, rng {va['rng']}/{vb['rng']}"
          + ("" if same else f"\n      A {va}\n      B {vb}"))


def step(side, mode):
    """One frame of a side, pressing A at text waits; at the battle menu the next planned move; in the Trade Center the planned choice."""
    gx = side.gx
    if side.parked is not None:
        if side.ready is None:
            gx.tick()
            return
        gx.set_mem(side.spin, 0xC3)
        gx.set_mem(side.spin + 1, side.parked & 255)
        gx.set_mem(side.spin + 2, side.parked >> 8)
        side.parked = None
    if gx.hits["HandlePartyMenuInput"] > side.party_seen and mode == "battle":
        side.party_seen = gx.hits["HandlePartyMenuInput"]
        side.log.append(("party", gx.r16("wBattleMonHP"), gx.r16("wEnemyMonHP")))
        gx.tick(20)
        gx.press("down", after=6)
        gx.press("a", after=6)
        return
    if mode == "trade":
        if side.trade_stage == 0 and gx.hits["TradeCenter_SelectMon"] >= 1:
            side.trade_stage = 1
            gx.tick(30)
            for _ in range(side.pick):
                gx.press("down", after=12)
            gx.press("a", after=30)
            gx.press("right", after=20)
            gx.press("a", after=10)
            return
        if side.trade_stage == 1:
            if gx.hits["TradeCenter_SelectMon"] >= 2:
                side.trade_stage = 2
                return
            if gx.hits["TradeCenter_Trade"] >= 1:
                gx.press("a", hold=4, after=20)
                return
    if gx.hits[PROMPT] > side.prompts and mode == "battle":
        side.prompts = gx.hits[PROMPT]
        gx.tick(20)
        gx.press("a", after=0)
        return
    if mode == "battle" and gx.r8("wIsInBattle") and gx.hits["DisplayBattleMenu"] > side.menus and gx.hits["HandleMenuInput"] and side.plan:
        if side.sweep and not side.go:
            side.at_menu = True  # run() lets both sides go once both are at the menu
            gx.tick()
            return
        side.go = side.at_menu = False
        side.menus = gx.hits["DisplayBattleMenu"]
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.tick(10)
        slot = side.plan.pop(0)
        gx.press("a", after=10)
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.tick(10)
        gx.menu_select(slot)
        gx.press("a", after=2)
        side.log.append(("chose", slot))
        return
    gx.tick()


def start(side, mode):
    gx, C = side.gx, side.C
    gx.watch("InitOpponent", "LoadEnemyMonFromParty", "LoadBattleMonFromParty", "DisplayBattleMenu", "HandleMenuInput", "ReturnToCableClubRoom",
             "HandlePartyMenuInput", "TradeCenter_SelectMon", "TradeCenter_Trade", "CableClub_DoBattleOrTradeAgain")
    side.party_seen = side.prompts = side.menus = side.trade_stage = 0
    gx.w8("hSerialConnectionStatus", C("USING_INTERNAL_CLOCK") if side.left else C("USING_EXTERNAL_CLOCK"))
    if mode == "battle":
        gx.w8("wSpritePlayerStateData1FacingDirection", C("SPRITE_FACING_RIGHT") if side.left else C("SPRITE_FACING_LEFT"))
        side.done = gx.call_async("CableClubLeftGameboy" if side.left else "CableClubRightGameboy")
    else:
        gx.w8("wLinkState", C("LINK_STATE_START_TRADE"))
        side.done = gx.call_async("CableClub_DoBattleOrTrade")


def run(a, b, mode, until, frames):
    a.other, b.other = b, a
    start(a, mode)
    start(b, mode)
    for f in range(frames):
        if f % 2000 == 0:
            print(f"  frame {f}: {a.label} link {a.gx.r8('wLinkState')} meets {len(a.log)} | {b.label} link {b.gx.r8('wLinkState')} meets {len(b.log)}", flush=True)
        step(a, mode)
        step(b, mode)
        # both at the battle menu: a fresh turn. One at it and the other already parked at the exchange: the other has no menu this
        # turn (charging Fly / Dig / SOLARBEAM, Thrash, Petal Dance): the multi-turn move goes on as it is, the first one repeats its move
        if a.sweep:
            if a.at_menu and b.at_menu:
                sweep_prepare(a, b)
                a.go = b.go = True
            elif (a.at_menu and b.parked is not None) or (b.at_menu and a.parked is not None):
                a.go, b.go = a.at_menu, b.at_menu
        if until():
            return f
    return frames


SWEEP = {"moves": [], "turn": 0}
POST = {"checks": 0, "damage": 0, "bad": 0}  # the post-turn mirror checks of sweep_prepare (M4 of the 12.0 review)


def post_turn_check(A, B):
    """M4 of the 12.0 review. Both Game Boys are at the battle menu after a turn and sweep_prepare has not reset anything yet: the
    turn's RESULTS (HP, status, battle status, stat stages, the move used, the RNG index) must mirror each other. The meeting compare
    runs after the reset and so only audits order and control flow. POST counts the checks and those that saw real damage (a check
    that never sees damage proves nothing); pair_sweep asserts both counts."""
    va, vb = A.view(), B.view()
    same = va["me"] == vb["foe"] and va["foe"] == vb["me"] and va["rng"] == vb["rng"]
    POST["checks"] += 1
    POST["bad"] += not same
    POST["damage"] += any(v["hp"] != 999 for v in (va["me"], va["foe"]))
    prev = next((e for e in reversed(A.log) if e[0] == "sweep"), ("sweep", 0, 0))
    check(f"post-turn {POST['checks']} (A used {prev[1]:#x}, B used {prev[2]:#x}): the results mirror", same,
          f"{A.label} me {va['me']['hp']} foe {va['foe']['hp']} | {B.label} me {vb['me']['hp']} foe {vb['foe']['hp']}, rng {va['rng']}/{vb['rng']}"
          + ("" if same else f"\n      A {va}\n      B {vb}"))


def load_battle_mon(gx, pre, party, i, unmod):
    """LoadBattleMonFromParty / LoadEnemyMonFromParty by hand (a gx.call cannot run while the exchange routine is pending): the struct
    i of `party` becomes the battle mon `pre` (species, HP, status, types, moves, DVs, PP, level, stats and the unmodified stats)."""
    a = gx.addr(party) + i * S
    m = lambda off: gx.mem(a + off)
    gx.w8(f"{pre}Species", m(0))
    for k in range(2):
        gx.set_mem(gx.addr(f"{pre}HP") + k, m(1 + k))
    gx.w8(f"{pre}Status", m(4))
    gx.w8(f"{pre}Type1", m(5))
    gx.w8(f"{pre}Type2", m(6))
    for k in range(4):
        gx.set_mem(gx.addr(f"{pre}Moves") + k, m(8 + k))
        gx.set_mem(gx.addr(f"{pre}PP") + k, m(29 + k))
    for k in range(2):
        gx.set_mem(gx.addr(f"{pre}DVs") + k, m(27 + k))
    gx.w8(f"{pre}Level", m(33))
    for j, st in enumerate(("MaxHP", "Attack", "Defense", "Speed", "Special")):
        for k in range(2):
            gx.set_mem(gx.addr(f"{pre}{st}") + k, m(34 + 2 * j + k))
            if st != "MaxHP":
                gx.set_mem(gx.addr(f"{unmod}Unmodified{st}") + k, m(34 + 2 * j + k))


def sweep_prepare(A, B):
    """The sweep scenario, once both Game Boys wait at the battle menu: every Pokemon of both parties (as each side holds them)
    gets full HP, no status and this turn's move in slot 0, the battle Pokemon are loaded again from those structs on both
    Game Boys (stat stages 7) and the battle's flags and counters are cleared: each turn is a fresh battle, whatever the previous
    move did (sleep, a trap, a substitute, Bide...). The RNG index and the used moves stay as they are."""
    moves, t = SWEEP["moves"], SWEEP["turn"]
    if t:
        post_turn_check(A, B)  # the previous turn's results, before the reset below wipes them
    SWEEP["turn"] += 1
    ma, mb = moves[t % len(moves)], moves[(t * 13 + 5) % len(moves)]
    A.log.append(("sweep", ma, mb))
    for X, Y, m in ((A, B, ma), (B, A, mb)):
        for gx, base in ((X.gx, "wPartyMons"), (Y.gx, "wEnemyMons")):
            for i in range(X.count):
                a = gx.addr(base) + i * S
                gx.set_mem(a + 4, 0)  # status
                for k in range(4):
                    gx.set_mem(a + 8 + k, m if k == 0 else 0)
                    gx.set_mem(a + 29 + k, 25 if k == 0 else 0)
                for off in (1, 34):
                    gx.set_mem(a + off, 999 >> 8)
                    gx.set_mem(a + off + 1, 999 & 255)
    for gx in (A.gx, B.gx):
        first, last = gx.addr("wPlayerBattleStatus1"), gx.addr("wPlayerBideAccumulatedDamage") + 2  # both sides' status, counters, disabled move, Bide
        for i in range(last - first):
            gx.set_mem(first + i, 0)
        gx.set_mem(gx.addr("wEnemyBideAccumulatedDamage"), 0)
        gx.set_mem(gx.addr("wEnemyBideAccumulatedDamage") + 1, 0)
        for name in ("wPlayerSubstituteHP", "wEnemySubstituteHP", "wPlayerMonMinimized", "wEnemyMonMinimized", "wPlayerDisabledMoveNumber",
                     "wEnemyDisabledMoveNumber"):
            gx.w8(name, 0)
        load_battle_mon(gx, "wBattleMon", "wPartyMons", gx.r8("wPlayerMonNumber"), "wPlayerMon")
        load_battle_mon(gx, "wEnemyMon", "wEnemyMons", gx.r8("wEnemyMonPartyPos"), "wEnemyMon")
        for pre in ("wPlayerMon", "wEnemyMon"):
            for st in ("Attack", "Defense", "Speed", "Special", "Accuracy", "Evasion"):
                gx.w8(f"{pre}{st}Mod", 7)


def pair_sweep(ba, bb, moves):
    """One Colosseum battle of len(moves) turns: each turn A uses moves[t], B another one (a permutation of the list), on fresh Pokemon
    (sweep_prepare). Every move of the list is used by both sides; the views must mirror each other at every turn."""
    A, B = Side(f"A{ba}", ba, True), Side(f"B{bb}", bb, False)
    SWEEP.update(moves=moves, turn=0)
    POST.update(checks=0, damage=0, bad=0)
    # a Ghost lead on each side: Red reads GX's Ghost byte ($1B) as no type at all and its own ($08) as GHOST, GX's chart has to do the same
    mons_a = [("GENGAR", 50, ["TACKLE"], 100, 3), ("MACHAMP", 50, ["TACKLE"], 100, 3), ("PIDGEOT", 50, ["TACKLE"], 100, 3)]
    mons_b = [("GENGAR", 50, ["TACKLE"], 90, 7), ("MR_MIME", 50, ["TACKLE"], 90, 7), ("PIDGEOT", 50, ["TACKLE"], 90, 7)]
    A.party(mons_a, hp=999)
    B.party(mons_b, hp=999)
    A.sweep = B.sweep = True
    A.plan = [0] * (len(moves) + 40)
    B.plan = [0] * (len(moves) + 40)
    n = run(A, B, "battle", lambda: SWEEP["turn"] > len(moves), int(os.environ.get("GX_FRAMES", 40000)) * 12)
    tag = f"{ba}-{bb} sweep"
    check(f"{tag}: the battle started on both", A.gx.hits["InitOpponent"] >= 1 and B.gx.hits["InitOpponent"] >= 1)
    check(f"{tag}: {len(moves)} moves used by each side, every turn met and in step (the checks above)", SWEEP["turn"] > len(moves),
          f"{SWEEP['turn']} fresh turns, {len(A.turn_views)} meetings in {n} frames")
    # one post-turn check per turn but the first; a sweep of a few moves may be all status moves, a real one is not vacuous
    check(f"{tag}: {POST['checks']} post-turn checks, {POST['damage']} after real damage, {POST['bad']} mismatched",
          POST["checks"] == SWEEP["turn"] - 1 and POST["bad"] == 0 and (len(moves) < 20 or POST["damage"] * 2 >= POST["checks"]),
          f"{POST['checks']} checks for {SWEEP['turn']} turns")
    A.gx.close()
    B.gx.close()


def pair_battle(ba, bb):
    A, B = Side(f"A{ba}", ba, True), Side(f"B{bb}", bb, False)
    modern = ba == bb == "10"  # (a pair of two older builds, 901-red, is the baseline of the mirror check only)
    # the moves that differ between Red and GX are in on purpose (THUNDERBOLT, ICE_BEAM 95 / 90, WING_ATTACK 35 / 60, HI_JUMP_KICK, DIG,
    # SURF, FIRE_BLAST, FLAMETHROWER; EXPLOSION is in the sweep): a link with Red uses Red's data on both sides (engine/link/link_gen1.asm, docs/battle-rules.md)
    A.party([("CLEFAIRY", 60, ["THUNDERBOLT", "ICE_BEAM", "BODY_SLAM", "FLAMETHROWER"], 100, 3),
             ("MAGNEMITE", 40, ["THUNDERBOLT", "SURF", "EARTHQUAKE", "BODY_SLAM"], 80, 5)])
    B.party([("MACHAMP", 60, ["HI_JUMP_KICK", "DIG", "ROCK_SLIDE", "BODY_SLAM"], 120, 7),
             ("MR_MIME", 40, ["PSYCHIC_M", "FIRE_BLAST", "ICE_BEAM", "SURF"], 90, 9),
             ("PIDGEOT", 50, ["WING_ATTACK", "SURF", "EARTHQUAKE", "THUNDERBOLT"], 110, 2)])
    A.plan = [0, 1, 0, 2, 3, 1, 0, 2]
    B.plan = [0, 1, 3, 0, 2, 1, 3, 0]
    turns = 6
    n = run(A, B, "battle", lambda: len(A.turn_views) >= turns, int(os.environ.get("GX_FRAMES", 40000)))
    tag = f"{ba}-{bb} Colosseum"
    check(f"{tag}: the battle started on both", A.gx.hits["InitOpponent"] >= 1 and B.gx.hits["InitOpponent"] >= 1,
          f"A {A.gx.hits['InitOpponent']} B {B.gx.hits['InitOpponent']}")
    check(f"{tag}: at least {turns} turns met, in step", len(A.turn_views) >= turns, f"{len(A.turn_views)} in {n} frames")
    # the types in RAM at the battle: what the shared data level says
    ids = lambda names, table: [tuple(T[t] for t in table[n]) for n in names]
    if modern:
        for s, own_names, foe_names in ((A, ("CLEFAIRY", "MAGNEMITE"), ("MACHAMP", "MR_MIME", "PIDGEOT")),
                                        (B, ("MACHAMP", "MR_MIME", "PIDGEOT"), ("CLEFAIRY", "MAGNEMITE"))):
            want_own = [tuple(T[t] for t in MODERN[n]) for n in own_names]
            want_foe = [tuple(T[t] for t in MODERN[n]) for n in foe_names]
            got_own = [s.mon("me", i)[1:] for i in range(len(own_names))]
            got_foe = [s.mon("foe", i)[1:] for i in range(len(foe_names))]
            check(f"{tag}: {s.label} own party holds the modern types in RAM", got_own == want_own, got_own)
            check(f"{tag}: {s.label} sees the partner's party with the modern types in RAM (Clefairy FAIRY, Magnemite ELECTRIC / STEEL, "
                  "Mr. Mime PSYCHIC / FAIRY)", got_foe == want_foe, got_foe)
        for s, o in ((A, B), (B, A)):
            check(f"{tag}: {s.label} wLinkGXPartner = 2 (the shared data level is 1)", s.gx.r8("wLinkGXPartner") == 2, s.gx.r8("wLinkGXPartner"))
    elif ba == "10":
        check(f"{tag}: the 10.0 side A holds Gen 1 types for the seven species in the battle and its partner's party as sent",
              [A.mon("me", i)[1:] for i in range(2)] == ids(("CLEFAIRY", "MAGNEMITE"), GEN1) and
              [A.mon("foe", i)[1:] for i in range(3)] == ids(("MACHAMP", "MR_MIME", "PIDGEOT"), GEN1),
              ([A.mon("me", i)[1:] for i in range(2)], [A.mon("foe", i)[1:] for i in range(3)]))
        want_gxp = 0 if bb == "red" else 1
        check(f"{tag}: wLinkGXPartner = {want_gxp} on the 10.0 side (an older partner)", A.gx.hits and A.gx.r8("wLinkGXPartner") == want_gxp,
              A.gx.r8("wLinkGXPartner"))
    print(f"  {tag}: HP of A's lead over the turns {[v['me']['hp'] for v in A.turn_views]}, B's {[v['me']['hp'] for v in B.turn_views]}")
    A.gx.close()
    B.gx.close()


def pair_refusal(ba, bb):
    """A 10.0 with a species or a move that a Gen 1 game does not have: the Colosseum is refused on the 10.0 side (the partner's game would read a
    Pokemon or a move it does not have). The Red side has no such check and starts its half of the battle: only the 10.0 side is asserted."""
    P_MOVE = dict(MODERN, UMBREON=("DARK", "DARK"))
    for label, mons in (("a GX species (UMBREON)", [("UMBREON", 40, ["TACKLE"], 100, 3)]),
                        ("a GX move (HIDDEN_POWER)", [("MACHAMP", 40, ["HIDDEN_POWER"], 100, 3)])):
        A, B = Side(f"A{ba}", ba, True), Side(f"B{bb}", bb, False)
        A.table = B.table = P_MOVE if ba == "10" else GEN1
        A.party(mons)
        B.party([("MACHAMP", 40, ["TACKLE"], 100, 3)])
        A.plan = [0] * 4
        B.plan = [0] * 4
        run(A, B, "battle", lambda: A.gx.hits["ReturnToCableClubRoom"] >= 1 or len(A.turn_views) >= 2, 8000)
        check(f"{ba}-{bb}: a party with {label} is refused against a Gen 1 game (no battle on the 10.0 side)",
              A.gx.hits["InitOpponent"] == 0 and A.gx.r8("wLinkState") != A.C("LINK_STATE_BATTLING"), (A.gx.hits["InitOpponent"], A.gx.r8("wLinkState")))
        A.gx.close()
        B.gx.close()


def pair_ghost(ba, bb):
    """GHOST is type $08 in Red and $1B in GX (where $08 is DARK), and the party is encoded before the partner's kind is known: GX has to
    send the one id every GX build reads, so the wire carries $1B. Measured here against pret's Red: a Gengar of ours is held as ($1B, POISON)
    by Red (a type it has no name for: no STAB, no chart row, the battle tables of engine/link/link_gen1.asm treat it the same way on
    both sides), and a Gengar of Red's is ($08, POISON) in the 10.0's view of the Colosseum (its tables are Red's ids) and ($1B, POISON) once
    traded to us (the arrival refresh, as for every received Pokemon)."""
    for what in ("trade", "battle"):
        A, B = Side(f"A{ba}", ba, True), Side(f"B{bb}", bb, False)
        mons = [("GENGAR", 40, ["TACKLE"], 100, 3), ("MACHAMP", 30, ["TACKLE"], 90, 3)]
        A.party(mons)
        B.party(mons)
        if what == "trade":
            A.pick = B.pick = 0
            run(A, B, "trade", lambda: A.trade_stage == 2 and B.trade_stage == 2, 40000)
            A.gx.tick(60)
            B.gx.tick(60)
            got_a, got_b = A.mon("me", 1), B.mon("me", 1)  # the Gengar each side received sits in the second slot
            check(f"{ba}-{bb} trade: a Gengar received from Red has the 10.0's ids ({A.C('GHOST'):#x}, POISON)",
                  got_a == (A.C("GENGAR"), A.C("GHOST"), A.C("POISON")), got_a)
            check(f"{ba}-{bb} trade: Red holds our Gengar as ($1B, POISON): the id GX sends to every partner", got_b[1:] == (0x1b, B.C("POISON")), got_b)
        else:
            A.plan = [0] * 4
            B.plan = [0] * 4
            run(A, B, "battle", lambda: len(A.turn_views) >= 2, 20000)
            foe_a, foe_b = A.mon("foe", 0), B.mon("foe", 0)
            check(f"{ba}-{bb} Colosseum: the 10.0 holds Red's Gengar with Red's own ids ($08, POISON)", foe_a[1:] == (B.C("GHOST"), B.C("POISON")), foe_a)
            check(f"{ba}-{bb} Colosseum: Red holds our Gengar as ($1B, POISON)", foe_b[1:] == (0x1b, B.C("POISON")), foe_b)
            check(f"{ba}-{bb} Colosseum: the two views mirror each other", len(A.turn_views) >= 2)
        A.gx.close()
        B.gx.close()


def pair_trade(ba, bb):
    A, B = Side(f"A{ba}", ba, True), Side(f"B{bb}", bb, False)
    A.party([("CLEFAIRY", 30, ["BODY_SLAM"], 100, 3), ("MAGNEMITE", 40, ["THUNDERBOLT"], 80, 5)])
    B.party([("MACHAMP", 30, ["SUBMISSION"], 120, 7), ("MR_MIME", 40, ["PSYCHIC_M"], 90, 9), ("PIDGEOT", 50, ["WING_ATTACK"], 110, 2)])
    A.pick, B.pick = 0, 1  # A gives Clefairy, B gives Mr. Mime
    n = run(A, B, "trade", lambda: A.trade_stage == 2 and B.trade_stage == 2, int(os.environ.get("GX_FRAMES", 40000)))
    tag = f"{ba}-{bb} Trade Center"
    A.gx.tick(60)
    B.gx.tick(60)
    check(f"{tag}: both sides reached the trade menu again after the trade", A.trade_stage == 2 and B.trade_stage == 2, f"{A.trade_stage}/{B.trade_stage} in {n} frames")
    ga, gb = A.gx, B.gx
    pa = [ga.mem(ga.addr("wPartySpecies") + i) for i in range(3)]
    pb = [gb.mem(gb.addr("wPartySpecies") + i) for i in range(4)]
    check(f"{tag}: A has Magnemite and Mr. Mime now, B Machamp, Pidgeot and Clefairy (species lists)",
          pa == [ga.const("MAGNEMITE"), ga.const("MR_MIME"), 0xFF] and pb == [gb.const("MACHAMP"), gb.const("PIDGEOT"), gb.const("CLEFAIRY"), 0xFF],
          (pa, pb))
    # the Pokemon received: A's last, B's last
    got_a = A.mon("me", 1)
    got_b = B.mon("me", 2)
    check(f"{tag}: A received Mr. Mime with the types of its build ({A.table['MR_MIME']})",
          got_a == (ga.const("MR_MIME"), T[A.table["MR_MIME"][0]], T[A.table["MR_MIME"][1]]), got_a)
    check(f"{tag}: B received Clefairy with the types of its build ({B.table['CLEFAIRY']})",
          got_b == (gb.const("CLEFAIRY"), T[B.table["CLEFAIRY"][0]], T[B.table["CLEFAIRY"][1]]), got_b)
    check(f"{tag}: our other Pokemon are untouched",
          A.mon("me", 0) == (ga.const("MAGNEMITE"), *[T[t] for t in A.table["MAGNEMITE"]]) and
          B.mon("me", 0)[0] == gb.const("MACHAMP") and B.mon("me", 1)[0] == gb.const("PIDGEOT"), (A.mon("me", 0), B.mon("me", 0), B.mon("me", 1)))
    ga.close()
    gb.close()


if __name__ == "__main__":
    PAIRS = ["10-10", "10-901", "10-80", "10-red"]  # 10-90 and 10-70 by name: the same result, kept out of the default for time
    want = sys.argv[1:] or PAIRS
    dirs = {"10": None, "901": L.ref901_dir(), "90": L.ref90_dir(), "80": L.ref80_dir(), "70": L.ref70_dir(), "red": L.red_pret_dir()}
    for name in want:
        ba, bb = name.split("-")
        missing = [b for b in (ba, bb) if b != "10" and dirs[b] is None]
        if missing:
            print(f"SKIP {name}: the {missing[0]} build cannot be had here (tag or branch missing, build failed or SHA1 not the release's)")
            continue
        ROMS.update({ba: dirs[ba], bb: dirs[bb]})
        print(f"=== {name}", flush=True)
        only = os.environ.get("GX_PAIR_ONLY")
        if only == "sweep":
            pair_sweep(ba, bb, [int(x) for x in os.environ["GX_SWEEP"].split(",")] if os.environ.get("GX_SWEEP") else [m for m in range(1, 166) if m != 99])  # not RAGE (99): its user is locked in until it faints, the sweep has no turn to count (GX_SWEEP=99 runs it: 21 turns in step)
            continue
        if only != "trade":
            pair_battle(ba, bb)
        if only != "battle":
            pair_trade(ba, bb)
        if bb == "red" and only is None:
            pair_refusal(ba, bb)
            pair_ghost(ba, bb)
    print("ALL OK" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)
