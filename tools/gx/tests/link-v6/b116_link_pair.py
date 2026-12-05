"""Lot 11.6: TWO EMULATED Game Boys on the cable, species and moves of 256 and above (docs/link-protocol.md "Link v6").

The pair harness of type-chart/b106c_link_pair.py (the cable replaced at the game's own exchange points, one build per Game Boy), with this
tree's DEBUG ROM on side A: it has the test species $0101-$0103 and the 70 test moves $101-$146 (the release has none until Lot 13).
Since Lot 13 the test species TEST_MON_1-3 of this tree's DEBUG ROM sit at $015F-$0161 (the ids $0101-$0103 above are CHIKORITA, BAYLEEF and MEGANIUM now),
and the "11-110" pair runs 11.0's DEBUG ROM, which knows other species at $0101-$0103 (12.0 final review, M2).

  11-11    both sides are this tree. A trades its TEST_MON_1 for B's TEST_MON_3 (each knows a move of 256 and above): each receives a Pokemon of the
           new id space whole (byte 26, the move bits, the species list entry), its other Pokemon byte for byte as they were. Then a Colosseum battle with
           a 256+ species and 256+ moves on each side: the two views mirror each other turn by turn, nothing is refused, our own party keeps its
           species high bytes and move bits through the whole session.
  11-110   against the real 11.0 (its debug ROM: it has the test species and moves too, so no refusal) (Lot 15d): a Kanto trade, a trade of held items
           (below) and a Kanto Colosseum battle
  11-100   against the real 10.0 release, 11-901 the 9.0.1, 11-80 the 8.0, 11-red pret's Red: a party with a 256+ species, or a Kanto species with a
           256+ move, is refused on our side (trade: the choice is refused before anything is sent; Colosseum: no battle starts on our side), and a trade
           of a Kanto Pokemon still completes (11-100, 11-901, 11-80), and against the real 10.0 a Kanto Colosseum battle mirrors on both sides (the older pairs
           with normal parties are in type-chart/b106c_link_pair.py, whose `10` is this tree).
  held items (Lot 15d, the new ids $C4-$D0 and the retired machine ids): a trade of a Pokemon holding an item the partner knows (LEFTOVERS) arrives
           with it, one holding an item above the shared bound (BLACKBELT_I $C4: 11.0, 10.0 and 9.0.1 stop at $A1) is refused at the choice, with
           nothing sent; an 8.0 partner refuses any held item, Red takes none (the item byte is dropped)
usage: python b116_link_pair.py [pair ...], pairs 11-11 11-110 11-100 11-901 11-80 11-red (default: all but 11-901 and 11-80)"""
import os
import faulthandler
faulthandler.dump_traceback_later(int(os.environ.get("GX_DUMP", "1700")), repeat=True)
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parents[0] / "type-chart"))
import b106c_link_pair as P  # noqa: E402
import link_tools as L  # noqa: E402

S = P.S
check = P.check

_init = P.Side.__init__


def _side_init(self, label, build, left):
    _init(self, label, build, left)
    if build in ("11", "100"):
        self.table = P.MODERN  # the types these builds give a species (the data level)


P.Side.__init__ = _side_init


def party16(side, mons, hp=180):
    """P.Side.party with species and moves that may be words: (species, level, moves, speed, nature), a name or an id above 255. The high byte of
    the species goes in struct byte 26, the high bit of each move in the high nibble of byte 25; the list holds the low byte."""
    gx, C = side.gx, side.C
    side.count = len(mons)
    base = gx.addr("wPartyMons")
    gx.w8("wPartyCount", len(mons))
    for i, (sp, lvl, moves, speed, nat) in enumerate(mons):
        spw = sp if isinstance(sp, int) else C(sp)
        raw = bytearray(S)
        raw[0] = spw & 255
        raw[1:3] = bytes([hp >> 8, hp & 255])
        raw[3] = lvl
        if isinstance(sp, str):
            t1, t2 = side.table[sp]
            raw[5], raw[6] = (C("PSYCHIC_TYPE" if t == "PSYCHIC" else t) for t in (t1, t2))
        raw[7] = 70
        nib = 0
        for k in range(4):
            mv = moves[k] if k < len(moves) else None
            w = 0 if mv is None else (mv if isinstance(mv, int) else C(mv))
            raw[8 + k] = w & 255
            nib |= (w >> 8) << k
            raw[29 + k] = 25 if mv else 0
        raw[25] = nib << 4
        raw[26] = spw >> 8
        raw[12:14] = bytes([0x12, 0x34])
        raw[14:17] = bytes([0x01, 0x00, 0x00])
        if side.is_gx:
            raw[23] = 0x80 | nat
        raw[27:29] = bytes([0x98, 0x88])
        raw[33] = lvl
        raw[34:36] = bytes([hp >> 8, hp & 255])
        for k, v in enumerate((100, 100, speed, 100)):
            raw[36 + 2 * k:38 + 2 * k] = bytes([v >> 8, v & 255])
        for k, b in enumerate(raw):
            gx.set_mem(base + i * S + k, b)
        gx.w8("wPartySpecies", spw & 255, i)
        for k in range(11):
            gx.set_mem(gx.addr("wPartyMonOT") + i * 11 + k, 0x80 + i if k == 0 else 0x50)
            gx.set_mem(gx.addr("wPartyMonNicks") + i * 11 + k, 0x80 + i + 3 if k == 0 else 0x50)
    gx.w8("wPartySpecies", 0xFF, len(mons))


def ident(side, who="me"):
    """Per Pokemon of the party (own: wPartyMons, the partner's: wEnemyMons): (species word, the four moves as words)."""
    gx = side.gx
    base = gx.addr("wPartyMons" if who == "me" else "wEnemyMons")
    out = []
    n = gx.r8("wPartyCount" if who == "me" else "wEnemyPartyCount")
    for i in range(n):
        a = base + i * S
        nib = gx.mem(a + 25) >> 4
        out.append((gx.mem(a) | gx.mem(a + 26) << 8, tuple(gx.mem(a + 8 + k) | (nib >> k & 1) << 8 for k in range(4))))
    return out


def blob(side):
    gx = side.gx
    return bytes(gx.mem(gx.addr("wPartyMons") + i) for i in range(6 * S))


T1, T2, T3 = 0x101, 0x102, 0x103
# Real moves since Lot 13c: AEROBLAST, TRIPLE_KICK, POWDER_SNOW, BEAT_UP. Not SKETCH ($101): it overwrites the user's move slot with the foe's last move
# for good (a game rule), which this test would read as a lost high bit.
M1, M2, M3, M4 = 0x10c, 0x102, 0x110, 0x146
# The three sets of moves the 11-11 pair is run with (13c review): "real" is the original one; "mag" carries MAGNITUDE and PRESENT (their draws once
# came from the link's shared random list every time the FIGHT menu loaded the move); "bp" gives B's lead BATON PASS (the passer must tell the partner
# which Pokemon it chose). TEST_MON_1's moves are the first of each set.
MOVE_SETS = {"real": (0x10c, 0x102, 0x110, 0x146), "mag": (0x131, 0x102, 0x12d, 0x146), "bp": (0x10c, 0x134, 0x110, 0x146)}


def use_moves(name):
    global M1, M2, M3, M4
    M1, M2, M3, M4 = MOVE_SETS[name]


def trade_anim_log(side):
    """Records what the trade animation of this Game Boy is given, as species words: the picture (Trade_LoadMonSprite: a + wCurPartySpeciesHi), the cry
    (PlayCry: a + wCurSpeciesHi) and the names (GetMonName: wNamedObjectIndex + Hi, from the trade text)."""
    g = side.gx
    log = {"pic": [], "cry": [], "name": []}
    rf = g.pb.register_file
    hooks = (("Trade_LoadMonSprite", "pic", lambda: rf.A | g.r8("wCurPartySpeciesHi") << 8),
             ("PlayCry", "cry", lambda: rf.A | g.r8("wCurSpeciesHi") << 8),
             ("GetMonName", "name", lambda: g.r8("wNamedObjectIndex") | g.r8("wNamedObjectIndexHi") << 8))
    for label, key, word in hooks:
        bank, addr = g.sym[label]
        g.pb.hook_register(bank, addr, lambda ctx, key=key, word=word: log[key].append(word()), label)
    return log


def pair_big(ba, bb, moves="real"):
    """11-11: a trade of a 256+ Pokemon each way, then a Colosseum battle with 256+ species and moves (only the battle for the extra move sets)."""
    use_moves(moves)
    tag = f"{ba}-{bb}" + ("" if moves == "real" else f" [{moves}]")
    if moves != "real":
        return colosseum(ba, bb, tag)
    # --- the trade
    A, B = P.Side(f"A{ba}", ba, True), P.Side(f"B{bb}", bb, False)
    party16(A, [(T1, 30, [M1, M3, "TACKLE"], 100, 3), ("JIGGLYPUFF", 20, ["TACKLE"], 90, 5)])
    party16(B, [("MACHAMP", 25, ["TACKLE", M2], 80, 7), (T2, 31, [M2, M4, "GROWL"], 110, 9), (T3, 40, [M4], 120, 2)])
    a_before, b_before = ident(A), ident(B)
    a_blob, b_blob = blob(A), blob(B)
    a_anim, b_anim = trade_anim_log(A), trade_anim_log(B)
    A.pick, B.pick = 0, 2  # A gives TEST_MON_1, B gives TEST_MON_3 (TEST_MON_2 evolves by trade, evos_moves_test.asm: not what this test is about)
    n = P.run(A, B, "trade", lambda: A.trade_stage == 2 and B.trade_stage == 2, int(os.environ.get("GX_FRAMES", 40000)))
    A.gx.tick(60)
    B.gx.tick(60)
    check(f"{tag} trade: both sides reached the trade menu again after the trade", A.trade_stage == 2 and B.trade_stage == 2, f"{A.trade_stage}/{B.trade_stage} in {n} frames")
    # (11.6, I1) the animation of a trade of 256+ species: each mon is shown with its own picture, cry and name (the order depends on which Game Boy
    # has the internal clock: the given mon first there, the received one first on the other)
    for who, anim, given, got in (("A", a_anim, T1, T3), ("B", b_anim, T3, T1)):
        check(f"{tag} trade animation on {who}: pictures {given:#x} and {got:#x} (Trade_LoadMonSprite, wCurPartySpeciesHi)", sorted(anim["pic"]) == sorted([given, got]), anim["pic"])
        check(f"{tag} trade animation on {who}: cries of {given:#x} and {got:#x} (PlayCry, wCurSpeciesHi)", sorted(w for w in anim["cry"] if w > 255) == sorted([given, got]), anim["cry"])
        check(f"{tag} trade animation on {who}: the trade text names {given:#x} and {got:#x} (GetMonName, wNamedObjectIndexHi)",
              given in anim["name"] and got in anim["name"], anim["name"])
    a_after, b_after = ident(A), ident(B)
    check(f"{tag} trade: A holds JIGGLYPUFF and TEST_MON_3 now, with B's moves (a move of 256+ among them)",
          a_after == [a_before[1], b_before[2]], (a_after, [a_before[1], b_before[2]]))
    check(f"{tag} trade: B holds MACHAMP, TEST_MON_2 and TEST_MON_1 with A's moves",
          b_after == [b_before[0], b_before[1], a_before[0]], (b_after, [b_before[0], b_before[1], a_before[0]]))
    lists = ([A.gx.mem(A.gx.addr("wPartySpecies") + i) for i in range(3)], [B.gx.mem(B.gx.addr("wPartySpecies") + i) for i in range(4)])
    check(f"{tag} trade: the species lists hold the low bytes and the sentinel", lists == ([a_before[1][0] & 255, T3 & 255, 0xFF],
          [b_before[0][0] & 255, T2 & 255, T1 & 255, 0xFF]), lists)
    a_after_blob = blob(A)
    check(f"{tag} trade: A's remaining Pokemon (JIGGLYPUFF) is byte for byte as it was except the types", a_after_blob[:5] == a_blob[S:S + 5] and
          a_after_blob[7:S] == a_blob[S + 7:2 * S], "differs")
    got_a = A.gx
    # the Pokemon A received: slot 1; the identity bytes of B's TEST_MON_2 (level, DVs, moves, PP) came with it
    recv = bytes(got_a.mem(got_a.addr("wPartyMons") + S + k) for k in range(S))
    sent = b_blob[2 * S:3 * S]
    check(f"{tag} trade: the received TEST_MON_3 = what B held (moves, PP, DVs, level, byte 25 / 26), with its slot, the types refreshed",
          recv[0] == sent[0] and recv[26] == 1 and recv[8:12] == sent[8:12] and recv[25] >> 4 == sent[25] >> 4 and recv[29:33] == sent[29:33]
          and recv[3] == sent[3], (recv.hex(), sent.hex()))
    A.gx.close()
    B.gx.close()
    colosseum(ba, bb, tag)


def colosseum(ba, bb, tag):
    # --- the Colosseum
    A, B = P.Side(f"A{ba}", ba, True), P.Side(f"B{bb}", bb, False)
    party16(A, [(T1, 60, [M1, "TACKLE", M3, M4], 100, 3), ("MACHAMP", 50, ["TACKLE"], 80, 5)])
    party16(B, [(T2, 60, [M2, M4, "TACKLE", M1], 90, 7), (T3, 50, [M3, "TACKLE"], 85, 9), ("PIDGEOT", 50, ["TACKLE"], 110, 2)])
    a_before, b_before = ident(A), ident(B)
    A.plan = [0, 1, 2, 3, 0, 2, 3, 1]
    B.plan = [0, 1, 3, 0, 2, 1, 3, 0]
    A.gx.watch("PrintLinkRefusal")
    B.gx.watch("PrintLinkRefusal")
    turns = 6
    # (review M4) the debug moves $1xx are clones of the Kanto move xx, so HP and status mirroring cannot see a lost high bit: compare the high bytes of the
    # moves in play (wBattleMonMovesHi / wEnemyMonMovesHi, wPlayerUsedMoveHi / wEnemyUsedMoveHi) of the two Game Boys at each meeting
    move_rows = []
    compare0 = P.compare

    def compare_hi(a, b):
        def hi(side):
            g = side.gx
            return (g.r8("wBattleMonMovesHi"), g.r8("wEnemyMonMovesHi"), (g.r8("wPlayerUsedMove"), g.r8("wPlayerUsedMoveHi")), (g.r8("wEnemyUsedMove"), g.r8("wEnemyUsedMoveHi")))
        move_rows.append((hi(a), hi(b)))
        return compare0(a, b)

    P.compare = compare_hi
    n = P.run(A, B, "battle", lambda: len(A.turn_views) >= turns, int(os.environ.get("GX_FRAMES", 40000)))
    P.compare = compare0
    t = f"{tag} Colosseum"
    def agree(ha, hb):
        # the used-move bytes are cleared at the start of a turn on each side at its own time: a meeting between the two clears sees (0, 0) on
        # one side and the previous turn's move on the other (a race of the sampling, not of the data): compare them when both are set
        def used(x, y):
            return x == y or (0, 0) in (x, y)
        return ha[0] == hb[1] and ha[1] == hb[0] and used(ha[2], hb[3]) and used(ha[3], hb[2])

    check(f"{t}: the high bits of the moves in play agree on the two Game Boys at every meeting (battle mon, enemy mon, last used moves)",
          move_rows and all(agree(ha, hb) for ha, hb in move_rows), [r for r in move_rows if not agree(*r)][:3])
    check(f"{t}: the test saw a move of 256+ in play (so the comparison is not vacuous)", any(ha[0] or ha[1] or ha[2][1] or ha[3][1] for ha, _ in move_rows), move_rows[:3])
    check(f"{t}: nothing refused, the battle started on both", A.gx.hits["PrintLinkRefusal"] == 0 and B.gx.hits["PrintLinkRefusal"] == 0
          and A.gx.hits["InitOpponent"] >= 1 and B.gx.hits["InitOpponent"] >= 1, (A.gx.hits["PrintLinkRefusal"], B.gx.hits["PrintLinkRefusal"],
                                                                              A.gx.hits["InitOpponent"], B.gx.hits["InitOpponent"]))
    check(f"{t}: at least {turns} turns met, the two views in step", len(A.turn_views) >= turns, f"{len(A.turn_views)} in {n} frames")
    check(f"{t}: our own party keeps its species and moves of 256+ through the session", ident(A) == a_before and ident(B) == b_before, (ident(A), a_before))
    check(f"{t}: each side sees the other's party whole (species words and moves with their high bits)", ident(A, "foe") == b_before and ident(B, "foe") == a_before,
          (ident(A, "foe"), b_before))
    a_hi = (A.gx.r8("wBattleMonSpeciesHi"), A.gx.r8("wEnemyMonSpeciesHi"))
    b_hi = (B.gx.r8("wBattleMonSpeciesHi"), B.gx.r8("wEnemyMonSpeciesHi"))
    check(f"{t}: the two Game Boys agree on who fights whom (A's battle mon is B's enemy mon, by species word)",
          (A.gx.r8("wBattleMonSpecies"), a_hi[0]) == (B.gx.r8("wEnemyMonSpecies"), b_hi[1]) and (A.gx.r8("wEnemyMonSpecies"), a_hi[1]) == (B.gx.r8("wBattleMonSpecies"), b_hi[0]),
          (a_hi, b_hi))
    print(f"  {t}: HP of A's lead over the turns {[v['me']['hp'] for v in A.turn_views]}, B's {[v['me']['hp'] for v in B.turn_views]}")
    A.gx.close()
    B.gx.close()


def refusal(ba, bb):
    """Our side (this tree) with a party that the partner's build cannot take: refused, nothing started or sent after the choice."""
    tag = f"{ba}-{bb}"
    cases = (("a 256+ species (TEST_MON_1)", [(T1, 40, ["TACKLE"], 100, 3), ("JIGGLYPUFF", 20, ["TACKLE"], 90, 5)]),
             ("a Kanto species with a move of 256+", [("MACHAMP", 40, ["TACKLE", M1], 100, 3), ("JIGGLYPUFF", 20, ["TACKLE"], 90, 5)]))
    for label, mons in cases:
        # the Colosseum
        A, B = P.Side(f"A{ba}", ba, True), P.Side(f"B{bb}", bb, False)
        party16(A, mons)
        B.party([("MACHAMP", 40, ["TACKLE"], 100, 3), ("JIGGLYPUFF", 20, ["TACKLE"], 90, 5)])
        before = ident(A)
        A.gx.watch("PrintLinkRefusal")
        A.plan = [0] * 4
        B.plan = [0] * 4
        P.run(A, B, "battle", lambda: A.gx.hits["ReturnToCableClubRoom"] >= 1 or len(A.turn_views) >= 2, 9000)
        check(f"{tag} Colosseum: {label} is refused on our side (the refusal screen shown, no battle)",
              A.gx.hits["PrintLinkRefusal"] >= 1 and A.gx.hits["InitOpponent"] == 0 and A.gx.r8("wLinkState") != A.C("LINK_STATE_BATTLING"),
              (A.gx.hits["PrintLinkRefusal"], A.gx.hits["InitOpponent"]))
        check(f"{tag} Colosseum: {label}: our party is untouched by the session", ident(A) == before, (ident(A), before))
        A.gx.close()
        B.gx.close()
        # the Trade Center: choose the Pokemon the partner cannot take
        A, B = P.Side(f"A{ba}", ba, True), P.Side(f"B{bb}", bb, False)
        party16(A, mons)
        B.party([("MACHAMP", 40, ["TACKLE"], 100, 3), ("JIGGLYPUFF", 20, ["TACKLE"], 90, 5)])
        before = ident(A)
        A.gx.watch("PrintLinkRefusal")
        A.pick, B.pick = 0, 0
        P.run(A, B, "trade", lambda: A.gx.hits["PrintLinkRefusal"] >= 1 or (A.trade_stage == 2 and B.trade_stage == 2), 12000)
        check(f"{tag} trade: {label}: choosing it is refused before anything is sent (refusal shown, no trade)",
              A.gx.hits["PrintLinkRefusal"] >= 1 and A.gx.hits["TradeCenter_Trade"] == 0, (A.gx.hits["PrintLinkRefusal"], A.gx.hits["TradeCenter_Trade"]))
        check(f"{tag} trade: {label}: our party is untouched by the session", ident(A) == before, (ident(A), before))
        A.gx.close()
        B.gx.close()


def kanto_trade(ba, bb):
    """A Kanto party with a 256+ one that is not chosen: the exchange itself is harmless to an older partner, and the trade of a Kanto Pokemon completes."""
    tag = f"{ba}-{bb}"
    A, B = P.Side(f"A{ba}", ba, True), P.Side(f"B{bb}", bb, False)
    party16(A, [("CLEFAIRY", 30, ["BODY_SLAM"], 100, 3), (T1, 40, [M1], 80, 5)])  # the 256+ one stays home
    B.party([("MACHAMP", 30, ["SUBMISSION"], 120, 7), ("MR_MIME", 40, ["PSYCHIC_M"], 90, 9)])
    before = ident(A)
    A.pick, B.pick = 0, 1  # A gives Clefairy, B gives Mr. Mime
    n = P.run(A, B, "trade", lambda: A.trade_stage == 2 and B.trade_stage == 2, int(os.environ.get("GX_FRAMES", 40000)))
    A.gx.tick(60)
    B.gx.tick(60)
    check(f"{tag} trade: a trade of a Kanto Pokemon completes although our party holds a 256+ one", A.trade_stage == 2 and B.trade_stage == 2, f"{n} frames")
    after = ident(A)
    check(f"{tag} trade: the 256+ Pokemon is untouched, Mr. Mime came", after[0] == before[1] and after[1][0] == A.C("MR_MIME"), (after, before))
    A.gx.close()
    B.gx.close()


def held_items(ba, bb):
    """Lot 15d: held items across the cable. A's lead holds LEFTOVERS, B's lead holds SOOTHE_BELL (both known to every GX build since 9.0): the trade
    delivers them (to a partner that carries items); a lead holding BLACKBELT_I ($C4, a Lot 15d item) is refused at the choice for a partner whose bound is
    $A1; an 8.0 partner refuses any held item, a Red partner gets none."""
    tag = f"{ba}-{bb}"
    LEFTOVERS, SOOTHE, NEW = 0x8E, 0xA1, 0xC4
    take = bb in ("110", "100", "901")        # builds that carry the item byte (9.0 and later)
    for label, item, refused in (("LEFTOVERS", LEFTOVERS, bb == "80"), ("BLACKBELT_I (above the shared bound)", NEW, take or bb == "80")):
        A, B = P.Side(f"A{ba}", ba, True), P.Side(f"B{bb}", bb, False)
        party16(A, [("CLEFAIRY", 30, ["BODY_SLAM"], 100, 3), ("JIGGLYPUFF", 20, ["TACKLE"], 90, 5)])
        B.party([("MACHAMP", 30, ["SUBMISSION"], 120, 7), ("MR_MIME", 40, ["PSYCHIC_M"], 90, 9)])
        A.gx.set_mem(A.gx.addr("wPartyMons") + 24, item)
        if B.is_gx:
            B.gx.set_mem(B.gx.addr("wPartyMons") + 24, SOOTHE)
        A.gx.watch("PrintLinkRefusal")
        A.pick, B.pick = 0, 0
        P.run(A, B, "trade", lambda: A.gx.hits["PrintLinkRefusal"] >= 1 or (A.trade_stage == 2 and B.trade_stage == 2) or (bb == "red" and A.trade_stage == 1), 20000)
        if refused:
            check(f"{tag} held items: {label}: the choice is refused (the refusal text), nothing is traded",
                  A.gx.hits["PrintLinkRefusal"] >= 1 and A.gx.hits["TradeCenter_Trade"] == 0, (A.gx.hits["PrintLinkRefusal"], A.gx.hits["TradeCenter_Trade"]))
        else:
            A.gx.tick(60)
            B.gx.tick(60)
            # (the Pokemon received is appended at the end of the party: the traded one left its slot)
            got_a = A.gx.mem(A.gx.addr("wPartyMons") + (A.gx.r8("wPartyCount") - 1) * S + 24)
            got_b = B.gx.mem(B.gx.addr("wPartyMons") + (B.gx.r8("wPartyCount") - 1) * S + 24) if B.is_gx else 0
            check(f"{tag} held items: {label}: the trade completes, A receives B's lead with its item (kept when the partner carries one)",
                  ((A.trade_stage == 2 and B.trade_stage == 2) or (bb == "red" and A.trade_stage == 1)) and got_a == (SOOTHE if take else 0),
                  (A.trade_stage, B.trade_stage, got_a))
            check(f"{tag} held items: {label}: B receives A's lead holding {label.split()[0]} (a GX partner), no machine id ever on the wire",
                  (not B.is_gx) or got_b in (item, 0), got_b)
        A.gx.close()
        B.gx.close()


if __name__ == "__main__":
    want = sys.argv[1:] or ["11-11", "11-110", "11-100", "11-901", "11-80", "11-red"]
    dirs = {"11": None, "110": L.ref110_dir(), "100": L.ref100_dir(), "901": L.ref901_dir(), "80": L.ref80_dir(), "red": L.red_pret_dir()}
    for name in want:
        ba, bb = name.split("-")
        if dirs[bb] is None and bb != "11":
            print(f"SKIP {name}: the {bb} build cannot be had here")
            continue
        P.ROMS.update({ba: dirs[ba], bb: dirs[bb]})
        print(f"=== {name}", flush=True)
        only = os.environ.get("GX_PAIR_ONLY")
        if bb == "11":
            for moves in os.environ.get("GX_MOVE_SETS", "real,mag,bp").split(","):
                pair_big(ba, bb, moves)
            continue
        if only == "held":
            held_items(ba, bb)
            continue
        if only != "kanto" and bb != "110":      # (the 11.0 debug ROM has the test species and moves too: nothing of 256+ is refused by it)
            refusal(ba, bb)
        if bb != "red" and only != "refusal":
            kanto_trade(ba, bb)
        if only in (None, "held"):
            held_items(ba, bb)
        if bb in ("100", "110") and only != "refusal":
            P.pair_battle(ba, bb)  # a Kanto party against the real 10.0 / 11.0: the views mirror each other, as ever
    print("ALL OK" if P.ok else "SOME FAILED")
    sys.exit(0 if P.ok else 1)
