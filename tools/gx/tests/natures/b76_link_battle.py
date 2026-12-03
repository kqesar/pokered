"""B7.6: a Cable Club battle against a scripted partner (docs/natures.md "Link cable (B7.6)"; debug ROM).

link_tools.Partner answers the exchanges of CableClub_DoBattleOrTrade, the real code runs the rest up to the first
enemy Pokemon being loaded (LoadEnemyMonFromParty). The entry is the game's own: CableClubRightGameboy (the player faces
the Game Boy on the Colosseum table) sets LINK_STATE_START_BATTLE and prints "just a moment", whose button wait runs
CableClub_Run; after a refusal the game comes back to that text, runs on, and the text closes on A.

  1. a Red / Blue / Yellow partner and a GX v4 partner: when the battle starts our party is byte for byte what it
     was (HealParty runs after: checked at InitOpponent), the partner's party is the migration's conversion (Red)
     or the struct it has (GX), all structs v4 and valid;
  2. the enemy Pokemon the battle loads has the stats the partner sent (bytes 34-43 of its struct: never
     recomputed, so the two Game Boys agree whatever the natures), its DVs and level;
  3. our EVs are not changed by the battle code between the exchange and the first turn (GainExperience returns
     first in a link battle: b73_ev_gain.py);
  4. our party after the battle starts: EVs, nature and DVs of every Pokemon as before (HealParty changes HP / PP /
     status only);
  5. the exchange keeps wGXSaveVersion and wHappinessStepCount, where the block ends (Batch 7 final review B1);
  6. (8.0) an 8.0 partner (side channel + extension block) gives wLinkSharedLastMove $C0, a 7.0 or Red partner $BF;
  7. (8.0) a party Pokemon that knows Hidden Power (move $C0): against a 7.0 or a Red partner the battle does not start
     (no InitOpponent, the refusal "PUISS. CACHEE: combat annulé" in the Cable Club box, back to the room, no
     battle state left); against an 8.0 partner the battle starts as usual."""
import random
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import link_tools as L

ok = True
S = L.STRUCT


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def read(gx, addr, n):
    return bytes(gx.mem(addr + i) for i in range(n))


def scenario(label, kind, rng, hp=False):
    gx = GX(f"b76_link_battle_{label}", video=False)
    gx.boot_debug()
    gx.encounters = False
    C = gx.const
    ENEMY = gx.addr("wEnemyMons")
    n_own = gx.r8("wPartyCount")
    for i in range(n_own):
        gx.set_evs(i, [rng.choice((0, 4, 100, 252, rng.randrange(253))) for _ in range(6)])
        gx.set_mem(gx.mon_addr(i) + C("MON_NATURE"), N.V4_MARK | rng.randrange(25))
    if hp:  # our third Pokemon knows Hidden Power
        gx.set_mem(gx.mon_addr(min(2, n_own - 1)) + C("MON_MOVES") + 3, C("HIDDEN_POWER"))
    check(f"{label}: our structs are v4 before", gx.assert_v4_structs())
    a = gx.addr("wPartyDataStart")
    before = read(gx, a, gx.addr("wPartyDataEnd") - a)

    species = [C("RATTATA"), C("PIDGEY")]
    structs = []
    for sp in species:
        s = bytearray(L.random_red_struct(rng, sp) if kind == "red" else L.random_v4_struct(rng, sp))
        s[3] = s[33] = 5
        s[1:3] = bytes([0x00, 0x14])  # HP 20 (a Pokemon with HP is sent out first)
        s[4] = 0  # no status (burn / paralysis would change the battle stats)
        structs.append(bytes(s))
    if kind == "red":
        wire, chans, expect = structs, None, [L.decode_struct(s) for s in structs]
    else:
        enc = [L.encode_struct(s) for s in structs]
        wire, chans, expect = [e[0] for e in enc], [e[1] for e in enc], list(structs)
    block, lst = L.partner_block(bytes([0x91, 0x84, 0x83, 0x50]), 2, species, wire,
                                 [bytes([0x81, 0x50])] * 2, [bytes([0x90, 0x50])] * 2)
    if chans:
        lst = bytearray(lst)
        lst[150:185] = L.side_channel(chans)
        if kind == "gx80":
            lst[185:185 + len(L.EXT_80)] = L.EXT_80
        lst = bytes(lst)
    block = block[:423] + b"\x15"  # lands on wGXSaveVersion: the exchange must keep ours (final review B1)
    gx.w8("wGXSaveVersion", gx.r8("wGXSaveVersion") | 0x80)
    gx.w8("wHappinessStepCount", 0x5A)
    saved_bytes = gx.r8("wGXSaveVersion"), 0x5A
    partner = L.Partner(gx, block, lst, shift=1, list_shift=2)
    gx.watch("InitOpponent", "LoadEnemyMonFromParty", "ReturnToCableClubRoom", "WaitForTextScrollButtonPress", "VBlank")
    seen = {}

    def on_exchange(bc, sent):
        if bc == 424:
            seen["own_wire"] = read(gx, gx.addr("wPartyMons"), 6 * S)
    partner.on_exchange = on_exchange
    gx.w8("hSerialConnectionStatus", C("USING_EXTERNAL_CLOCK"))
    gx.w8("wSpritePlayerStateData1FacingDirection", C("SPRITE_FACING_LEFT"))
    done = gx.call_async("CableClubRightGameboy")
    refused = hp and kind != "gx80"
    pages, prompts = [], 0
    for _ in range(4000):
        if gx.hits["InitOpponent"] >= 1 or done():
            break
        if gx.hits["WaitForTextScrollButtonPress"] > prompts:  # the "just a moment" text, then each page of a refusal
            prompts = gx.hits["WaitForTextScrollButtonPress"]
            gx.tick(30)
            rows = [gx.screen_text(0, r) for r in range(12, 18)]
            if any("Le jeu de ton ami" in r or "PUISS. CACHEE" in r for r in rows):
                pages.append(rows)
                gx.snap(f"page{len(pages)}")
                gx.press("a", after=0)
        elif gx.hits["ReturnToCableClubRoom"] and gx.r8("wLinkState") == C("LINK_STATE_IN_CABLE_CLUB"):
            break  # CableClub_Run is over: back in the "just a moment" text
        gx.tick()
    check(f"{label}: wLinkSharedLastMove = ${0xC0 if kind == 'gx80' else 0xBF:02X}", gx.r8("wLinkSharedLastMove") == (0xC0 if kind == "gx80" else 0xBF),
          hex(gx.r8("wLinkSharedLastMove")))
    if refused:
        vblanks, prompts = gx.hits["VBlank"], gx.hits["WaitForTextScrollButtonPress"]
        gx.tick(120)  # (silent here, the game froze: CheckLinkBattleParty plays the music again)
        alive = gx.hits["VBlank"] - vblanks >= 110 and gx.hits["WaitForTextScrollButtonPress"] == prompts
        for _ in range(20):
            if done():
                break
            gx.press("a", after=30)
        check(f"{label}: Hidden Power in the party: the battle does not start, the game goes back to the room and to its text, runs on, the text closes",
              gx.hits["InitOpponent"] == 0 and gx.hits["ReturnToCableClubRoom"] >= 1 and alive and done(), (alive, gx.hits))
        text = " / ".join(" ".join(p) for p in pages)
        check(f"{label}: the refusal, two pages: the partner's game does not know PUISS. CACHEE, the battle is cancelled",
              len(pages) == 2 and "Le jeu de ton ami" in text and "PUISS. CACHEE:" in pages[1][2] and "combat annul" in pages[1][4], pages)
        check(f"{label}: no battle state left (back in the Cable Club state, wIsInBattle 0)",
              gx.r8("wLinkState") == C("LINK_STATE_IN_CABLE_CLUB") and gx.r8("wIsInBattle") == 0, (gx.r8("wLinkState"), gx.r8("wIsInBattle")))
        gx.close()
        return
    check(f"{label}: the battle is about to start (InitOpponent)", gx.hits["InitOpponent"] >= 1, gx.hits)
    check(f"{label}: wGXSaveVersion and wHappinessStepCount kept by the exchange",
          (gx.r8("wGXSaveVersion"), gx.r8("wHappinessStepCount")) == saved_bytes,
          [hex(gx.r8("wGXSaveVersion")), hex(gx.r8("wHappinessStepCount"))])
    after = read(gx, a, gx.addr("wPartyDataEnd") - a)
    check(f"{label}: at the start of the battle our party area is byte for byte what it was", after == before,
          [i for i in range(len(after)) if after[i] != before[i]][:8])
    check(f"{label}: the party was in Gen 1 format on the wire (EV squares in 17-26 of the first struct)",
          seen["own_wire"][17] * 256 + seen["own_wire"][18] == gx.evs(0)[0] ** 2, seen["own_wire"][17:27].hex())
    enemy = read(gx, ENEMY, 2 * S)
    for i in range(2):
        check(f"{label}: partner struct {i} = " + ("the migration's conversion of its Gen 1 struct" if kind == "red" else "the struct it has"),
              enemy[i * S:(i + 1) * S] == expect[i], [j for j in range(S) if enemy[i * S + j] != expect[i][j]])
    for _ in range(3000):
        if gx.hits["LoadEnemyMonFromParty"] >= 1:
            break
        gx.tick()
    check(f"{label}: the first enemy Pokemon is loaded", gx.hits["LoadEnemyMonFromParty"] >= 1, gx.hits)
    gx.tick(20)
    # the stats of the battle mon are the sent ones: max HP, Attack, Defense, Speed, Special
    first = structs[0]
    got = [gx.r16("wEnemyMonMaxHP"), gx.r16("wEnemyMonAttack"), gx.r16("wEnemyMonDefense"), gx.r16("wEnemyMonSpeed"), gx.r16("wEnemyMonSpecial")]
    want = [first[34] << 8 | first[35], first[36] << 8 | first[37], first[38] << 8 | first[39], first[40] << 8 | first[41],
            first[42] << 8 | first[43]]
    check(f"{label}: the enemy's stats are the sent ones (not recomputed)", got == want, (got, want))
    check(f"{label}: its DVs, species and level", [gx.r8("wEnemyMonDVs"), gx.r8("wEnemyMonDVs", 1), gx.r8("wEnemyMonSpecies"), gx.r8("wEnemyMonLevel")]
          == [first[27], first[28], species[0], 5], "")
    check("%s: link state is LINK_STATE_BATTLING" % label, gx.r8("wLinkState") == C("LINK_STATE_BATTLING"), gx.r8("wLinkState"))
    evs = [gx.evs(i) for i in range(n_own)]
    gx.tick(120)  # the battle goes on (b73_ev_gain.py checks that GainExperience returns first in a link battle)
    check(f"{label}: our EVs are unchanged when the battle has started", [gx.evs(i) for i in range(n_own)] == evs, "")
    check(f"{label}: our structs are v4 with the EVs, natures and DVs of before",
          gx.assert_v4_structs() and all(
              read(gx, gx.mon_addr(i) + 12, 16) == before[8 + i * S + 12:8 + i * S + 28] for i in range(n_own)), "")
    gx.close()


rng = random.Random(0x7607)
scenario("red", "red", rng)
scenario("gx", "gx", rng)
scenario("gx80", "gx80", rng)
scenario("hp_vs_70", "gx", rng, hp=True)
scenario("hp_vs_red", "red", rng, hp=True)
scenario("hp_vs_80", "gx80", rng, hp=True)

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
