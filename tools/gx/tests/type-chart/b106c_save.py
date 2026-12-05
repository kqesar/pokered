"""B10.6c: a save made by the real 9.0.1 release ROM, loaded by this build (docs/types.md; release ROM, no debug code).

The fixture (save-compat/fixtures/v5_gx901_types.sav, made by save-compat/make_types_save.py) holds Clefairy, Jigglypuff, Mr. Mime
and Magnemite (and Pikachu and Pidgeot as controls) in the party, in the current box and, for Mr. Mime, in the Day Care, with the
types and Attack / Defense / Speed / Special of 9.0.1's tables. Clefairy is hurt (9 HP), Magnemite fainted.

  - the file really holds the old data (the test reads the SRAM before the game ever runs);
  - CONTINUE: the party gets the modern types and the stats of this build's base data (the model of nature_tools: the struct's
    level, DVs, EVs and nature), HP / max HP / status and every other byte untouched; the file is v5, migrated to v6 at this load (Lot 11.1: the PC items, the stamp) with the party it saves refreshed;
  - the box and the Day Care keep what they stored until the Pokémon comes back to the party: MoveMon (the PC withdraw and the
    Day Care both end in it) then gives the modern types and the stats of the new tables;
  - START > SAUVER and a second load: still modern, nothing else moved."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N

FIX = pathlib.Path(__file__).resolve().parents[1] / "save-compat" / "fixtures"
SAV, RTC = FIX / "v5_gx901_types.sav", FIX / "v5_gx901_types.rtc"
ok = True
S = 44  # party struct
OLD = {"CLEFAIRY": ("NORMAL", "NORMAL"), "JIGGLYPUFF": ("NORMAL", "NORMAL"), "MR_MIME": ("PSYCHIC_TYPE", "PSYCHIC_TYPE"),
       "MAGNEMITE": ("ELECTRIC", "ELECTRIC"), "PIKACHU": ("ELECTRIC", "ELECTRIC"), "PIDGEOT": ("NORMAL", "FLYING")}
NEW = {"CLEFAIRY": ("FAIRY", "FAIRY"), "JIGGLYPUFF": ("NORMAL", "FAIRY"), "MR_MIME": ("PSYCHIC_TYPE", "FAIRY"),
       "MAGNEMITE": ("ELECTRIC", "STEEL"), "PIKACHU": ("ELECTRIC", "ELECTRIC"), "PIDGEOT": ("NORMAL", "FLYING")}
PARTY = ["CLEFAIRY", "JIGGLYPUFF", "MR_MIME", "MAGNEMITE", "PIKACHU", "PIDGEOT"]
BOX = ["CLEFAIRY", "JIGGLYPUFF", "MR_MIME", "MAGNEMITE"]


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def read(gx, addr, n):
    return bytes(gx.mem(addr + i) for i in range(n))


def types_of(raw, C):
    return raw[5], raw[6]


def masked(raw):
    """A party struct without the two types and the four stats (bytes 5-6 and 36-43): what a refresh may change."""
    r = bytearray(raw)
    r[5:7] = bytes(2)
    r[36:44] = bytes(8)
    return bytes(r)


gx = GX("b106c_save", debug=False, sav=SAV, rtc=RTC, feature="b106c")
C = gx.const
T = lambda pair: (C(pair[0]), C(pair[1]))
sym_party = gx.sym["sPartyData"]
bank = sym_party[0] or 1
party_off = gx.addr("wPartyMons") - gx.addr("wPartyDataStart")
box_off = gx.addr("wBoxMons") - gx.addr("wBoxDataStart")

# ---- the file itself (SRAM before the game runs)
file_party = gx.sram(bank, sym_party[1], gx.addr("wPartyDataEnd") - gx.addr("wPartyDataStart"))
check("the file holds 6 Pokemon in the party, 9.0.1's types", file_party[0] == 6 and all(
    types_of(file_party[party_off + i * S:party_off + (i + 1) * S], C) == T(OLD[n]) for i, n in enumerate(PARTY)),
    [types_of(file_party[party_off + i * S:party_off + (i + 1) * S], C) for i in range(6)])
file_box = gx.sram(bank, gx.sym["sCurBoxData"][1], gx.addr("wBoxDataEnd") - gx.addr("wBoxDataStart"))
check("the file holds the 4 box Pokemon with 9.0.1's types", file_box[0] == 4 and all(
    types_of(file_box[box_off + i * 33:box_off + (i + 1) * 33], C) == T(OLD[n]) for i, n in enumerate(BOX)), "")
file_version = gx.sram(bank, gx.sym["sGXSaveVersion"][1], 1)[0] & C("GX_SAVE_VERSION_MASK")
check("the file is version 5 (made by the 9.0.1 release)", file_version == 5, file_version)
base_stats = N.rom_base_stats(gx)
hp_cases = [(0, 9), (3, 0)]
check("the file: Clefairy hurt (9 HP), Magnemite fainted", all(
    file_party[party_off + i * S + 1] << 8 | file_party[party_off + i * S + 2] == hp for i, hp in hp_cases), "")
changed_stats = [i for i in range(6) if N.party_stats(file_party[party_off + i * S:party_off + (i + 1) * S], base_stats) !=
                 [file_party[party_off + i * S + 36 + 2 * k] << 8 | file_party[party_off + i * S + 37 + 2 * k] for k in range(4)]]
check("the file's stats are those of the old tables: Jigglypuff (Special 25 to 45), Pikachu (Defense) and Pidgeot (Speed) differ "
      "from the new ones, the other three do not", changed_stats == [1, 4, 5], changed_stats)

# ---- CONTINUE
assert gx.continue_game(), "CONTINUE"
gx.settle(stable=20)
party = read(gx, gx.addr("wPartyMons"), 6 * S)
check("CONTINUE: still 6 Pokemon, wGXSaveVersion 7 (the 9.0.1 file is migrated through v6 to v7 at this load: Lot 11.1, then Lot 15d-bis MigrateToV7)",
      gx.r8("wPartyCount") == 6 and gx.r8("wGXSaveVersion") & C("GX_SAVE_VERSION_MASK") == 7, gx.r8("wGXSaveVersion"))
for i, name in enumerate(PARTY):
    raw = party[i * S:(i + 1) * S]
    want_stats = N.party_stats(raw, base_stats)
    got_stats = [raw[36 + 2 * k] << 8 | raw[37 + 2 * k] for k in range(4)]
    check(f"party {i} {name}: modern types {NEW[name]}", types_of(raw, C) == T(NEW[name]), types_of(raw, C))
    check(f"party {i} {name}: Attack / Defense / Speed / Special = the model of the new base stats", got_stats == want_stats,
          (got_stats, want_stats))
    old = file_party[party_off + i * S:party_off + (i + 1) * S]
    check(f"party {i} {name}: HP, max HP, status, level, moves, DVs, EVs, nature, item, ball all as the file made them",
          masked(raw) == masked(old), [k for k in range(S) if raw[k] != old[k]])
check("party: Jigglypuff's Special, Pikachu's Defense and Pidgeot's Speed did change", party[1 * S + 42:1 * S + 44] != file_party[party_off + 1 * S + 42:party_off + 1 * S + 44] and party[4 * S + 38:4 * S + 40] != file_party[party_off + 4 * S + 38:party_off + 4 * S + 40]
      and party[5 * S + 40:5 * S + 42] != file_party[party_off + 5 * S + 40:party_off + 5 * S + 42], "")
check("party: Clefairy keeps its 9 HP, Magnemite stays at 0 (fainted)",
      party[1] << 8 | party[2] == 9 and party[3 * S + 1] << 8 | party[3 * S + 2] == 0, "")
check("party: no HP above max HP", all((party[i * S + 1] << 8 | party[i * S + 2]) <= (party[i * S + 34] << 8 | party[i * S + 35])
                                        for i in range(6)), "")

# ---- the box and the Day Care keep their stored bytes until the Pokemon comes back
box = read(gx, gx.addr("wBoxMons"), 4 * 33)
check("CONTINUE: the box Pokemon are exactly as stored (derived data is refreshed when they join the party)",
      box == file_box[box_off:box_off + 4 * 33], "")
day = read(gx, gx.addr("wDayCareMon"), 33)
check("CONTINUE: the Day Care Pokemon (Mr. Mime) too: 9.0.1's types", gx.r8("wDayCareInUse") == 1 and types_of(day, C) == T(OLD["MR_MIME"]),
      types_of(day, C))

# ---- MoveMon: the PC withdraw (BOX_TO_PARTY) and the Day Care (DAYCARE_TO_PARTY)
gx.w8("wPartyCount", 1)
gx.w8("wPartySpecies", C("CLEFAIRY"))
gx.w8("wPartySpecies", 0xFF, 1)
for i, name in enumerate(BOX):
    gx.w8("wCurPartySpecies", C(name))
    gx.w8("wWhichPokemon", i)
    gx.w8("wMoveMonType", C("BOX_TO_PARTY"))
    gx.call("MoveMon")
    slot = gx.r8("wPartyCount") - 1
    raw = read(gx, gx.mon_addr(slot), S)
    lvl = raw[33]
    want = N.party_stats(raw, base_stats)
    got = [raw[36 + 2 * k] << 8 | raw[37 + 2 * k] for k in range(4)]
    check(f"PC withdraw of {name}: modern types {NEW[name]}, stats of the new tables (level {lvl})",
          types_of(raw, C) == T(NEW[name]) and got == want, (types_of(raw, C), got, want))
gx.w8("wPartyCount", 5)
gx.w8("wCurPartySpecies", C("MR_MIME"))
gx.w8("wMoveMonType", C("DAYCARE_TO_PARTY"))
gx.call("MoveMon")
raw = read(gx, gx.mon_addr(gx.r8("wPartyCount") - 1), S)
check("Day Care withdraw of Mr. Mime: PSYCHIC / FAIRY", types_of(raw, C) == T(NEW["MR_MIME"]), types_of(raw, C))
gx.w8("wPartyCount", 6)

# ---- save again, load again
gx.w8("wPartyCount", 6)
first = read(gx, gx.addr("wPartyMons"), S)
saved = gx.save_game()
check("START > SAUVER", saved, "")
out = gx.work / "after.sav"
gx.stop_save(out, gx.work / "after.rtc")
gx.close()
gx2 = GX("b106c_save2", debug=False, sav=out, rtc=gx.work / "after.rtc", feature="b106c")
assert gx2.continue_game(), "CONTINUE of the re-saved file"
gx2.settle(stable=20)
again = read(gx2, gx2.addr("wPartyMons"), S)
check("second load: the first Pokemon (Clefairy, FAIRY) as saved, version 7", again == first and types_of(again, C) == T(NEW["CLEFAIRY"])
      and gx2.r8("wGXSaveVersion") & C("GX_SAVE_VERSION_MASK") == 7, types_of(again, C))
gx2.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
