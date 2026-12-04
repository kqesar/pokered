"""11.4 (f), the Hall of Fame with species of 256 and above (docs/species16.md "11.4 (f)", docs/save-v6-plan.md "Hall of Fame"). Debug ROM.

A party of TEST_MON_1, PIKACHU, TEST_MON_3 is inducted (AnimateHallOfFame, for real), the game is saved, the console is switched off and on,
and the League PC shows the team again:

  record    the SRAM record of a Pokémon is species low byte, level, nickname, and the high byte at offset 13 (HOF_MON_SPECIES_HI); a Kanto
            member's is 0; the terminator is still the species $ff after the last record
  screens   for each member the induction screen and the League PC use the WORD: the cry (PlayCry's A and wCurSpeciesHi), the front picture
            (wCurPartySpecies / Hi), the back picture (wBattleMonSpecies2 / Hi), the palette byte (wWholeScreenPaletteMonSpeciesHi), the types
            printed, the picture's tiles in VRAM: those of the Kanto clone's own species (BULBASAUR for TEST_MON_1, MEWTWO for TEST_MON_3)
  reload    SAUVER, power cycle, CONTINUE: wNumHoFTeams is 1, the League PC shows the same three members, names, levels and screens
  idle      wHoFMonSpeciesHi, wCurSpeciesHi, wPokedexNumHi are 0 afterwards (the guard checked them at every idle point)
  old       a record of an older save (spare bytes 0, hand-made here; the base build's real one is b114f_kanto_parity.py) is shown as the
            Kanto species it names; a record with a high byte of 1 whose low byte is the same species is another one
usage: b114f_hall_of_fame.py"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT
from battle16_tools import Battle16

gx = GX("b114f_hall_of_fame", feature="species16")
gx.boot_debug()
gx.encounters = False
C = gx.const
B = Battle16(gx)
S, HI = B.S, B.HI
T1, T2, T3 = B.T1, B.T2, B.T3
HOF_MON, HOF_TEAM, SPEC_HI = C("HOF_MON"), C("HOF_TEAM"), C("HOF_MON_SPECIES_HI")
FRONT = gx.addr("vFrontPic")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def text_of(addr):
    out = ""
    for i in range(11):
        b = gx.mem(addr + i)
        if b == 0x50:
            break
        out += chr(b - 0x80 + 65) if 0x80 <= b <= 0x99 else chr(b - 0xF6 + 48) if 0xF6 <= b <= 0xFF else {0xE3: "-", 0x7F: " "}.get(b, f"<{b:02x}>")
    return out


def record(i):
    base = gx.addr("wHallOfFame") + i * HOF_MON
    return bytes(gx.mem(base + k) for k in range(HOF_MON))


def dedup(seq):
    return [x for i, x in enumerate(seq) if i == 0 or x != seq[i - 1]]


def vram(addr, n):
    return bytes(gx.mem(addr + k) for k in range(n))


shots = []  # one entry per screen shown: (species word of the info box, nickname, the picture's VRAM tiles, the types' tiles)


def on_info(_):
    shots.append(dict(word=gx.r8("wHoFMonSpecies") | gx.r8("wHoFMonSpeciesHi") << 8, name=text_of(gx.addr("wNameBuffer")),
                      level=gx.r8("wHoFMonLevel"), front=vram(FRONT, 49 * 16),
                      wholeHi=gx.r8("wWholeScreenPaletteMonSpeciesHi"), partyHi=gx.r8("wCurPartySpeciesHi"), b2Hi=gx.r8("wBattleMonSpecies2Hi"),
                      tiles=bytes(gx.mem(gx.addr("wTileMap") + k) for k in range(360))))


def install_hooks():
    bank, addr = gx.sym["HoFDisplayMonInfo"]
    gx.pb.hook_register(bank, addr, on_info, None)
    B.record()


install_hooks()


def drive(label, max_ticks=16000):
    """A routine that shows screens and waits for A: the texts get A."""
    done = gx.call_async(label)
    for _ in range(max_ticks):
        if done():
            return True
        if gx.hits[PROMPT] > gx._prompts_done:
            gx.tick(6)
            gx.press("a", after=0)
        gx.tick()
    rfx = gx.pb.register_file
    print("drive: no return;", label, f"PC {rfx.PC:04x} SP {rfx.SP:04x}", " / ".join(gx.screen_text(0, r) for r in range(18)))
    return False


def kanto_dex_only():
    """DexRatingsTable ends at NUM_POKEMON + 1 owned: a Pokédex that owns a number above it (the test species' 194-196 and the
    debug party's flags) runs off the table, a fact of the Pokédex step (e), not of the Hall of Fame. Clear the bits above NUM_POKEMON."""
    n = C("NUM_POKEMON")
    for arr in ("wPokedexOwned", "wPokedexSeen"):
        for byte in range(n // 8, 25):
            keep = ((1 << (n % 8)) - 1) if byte == n // 8 else 0
            gx.w8(arr, gx.r8(arr, byte) & keep, byte)


def induct(party):
    B.make_party(*party)
    kanto_dex_only()
    gx.w8("wNumHoFTeams", 0)
    shots.clear()
    B.forget()
    return drive("AnimateHallOfFame")


# ---- the reference: the Kanto clones (BULBASAUR, MEWTWO) in the same slots, to compare the pictures and the types
ref_party = ((C("BULBASAUR"), 33), (C("PIKACHU"), 20), (C("MEWTWO"), 50))
check("the induction of the Kanto clones ends", induct(ref_party))
ref = list(shots)
check("the reference shows three screens", len(ref) == 3, len(ref))

# ---- the test species
party = ((T1, 33), (C("PIKACHU"), 20), (T3, 50))
gx.guard_species_hi()
check("the induction of TEST_MON_1, PIKACHU, TEST_MON_3 ends", induct(party))
mine = list(shots)
check("three screens are shown, in party order, for the words (ESSAI1, PIKACHU, ESSAI3) at levels 33, 20, 50",
      [s["word"] for s in mine] == [T1, C("PIKACHU"), T3] and [s["level"] for s in mine] == [33, 20, 50]
      and [s["name"] for s in mine][0] == "ESSAI1" and [s["name"] for s in mine][2] == "ESSAI3", [(hex(s["word"]), s["name"], s["level"]) for s in mine])
check("the cries are the words' (the low byte in A, the high byte in wCurSpeciesHi): TEST_MON_1, PIKACHU, TEST_MON_3 (and no RHYDON, NIDORAN_M)",
      [c for c in B.cries if c[0] in (T1 & 0xFF, C("PIKACHU"), T3 & 0xFF)][:3] == [(T1 & 0xFF, 1), (C("PIKACHU"), 0), (T3 & 0xFF, 1)], B.cries)
check("the front pictures were loaded for the words", dedup([f for f in B.fronts if f[0] in (T1 & 0xFF, C("PIKACHU"), T3 & 0xFF)])[:3]
      == [(T1 & 0xFF, 1), (C("PIKACHU"), 0), (T3 & 0xFF, 1)], B.fronts)
check("the back pictures were loaded for the words", [f for f in B.backs if f[0] in (T1 & 0xFF, C("PIKACHU"), T3 & 0xFF)][:3]
      == [(T1 & 0xFF, 1), (C("PIKACHU"), 0), (T3 & 0xFF, 1)], B.backs)
check("the palette and picture bytes carry the high byte at each screen (wWholeScreenPaletteMonSpeciesHi, wCurPartySpeciesHi, wBattleMonSpecies2Hi)",
      [(s["wholeHi"], s["partyHi"], s["b2Hi"]) for s in mine] == [(1, 1, 1), (0, 0, 0), (1, 1, 1)], [(s["wholeHi"], s["partyHi"], s["b2Hi"]) for s in mine])
for i, name in ((0, "TEST_MON_1 (BULBASAUR's data)"), (2, "TEST_MON_3 (MEWTWO's data)")):
    check(f"{name}: the front picture in VRAM is the clone's (the same tiles as the Kanto species in the reference run)",
          mine[i]["front"] == ref[i]["front"] and mine[i]["front"] != bytes(len(mine[i]["front"])), "pictures differ")
    rows = lambda s: [bytes(s["tiles"][r * 20 + 3: r * 20 + 10]) for r in (9, 10)]
    check(f"{name}: the types printed are the clone's (the tiles of the TYPE rows equal the reference run)", rows(mine[i]) == rows(ref[i]), (rows(mine[i]), rows(ref[i])))
check("PIKACHU (Kanto member between them): its screen equals the reference's, name and all", mine[1]["tiles"] == ref[1]["tiles"] and mine[1]["front"] == ref[1]["front"])
gx.snap("1_hof_test_species")

# ---- the SRAM record: what the induction wrote
gx.w8("wHoFTeamIndex", 0)
# (LoadHallOfFameTeams copies sHallOfFame + team * HOF_TEAM to wHallOfFame)
for i in range(HOF_TEAM):
    gx.w8("wHallOfFame", 0x55, i)
gx.call("LoadHallOfFameTeams")
recs = [record(i) for i in range(4)]
check("the SRAM record of member 1: low byte of TEST_MON_1, level 33, the nickname, the HIGH BYTE 1 at offset 13",
      recs[0][0] == T1 & 0xFF and recs[0][1] == 33 and text_of(gx.addr("wHallOfFame") + 2) == "ESSAI1" and recs[0][SPEC_HI] == 1, recs[0].hex())
check("member 2 (PIKACHU): high byte 0; member 3 (TEST_MON_3): 1", recs[1][0] == C("PIKACHU") and recs[1][SPEC_HI] == 0 and recs[2][0] == T3 & 0xFF
      and recs[2][SPEC_HI] == 1 and recs[2][1] == 50, (recs[1].hex(), recs[2].hex()))
check("the next record starts with the terminator $ff", recs[3][0] == 0xFF, recs[3].hex())
check("offsets 14 and 15 of every record are 0 (the other two spare bytes)", all(r[14] == 0 and r[15] == 0 for r in recs[:3]), [r.hex() for r in recs[:3]])
check("wNumHoFTeams is 1", gx.r8("wNumHoFTeams") == 1)
check("the scratch bytes are 0 afterwards", gx.r8("wHoFMonSpeciesHi") == 0 and gx.r8("wCurSpeciesHi") == 0 and gx.r8("wPokedexNumHi") == 0,
      (gx.r8("wHoFMonSpeciesHi"), gx.r8("wCurSpeciesHi"), gx.r8("wPokedexNumHi")))

# ---- save, power cycle, CONTINUE
gx.settle(stable=30)
check("SAUVER writes the game", gx.save_game())
gx.reboot()
gx.boot_main_menu()
check("CONTINUE loads it", gx.continue_game())
install_hooks()  # (a new PyBoy)
gx.guard_species_hi()
gx.watch("HandleMenuInput")
check("wNumHoFTeams is still 1 after the reload", gx.r8("wNumHoFTeams") == 1)

# ---- the League PC shows the team again
shots.clear()
B.forget()
check("the League PC runs through the three members", drive("PKMNLeaguePC"))
check("it showed the same three words, names and levels",
      [s["word"] for s in shots] == [T1, C("PIKACHU"), T3] and [s["level"] for s in shots] == [33, 20, 50]
      and [s["name"] for s in shots][0] == "ESSAI1" and [s["name"] for s in shots][2] == "ESSAI3", [(hex(s["word"]), s["name"], s["level"]) for s in shots])
check("the League PC's cries and front pictures are the words'",
      [c for c in B.cries if c[0] in (T1 & 0xFF, C("PIKACHU"), T3 & 0xFF)][:3] == [(T1 & 0xFF, 1), (C("PIKACHU"), 0), (T3 & 0xFF, 1)]
      and dedup([f for f in B.fronts if f[0] in (T1 & 0xFF, C("PIKACHU"), T3 & 0xFF)])[:3] == [(T1 & 0xFF, 1), (C("PIKACHU"), 0), (T3 & 0xFF, 1)], (B.cries, B.fronts))
for i, name in ((0, "TEST_MON_1"), (2, "TEST_MON_3")):
    check(f"League PC, {name}: the picture in VRAM is the clone's", shots[i]["front"] == ref[i]["front"], "pictures differ")
    rows = lambda s: [bytes(s["tiles"][r * 20 + 3: r * 20 + 10]) for r in (9, 10)]
    check(f"League PC, {name}: the types printed are the clone's", rows(shots[i]) == rows(ref[i]), (rows(shots[i]), rows(ref[i])))
check("the League PC leaves wHoFMonSpeciesHi and the argument bytes at 0",
      gx.r8("wHoFMonSpeciesHi") == 0 and gx.r8("wCurSpeciesHi") == 0 and gx.r8("wPokedexNumHi") == 0)
gx.settle(stable=30)

# ---- an old record: the spare bytes are 0 and the species is a Kanto one; the same low byte with a high byte of 1 is another species
shots.clear()
gx.w8("wHoFTeamIndex", 0)
gx.call("LoadHallOfFameTeams")
base = gx.addr("wHallOfFame")
for k in range(HOF_TEAM):
    gx.set_mem(base + k, 0)
name = bytes((0x80 + 17, 0x80 + 7, 0x80 + 3, 0x80 + 13, 0x80 + 14, 0x50)) + bytes([0x50] * 5)  # "RHYDON"-ish; the text is not the point
for i, (lo, hi) in enumerate(((C("RHYDON"), 0), (C("RHYDON"), 1))):
    gx.set_mem(base + i * HOF_MON, lo)
    gx.set_mem(base + i * HOF_MON + 1, 25 + i)
    for k, b in enumerate(name):
        gx.set_mem(base + i * HOF_MON + 2 + k, b)
    gx.set_mem(base + i * HOF_MON + SPEC_HI, hi)
gx.set_mem(base + 2 * HOF_MON, 0xFF)
B.forget()
# write the team into the SRAM slot 0 the way the game does, then the League PC reads it back (SaveHallOfFameTeams is the writer)
gx.w8("wNumHoFTeams", 1)
gx.call("SaveHallOfFameTeams")
check("the League PC shows a hand-made old-style record (spare 0) as RHYDON and the record with high byte 1 as TEST_MON_1", drive("PKMNLeaguePC"))
check("RHYDON then TEST_MON_1 (the same low byte)", [s["word"] for s in shots] == [C("RHYDON"), T1], [hex(s["word"]) for s in shots])
check("the two pictures differ (RHYDON's, BULBASAUR's clone)", len(shots) == 2 and shots[0]["front"] != shots[1]["front"])
check("RHYDON's picture is RHYDON's, not the clone's of TEST_MON_1: the front picture was loaded for (RHYDON, 0) then (RHYDON's low byte, 1)",
      dedup([f for f in B.fronts if f[0] == C("RHYDON")])[:2] == [(C("RHYDON"), 0), (C("RHYDON"), 1)], B.fronts)

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
