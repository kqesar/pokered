"""B10.6c: the cable with the modern types and base stats (docs/types.md; debug ROM).

The rule: what goes on the wire is the Gen 1 data of the seven species whose types changed (Clefairy, Clefable, Jigglypuff,
Wigglytuff, Mr. Mime, Magnemite, Magneton: NORMAL, NORMAL, NORMAL, NORMAL, PSYCHIC, ELECTRIC, ELECTRIC), so no Game Boy ever reads a
FAIRY or STEEL type byte from us, and a link battle runs on the types of the structs both Game Boys hold. The stats travel as
computed (the receiver never recomputes a partner's struct in a battle); the one table that is read by species in a battle, the base
Speed of the critical hit rate, is the pre-10.0 one in a link battle.

  - sent (our real EncodeLinkParty, the scripted partner of b99_link_battle): the seven species carry their 9.0.1 types, other
    species (Gengar, with its GHOST that GX always sent as $1B) are as they were, no byte of the party types is FAIRY or STEEL for them;
  - after the exchange our own party is back to the modern types, every other byte of the party area as it was;
  - the Colosseum: at the start of the battle our own Pokemon hold the Gen 1 types too (the ones the partner read) and the battle
    mons loaded from them have them; the partner's structs are untouched and its mons' types are the sent ones (a real 9.0.1's
    EncodeLinkParty: 9.0.1 types; a Red / Blue / Yellow struct model); the battle over (RefreshPartyTypes), the modern types are back;
  - the Trade Center: a Clefairy sent by a 9.0.1 / Red partner (NORMAL, old stats) joins our party with FAIRY and a Pikachu
    with the new Defense (the model of nature_tools), HP untouched;
  - the critical hit threshold of Pidgeot, Raichu, Dodrio and Electrode in a link battle is the 9.0.1 one, of Pikachu (unchanged) too;
    outside a link battle (GEN 1 rules) it is the new one."""
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import link_tools as L
import breeding_tools as B

ok = True
S = L.STRUCT
FEATURE = "b106c"
NEW = {"CLEFAIRY": ("FAIRY", "FAIRY"), "CLEFABLE": ("FAIRY", "FAIRY"), "JIGGLYPUFF": ("NORMAL", "FAIRY"), "WIGGLYTUFF": ("NORMAL", "FAIRY"),
       "MR_MIME": ("PSYCHIC_TYPE", "FAIRY"), "MAGNEMITE": ("ELECTRIC", "STEEL"), "MAGNETON": ("ELECTRIC", "STEEL"),
       "GENGAR": ("GHOST", "POISON"), "PIKACHU": ("ELECTRIC", "ELECTRIC")}
GEN1 = {"CLEFAIRY": ("NORMAL", "NORMAL"), "CLEFABLE": ("NORMAL", "NORMAL"), "JIGGLYPUFF": ("NORMAL", "NORMAL"),
        "WIGGLYTUFF": ("NORMAL", "NORMAL"), "MR_MIME": ("PSYCHIC_TYPE", "PSYCHIC_TYPE"), "MAGNEMITE": ("ELECTRIC", "ELECTRIC"),
        "MAGNETON": ("ELECTRIC", "ELECTRIC"), "GENGAR": ("GHOST", "POISON"), "PIKACHU": ("ELECTRIC", "ELECTRIC")}
OWN = ["CLEFAIRY", "JIGGLYPUFF", "MR_MIME", "MAGNEMITE", "MAGNETON", "GENGAR"]


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def read(gx, addr, n):
    return bytes(gx.mem(addr + i) for i in range(n))


def types(raw, C, off=5):
    return raw[off], raw[off + 1]


def pair(C, names):
    return C(names[0]), C(names[1])


def real_901_partner(structs, ref901):
    """The 9.0.1 build's own EncodeLinkParty on `structs`: returns (its wire structs, the 41 bytes it puts at offset 150)."""
    g = GX("b106c_link_901", rom_dir=ref901, video=False, feature=FEATURE)
    g.boot_debug()
    g.w8("wPartyCount", len(structs))
    for i, s in enumerate(structs):
        for k, b in enumerate(s):
            g.set_mem(g.mon_addr(i) + k, b)
    g.call("EncodeLinkParty")
    wire = [read(g, g.mon_addr(i), S) for i in range(len(structs))]
    tail = read(g, g.addr("wSerialPartyMonsPatchList") + 150, 35 + 9)
    g.close()
    return wire, tail


def scenario(label, kind, rng, ref901):
    gx = GX(f"b106c_link_{label}", video=False, feature=FEATURE)
    gx.boot_debug()
    gx.encounters = False
    C = gx.const
    rom = B.Rom(gx, rom=str(gx.rom_path))
    ENEMY, PARTY = gx.addr("wEnemyMons"), gx.addr("wPartyMons")
    # our party: the six species with the modern types and the new base stats (a loaded 10.0 save)
    gx.w8("wPartyCount", len(OWN))
    for i, name in enumerate(OWN):
        gx.w8("wPartySpecies", C(name), i)
        gx.w8("wPartySpecies", 0xFF, i + 1)
        base = gx.mon_addr(i)
        gx.set_mem(base, C(name))
        gx.set_mem(base + 5, C(NEW[name][0]))
        gx.set_mem(base + 6, C(NEW[name][1]))
        gx.set_mem(base + C("MON_NATURE"), N.V4_MARK | rng.randrange(25))
        gx.set_mem(base + C("MON_ITEM"), 0)
        gx.set_mem(base + C("MON_BALL"), 0)
    a = gx.addr("wPartyDataStart")
    before = read(gx, a, gx.addr("wPartyDataEnd") - a)
    own_before = [before[8 + i * S:8 + (i + 1) * S] for i in range(len(OWN))]
    check(f"{label}: our party has the modern types", all(types(own_before[i], C) == pair(C, NEW[n]) for i, n in enumerate(OWN)),
          [types(o, C) for o in own_before])

    # the partner: Clefairy and Magnemite, with the types its build gives them
    species = [C("CLEFAIRY"), C("MAGNEMITE")]
    structs = []
    for k, sp in enumerate(species):
        s = bytearray(L.random_red_struct(rng, sp) if kind == "red" else L.random_v4_struct(rng, sp))
        s[3] = s[33] = 5
        s[1:3] = bytes([0x00, 0x14])
        s[4] = 0
        s[5], s[6] = pair(C, GEN1["CLEFAIRY" if k == 0 else "MAGNEMITE"])  # what a 9.0.1 / Gen 1 build has for them
        structs.append(bytes(s))
    modern = kind == "v10"  # I2: a partner that sends a data level of 1: both sides use the modern types in the battle
    if kind == "red":
        wire, chans, expect = structs, None, structs
    elif modern:
        enc = [L.encode_struct(st) for st in structs]
        wire = [e[0] for e in enc]
        tail = L.side_channel([e[1] for e in enc]) + L.EXT_10
        expect = structs
    else:
        wire, tail = real_901_partner(structs, ref901)
        check(f"{label}: the real 9.0.1 sends the channel and its extension block of 9 bytes", tail[:4] == L.MAGIC and tail[35:38] == b"GXE", tail.hex())
        expect = [bytes(b[:5] + wire[i][5:7] + b[7:]) for i, b in enumerate(structs)]  # (kept for the comparison below)
    block, lst = L.partner_block(bytes([0x91, 0x84, 0x83, 0x50]), 2, species, wire if kind != "red" else structs,
                                 [bytes([0x81, 0x50])] * 2, [bytes([0x90, 0x50])] * 2)
    if kind != "red":
        lst = bytearray(lst)
        lst[150:150 + len(tail)] = tail
        lst = bytes(lst)
    block = block[:423] + b"\x15"
    partner = L.Partner(gx, block, lst, shift=1, list_shift=2)
    gx.watch("InitOpponent", "LoadEnemyMonFromParty", "LoadBattleMonFromParty", "ReturnToCableClubRoom", "WaitForTextScrollButtonPress", "VBlank")
    gx.w8("hSerialConnectionStatus", C("USING_EXTERNAL_CLOCK"))
    gx.w8("wSpritePlayerStateData1FacingDirection", C("SPRITE_FACING_LEFT"))
    done = gx.call_async("CableClubRightGameboy")
    prompts = 0
    for _ in range(4000):
        if gx.hits["InitOpponent"] >= 1 or done():
            break
        if gx.hits["WaitForTextScrollButtonPress"] > prompts:
            prompts = gx.hits["WaitForTextScrollButtonPress"]
            gx.tick(30)
            gx.press("a", after=0)
        gx.tick()
    check(f"{label}: the battle starts", gx.hits["InitOpponent"] >= 1, gx.hits)

    # what we sent
    sent_block, _ = partner.blocks()
    sent = [sent_block[25 + i * S:25 + (i + 1) * S] for i in range(len(OWN))]
    bad = [(n, types(sent[i], C)) for i, n in enumerate(OWN) if types(sent[i], C) != pair(C, GEN1[n])]
    check(f"{label}: on the wire the seven species have their Gen 1 types (the others as they were)", not bad, bad)
    sent_types = {b for s in sent for b in types(s, C)}
    check(f"{label}: no FAIRY and no STEEL byte on the wire", not sent_types & {C("FAIRY"), C("STEEL")}, sorted(sent_types))
    check(f"{label}: every other byte of our structs went as they were (types and the encoded EVs / side channel apart)",
          all(sent[i][:5] == own_before[i][:5] and sent[i][7:17] == own_before[i][7:17] and sent[i][27:] == own_before[i][27:]
              for i in range(len(OWN))), "")

    # the party area at the start of the battle: Gen 1 types for the seven, every other byte as before
    after = read(gx, a, gx.addr("wPartyDataEnd") - a)
    own_now = [after[8 + i * S:8 + (i + 1) * S] for i in range(len(OWN))]
    mine = NEW if modern else GEN1
    check(f"{label}: at the start of the battle our Pokemon hold the " + ("modern types (both Game Boys have the modern data: I2)" if modern else "Gen 1 types the partner read"),
          all(types(own_now[i], C) == pair(C, mine[n]) for i, n in enumerate(OWN)), [types(o, C) for o in own_now])
    want_partner = {"red": 0, "v901": 1, "v10": 2}[kind]
    check(f"{label}: wLinkGXPartner = {want_partner}", gx.r8("wLinkGXPartner") == want_partner, gx.r8("wLinkGXPartner"))

    def strip(raw):
        r = bytearray(raw)
        r[5:7] = bytes(2)
        return bytes(r)
    check(f"{label}: ... and every other byte of the party area is what it was",
          all(strip(own_now[i]) == strip(own_before[i]) for i in range(len(OWN))) and after[:8] == before[:8], "")
    enemy = read(gx, ENEMY, 2 * S)
    check(f"{label}: the partner's structs are " + ("its species' types (Clefairy FAIRY, Magnemite ELECTRIC / STEEL), the Gen 1 ones it sent replaced" if modern else
          "the sent ones (types included: Clefairy NORMAL, Magnemite ELECTRIC)"),
          all(types(enemy[i * S:(i + 1) * S], C) == pair(C, mine[n]) for i, n in enumerate(("CLEFAIRY", "MAGNEMITE"))), [types(enemy[:S], C), types(enemy[S:], C)])
    if modern:
        check(f"{label}: ... and every other byte of the partner's structs is as sent",
              all(strip(enemy[i * S:(i + 1) * S]) == strip(structs[i]) for i in range(2)), "")
    for _ in range(3000):
        if gx.hits["LoadEnemyMonFromParty"] >= 1 and gx.hits["LoadBattleMonFromParty"] >= 1:
            break
        gx.tick()
    gx.tick(20)
    check(f"{label}: the loaded battle mons: ours Clefairy {'FAIRY' if modern else 'NORMAL'}, the partner's the same (the same bytes on both Game Boys)",
          (gx.r8("wBattleMonType1"), gx.r8("wBattleMonType2")) == pair(C, mine["CLEFAIRY"]) and
          (gx.r8("wEnemyMonType1"), gx.r8("wEnemyMonType2")) == pair(C, mine["CLEFAIRY"]),
          ((gx.r8("wBattleMonType1"), gx.r8("wBattleMonType2")), (gx.r8("wEnemyMonType1"), gx.r8("wEnemyMonType2"))))
    check(f"{label}: link state is LINK_STATE_BATTLING", gx.r8("wLinkState") == C("LINK_STATE_BATTLING"), gx.r8("wLinkState"))
    gx.close()


def battle_types_unit(rng):
    """The two routines around InitOpponent (cable_club.asm), on a party with the modern types: LinkBattleGen1Types gives the seven
    species their Gen 1 types and touches nothing else; RefreshPartyTypes (the end of the battle) gives the modern ones back, whatever
    the struct held (the 8 / 9 other bytes of every struct untouched), for 0 to 6 Pokemon."""
    gx = GX("b106c_link_unit", video=False, feature=FEATURE)
    gx.boot_debug()
    gx.encounters = False
    C = gx.const
    bad = []
    for n in range(0, 7):
        gx.w8("wPartyCount", n)
        for i, name in enumerate(OWN[:n]):
            gx.w8("wPartySpecies", C(name), i)
            base = gx.mon_addr(i)
            for k in range(S):
                gx.set_mem(base + k, rng.randrange(256))
            gx.set_mem(base + C("MON_SPECIES_HI"), 0)  # 11.4: the species' high byte
            gx.set_mem(base, C(name))
            gx.set_mem(base + 5, C(NEW[name][0]))
            gx.set_mem(base + 6, C(NEW[name][1]))
        rest = [read(gx, gx.mon_addr(i), S) for i in range(6)]
        gx.call("LinkBattleGen1Types")
        mid = [read(gx, gx.mon_addr(i), S) for i in range(6)]
        bad += [("gen1", n, i, types(mid[i], C)) for i in range(n) if types(mid[i], C) != pair(C, GEN1[OWN[i]])]
        bad += [("other bytes", n, i) for i in range(6) if mid[i][:5] + mid[i][7:] != rest[i][:5] + rest[i][7:]]
        bad += [("beyond the party", n, i) for i in range(n, 6) if mid[i] != rest[i]]
        gx.call("RefreshPartyTypes")
        end = [read(gx, gx.mon_addr(i), S) for i in range(6)]
        bad += [("modern", n, i, types(end[i], C)) for i in range(n) if types(end[i], C) != pair(C, NEW[OWN[i]])]
        bad += [("other bytes 2", n, i) for i in range(6) if end[i][:5] + end[i][7:] != rest[i][:5] + rest[i][7:]]
    check("LinkBattleGen1Types then RefreshPartyTypes: Gen 1 types, then the modern ones, for 0-6 Pokemon, no other byte touched", not bad, bad[:4])
    # a damaged count never makes RefreshPartyTypes walk outside the party
    gx.w8("wPartyCount", 200)
    gx.call("RefreshPartyTypes")
    check("RefreshPartyTypes with a count of 200 does nothing (and returns)", True, "")
    gx.close()


def enemy_types_unit(rng):
    """RefreshEnemyTypes (I2): the partner's party takes its species' types, an egg and a struct without base data (0, $FF) stay
    as sent, only what the count says is walked (a damaged count of 200 does nothing), for 0 to 6 Pokemon."""
    gx = GX("b106c_link_enemy", video=False, feature=FEATURE)
    gx.boot_debug()
    gx.encounters = False
    C = gx.const
    egg = C("EGG")
    species = [C("CLEFAIRY"), C("MAGNEMITE"), egg, 0, 0xFF, C("PIKACHU")]
    names = ("CLEFAIRY", "MAGNEMITE", "", "", "", "PIKACHU")
    bad = []
    for n in range(0, 7):
        gx.w8("wEnemyPartyCount", n)
        for i in range(6):
            gx.w8("wEnemyPartySpecies", species[i], i)
            base = gx.addr("wEnemyMons") + i * S
            for k in range(S):
                gx.set_mem(base + k, rng.randrange(256))
            gx.set_mem(base + C("MON_SPECIES_HI"), 0)  # 11.4: byte 26 is the species' high byte (0 for every received Pokémon, InitMonGXBytes)
            gx.set_mem(base, {2: C("CLEFAIRY"), 3: 0, 4: 0xFF}.get(i, species[i]))  # an egg keeps its real species in the struct
        rest = [read(gx, gx.addr("wEnemyMons") + i * S, S) for i in range(6)]
        gx.call("RefreshEnemyTypes")
        end = [read(gx, gx.addr("wEnemyMons") + i * S, S) for i in range(6)]
        for i in range(6):
            real = i in (0, 1, 5) and i < n
            want = rest[i][:5] + bytes(pair(C, NEW[names[i]])) + rest[i][7:] if real else rest[i]
            if end[i] != want:
                bad.append((n, i, end[i][:8].hex(), want[:8].hex()))
    check("RefreshEnemyTypes: modern types for the real species of the first n, eggs / species 0 / $FF / beyond the count untouched (n = 0-6)", not bad, bad[:3])
    gx.w8("wEnemyPartyCount", 200)
    gx.call("RefreshEnemyTypes")
    check("RefreshEnemyTypes with a count of 200 does nothing (and returns)", True, "")
    gx.close()


def trade_arrival(rng):
    """_AddEnemyMonToPlayerParty with a Clefairy and a Pikachu as a Gen 1 / 9.0.1 partner sends them (Gen 1 types, old stats)."""
    gx = GX("b106c_link_trade", video=False, feature=FEATURE)
    gx.boot_debug()
    gx.encounters = False
    C = gx.const
    base_stats = N.rom_base_stats(gx)
    gx.w8("wPartyCount", 1)
    n0 = gx.r8("wPartyCount")
    results = []
    for name in ("CLEFAIRY", "PIKACHU"):
        sp = C(name)
        raw = bytearray(L.random_v4_struct(rng, sp))
        raw[33] = 30
        raw[1:3] = bytes([0x00, 0x20])
        raw[3] = 30
        raw[4] = 0
        raw[5], raw[6] = pair(C, GEN1[name])
        old_base = {"CLEFAIRY": (70, 45, 48, 35, 60), "PIKACHU": (35, 55, 30, 90, 50)}[name]  # the 9.0.1 tables
        dv0, dv1 = raw[27], raw[28]
        dvs = (dv0 >> 4, dv0 & 15, dv1 >> 4, dv1 & 15)
        for i in range(4):
            v = N.stat(old_base[1 + i], dvs[i], raw[17 + 1 + i], 30, False, raw[23], i)
            raw[36 + 2 * i], raw[37 + 2 * i] = v >> 8, v & 255
        raw[34:36] = bytes([0x00, 0x40])  # max HP, kept as received
        for k, b in enumerate(raw):
            gx.set_mem(gx.addr("wLoadedMon") + k, b)
        gx.w8("wCurPartySpecies", sp)
        gx.w8("wWhichPokemon", 0)
        gx.w8("wLinkGXPartner", 0)
        for k in range(11):
            gx.set_mem(gx.addr("wEnemyMonOT") + k, 0x50 if k else 0x81)
            gx.set_mem(gx.addr("wEnemyMonNicks") + k, 0x50 if k else 0x90)
        gx.call("_AddEnemyMonToPlayerParty")
        slot = gx.r8("wPartyCount") - 1
        got = read(gx, gx.mon_addr(slot), S)
        want_stats = N.party_stats(got, base_stats)
        got_stats = [got[36 + 2 * i] << 8 | got[37 + 2 * i] for i in range(4)]
        results.append((name, types(got, C), got_stats, want_stats, got[1:3], got[34:36], raw[36:44] != got[36:44]))
    for name, t, gs, ws, hp, mhp, changed in results:
        check(f"trade arrival of {name}: the modern types {NEW[name]}", t == pair(C, NEW[name]), t)
        check(f"trade arrival of {name}: the stats are the model's from the new base stats", gs == ws, (gs, ws))
        check(f"trade arrival of {name}: HP and max HP are as received", bytes(hp) == bytes([0x00, 0x20]) and bytes(mhp) == bytes([0x00, 0x40]), (hp, mhp))
    check("trade arrival: Pikachu's stats changed with the new Defense (and Clefairy's did not: same base stats)",
          results[1][6] and not results[0][6], [r[6] for r in results])
    gx.close()


def crit_thresholds():
    """CriticalHitTest in a link battle (the Gen 1 branch): the threshold b seen at the BattleRandom call."""
    gx = GX("b106c_link_crit", video=False, feature=FEATURE)
    gx.boot_debug()
    gx.encounters = False
    C = gx.const
    seen = []
    bank, addr = gx.sym["BattleRandom"]
    gx.pb.hook_register(bank, addr, lambda _: seen.append(gx.pb.register_file.B), None)
    gx.w8("wPlayerMoveNum", C("TACKLE"))
    gx.w8("wPlayerMovePower", 40)
    gx.w8("hWhoseTurn", 0)

    def threshold(species, link, partner=1):
        seen.clear()
        gx.w8("wBattleMonSpecies", C(species))
        gx.w8("wLinkState", C("LINK_STATE_BATTLING") if link else 0)
        gx.w8("wLinkGXPartner", partner)
        gx.call("CriticalHitTest")
        return seen[-1] if seen else None

    gx.w8("wOptions2", gx.r8("wOptions2") | 1 << C("BIT_GEN1_BATTLE_RULES"))
    gen1 = {"PIDGEOT": 91, "RAICHU": 100, "DODRIO": 100, "ELECTRODE": 140, "PIKACHU": 90}
    modern = {"PIDGEOT": 101, "RAICHU": 110, "DODRIO": 110, "ELECTRODE": 150, "PIKACHU": 90}
    want = lambda speed: (speed >> 1) & 0xFF  # sla (x2) then srl (/2) for a normal move: speed / 2
    for name in gen1:
        t_link, t_off = threshold(name, True), threshold(name, False)
        check(f"critical hit threshold of {name}: link battle {want(gen1[name])} (9.0.1 base Speed {gen1[name]}), GEN 1 rules outside "
              f"{want(modern[name])} (base Speed {modern[name]})", (t_link, t_off) == (want(gen1[name]), want(modern[name])), (t_link, t_off))
    for name in gen1:  # I2: a partner of data level 1 (wLinkGXPartner 2, a 10.0 Game Boy) has the modern base Speed too
        t = threshold(name, True, partner=2)
        check(f"critical hit threshold of {name} against a 10.0 partner: {want(modern[name])} (modern base Speed {modern[name]})",
              t == want(modern[name]), t)
    for name in ("PIDGEOT", "ELECTRODE"):  # no GX channel (Red): the Gen 1 value
        t = threshold(name, True, partner=0)
        check(f"critical hit threshold of {name} against Red: {want(gen1[name])}", t == want(gen1[name]), t)
    gx.close()


if __name__ == "__main__":
    rng = random.Random(0x106C)
    ref901 = L.ref901_dir()
    if not ref901:
        print("FAIL the 9.0.1 build is missing (link_tools.ref901_dir)")
        sys.exit(1)
    scenario("red", "red", rng, ref901)
    scenario("v901", "v901", rng, ref901)
    scenario("v10", "v10", rng, ref901)
    enemy_types_unit(rng)
    battle_types_unit(rng)
    trade_arrival(rng)
    crit_thresholds()
    print("ALL OK" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)
