#!/usr/bin/env python3
"""Regenerates the old-save fixture (fixtures/b54ff977.sav + .json).

The fixture is a save made by the build just BEFORE Batch 5 (commit b54ff977: English
only, no happiness, no clock). b5_old_save.py loads it with every newer build, so a
player's save must keep working whatever Batch 5 and later change.

How it is made (no committed ROM; the old build is rebuilt outside the repo):
  1. `git archive b54ff977` into $GX_OLD_ROMS (default $GX_WORKDIR/old-b54ff977), `make`.
  2. OLD DEBUG ROM (the only one that can build a rich state quickly): memory is edited
     through the game's own routines (AddPartyMon for the party and the box), then the
     in-game START > SAVE writes the .sav. The debug flag is cleared first: it is saved
     with the game and would make the save unlike a release one.
  3. OLD RELEASE ROM: CONTINUE on that save, one step, START > SAVE again. This is the
     fixture, written by the release build exactly as a player's would be.
  4. The expected values are read in the release ROM's RAM with the OLD .sym and stored
     in the JSON: raw byte regions (symbol, offset, bytes) so a newer build is compared
     byte for byte, plus a readable summary.

usage: GX_WORKDIR=/scratch python tools/gx/tests/save-compat/make_old_save.py --regenerate
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from harness import GX, REPO  # noqa: E402

COMMIT = "b54ff977"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
WORK = Path(os.environ["GX_WORKDIR"])
OLD = Path(os.environ.get("GX_OLD_ROMS") or WORK / f"old-{COMMIT}")


def build_old():
    if (OLD / "pokered.gbc").exists() and (OLD / "pokered_debug.gbc").exists():
        return
    OLD.mkdir(parents=True, exist_ok=True)
    tar = subprocess.Popen(["git", "-C", str(REPO), "archive", COMMIT], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(OLD)], stdin=tar.stdout, check=True)
    assert tar.wait() == 0
    subprocess.run(["make", "-j8"], cwd=OLD, check=True, stdout=subprocess.DEVNULL)


def charmap(src):
    table = {}
    for line in open(src / "constants/charmap.asm"):
        m = re.match(r'\s*charmap "(.)",\s*\$([0-9a-f]{2})\s', line)
        if m:
            table.setdefault(m.group(1), int(m.group(2), 16))
    return table


def main():
    build_old()
    chars = charmap(OLD)

    def enc(name):
        return [chars[c] for c in name] + [0x50] * (11 - len(name))

    def put(gx, sym, data, off=0):
        for i, b in enumerate(data):
            gx.w8(sym, b, off + i)

    # ------------------------------------------------ 1. old debug ROM: build the state
    gx = GX("mk_debug", debug=True, rom_dir=OLD, feature="save-compat")
    gx.boot_debug()
    C = gx.const
    gx.encounters = False
    def reset_party():
        gx.w8("wPartyCount", 0)
        gx.w8("wPartySpecies", 0xFF)

    def add_mon(species, level):
        gx.w8("wMonDataLocation", 0x40)  # player's party, no nickname prompt (debug ROM only)
        gx.w8("wCurPartySpecies", C(species))
        gx.w8("wCurEnemyLevel", level)
        gx.call("AddPartyMon")

    # the box: add to the party, then the game's own party -> box copy
    boxed = [("HAPPINY", 12), ("RHYPERIOR", 63), ("SNORLAX", 30)]
    gx.w8("wBoxCount", 0)
    gx.w8("wBoxSpecies", 0xFF)
    for species, level in boxed:
        reset_party()
        add_mon(species, level)
        gx.w8("wWhichPokemon", 0)
        gx.w8("wMoveMonType", C("PARTY_TO_BOX"))
        gx.call("MoveMon")
    reset_party()
    party = [("PIKACHU", 27), ("MUNCHLAX", 14), ("SALAMENCE", 55), ("GYARADOS", 33),
             ("ALAKAZAM", 41), ("MIME_JR", 9)]
    for species, level in party:
        add_mon(species, level)
    gx.w8("wMonDataLocation", 0)

    nicks = ["SPARKY", "BIG ZZZ", "DRAKE", "SPLASH", "ABRA CADA", "MIMI"]
    for i, n in enumerate(nicks):
        put(gx, "wPartyMonNicks", enc(n), i * 11)
    put(gx, "wPartyMonOT", enc("TRADER"), 11 * 2)  # a traded mon: another OT
    box_nicks = ["TINY", "ROCKY", "LAZY"]
    for i, n in enumerate(box_nicks):
        put(gx, "wBoxMonNicks", enc(n), i * 11)
    # non-default moves and PP (the species' level-up moves otherwise)
    moves = {0: ["THUNDERBOLT", "SURF", "QUICK_ATTACK", "THUNDER_WAVE"],
             2: ["DRAGON_CLAW", "FLY", "FLAMETHROWER", "EARTHQUAKE"],
             4: ["PSYCHIC_M", "RECOVER", "SHADOW_BALL"]}
    for slot, names in moves.items():
        base = gx.addr("wPartyMons") + slot * 44
        for j in range(4):
            gx.set_mem(base + 8 + j, C(names[j]) if j < len(names) else 0)
            gx.set_mem(base + 29 + j, 15 - j if j < len(names) else 0)
    # a hurt mon and a status
    gx.w16("wPartyMon4HP", 17)
    gx.w8("wPartyMon4Status", 0x04)  # poisoned
    # money, badges, options, play time
    put(gx, "wPlayerMoney", [0x12, 0x34, 0x56])
    gx.w8("wObtainedBadges", 0b00000101)  # Boulder + Thunder
    gx.w8("wOptions", 0x01 | 0x40)        # fast text, SET battle style
    gx.w8("wPlayTimeHours", 3)
    gx.w8("wPlayTimeMinutes", 27)
    gx.w8("wPlayTimeMaxed", 0)
    put(gx, "wPlayerName", enc("ASH"))
    put(gx, "wRivalName", enc("GARY"))
    # bag, PC items, TM case
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)
    for item, qty in [("POTION", 5), ("ANTIDOTE", 3), ("POKE_BALL", 12), ("REPEL", 2), ("BICYCLE", 1)]:
        gx.give_item(item, qty)
    for item in ("TM_THUNDERBOLT", "HM_SURF"):
        gx.give_machine(item)
    pc = [("SUPER_POTION", 4), ("ESCAPE_ROPE", 1), ("FULL_HEAL", 7)]
    gx.w8("wNumBoxItems", len(pc))
    for i, (item, qty) in enumerate(pc):
        put(gx, "wBoxItems", [C(item), qty], 2 * i)
    gx.w8("wBoxItems", 0xFF, 2 * len(pc))
    # events: two flags that are not set at a new game
    for ev in ("EVENT_FOLLOWED_OAK_INTO_LAB", "EVENT_BEAT_BROCK", "EVENT_GOT_POKEDEX", "EVENT_BEAT_ROUTE_3_TRAINER_0"):
        gx.set_event(ev)
    gx.set_bit("wStatusFlags6", C("BIT_DEBUG_MODE"), False)
    # position: Route 1, a few tiles in
    gx.walk("r5 u9")
    gx.settle(stable=20)
    gx.walk("u4")
    gx.settle(stable=20)
    assert gx.cur_map() == C("ROUTE_1"), gx.cur_map()
    assert gx.save_game("SAVE"), "stage 1 not saved"
    tmp_sav = WORK / "mk_stage1.sav"
    gx.stop_save(tmp_sav)
    gx.close()

    # ------------------------------------------------ 2. old release ROM: CONTINUE, step, save
    gx = GX("mk_release", debug=False, rom_dir=OLD, sav=tmp_sav, feature="save-compat")
    assert gx.continue_game(), "CONTINUE did not reach the overworld"
    gx.encounters = False
    assert gx.step("up"), "no step on the route"
    assert gx.pos() == (10, 28)  # the fixture stands just below a ledge
    gx.settle(stable=20)
    assert gx.save_game("SAVE"), "not saved"
    gx.snap("fixture_old_release")

    # ------------------------------------------------ 3. record the expected values (old .sym)
    def region(name, sym, length, skip=(), mode="exact"):
        data = [gx.mem(gx.addr(sym) + i) for i in range(length)]
        return {"name": name, "sym": sym, "mode": mode, "skip": list(skip), "bytes": data}

    # catch rate / happiness byte of each struct: the one a later build rewrites
    skip_party = [i * 44 + 7 for i in range(6)]
    skip_box = [i * 33 + 7 for i in range(20)]
    regions = [
        region("player name", "wPlayerName", 11),
        region("rival name", "wRivalName", 11),
        region("player id", "wPlayerID", 2),
        region("party count + species", "wPartyCount", 8),
        region("party structs", "wPartyMons", 6 * 44, skip_party),
        region("party OT names", "wPartyMonOT", 66),
        region("party nicknames", "wPartyMonNicks", 66),
        region("money", "wPlayerMoney", 3),
        region("badges", "wObtainedBadges", 1),
        region("options", "wOptions", 1),
        region("bag", "wNumBagItems", 42),
        region("PC items", "wNumBoxItems", 42),
        region("TM case", "wTMCaseFlags", 8),
        region("pokedex owned", "wPokedexOwned", 19, mode="superset"),
        region("pokedex seen", "wPokedexSeen", 19, mode="superset"),
        region("event flags", "wEventFlags", 320, mode="superset"),
        region("box count + species", "wBoxCount", 22),
        region("box structs", "wBoxMons", 20 * 33, skip_box),
        region("box OT names", "wBoxMonOT", 220),
        region("box nicknames", "wBoxMonNicks", 220),
    ]
    summary = {
        "built_from": COMMIT,
        "party": [(g, lvl) for g, lvl in party],
        "party nicknames": nicks,
        "box": boxed,
        "box nicknames": box_nicks,
        "money": 123456,
        "map": "ROUTE_1",
        "note": "struct byte 7 (MON_CATCH_RATE, later the happiness) is skipped by the test",
    }
    expected = {
        "summary": summary,
        "map": gx.cur_map(), "map_name": "ROUTE_1",
        "x": gx.r8("wXCoord"), "y": gx.r8("wYCoord"),
        "play_hours": gx.r8("wPlayTimeHours"), "play_minutes": gx.r8("wPlayTimeMinutes"),
        "regions": regions,
    }
    gx.stop_save(FIXTURES / f"{COMMIT}.sav")
    gx.close()
    (FIXTURES / f"{COMMIT}.json").write_text(json.dumps(expected, indent=1) + "\n")
    print("fixture written:", FIXTURES / f"{COMMIT}.sav", f"map={expected['map']} pos={expected['x']},{expected['y']}")


if __name__ == "__main__":
    if "--regenerate" not in sys.argv:  # run_tests.sh runs every script of the folder
        sys.exit(print("SKIP fixture generator, not a test: pass --regenerate to rebuild fixtures/"))
    FIXTURES.mkdir(parents=True, exist_ok=True)
    main()
