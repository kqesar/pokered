"""11.4 (e): the Pokédex of 16-bit numbers through the real flows, with the debug ROM's test species (numbers 194-196) and the guard on.
In the debug ROM the second range of flags starts at number 196 (DEX_WRAM_FLAGS = 195), so TEST_MON_3 (#196) lives in the GX block's SRAM
arrays while TEST_MON_1 and 2 (#194, #195) live in WRAM: each flow runs both ranges (b114e_dex_flags.py has the arithmetic).

  seen / owned   a wild battle (seen), AddPartyMon and the box path (owned + seen), a gift (owned), the hatch (owned + seen), DisplayPokedex (seen):
                 the flag of the number is set, in its range, and no other byte of the 50 + 24 changed; wPokedexNumHi is 0 afterwards
  the list       the Pokédex menu with the three test species seen: the rows, the ball of an owned one, the counts, the scroll (a list of
                 up to 296 entries: a highest seen number of 290 is forced, the rows 251-257 and 284-290 are read, Up / Down / Left / Right at
                 both ends), the side menu (INFO, CRY, AREA) of a species of 256+ through the word it keeps in wCurPartySpecies / Hi
  the entry      the data screen of #196: name, number, the owned or seen-only difference (the second range), the base stats page with the
                 clone's Sp. Def, the evolution page
  counts         the START menu's save screen, DisplayDexRating (the counts are words, 291 flags: capped at 254 for the table, printed in full)
"""
import os
import sys
import pathlib

os.environ["GX_HI_GUARD"] = "1"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT
import happiness_tools as H
from battle16_tools import Battle16

gx = GX("b114e_dex_flows")
gx.boot_debug()
gx.encounters = False
B = Battle16(gx)
C, S, HI, T1, T2, T3 = gx.const, B.S, B.HI, B.T1, B.T2, B.T3
WF, NF = C("DEX_WRAM_FLAGS"), C("NUM_DEX_FLAGS")
NUM_DEX = C("NUM_DEX_SLOTS")
D1, D2, D3 = B.dex_of(T1), B.dex_of(T2), B.dex_of(T3)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


owned, seen = gx.addr("wPokedexOwned"), gx.addr("wPokedexSeen")
sram_o, sram_s = gx.sym["sGXDexOwnedExt"][1], gx.sym["sGXDexSeenExt"][1]


def flags():
    """Every flag byte: 25 + 25 of WRAM, 12 + 12 of the GX block."""
    return bytes(gx.mem(owned + i) for i in range(50)) + gx.sram(1, sram_o, 24)


def only(*which):
    """The state flags() has when exactly the (array, number) pairs are set."""
    w, s = bytearray(50), bytearray(24)
    for arr, n in which:
        kind, a, mask = gx.dex_flag_where(arr, n)
        if kind == "w":
            w[a - owned] |= mask
        else:
            s[a - sram_o] |= mask
    return bytes(w) + bytes(s)


def run_call(label, regs, max_frames=3600):
    """A routine that talks (a gift): the texts get A, the nickname question NON."""
    done = gx.call_async(label, regs)
    for _ in range(max_frames):
        if done():
            return done.result
        if gx.on_screen("surnom") and gx.on_screen("OUI") and gx.on_screen("NON"):
            gx.tick(10)
            gx.press("down", after=6)
            gx.press("a", after=20)
            continue
        if gx.hits[PROMPT] > gx._prompts_done:
            gx.tick(6)
            gx.press("a", after=0)
        gx.tick()
    raise TimeoutError(" / ".join(gx.screen_text(0, r) for r in range(18)))


def idle(label):
    gx.settle(stable=40)
    bad = [(n, gx.r8(n)) for n in gx.HI_GUARD_BYTES if gx.r8(n)]
    check(f"{label}: back to idle, the scratch bytes are 0", not bad, bad)
    check(f"{label}: no scratch byte was set at an idle point on the way", not gx.hi_violations, gx.hi_violations[:4])
    gx.hi_violations.clear()


# Lot 13a: the 94 Johto species are #194-287 (CHIKORITA #194 is the last of them in WRAM's range up to 200), the test species come after (288-290, all SRAM)
check("the numbers of the test species are 288, 289 and 290, all in the SRAM range, and #194 (CHIKORITA) is in WRAM",
      (D1, D2, D3) == (288, 289, 290) and all(gx.dex_flag_where("owned", d)[0] == "s" for d in (D1, D2, D3)) and gx.dex_flag_where("owned", 194)[0] == "w"
      and gx.dex_flag_where("owned", D3)[1] == sram_o + (D3 - WF - 1) // 8, (D1, D2, D3, WF))
gx.guard_species_hi()
B.make_party((C("PIKACHU"), 60))
gx.clear_dex_flags()
B.record()

# ================================================================ a wild battle: seen
for sp, d in ((T1, D1), (T2, D2), (T3, D3)):
    gx.clear_dex_flags()
    gx.w8("wPokedexNumHi", 0)
    B.start_wild(sp, 12)
    check(f"wild {sp:#x}: the seen flag of #{d} is set, nothing else (owned stays empty)", flags() == only(("seen", d)), flags().hex())
    gx.run_away()
    idle(f"wild #{d}")

# ================================================================ AddPartyMon (the party) and the box path
for sp, d in ((T1, D1), (T3, D3)):
    gx.clear_dex_flags()
    B.make_party((C("PIKACHU"), 60), (sp, 7))
    check(f"AddPartyMon #{d}: owned and seen, nothing else", flags() == only(("owned", d), ("seen", d)) or
          flags() == only(("owned", d), ("seen", d), ("owned", 25), ("seen", 25)), flags().hex())
    check(f"AddPartyMon #{d}: wPokedexNumHi is 0 afterwards", gx.r8("wPokedexNumHi") == 0)
gx.clear_dex_flags()
B.make_party(*([(C("PIKACHU"), 60)] * 6))
gx.w8("wBoxCount", 0)
gx.w8("wBoxSpecies", 0xFF)
gx.clear_dex_flags()
run_call("GivePokemon16", {"B": T3 & 0xFF, "D": T3 >> 8, "C": 9})
gx.settle(stable=30)
check("the box path (a gift with a full party, SendNewMonToBox): owned and seen of #196 (the SRAM range), nothing else", flags() == only(("owned", D3), ("seen", D3)), flags().hex())
check("... and the box holds the word", gx.r8("wBoxMons", HI) == 1 and gx.r8("wBoxMons", 0) == T3 & 0xFF)
idle("box path")

# ================================================================ a gift: owned only (SetPokedexOwnedFlag), then the whole GivePokemon16
gx.clear_dex_flags()
gx.w8("wCurPartySpecies", T3 & 0xFF)
gx.w8("wCurPartySpeciesHi", T3 >> 8)
gx.call("SetPokedexOwnedFlag", max_frames=3000, button="a")
gx.w8("wCurPartySpeciesHi", 0)
check("SetPokedexOwnedFlag (gifts, trades): the owned flag of #196 only", flags() == only(("owned", D3)), flags().hex())
check("... it leaves wPokedexNumHi at 0", gx.r8("wPokedexNumHi") == 0)
B.make_party((C("PIKACHU"), 60))
gx.clear_dex_flags()
run_call("GivePokemon16", {"B": T3 & 0xFF, "D": T3 >> 8, "C": 9})
gx.settle(stable=30)
check("GivePokemon16 (party): owned and seen of #196", flags() == only(("owned", D3), ("seen", D3)), flags().hex())
idle("gift")

# ================================================================ the hatch
B.make_party((C("PIKACHU"), 60), (T3, 5))
gx.clear_dex_flags()
gx.w8("wWhichPokemon", 1)
gx.call("HatchMakeMon", max_frames=3000, button="b")
check("HatchMakeMon: owned and seen of #196, nothing else", flags() == only(("owned", D3), ("seen", D3)), flags().hex())
check("... it leaves wPokedexNumHi at 0", gx.r8("wPokedexNumHi") == 0)
idle("hatch")

# ================================================================ DisplayPokedex (a script shows an entry and marks it seen)
gx.clear_dex_flags()
def set_hi():  # (at the instant of the call: DisplayPokedex takes the low byte in a, the high byte in wPokedexNumHi)
    gx.w8("wPokedexNumHi", T3 >> 8)


done = gx.call_async("DisplayPokedex", regs={"A": T3 & 0xFF}, on_start=set_hi)
for i in range(900):
    gx.tick()
    if done():
        break
    if i % 40 == 39:
        gx.press("b", after=4)
check("DisplayPokedex of the word $0103 returns", done())
check("... it marked #196 seen (SRAM range) and nothing else", flags() == only(("seen", D3)), flags().hex())
check("... wPokedexNumHi is 0 afterwards", gx.r8("wPokedexNumHi") == 0)
idle("DisplayPokedex")

# ================================================================ the Pokédex list
def open_dex():
    gx.start_menu("POKéDEX")
    gx.until_called("HandleMenuInput", None, max_frames=600)
    gx.tick(40)


def rows():
    """The 7 rows of the list: the number (3 digits) over the name, the ball tile in front of the name."""
    return [gx.screen_text(1, 2 + 2 * i, 3) + " " + gx.screen_text(4, 3 + 2 * i, 10).replace("?", " ") for i in range(7)]


gx.clear_dex_flags()
for n in (1, 2, 3, 25, 150, D1, D2, D3):
    gx.set_dex_flag("seen", n)
for n in (1, 25, D2, D3):
    gx.set_dex_flag("owned", n)
n_seen, n_owned = 8, 4
open_dex()
panel = (gx.screen_text(16, 2, 4), gx.screen_text(16, 3, 4).strip().replace("?", ""), gx.screen_text(16, 5, 4), gx.screen_text(16, 6, 4).strip().replace("?", ""))
check(f"the list: the panel counts {n_seen} seen and {n_owned} owned (both ranges counted)", panel[1] == str(n_seen) and panel[3] == str(n_owned), panel)
check("the list: the first rows are numbers 1-7, the seen ones named, the others dashed", rows()[0].startswith("001 BULBIZARRE") and rows()[2].startswith("003 FLORIZARRE") and
      "-----" in rows()[3], rows())
hmax = D3
for _ in range(50):  # Right: 7 rows at a time, down to the last offset (the highest seen number - 7)
    gx.press("right", after=6)
gx.tick(10)
r = rows()
check(f"the list: at the end the last row is #{D3} (ESSAI3, owned: the ball), the one above #{D2}, then #{D1}", r[6].startswith(str(D3)) and "ESSAI3" in r[6]
      and r[5].startswith(str(D2)) and "ESSAI2" in r[5] and r[4].startswith(str(D1)) and "ESSAI1" in r[4], r)
check("the list: the ball tile is in front of the owned ones (#196, #195) and not #194", gx.tile(3, 3 + 2 * 6) == 0x72 and gx.tile(3, 3 + 2 * 5) == 0x72
      and gx.tile(3, 3 + 2 * 4) != 0x72, (gx.tile(3, 15), gx.tile(3, 13), gx.tile(3, 11)))
check("the list: the scroll offset is the highest seen number - 7 (283), a word", gx.r8("wListScrollOffset") | gx.r8("wDexScrollOffsetHi") << 8 == hmax - 7
      and gx.r8("wDexMaxSeenMon") | gx.r8("wDexMaxSeenHi") << 8 == hmax, (gx.r8("wListScrollOffset"), gx.r8("wDexMaxSeenMon")))
gx.snap("1_list_end")
for _ in range(6):  # the cursor goes down to the last row (#196)
    gx.press("down", after=6)
gx.press("a", after=20)
gx.tick(20)
# PokedexGXWaitForButton loops on its own label (its hook counts iterations): the pages are counted with PokedexGXShowPage
gx.watch("PokedexGXWaitForButton", "PokedexGXShowPage", "ShowPokedexDataInternal")
gx.press("a")  # INFO
check("the data screen of the owned #196 is drawn and waits (the description)", gx.until_called("PokedexGXWaitForButton", "a", max_frames=2400))
gx.tick(20)
check(f"the data screen (the second range): name ESSAI3 and number {D3}", gx.screen_text(9, 2, 6) == "ESSAI3" and gx.screen_text(2, 8, 5).replace("?", "").endswith(str(D3)),
      (gx.screen_text(9, 2, 8), gx.screen_text(2, 8, 8)))
check("... #196 is owned (SRAM range): the height and weight are printed, not ???", gx.screen_text(13, 6, 3) != "???" and gx.screen_text(12, 8, 4) != "???",
      (gx.screen_text(9, 6, 11), gx.screen_text(9, 8, 11)))
gx.snap("2_data_196")
check("... the persistent pair holds the species word while the menu runs", gx.r8("wCurPartySpeciesHi") in (0, 1))


def next_page():
    shown = gx.hits["PokedexGXShowPage"]
    gx.press("a")
    ok_ = gx.until(lambda: gx.hits["PokedexGXShowPage"] > shown, None, max_frames=600)
    gx.tick(30)
    return ok_


# the pages: base stats (A), evolution (A), then A leaves the data screen
check("the base stats page is drawn", next_page())
t_ = gx.screen_text(1, 10, 14)
check("the base stats page of #196 (the first A after the description)", t_.startswith("STATS DE BASE"), t_)
base = B.base[T3]
num = lambda c, r: gx.screen_text(c, r, 3).strip().replace("?", "")
check("... its HP, Attack, Defense and Speed are the clone's (MEWTWO's: header of the word)",
      [num(6, 12), num(15, 12), num(6, 13), num(15, 13)] == [str(base[0]), str(base[1]), str(base[2]), str(base[4 - 1])],
      ([num(6, 12), num(15, 12), num(6, 13), num(15, 13)], base))
gx.snap("3_stats_196")
check("the evolution page is drawn", next_page())
check("the evolution page of #196 (MEWTWO's clone: no evolution)", gx.screen_text(1, 10, 9) == "EVOLUTION", gx.screen_text(1, 10, 12))
gx.press("a")
gx.tick(90)
check("back to the list (guard: no byte set at the menu)", not gx.hi_violations, gx.hi_violations[:3])
check("the species word is kept in the pair (cry and area use it)", gx.r8("wCurPartySpecies") == T3 & 0xFF and gx.r8("wCurPartySpeciesHi") == 1,
      (gx.r8("wCurPartySpecies"), gx.r8("wCurPartySpeciesHi")))
# CRY: PlayCry takes the word
B.forget()


def open_side_menu():
    """A on the list row: the side menu is open once its filled arrow is drawn (the INFO CRI ZONE RET text is always there)."""
    for _ in range(8):
        gx.press("a", after=4)
        for _ in range(60):
            if gx.screen_text(15, 10, 1) == "\u25b6":
                gx.tick(8)
                return True
            gx.tick()
    return False


check("the side menu opens again (the arrow is on INFO)", open_side_menu())
gx.press("down", after=10)
gx.press("a", after=4)  # CRI
gx.tick(90)
check("the side menu's CRY plays the cry of the word ($0103: a = 3, wCurSpeciesHi = 1)", (T3 & 0xFF, 1) in B.cries, B.cries)
# AREA: the nest screen names the species
gx.press("down", after=10)
gx.press("a", after=4)  # ZONE
for _ in range(400):
    gx.tick()
    if "ESSAI3" in gx.screen_text(0, 0, 20):
        break
t_ = gx.screen_text(0, 0, 20)
check("the side menu's AREA names the species of the word (NID DE ESSAI3)", "ESSAI3" in t_, t_)
gx.press("b", after=30)
gx.tick(90)
gx.press("b", after=20)  # leave the side menu
gx.tick(20)
gx.press("b", after=30)  # leave the Pokédex
idle("the Pokédex list")

# ---- a forced highest seen number above 255: the scroll arithmetic in words (the debug ROM has no entry that far)
gx.clear_dex_flags()
for n in (1, 2):
    gx.set_dex_flag("seen", n)
FORCED = 290
bank_h, addr_h = gx.sym["HandlePokedexListMenu.storeMaxSeenPokemon"]


def force_max(_):
    rf = gx.pb.register_file
    rf.D, rf.E = FORCED >> 8, FORCED & 0xFF


gx.pb.hook_register(bank_h, addr_h, force_max, None)
open_dex()
expected_first = lambda off: [f"{off + 1 + i:03d}" for i in range(7)]


def list_numbers():
    return [r[:3] for r in rows()]


check("forced max 290: the list starts at 001", list_numbers() == expected_first(0), list_numbers())
check("... the words: max 290 = $0122, offset 0", gx.r8("wDexMaxSeenMon") == FORCED & 0xFF and gx.r8("wDexMaxSeenHi") == 1 and gx.r8("wDexScrollOffsetHi") == 0)
offs = []
for i in range(46):
    gx.press("right", after=5)
    off = gx.r8("wListScrollOffset") | gx.r8("wDexScrollOffsetHi") << 8
    offs.append(off)
    if i in (36, 37, 38):
        pass
want = [min(7 * (i + 1), FORCED - 7) for i in range(46)]
check("forced max 290: Right moves 7 rows at a time and stops at 283 (across 255 -> 256)", offs == want and offs[-1] == 283, (offs[34:], want[34:]))
gx.tick(10)
check("... the last page shows 284-290", list_numbers() == expected_first(FORCED - 7), list_numbers())
gx.snap("4_list_283")
for i in range(3):  # Left from 283: 276, 269, ...
    gx.press("left", after=5)
off = gx.r8("wListScrollOffset") | gx.r8("wDexScrollOffsetHi") << 8
check("Left x3 from 283: 262", off == 262, off)
for _ in range(7):
    gx.press("left", after=5)
off = gx.r8("wListScrollOffset") | gx.r8("wDexScrollOffsetHi") << 8
check("Left x7 more: 213", off == 213, off)
gx.tick(10)
check("... the rows are 214-220 (numbers of 200 and above printed, flags read from SRAM: dashed)", list_numbers() == expected_first(213)
      and all("-----" in r for r in rows()), rows())
# 255 / 256 boundary of the rows: scroll to 252 and read 253-259 (a number >= 256 printed through wSpecies16Tmp)
for _ in range(6):
    gx.press("right", after=5)
off = gx.r8("wListScrollOffset") | gx.r8("wDexScrollOffsetHi") << 8
check("Right x6: 255", off == 255, off)
gx.tick(10)
check("... the rows read 256-262: the numbers across the byte boundary are 3 digits of a word", list_numbers() == expected_first(255), list_numbers())
# the one-row scroll uses the cursor: Down on the last row scrolls
for _ in range(8):
    gx.press("down", after=6)
off = gx.r8("wListScrollOffset") | gx.r8("wDexScrollOffsetHi") << 8
check("Down on the last visible row scrolls one entry at a time (255 -> 256 ... )", off > 255, off)
for _ in range(300):
    gx.press("up", after=3)
off = gx.r8("wListScrollOffset") | gx.r8("wDexScrollOffsetHi") << 8
check("Up past the top of the page scrolls back to the first entry (offset 0)", off == 0 and gx.r8("wDexScrollOffsetHi") == 0, off)
gx.press("b", after=30)
idle("the forced list")
gx.pb.hook_deregister(bank_h, addr_h)

# ================================================================ the pages of an owned species of 256+ that evolves (TEST_MON_1: four evolutions)
gx.clear_dex_flags()
gx.set_dex_flag("owned", D1)
gx.set_dex_flag("seen", D1)
open_dex()  # (the highest seen number is D1: the last offset is D1 - 7, #D1 is the last row)
for _ in range(50):
    gx.press("right", after=5)
for _ in range(6):
    gx.press("down", after=6)
check(f"the list: TEST_MON_1 (#{D1}) is the last row", rows()[6].startswith(f"{D1} ESSAI1"), rows())
check("the side menu opens", open_side_menu())
gx.press("a")
gx.until_called("PokedexGXWaitForButton", "a", max_frames=2400)
gx.tick(20)
pages = []
for k in range(4):
    shown = gx.hits["PokedexGXShowPage"]
    gx.press("a")
    if not gx.until(lambda: gx.hits["PokedexGXShowPage"] > shown, None, max_frames=300):
        break
    gx.tick(30)
    pages.append(" ".join(gx.screen_text(1, r, 18) for r in range(10, 17)))
    gx.snap(f"5_pages_of_test_mon_1_{k}")
check("TEST_MON_1: the base stats page and two evolution pages follow the description", len(pages) == 3, [p_[:40] for p_ in pages])
if len(pages) == 3:
    base1 = B.base[T1]
    check("... the stats page is BULBASAUR's (the header of the word)", str(base1[0]) in pages[0], pages[0][:60])
    check("... the first evolution page names ESSAI2 (level 15) and HERBIZARRE (the Leaf Stone)", "ESSAI2" in pages[1] and "HERBIZARRE" in pages[1], pages[1])
    check("... the second names ESSAI3 (the Thunder Stone) and FLORIZARRE (happiness)", "ESSAI3" in pages[2] and "FLORIZARRE" in pages[2], pages[2])
gx.tick(90)
check("the list is back and takes B", gx.screen_text(1, 1, 8) == "SOMMAIRE")
gx.press("b", after=20)
gx.tick(30)
gx.press("b", after=30)
check("... wPokedexNumHi and wCurPartySpeciesHi are 0 afterwards", gx.r8("wPokedexNumHi") == 0 and gx.r8("wCurPartySpeciesHi") == 0, (gx.r8("wPokedexNumHi"), gx.r8("wCurPartySpeciesHi")))
idle("the pages of TEST_MON_1")

# ================================================================ counts: the save screen and the rating
gx.clear_dex_flags()
for n in list(range(1, WF + 1)) + list(range(WF + 1, NF + 1)):
    gx.set_dex_flag("owned", n)
    gx.set_dex_flag("seen", n)
gx.call("DisplayDexRating", max_frames=3000, button="a")
seen_n, own_n = gx.r16("wDexRatingNumMonsSeen"), gx.r16("wDexRatingNumMonsOwned")
check(f"DisplayDexRating: the counts are words, {NF} seen and {NF} owned (both ranges)", (seen_n, own_n) == (NF, NF), (seen_n, own_n))
check("... the rating is chosen from the owned count capped at 254", gx.r8("hDexRatingNumMonsOwned") == 254, gx.r8("hDexRatingNumMonsOwned"))
gx.clear_dex_flags()
for n in range(1, 21):
    gx.set_dex_flag("owned", n)
    gx.set_dex_flag("seen", n)
gx.call("DisplayDexRating", max_frames=3000, button="a")
check("DisplayDexRating with 20 flags: 20 and 20, hDexRatingNumMonsOwned = 20", (gx.r16("wDexRatingNumMonsSeen"), gx.r16("wDexRatingNumMonsOwned"), gx.r8("hDexRatingNumMonsOwned")) == (20, 20, 20),
      (gx.r16("wDexRatingNumMonsSeen"), gx.r16("wDexRatingNumMonsOwned"), gx.r8("hDexRatingNumMonsOwned")))
# the text of the completion box prints the words
gx.clear_dex_flags()
for n in (1, 2, D3):
    gx.set_dex_flag("owned", n)
for n in (1, 2, 3, D3):
    gx.set_dex_flag("seen", n)
done = gx.call_async("PrintNumSeenMons", regs={"HL": gx.addr("wTileMap") + 20 * 4 + 4})
for _ in range(30):
    gx.tick()
    if done():
        break
check("PrintNumSeenMons: 4 seen (the SRAM flag included)", gx.screen_text(4, 4, 3).replace("?", "").strip() == "4", gx.screen_text(4, 4, 3))
done = gx.call_async("PrintNumOwnedMons", regs={"HL": gx.addr("wTileMap") + 20 * 5 + 4})
for _ in range(30):
    gx.tick()
    if done():
        break
check("PrintNumOwnedMons: 3 owned (the SRAM flag included)", gx.screen_text(4, 5, 3).replace("?", "").strip() == "3", gx.screen_text(4, 5, 3))
gx.clear_dex_flags()

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
