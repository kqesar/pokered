#!/usr/bin/env python3
"""Regenerates the version 2 save fixture (fixtures/v2_205ed4d4.sav + .json).

The fixture is a save written by the RELEASE build of commit 205ed4d4, the last one before
Batch 6.3 (save version 2: happiness, French nicknames, no SRAM extension block).
b63_v3_migration.py loads it with every newer build, so a player's version 2 save must keep
working whatever the later batches change.

How it is made (no committed ROM; the old build is rebuilt outside the repo, like
make_old_save.py does for b54ff977):
  1. `git archive 205ed4d4` into $GX_OLD_ROMS (default $GX_WORKDIR/old-205ed4d4), `make`.
  2. OLD DEBUG ROM: party, box, day care mon, bag and money are written through the game's
     own routines or plain memory writes, then START > SAUVER writes the .sav. The debug
     flag is cleared first (it is saved with the game).
  3. OLD RELEASE ROM: CONTINUE on that save (the clock is asked: the default answer), one
     step, START > SAUVER again. That is the fixture.
  4. The expected values (raw byte regions read with the OLD .sym, plus a summary) go to the
     JSON.
The party holds a Bulbasaur nicknamed "BULBASAUR": in a version 2 save that is a name the
player typed, and the migration to version 3 must not turn it into BULBIZARRE.

usage: GX_WORKDIR=/scratch python tools/gx/tests/save-compat/make_v2_save.py --regenerate
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from harness import GX, REPO  # noqa: E402

COMMIT = "205ed4d4"
RELEASE_SHA1 = None  # if set (make_delivered_save.py): the rebuilt release ROM must have this SHA1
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


def check_release_rom():
    if RELEASE_SHA1:
        import hashlib
        got = hashlib.sha1((OLD / "pokered.gbc").read_bytes()).hexdigest()
        assert got == RELEASE_SHA1, f"the rebuilt release ROM of {COMMIT} is {got}, not the delivered {RELEASE_SHA1}"


def charmap(src):
    table = {}
    for line in open(src / "constants/charmap.asm"):
        m = re.match(r'\s*charmap "(.)",\s*\$([0-9a-f]{2})\s', line)
        if m:
            table.setdefault(m.group(1), int(m.group(2), 16))
    return table


def main():
    build_old()
    check_release_rom()
    chars = charmap(OLD)

    def enc(name):
        return [chars[c] for c in name] + [0x50] * (11 - len(name))

    def put(gx, sym, data, off=0):
        for i, b in enumerate(data):
            gx.w8(sym, b, off + i)

    gx = GX("mk2_debug", debug=True, rom_dir=OLD, feature="save-compat")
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

    boxed = [("HAPPINY", 12), ("SNORLAX", 30)]
    gx.w8("wBoxCount", 0)
    gx.w8("wBoxSpecies", 0xFF)
    for species, level in boxed:
        reset_party()
        add_mon(species, level)
        gx.w8("wWhichPokemon", 0)
        gx.w8("wMoveMonType", C("PARTY_TO_BOX"))
        gx.call("MoveMon")
    reset_party()
    party = [("PIKACHU", 27), ("BULBASAUR", 16), ("SALAMENCE", 55), ("MIME_JR", 9)]
    for species, level in party:
        add_mon(species, level)
    gx.w8("wMonDataLocation", 0)

    nicks = ["SPARKY", "BULBASAUR", "DRAKE", "MIMI"]  # slot 1: the species' own English name
    for i, n in enumerate(nicks):
        put(gx, "wPartyMonNicks", enc(n), i * 11)
    put(gx, "wPartyMonOT", enc("TRADER"), 11 * 2)
    box_nicks = ["TINY", "SNORLAX"]  # box slot 1: the same
    for i, n in enumerate(box_nicks):
        put(gx, "wBoxMonNicks", enc(n), i * 11)
    # Batch 5 happiness, not the default 70: the migration must leave it alone
    happy = [200, 133, 31, 255]
    for i, h in enumerate(happy):
        gx.w8("wPartyMon1Happiness", h, i * 44)
    box_happy = [90, 12]
    for i, h in enumerate(box_happy):
        gx.w8("wBoxMon1Happiness", h, i * 33)
    # the Day Care: a Pikachu-like struct copied from the party, its own name and OT
    gx.w8("wDayCareInUse", 1)
    put(gx, "wDayCareMonName", enc("GRANDPA"))
    put(gx, "wDayCareMonOT", enc("OLDMAN"))
    for k in range(33):
        gx.set_mem(gx.addr("wDayCareMon") + k, gx.mem(gx.addr("wPartyMon1") + k))
    gx.w8("wDayCareMonHappiness", 77)
    put(gx, "wPlayerMoney", [0x04, 0x56, 0x78])
    gx.w8("wObtainedBadges", 0b00000011)
    gx.w8("wOptions", 0x01 | 0x40)
    put(gx, "wPlayerName", enc("ASH"))
    put(gx, "wRivalName", enc("GARY"))
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)
    for item, qty in [("POTION", 5), ("POKE_BALL", 12), ("REPEL", 2)]:
        gx.give_item(item, qty)
    gx.set_bit("wStatusFlags6", C("BIT_DEBUG_MODE"), False)
    gx.settle(stable=20)
    assert gx.save_game("SAUVER"), "stage 1 not saved"
    tmp_sav = WORK / "mk2_stage1.sav"
    gx.stop_save(tmp_sav)
    gx.close()

    gx = GX("mk2_release", debug=False, rom_dir=OLD, sav=tmp_sav, feature="save-compat")
    assert gx.continue_game(), "CONTINUE did not reach the overworld"
    gx.encounters = False
    gx.settle(stable=20)
    assert gx.save_game("SAUVER"), "not saved"
    gx.snap("fixture_v2_release")
    assert gx.r8("wGXSaveVersion") & 0x7F == 2, gx.r8("wGXSaveVersion")

    def region(name, sym, length):
        return {"name": name, "sym": sym, "mode": "exact", "skip": [],
                "bytes": [gx.mem(gx.addr(sym) + i) for i in range(length)]}

    regions = [
        region("player name", "wPlayerName", 11),
        region("rival name", "wRivalName", 11),
        region("player id", "wPlayerID", 2),
        region("party count + species", "wPartyCount", 6),
        region("party structs", "wPartyMons", 4 * 44),
        region("party OT names", "wPartyMonOT", 44),
        region("party nicknames", "wPartyMonNicks", 44),
        region("money", "wPlayerMoney", 3),
        region("badges", "wObtainedBadges", 1),
        region("options", "wOptions", 1),
        region("bag", "wNumBagItems", 8),
        region("box count + species", "wBoxCount", 4),
        region("box structs", "wBoxMons", 2 * 33),
        region("box OT names", "wBoxMonOT", 22),
        region("box nicknames", "wBoxMonNicks", 22),
        region("day care", "wDayCareInUse", 56),
    ]
    expected = {
        "summary": {"built_from": COMMIT, "party": party, "party nicknames": nicks, "box": boxed,
                    "box nicknames": box_nicks, "party happiness": happy, "box happiness": box_happy,
                    "day care": "GRANDPA / OLDMAN, happiness 77"},
        "map": gx.cur_map(), "x": gx.r8("wXCoord"), "y": gx.r8("wYCoord"),
        "regions": regions,
    }
    gx.stop_save(FIXTURES / f"v2_{COMMIT}.sav", FIXTURES / f"v2_{COMMIT}.rtc")
    gx.close()
    (FIXTURES / f"v2_{COMMIT}.json").write_text(json.dumps(expected, indent=1) + "\n")
    print("fixture written:", FIXTURES / f"v2_{COMMIT}.sav", f"map={expected['map']} pos={expected['x']},{expected['y']}")


if __name__ == "__main__":
    if "--regenerate" not in sys.argv:  # run_tests.sh runs every script of the folder
        sys.exit(print("SKIP fixture generator, not a test: pass --regenerate to rebuild fixtures/"))
    FIXTURES.mkdir(parents=True, exist_ok=True)
    main()
