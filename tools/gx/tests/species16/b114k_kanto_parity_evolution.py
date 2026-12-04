"""11.4 (d), Kanto parity of evolutions, learnsets, the Tutor and the Reminder: one seeded session on the RELEASE ROM of the build before
this sub-step (lot11-int, `GX_BASE_DIR`, default /var/tmp/gx/114d/base: pokered.gbc and its .sym) and on this one gives the same log.
`Random` is a seeded LCG (the call from VBlank is a no-op). Both sessions run in parallel from the same v5 fixture. Logged:

  evolutions   Rare Candy: PIDGEY, BULBASAUR (learns), CATERPIE; happiness GOLBAT / PICHU / EEVEE by day and by night; stones (FIRE_STONE on EEVEE,
               THUNDER_STONE on PIKACHU, MOON_STONE on NIDORINA, METAL_COAT on SCYTHER, CABLE_LINK on KADABRA); TYROGUE by its three comparisons
               (TryEvolvingMon with the stats written); an EVERSTONE holder; B pressed during a Rare Candy evolution; a won battle (the evolution after it)
  tables       for every species: WriteMonMoves at level 30 (the learnset), the Move Reminder's list at level 45 knowing TACKLE, CanLearnTM for every TM and
               HM, CanLearnTutorMove for every tutor move
  per entry    the party's species list and structs (the nicknames apart: see below), the bag, the Pokédex bits, the money, RNG draws, the screen's text
One difference is expected and checked on its own: since 11.4 (d) a default nickname follows the species at an evolution (RenameEvolvedMon read the
header of the NEW species and never renamed, since 8.0). On the base build the nickname stays the old species' name, on this one it is the new one.
Skipped (exit 0) when the base build is missing.  usage: b114k_kanto_parity_evolution.py"""
import json
import os
import subprocess
import sys
import pathlib

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parents[1] / "happiness"))
BASE = pathlib.Path(os.environ.get("GX_BASE_DIR", "/var/tmp/gx/114d/base"))
FIXTURE = HERE.parents[1] / "save-compat/fixtures/v5_gx100_base"


def session(which, out):
    from harness import GX, PROMPT, REPO
    import evolution_tools as E
    import happiness_tools as H
    rom_dir = BASE if which == "base" else REPO
    g = GX(f"b114k_{which}", debug=False, rom_dir=rom_dir, sav=f"{FIXTURE}.sav", rtc=f"{FIXTURE}.rtc", feature="species16", video=False)
    g.encounters = False
    C = g.const
    log, nicks = [], []
    state = {"x": 0x1234567, "n": 0}
    rf, mem = g.pb.register_file, g.pb.memory
    timing_call = g.timing_random_caller()
    HADD, HSUB = g.addr("hRandomAdd"), g.addr("hRandomSub")

    def rnd_hook(_):
        sp = rf.SP
        ret = mem[sp] | mem[sp + 1] << 8
        rf.PC = ret
        rf.SP = sp + 2
        if timing_call(ret):
            return
        state["x"] = (state["x"] * 1103515245 + 12345) & 0x7FFFFFFF
        v = state["x"] >> 13
        mem[HADD], mem[HSUB], rf.A = v & 0xFF, (v >> 8) & 0xFF, v & 0xFF
        state["n"] += 1

    assert g.continue_game()
    g.settle(stable=20)
    g.pb.hook_register(0, g.sym["Random"][1], rnd_hook, None)
    g.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput", "DisplayBattleMenu")
    S = 44
    names = E.display_names(g)  # the French name of each species: the default nickname

    def blk(a, n):
        base = g.addr(a)
        return bytes(g.mem(base + i) for i in range(n)).hex()

    def snapshot(tag, slot=0):
        party = g.addr("wPartyMons")
        structs = "".join(bytes(g.mem(party + i * S + k) for k in range(S)).hex() for i in range(g.r8("wPartyCount")))
        log.append(["after", tag, blk("wPartySpecies", 8), structs, blk("wNumBagItems", 12), blk("wPlayerMoney", 3), blk("wPokedexOwned", 20),
                    blk("wPokedexSeen", 20), state["n"], g.r8("wCurMap")])
        sp = E.species_of(g, slot)
        nicks.append([tag, sp, bytes(g.mem(g.addr("wPartyMonNicks") + slot * 11 + k) for k in range(11)).hex(), bytes(E._name_bytes(names[sp])).hex()])

    P = g.addr("wPartyMons")

    def one(species, level, how, happy=0, hour=12, held=0, button="a", item=None, moves=("TACKLE",), stats=None, bug=False):
        """Party slot 1 becomes `species` at `level`; `how` is "candy", "item" (a stone of the bag), "direct" (TryEvolvingMon) or "battle"."""
        H.set_all_happy(g, 0)
        E.make_mon(g, 1, species, level - 1 if how in ("candy", "battle") else level, happy, list(moves))
        if how == "candy" and not bug:
            # the base build's Rare Candy teaches the level-up move of the species of the LAST party member (RedrawPartyMenu leaves its species in
            # wCurSpecies; fixed in 11.4 d): with the same species there, the two builds agree (the difference itself is `bugs`, below)
            E.make_mon(g, 5, species, level - 1, happy, list(moves))
        for k, byte in enumerate(E._name_bytes(names[species])):  # a default nickname: the species' French name
            g.w8("wPartyMonNicks", byte, 11 + k)
        g.set_mem(P + S + C("MON_ITEM"), held)
        E.at_time(g, hour)
        if how == "candy":
            E.use_item_on(g, "RARE_CANDY", 1, button=button)
        elif how == "item":
            E.use_item_on(g, item, 1)
        elif how == "direct":
            if stats:
                a = P + S
                for off, v in ((C("MON_ATK"), stats[0]), (C("MON_DEF"), stats[1])):
                    g.set_mem(a + off, v >> 8)
                    g.set_mem(a + off + 1, v & 0xFF)
            g.w8("wWhichPokemon", 1)
            g.w8("wCurItem", 0)
            g.w8("wForceEvolution", 0)
            g.call("TryEvolvingMon", max_frames=4000, button="a")
        elif how == "battle":
            H.set_exp(g, 1, E.exp_at(species, level) - 1)
            H.swap_party(g, 0, 1)
            H.start_wild(g, "RATTATA", 3)
            g.w8("wPartyGainExpFlags", 1)
            g.win_battle()
            g.settle(stable=30, button="a")
            H.swap_party(g, 0, 1)
        g.settle(stable=30, button="b")
        snapshot(f"{how}-{species}-{level}-{hour}-{happy}-{held}-{item}-{button}", 1)
        g.settle(stable=30, button="b")

    g.give_item("RARE_CANDY", 99)
    for it in ("FIRE_STONE", "THUNDER_STONE", "MOON_STONE", "METAL_COAT", "CABLE_LINK"):
        g.give_item(it, 5)
    snapshot("start")

    # ---- evolutions
    for species, level in (("PIDGEY", 18), ("BULBASAUR", 16), ("CATERPIE", 7), ("MAGIKARP", 20), ("ABRA", 16), ("WEEDLE", 7), ("MACHOP", 28)):
        one(species, level, "candy")
    for species, level, happy, hour in (("GOLBAT", 30, 230, 12), ("PICHU", 5, 230, 12), ("EEVEE", 20, 240, 12), ("EEVEE", 20, 240, 23), ("CLEFFA", 5, 150, 12)):
        one(species, level, "candy", happy=happy, hour=hour)
    for species, level, item in (("EEVEE", 20, "FIRE_STONE"), ("PIKACHU", 20, "THUNDER_STONE"), ("NIDORINA", 20, "MOON_STONE"),
                                 ("SCYTHER", 30, "METAL_COAT"), ("KADABRA", 30, "CABLE_LINK"), ("PIDGEY", 20, "FIRE_STONE"), ("PIKACHU", 20, "MOON_STONE")):
        one(species, level, "item", item=item)
    for atk, dfn in ((100, 90), (90, 100), (100, 100), (50, 60)):
        one("TYROGUE", 22, "direct", stats=(atk, dfn))
    one("TYROGUE", 15, "direct", stats=(100, 90))
    one("BULBASAUR", 16, "candy", held=C("EVERSTONE"))
    one("PIDGEY", 18, "candy", button="b")
    one("EEVEE", 20, "item", item="FIRE_STONE", held=C("EVERSTONE"))
    one("PIDGEY", 18, "battle")
    one("MAGNEMITE", 30, "battle")

    # ---- the one place where the builds differ besides the nicknames: the level-up move of a Rare Candy
    bugs = []
    for species, level, last in (("PICHU", 5, "PIDGEOT"), ("CATERPIE", 3, "PIKACHU")):
        E.make_mon(g, 1, species, level - 1, 0, ["TACKLE"])
        E.make_mon(g, 5, last, 40, 0, ["TACKLE"])
        E.use_item_on(g, "RARE_CANDY", 1)
        g.settle(stable=30, button="b")
        bugs.append([species, level, last, E.moves_of(g, 1)])
        g.settle(stable=30, button="b")

    # ---- the tables, species by species
    ids = [i for i in sorted(g.species) if g.species[i] and (REPO / f"data/pokemon/base_stats/{g.species[i].lower().replace('_', '')}.asm").exists()]
    buf = g.addr("wBuffer")
    tbank, taddr = g.sym["TechnicalMachines"]
    tms = [mem[tbank, taddr + i] if taddr >= 0x4000 else mem[taddr + i] for i in range(C("NUM_TM_HM"))]
    moves_out, tm_out, tutor_out, rem_out = [], [], [], []
    first, rows = C("FIRST_TUTOR_MOVE"), C("NUM_TUTOR_ROWS")
    for sid in ids:
        g.w8("wCurPartySpecies", sid)
        for i in range(4):
            g.set_mem(buf + i, 0)
        g.w8("wCurEnemyLevel", 30)
        g.w8("wLearningMovesFromDayCare", 0)
        g.w8("wMonDataLocation", 0)
        g.w16("wPredefHL", 0)
        g.w16("wPredefDE", buf)
        g.w16("wPredefBC", 0)
        g.call("WriteMonMoves")
        moves_out.append([sid, bytes(g.mem(buf + i) for i in range(4)).hex()])
        g.w8("wCurPartySpecies", sid)
        bits = ""
        for mv in tms:
            g.w8("wMoveNum", mv)
            bits += str(g.call("CanLearnTM")["C"])
        tm_out.append([sid, bits])
        bits = ""
        for k in range(rows):
            g.w8("wMoveNum", first + k)
            bits += str(g.call("CanLearnTM")["C"])
        tutor_out.append([sid, bits])
        g.w8("wCurPartySpecies", 0)
    g.settle(stable=30, button="b")
    for sid in ids[::3]:
        E.make_mon(g, 0, g.species[sid], 45, 0, ["TACKLE"])
        g.w8("wCurPartySpecies", sid)
        g.w8("wWhichPokemon", 0)
        g.call("MoveReminderBuildList")
        rem_out.append([sid, blk("wBuffer", 30)])
    log.append(["moves", moves_out])
    log.append(["tm", tm_out])
    log.append(["tutor", tutor_out])
    log.append(["reminder", rem_out])
    log.append(["rng", state["n"]])
    g.close()
    pathlib.Path(out).write_text(json.dumps({"log": log, "nicks": nicks, "bugs": bugs}))
    print(which, "entries", len(log), "rng calls", state["n"])


if len(sys.argv) > 1 and sys.argv[1] == "run":
    session(sys.argv[2], sys.argv[3])
    sys.exit(0)

if not (BASE / "pokered.gbc").exists():
    print(f"SKIP: no base release build in {BASE}")
    sys.exit(0)
work = pathlib.Path(os.environ.get("GX_WORKDIR", "/tmp"))
outs = {w: work / f"b114k_{w}.json" for w in ("base", "branch")}
procs = {w: subprocess.Popen([sys.executable, str(HERE), "run", w, str(outs[w])]) for w in outs}
rc = {w: p.wait() for w, p in procs.items()}
if any(rc.values()):
    print(f"FAIL a session failed: {rc}")
    sys.exit(1)
da, db = (json.loads(outs[w].read_text()) for w in ("base", "branch"))
a, b = da["log"], db["log"]
bad = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
ok = len(a) == len(b) and not bad
afters = sum(1 for e in a if e[0] == "after")
print(("OK  " if ok else "FAIL") + f" Kanto parity of evolutions, learnsets, TMs, tutors and the Reminder: the two logs are equal ({len(a)} entries, {afters} snapshots)"
      + ("" if not bad else f": first difference at {bad[0]}: {str(a[bad[0]])[:200]} / {str(b[bad[0]])[:200]}"))
na, nb = da["nicks"], db["nicks"]
# the nickname field is the one thing the two builds do not share: this build gives a default nickname the new species' name
# (the written stats of the TYROGUE cases make Hitmonchan evolve once more, by its EQ entry: the second evolution keeps the first rename,
# a quirk of walking the rest of the row that both builds share and no real Pokémon reaches)
names_ok = all(y[2][:len(y[3])] == y[3] for y in nb if not y[0].startswith("direct-TYROGUE-22"))
check_base = [x for x in na if x[2][:len(x[3])] != x[3]]
print(("OK  " if len(na) == len(nb) and names_ok else "FAIL") + f" this build: every default nickname is the French name of the species it has now ({len(nb)} snapshots)")
ok2 = len(na) == len(nb) and len(check_base) >= 15 and names_ok
print(("OK  " if len(check_base) >= 15 else "FAIL") + f" the base build kept the old species' name as the nickname of {len(check_base)} evolved Pokémon (the bug of 8.0 fixed here)")
ba, bb = da["bugs"], db["bugs"]
# base: PICHU 4 -> 5 learns SAND_ATTACK (PIDGEOT's, the last party member's species); this build learns what PICHU learns at 5: nothing
ok3 = ba[0][3] == ["TACKLE", "SAND_ATTACK"] and bb[0][3] == ["TACKLE"] and bb[1][3] == ba[1][3]
print(("OK  " if ok3 else "FAIL") + f" Rare Candy: the base build teaches the move of the LAST party member's species ({ba}), this build the candied one's ({bb})")
sys.exit(0 if ok and ok2 and ok3 else 1)
