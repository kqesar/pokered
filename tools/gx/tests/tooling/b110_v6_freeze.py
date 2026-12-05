"""Step 11.0: the frozen save v6 layout against the build (docs/save-v6-plan.md), and the width checkers. No emulator.

  layout    every address the plan freezes, read from the release `pokered.sym`: the Main Data to SRAM mapping
            (SRAM = WRAM - $2d54), the 102 B that W1 frees, the blackout region byte (unnamed until 12.1 named it wLastBlackoutRegion), the GX
            extension block and the free tail of SRAM bank 1, the transient block, the ids the plan appends after
  ids       the 70 new moves ($101-$146) are exactly the Crystal moves GX lacks (with the clones in ~/wd)
  checkers  species_width.py / move_width.py: symbol lists, the escape marker, the ratchet, on synthetic sources
Re-run after any change to ram/*.asm: a moved address means the plan's tables must be redone."""
import json
import sys
import tempfile
from pathlib import Path

GX = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GX))
import johto_budget as jb  # noqa: E402
import move_width  # noqa: E402
import species_width  # noqa: E402
import width_sites  # noqa: E402

REPO = GX.parents[1]
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# ---------------------------------------------------------------- layout
sym = {n: a for n, (b, a) in jb.parse_sym(REPO / "pokered.sym").items()}
consts = jb.rgbasm_constants(REPO)
MAIN_TO_SRAM = sym["sMainData"] - sym["wMainDataStart"]          # added to a Main Data address (mod 2^16)


def sram(name):
    return (sym[name] + MAIN_TO_SRAM) & 0xFFFF


check("Main Data maps to SRAM bank 1 by -$2d54", MAIN_TO_SRAM & 0xFFFF == (0xA5A3 - 0xD2F7) & 0xFFFF,
      hex(MAIN_TO_SRAM & 0xFFFF))
check("the version byte lands where the file keeps it", sram("wGXSaveVersion") == sym["sGXSaveVersion"] == 0xACF2,
      hex(sram("wGXSaveVersion")))
check("wCurRegion (10.1b) = $da4c, SRAM $acf8", sym["wCurRegion"] == 0xDA4C and sram("wCurRegion") == 0xACF8)
# W1 (built in 11.1): the PC item box (1 + 101 bytes at $d546-$d5ab) moved to SRAM; the 102 bytes are a transient range and a
# persistent one, and wCurrentBoxNum follows them
check("W1: the freed range is 102 B = 67 transient + 35 persistent, then wCurrentBoxNum",
      sym["wGXV6Persistent"] - sym["wGXV6Transient"] == consts["GX_PC_TRANSIENT_SIZE"] == 67
      and sym["wCurrentBoxNum"] - sym["wGXV6Persistent"] == consts["GX_PC_PERSISTENT_SIZE"] == 35
      and sym["wCurrentBoxNum"] - sym["wGXV6Transient"] == 102 == consts["GX_PC_ITEMS_SIZE"]
      and consts["PC_ITEM_CAPACITY"] * 2 + 2 == 102,
      (hex(sym["wGXV6Transient"]), hex(sym["wCurrentBoxNum"])))
check("W1: the freed range is $d546-$d5ab, SRAM $a7f2-$a857", sym["wGXV6Transient"] == 0xD546
      and sram("wGXV6Transient") == 0xA7F2 and sym["wCurrentBoxNum"] == 0xD5AC)
check("W1: the PC list left WRAM (no wNumBoxItems / wBoxItems symbol)", "wNumBoxItems" not in sym and "wBoxItems" not in sym)
check("blackout region: the byte $d722 sits between wRivalStarter and wPlayerStarter, named wLastBlackoutRegion by 12.1 (docs/save-v6-plan.md)",
      sym["wRivalStarter"] + 1 == 0xD722 and sym["wPlayerStarter"] == 0xD723
      and sym.get("wLastBlackoutRegion") == 0xD722 and [n for n, a in sym.items() if a == 0xD722] == ["wLastBlackoutRegion"],
      [n for n, a in sym.items() if a == 0xD722])
check("blackout region: SRAM $a9ce", (0xD722 + MAIN_TO_SRAM) & 0xFFFF == 0xA9CE)
check("TM bits already exist (tm-case.md): wTMCaseFlags $d5d2, 7 B, SRAM $a87e",
      sym["wTMCaseFlags"] == 0xD5D2 and sym["wToggleableObjectFlagsEnd"] == sym["wTMCaseFlags"]
      and sram("wTMCaseFlags") == 0xA87E and (consts["NUM_TM_HM"] + 7) // 8 == 7 and consts["NUM_TM_HM"] == 55,
      consts["NUM_TM_HM"])
check("Pokedex flags 1-200: owned 25 B at $d2f7, seen 25 B at $d310",
      sym["wPokedexOwned"] == 0xD2F7 and sym["wPokedexSeen"] == 0xD310 and sym["wPokedexSeenEnd"] == 0xD329)
check("main data is $d2f7-$da8b (1,941 B), version stamp at $da46",
      sym["wMainDataStart"] == 0xD2F7 and sym["wMainDataEnd"] == 0xDA8C and sym["wMainDataEnd"] - sym["wMainDataStart"] == 1941
      and sym["wGXSaveVersion"] == 0xDA46)
check("W4 (review C1): wJohtoBadges is the old wBeatGymFlags byte, $d736 (SRAM $a9e2); the v6 step zeroes it",
      sym["wJohtoBadges"] == 0xD736 and sram("wJohtoBadges") == 0xA9E2 and "wBeatGymFlags" not in sym)
gym = [f for f in ("PewterGym", "CeruleanGym", "VermilionGym", "CeladonGym", "FuchsiaGym", "SaffronGym", "CinnabarGym", "ViridianGym")
       if "wBeatGymFlags" in (REPO / f"scripts/{f}.asm").read_text(encoding="utf-8")]
check("W4: no gym script writes or reads the second badge byte any more (11.1)", not gym
      and "wBeatGymFlags" not in (REPO / "engine/events/hidden_events/gym_statues.asm").read_text(encoding="utf-8"), gym)
# SRAM bank 1
check("SRAM bank 1: main data checksum $b52f, GX block play $b530 / saved $b5b0 / checksum $b630",
      sym["sMainDataCheckSum"] == 0xB52F and sym["sGXExtPlay"] == 0xB530 and sym["sGXExtSaved"] == 0xB5B0
      and sym["sGXExtChecksum"] == 0xB630 and consts["GX_EXT_SIZE"] == 128)
check("GX block: the dex flags 201-296 at $b56b (owned) and $b577 (seen), 12 B each since 11.4 e, the reserved bytes start at $b583: 45 B",
      sym["sGXDexOwnedExt"] == 0xB56B and sym["sGXDexSeenExt"] == 0xB577 and sym["sGXExtReserved"] == 0xB583
      and sym["sGXExtSaved"] - sym["sGXExtReserved"] == 45)
tail = sorted(n for n, (b, a) in jb.parse_sym(REPO / "pokered.sym").items() if b == 1 and 0xB631 <= a < 0xC000)
check("SRAM bank 1 tail: sGXExtChecksum + 1 == $b631; the bank-1 symbols from there are the PC block (ends $b6fd) and, since 11.6, the Johto block "
      "(play $b6fe-$b7fd, saved $b7fe-$b8fd, checksum $b8fe: 256 + 256 + 1, so 1,793 B are free from $b8ff)",
      sym["sGXExtChecksum"] + 1 == 0xB631 and tail == ["sGXJohto", "sGXJohtoChecksum", "sGXJohtoSaved", "sGXPCItems", "sGXPCItemsChecksum", "sGXPCItemsSaved"]
      and sym["sGXPCItemsChecksum"] + 1 == 0xB6FE and sym["sGXJohto"] == 0xB6FE and sym["sGXJohtoSaved"] == 0xB7FE and sym["sGXJohtoChecksum"] == 0xB8FE
      and consts["GX_JOHTO_SIZE"] == 256 and consts["GX_JOHTO_FORMAT"] == 1 and consts["GXJOHTO_PLAY"] == 0xB6FE and 0xC000 - 0xB8FF == 1793, tail)
check("W1 range: 102 B = 67 transient + 3 persistent + 20 wild-slot + 12 reserve ($d546-$d5ab)",
      67 + 3 + 20 + 12 == sym["wCurrentBoxNum"] - sym["wGXV6Transient"] == 102 and sym["wGXV6Persistent"] == 0xD589)
check("W1: the PC block is built at $b631 (play) / $b697 (saved) / $b6fd (checksum), 102 + 102 + 1 B, bank 1",
      sym["sGXPCItems"] == 0xB631 and sym["sGXPCItemsSaved"] == 0xB697 and sym["sGXPCItemsChecksum"] == 0xB6FD
      and jb.parse_sym(REPO / "pokered.sym")["sGXPCItems"][0] == 1 and sym["sGXPCItemsSaved"] - sym["sGXPCItems"] == 102)
check("v6 stamp (11.1) and the v7 stamp (Lot 15d): GX_SAVE_VERSION is 7, GX_V6_VERSION 6", consts["GX_SAVE_VERSION"] == 7 and consts["GX_V6_VERSION"] == 6)
# transient state
check("wGXScriptState $d112-$d138 is 39 B",
      sym["wGXScriptState"] == 0xD112 and sym["wGXScriptStateEnd"] - sym["wGXScriptState"] == 39)
check("wGXScriptState: VM state ends after wGXScriptMap (22 B)",
      sym["wGXScriptTextFar"] - sym["wGXScriptState"] == 22, sym["wGXScriptTextFar"] - sym["wGXScriptState"])
check("wGXScriptState: aux = TextFar 5 + Scene 1 + Coord 3, spare 8",
      sym["wGXScriptScene"] - sym["wGXScriptTextFar"] == 5 and sym["wGXScriptCoordMap"] - sym["wGXScriptScene"] == 1
      and sym["wGXScriptSpare"] - sym["wGXScriptCoordMap"] == 3
      and sym["wGXScriptStateEnd"] - sym["wGXScriptSpare"] == 8)
check("struct bytes: MON_BALL 25, MON_SPECIES_HI 26, party 44 B, box 33 B",
      consts["MON_BALL"] == 25 and consts["MON_SPECIES_HI"] == 26 and consts["PARTYMON_STRUCT_LENGTH"] == 44
      and consts["BOXMON_STRUCT_LENGTH"] == 33)
check("link: the 11.0 extension block (n = 7, 12 B; deviation of 11.6: 10.0 shipped the data level at payload byte 4, so the two new bytes are 5 and 6) fits: "
      "150 + 35 + 4 + 7 + 1 = 197 <= 200",
      consts["LINK_SIDE_OFFSET"] + consts["LINK_SIDE_LENGTH"] + 4 + 7 + 1 == 197 <= 200 and consts["LINK_EXT_LENGTH"] == 12,
      (consts["LINK_SIDE_OFFSET"], consts["LINK_SIDE_LENGTH"], consts["LINK_EXT_LENGTH"]))
check("ids: 197 moves + 37 animation ids end at NUM_ATTACK_ANIMS $ea; 20 move ids free below CANNOT_MOVE",
      consts["NUM_ATTACKS"] == 0xC5 and consts["NUM_ATTACK_ANIMS"] == 0xEA and consts["CANNOT_MOVE"] == 0xFF)
check("ids: I1 (11.5) took the 14 floors out of the item ids; Lot 15d retired the 55 machine ids ($C4-$FA): 13 items took $C4-$D0 (NUM_ITEMS), the marker ITEM_MACHINE is $FD",
      consts["NUM_FLOORS"] == 14 and consts["ITEM_MACHINE"] == 0xFD and consts["NUM_ITEMS"] == 0xD0
      and consts["ITEM_MACHINE"] - (consts["NUM_ITEMS"] + 1) == 44)

# ---------------------------------------------------------------- ids: the 70 new moves
import re  # noqa: E402

home = Path.home() / "wd"
crystal = home / "pokecrystal/constants/move_constants.asm"
if crystal.exists():
    def moves(path, stop):
        out = []
        for line in open(path, encoding="utf-8"):
            m = re.match(r"\s*const (\w+)", line)
            if m:
                out.append(m.group(1))
                if m.group(1) == stop:
                    break
        return out
    norm = lambda s: s.replace("_", "")
    ours = {norm(m) for m in moves(REPO / "constants/move_constants.asm", "ATTRACT")} | {"FAINTATTACK"}
    missing = [m for m in moves(crystal, "BEAT_UP")[1:] if norm(m) not in ours]
    check("ids: Crystal has exactly 70 moves GX lacks ($101-$146), in Crystal's order, Sketch first, Beat Up last",
          len(missing) == 70 and missing[0] == "SKETCH" and missing[-1] == "BEAT_UP", len(missing))
else:
    print("SKIP ids: no pokecrystal clone in ~/wd")

# ---------------------------------------------------------------- the width checkers
check("species symbols: struct fields, scratch bytes and MON_SPECIES, not unrelated names",
      all(species_width.is_symbol(n) for n in ("wCurSpecies", "wPartyMon1Species", "wEnemyMonSpecies2", "wBoxSpecies",
                                               "wPokedexNum", "wNamedObjectIndex", "wCurOpponent", "MON_SPECIES"))
      and not any(species_width.is_symbol(n) for n in ("wCurMap", "wNumBagItems", "SpeciesTableIndex", "wPartyCount")))
check("move symbols: struct fields, selected / used / disabled, lists; not a count",
      all(move_width.is_symbol(n) for n in ("wBattleMonMoves", "wPartyMon3Moves", "wMoves", "wPlayerSelectedMove",
                                            "wEnemyMoveNum", "wFieldMoves", "MON_MOVES", "wMonHMoves"))
      and not any(move_width.is_symbol(n) for n in ("wNumFieldMoves", "wPlayerMoveEffect", "wMovesString", "wCurMap")))
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "engine").mkdir()
    (root / "ram").mkdir()
    (root / "engine/a.asm").write_text(
        "\tld a, [wCurSpecies]\n"
        "\tld [wCurPartySpecies], a ; species-lo ok\n"
        "\t; ld a, [wCurSpecies] in a comment\n"
        "wCurSpecies:: db\n"
        "\tld hl, wPartyMon1Species\n"
        "\tcp POUND\n")
    (root / "ram/wram.asm").write_text("\tld a, [wCurSpecies]\n")
    sites = width_sites.scan(species_width.is_symbol, species_width.MARKER, root)
    check("scan: one site per code line; marker, comment, definition and ram/ are skipped",
          [(s[0], s[1]) for s in sites] == [("engine/a.asm", 1), ("engine/a.asm", 5)], sites)
# 11.1: constants count only as operands of an instruction, routines that take an id are symbols
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "engine").mkdir()
    (root / "engine/c.asm").write_text(
        "\tcp PIKACHU\n"
        "\tld a, MEW ; species-lo ok\n"
        "\tdb PIKACHU, MEW\n"
        "\tld b, NUM_POKEMON_INDEXES\n"
        "\tcall GetMonName\n"
        "\tcp TACKLE\n"
        "\tdb TACKLE\n"
        "\tld a, SURF\n"
        "\tld a, POUND ; move-lo ok\n"
        "\tcall GetMoveName\n"
        "\tld a, NO_MOVE\n")
    sp = width_sites.scan(species_width.is_symbol, species_width.MARKER, root, species_width.is_const)
    mv = width_sites.scan(move_width.is_symbol, move_width.MARKER, root, move_width.is_const)
    check("species constants and routines: `cp PIKACHU`, `ld b, NUM_POKEMON_INDEXES`, `call GetMonName` count; `db`, the marker, TACKLE do not",
          [s[1] for s in sp] == [1, 4, 5], [s[1] for s in sp])
    check("move constants and GetMoveName: `cp TACKLE`, `ld a, SURF`, `call GetMoveName` count; `db`, the marker, NO_MOVE do not",
          [s[1] for s in mv] == [6, 8, 10], [s[1] for s in mv])
real_sites = width_sites.scan(species_width.is_symbol, species_width.MARKER, is_const=species_width.is_const, converted=species_width.converted)
baseline = json.loads(species_width.BASELINE.read_text())
check("species baseline is not exceeded by the tree (refresh with --write after converting sites)",
      baseline["sites"] >= len(real_sites), (baseline["sites"], len(real_sites)))
real_moves = width_sites.scan(move_width.is_symbol, move_width.MARKER, is_const=move_width.is_const, converted=move_width.converted)
baseline = json.loads(move_width.BASELINE.read_text())
check("move baseline is not exceeded by the tree", baseline["sites"] >= len(real_moves), (baseline["sites"], len(real_moves)))

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
