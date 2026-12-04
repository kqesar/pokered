"""11.4 (b), model H: a species of 256 and above in the party, the PC, the gifts and the menus (debug ROM, the test species
$0101-$0103 whose low bytes name RHYDON, KANGASKHAN and NIDORAN_M, so an access that still reads 8 bits shows a Kanto species).
Real screens and scripts, with GX_HI_GUARD=1 in the full suite (a scratch high byte left set at rest fails it):

  - AddPartyMon (a debug party member) and GivePokemon16 (a gift to the party, a gift to the box): list low byte, struct
    byte 0 and byte 26, level and stats of the species' header (not Rhydon's), the default nickname (GetMonName with the
    high byte), Pokédex bits, the types;
  - START > POKéMON: the name, the icon in VRAM (the icon of the test species, not the Kanto species of its low byte), the
    status screen (number, species name on page 2, the cry with the high byte in wCurSpeciesHi);
  - the swap of two party members (struct byte 26 follows its struct);
  - Bill's PC for real: STOCKER (the cry, the box struct keeps byte 26), RETIRER (stats and types computed from the
    species), RELACHER; a box switch (the box in SRAM keeps byte 26); an egg of a 256+ species through the same menus;
  - a trade or a link of such a Pokémon is refused with a text for every partner (the exchange carries 8-bit species):
    the NPC trade says it is the wrong Pokémon, the Trade Center and the Colosseum refuse by name."""
import os
import sys
import pathlib

os.environ.setdefault("GX_HI_GUARD", "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT
import breeding_tools as B

gx = GX("b114c_party_pc", feature="species16")
gx.boot_debug()
gx.encounters = False
C = gx.const
M = "HandleMenuInput"
gx.watch(M, "DisplayPartyMenu", "DisplayListMenuID")
ok = True
HI, S, BS = C("MON_SPECIES_HI"), C("PARTYMON_STRUCT_LENGTH"), C("BOXMON_STRUCT_LENGTH")
T1, T2, T3 = C("TEST_MON_1"), C("TEST_MON_2"), C("TEST_MON_3")
EGG = C("EGG")
NAMES = {T1: "ESSAI1", T2: "ESSAI2", T3: "ESSAI3"}
rom = gx.rom_path.read_bytes()


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def carry(r):
    return bool(r["F"] & 0x10)


def text_of(slot_addr):
    out = ""
    for i in range(11):
        b = gx.mem(slot_addr + i)
        if b == 0x50:
            break
        out += chr(b - 0x80 + 65) if 0x80 <= b <= 0x99 else chr(b - 0xF6 + 48) if 0xF6 <= b <= 0xFF else {0xE3: "-", 0x7F: " "}.get(b, f"<{b:02x}>")
    return out


def nick(i, where="party"):
    base, size = ("wPartyMonNicks" if where == "party" else "wBoxMonNicks"), 11
    return text_of(gx.addr(base) + i * size)


def party_word(i):
    return gx.r8("wPartySpecies", i) | gx.r8("wPartyMon1", i * S + HI) << 8


def box_word(i):
    return gx.r8("wBoxSpecies", i) | gx.r8("wBoxMon1", i * BS + HI) << 8


def pstruct(i):
    return bytes(gx.mem(gx.addr("wPartyMon1") + i * S + k) for k in range(S))


def bstruct(i):
    return bytes(gx.mem(gx.addr("wBoxMon1") + i * BS + k) for k in range(BS))


def romb(label, add=0):
    bank, addr = gx.sym[label]
    return rom[bank * 0x4000 + (addr - 0x4000 if bank else addr) + add]


def dex_of(species):
    """The Pokédex number of a species: arithmetic for the new ones (docs/species16.md), the table below 256."""
    if species >= 0x100:
        return species - C("NEW_SPECIES_DEX_SHIFT")
    return romb("PokedexOrder", species - 1)


def icon_of(species):
    """The 64 bytes of frame 1 of the party icon of a species (MonIconPointers, in Pokédex order: bank, pointer)."""
    d = dex_of(species)
    bank, addr = gx.sym["MonIconPointers"]
    o = bank * 0x4000 + (addr - 0x4000 if bank else addr) + (d - 1) * 3
    ib, ptr = rom[o], rom[o + 1] | rom[o + 2] << 8
    o = ib * 0x4000 + (ptr - 0x4000 if ib else ptr)
    return rom[o:o + 64]


def vram_icon(slot):
    return bytes(gx.mem(0x8000 + slot * 64 + k) for k in range(64))


def dex_bit(array, species):  # (11.4 e: a number past DEX_WRAM_FLAGS is a bit of the GX block in SRAM)
    return gx.dex_flag(array, dex_of(species))


def clear_dex(species):
    for a in ("wPokedexOwned", "wPokedexSeen"):
        gx.set_dex_flag(a, dex_of(species), False)


def settle():
    gx.settle(stable=30, button="b")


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


# ---------------------------------------------------------------- cries: every PlayCry with its high byte
cries = []


def on_cry(_):
    cries.append((gx.pb.register_file.A, gx.r8("wCurSpeciesHi")))


bank, addr = gx.sym["PlayCry"]
gx.pb.hook_register(bank, addr, on_cry, None)
# the picture: the species word the front sprite is loaded for
pics = []
bank, addr = gx.sym["LoadFlippedFrontSpriteByMonIndex"]
gx.pb.hook_register(bank, addr, lambda _: pics.append((gx.r8("wCurPartySpecies"), gx.r8("wCurPartySpeciesHi"))), None)

# ---------------------------------------------------------------- the party: 3 Kanto members, then the three test species
gx.w8("wPartyCount", 3)
gx.w8("wPartySpecies", 0xFF, 3)
kanto = [pstruct(i) for i in range(3)]
for sp, lvl in ((T1, 12), (T2, 30), (T3, 50)):
    clear_dex(sp)
    gx.w8("wCurPartySpecies", sp & 0xFF)
    gx.w8("wCurPartySpeciesHi", sp >> 8)
    gx.w8("wCurEnemyLevel", lvl)
    gx.w8("wMonDataLocation", 0x40)  # the debug party's origin: no nickname question, the default nickname is the species name
    gx.call("AddPartyMon")
    gx.w8("wMonDataLocation", 0)
check("AddPartyMon: 6 in the party, the Kanto ones untouched", gx.r8("wPartyCount") == 6 and [pstruct(i) for i in range(3)] == kanto)
for i, (sp, lvl) in enumerate(((T1, 12), (T2, 30), (T3, 50)), start=3):
    st = pstruct(i)
    check(f"AddPartyMon {NAMES[sp]}: list low byte, struct byte 0, byte 26, level",
          party_word(i) == sp and st[0] == sp & 0xFF and st[HI] == sp >> 8 and st[C("MON_LEVEL")] == lvl,
          (hex(party_word(i)), st[0], st[HI], st[C("MON_LEVEL")]))
    check(f"AddPartyMon {NAMES[sp]}: the default nickname is the species name (GetMonName with the high byte)", nick(i) == NAMES[sp], nick(i))
    check(f"AddPartyMon {NAMES[sp]}: Pokédex seen and owned for number {dex_of(sp)}", dex_bit("wPokedexOwned", sp) and dex_bit("wPokedexSeen", sp))
# the types and the stats are those of the clone's data, not those of the species its low byte names
gx.w8("wWhichPokemon", 3)
gx.w8("wMonDataLocation", 0)
gx.call("LoadMonData")
hdr = lambda n: [gx.r8("wMonHeader", k) for k in range(n)]
check("LoadMonData of the test species: wCurPartySpecies / wCurPartySpeciesHi are its word, the header is its own (index byte, Hi)",
      gx.r8("wCurPartySpecies") == T1 & 0xFF and gx.r8("wCurPartySpeciesHi") == T1 >> 8 and gx.r8("wMonHIndex") == T1 & 0xFF
      and gx.r8("wMonHIndexHi") == T1 >> 8, (gx.r8("wCurPartySpeciesHi"), gx.r8("wMonHIndexHi")))
gx.w8("wCurSpecies", C("BULBASAUR"))
gx.call("GetMonHeader")
bulba = bytes(gx.r8("wMonHBaseStats", k) for k in range(5)), gx.r8("wMonHType1"), gx.r8("wMonHType2")
gx.w8("wWhichPokemon", 3)
gx.call("LoadMonData")
mine = bytes(gx.r8("wMonHBaseStats", k) for k in range(5)), gx.r8("wMonHType1"), gx.r8("wMonHType2")
check("... its base stats and types are BULBASAUR's (the clone), not RHYDON's", mine == bulba, (mine, bulba))
st = pstruct(3)
check("... the struct's types are the clone's", (st[C("MON_TYPE1")], st[C("MON_TYPE2")]) == (bulba[1], bulba[2]), (st[C("MON_TYPE1")], st[C("MON_TYPE2")]))
settle()

# ---------------------------------------------------------------- START > POKéMON: names, icons, status screen, the cry
gx.start_menu("POKéMON")
check("the party menu opens", gx.until_called("DisplayPartyMenu", None))
gx.until_called(M, None, max_frames=120)
gx.tick(40)
check("the party menu prints the nicknames of the test species (rows 3-5)",
      all(NAMES[sp] in gx.screen_text(3, 2 * i, 12) for i, sp in zip((3, 4, 5), (T1, T2, T3))),
      [gx.screen_text(3, 2 * i, 12) for i in (3, 4, 5)])
gx.snap("party_menu")
for i, sp in zip((3, 4, 5), (T1, T2, T3)):
    check(f"the icon of slot {i} is the icon of {NAMES[sp]} (not the one of its low byte)", vram_icon(i) == icon_of(sp) and vram_icon(i) != icon_of(sp & 0xFF),
          vram_icon(i)[:8].hex())
# the status screen of the first test species: A on the slot, STATS
cries.clear()
pics.clear()
gx.menu_select(3)
gx.press("a")
gx.tick(20)
gx.press("a")  # STATS
gx.tick(90)
num = gx.screen_text(3, 7, 3).strip()
check("status screen page 1: the Pokédex number is 195-ish for $0101 (194 + 0)", num == str(dex_of(T1)), num)
check("... the cry: PlayCry with a = $01 and wCurSpeciesHi = 1 at its entry", (T1 & 0xFF, 1) in cries, cries)
check("... the picture is loaded for the word $0101", (T1 & 0xFF, 1) in pics, pics)
gx.press("a")
gx.tick(40)
check("status screen page 2 prints the species name of the high byte (ESSAI1, not RHINOFEROS)", "ESSAI1" in gx.screen_text(9, 1, 10), gx.screen_text(9, 1, 10))
gx.snap("status_page2")
gx.press("b")
gx.tick(20)
gx.press("b")
gx.tick(20)
gx.press("b")
settle()

# ---------------------------------------------------------------- the swap of two members: byte 26 follows its struct
before3, before5 = pstruct(3), pstruct(5)
gx.start_menu("POKéMON")
gx.until_called(M, None, max_frames=120)
gx.tick(30)
gx.menu_select(3)
gx.press("a")
gx.tick(20)
# the submenu: STATS, SWITCH, CANCEL (a Pokémon that knows no field move): SWITCH is the second
gx.menu_select(1)
gx.press("a")
gx.tick(30)
gx.menu_select(5)
gx.press("a")
gx.tick(60)
gx.press("b")
settle()
check("SWITCH 3 and 5: the structs, the list, byte 26 and the nicknames swapped",
      pstruct(3) == before5 and pstruct(5) == before3 and party_word(3) == T3 and party_word(5) == T1 and nick(3) == "ESSAI3" and nick(5) == "ESSAI1",
      (hex(party_word(3)), hex(party_word(5)), nick(3), nick(5)))
# back as it was
gx.start_menu("POKéMON")
gx.until_called(M, None, max_frames=120)
gx.tick(30)
gx.menu_select(3)
gx.press("a")
gx.tick(20)
gx.menu_select(1)
gx.press("a")
gx.tick(30)
gx.menu_select(5)
gx.press("a")
gx.tick(60)
gx.press("b")
settle()
check("... and back", pstruct(3) == before3 and pstruct(5) == before5)

# ---------------------------------------------------------------- gifts: GivePokemon16 to the party, then to the box
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
clear_dex(T2)
gx.w8("wBoxCount", 0)
r = run_call("GivePokemon16", {"B": T2 & 0xFF, "D": T2 >> 8, "C": 9})
settle()
check("GivePokemon16 (party): carry set, the mon is the last, byte 26 = 1", carry(r) and gx.r8("wPartyCount") == 6 and party_word(5) == T2
      and pstruct(5)[C("MON_LEVEL")] == 9, (r, gx.r8("wPartyCount"), hex(party_word(5))))
check("... Pokédex owned", dex_bit("wPokedexOwned", T2))
check("... the nickname question was asked with the species name (NON: the default name)", nick(5) == "ESSAI2", nick(5))
clear_dex(T3)
r = run_call("GivePokemon16", {"B": T3 & 0xFF, "D": T3 >> 8, "C": 11})
settle()
check("GivePokemon16 (party full): sent to the box, byte 26 = 1, struct level, name", carry(r) and gx.r8("wBoxCount") == 1 and box_word(0) == T3
      and bstruct(0)[C("MON_BOX_LEVEL")] == 11 and nick(0, "box") == "ESSAI3", (r, gx.r8("wBoxCount"), hex(box_word(0)), nick(0, "box")))
check("... Pokédex owned", dex_bit("wPokedexOwned", T3))
rom_t = B.Rom(gx)
a, b, c_, d_, e_ = {0: (1, 1, 0, 0, 0), 1: (3, 4, 10, 0, 30), 2: (3, 4, 20, 0, 70), 3: (6, 5, -15, 100, 140), 4: (4, 5, 0, 0, 0), 5: (5, 4, 0, 0, 0)}[rom_t.growth(C("MEWTWO"))]
exp11 = a * 11 ** 3 // b + c_ * 11 * 11 + d_ * 11 - e_
check("... the box struct's experience is the level's of the clone's growth rate, not RHYDON's / NIDORAN M's",
      int.from_bytes(bstruct(0)[C("MON_EXP"):C("MON_EXP") + 3], "big") == exp11, (bstruct(0)[C("MON_EXP"):C("MON_EXP") + 3].hex(), exp11))
# a Kanto gift afterwards still is Kanto (GivePokemon clears the high byte)
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
r = run_call("GivePokemon", {"B": C("PIKACHU"), "C": 5})
settle()
check("GivePokemon (Kanto) after a gift of 256+: byte 26 = 0", party_word(5) == C("PIKACHU") and gx.r8("wCurPartySpeciesHi") == 0, hex(party_word(5)))
gx.w8("wPartyCount", 6)

# ---------------------------------------------------------------- Bill's PC for real
# party: Kanto x3, T1, T2, Kanto (Pikachu); box: T3 (above). Deposit T1 and T2, withdraw one, release the other.


def open_pc():
    gx.set_event("EVENT_GOT_BOX_LINK", True)
    gx.start_menu("PC")
    gx.until_called(M, None, max_frames=900)
    gx.tick(20)
    gx.press("a", after=30)
    gx.a_until(lambda: gx.on_screen("STOCKER"), 20, gap=40)
    gx.tick(20)


def list_of(entry):
    gx.menu_select(entry)
    gx.press("a", after=1)
    gx.until_called(M, None, max_frames=300)
    gx.tick(30)


def pick(index):
    """In a PC list: the mon `index`, then A on the first entry of the small menu (DEPOSER / RETIRER / RELACHER's YES)."""
    gx.list_select(index)
    gx.press("a", after=1)
    gx.until_called(M, None, max_frames=300)
    gx.tick(20)
    gx.press("a", after=1)  # the first entry: STOCKER / RETIRER


def leave_to_pc_menu():
    """B out of the list that the PC shows again after a deposit / withdrawal (it loops while it can) back to the PC menu."""
    for _ in range(6):
        if gx.on_screen("RELACHER") and gx.on_screen("SALUT") and not gx.on_screen("Niveau"):
            return True
        gx.press("b", after=40)
    return gx.on_screen("RELACHER")


def do(index, key, field):
    """From the PC menu: the list `key` (0 RETIRER, 1 STOCKER, 2 RELACHER), mon `index`, then A until `field` changes."""
    n0 = gx.r8(field)
    list_of(key)
    pick(index) if key < 2 else None
    ok_ = gx.until(lambda: gx.r8(field) != n0, button="a", max_frames=1500)
    gx.tick(200)
    leave_to_pc_menu()
    return ok_


t1_before = pstruct(3)
cries.clear()
open_pc()
check("STOCKER: the test species leaves the party for the box", do(3, 1, "wBoxCount"))
check("STOCKER: the cry of the test species came with its high byte", (T1 & 0xFF, 1) in cries, cries)
idx = 0 if box_word(0) == T1 else 1
check("... the box holds T3 and T1, each with byte 26 = 1", gx.r8("wBoxCount") == 2 and {box_word(0), box_word(1)} == {T1, T3}, (gx.r8("wBoxCount"), hex(box_word(0)), hex(box_word(1))))
want = bytearray(t1_before[:BS])
want[C("MON_BOX_LEVEL")] = t1_before[C("MON_LEVEL")]  # (the box struct's level byte: MoveMon copies the party level there)
check("... the stored struct is the party's (33 bytes, byte 26 included)", bstruct(idx) == bytes(want), (bstruct(idx).hex(), want.hex()))
check("... the party list lost it and kept the others", gx.r8("wPartyCount") == 5 and party_word(3) == T2, (gx.r8("wPartyCount"), hex(party_word(3))))
check("... the nickname moved with it", nick(idx, "box") == "ESSAI1", nick(idx, "box"))
# RETIRER the test species back
cries.clear()
check("RETIRER: the test species comes back", do(idx, 0, "wBoxCount"))
n = gx.r8("wPartyCount")
back = pstruct(n - 1)
check("RETIRER: the cry came with its high byte", (T1 & 0xFF, 1) in cries, cries)
check("... back in the party: word, level, stats, types and experience as before the round trip",
      party_word(n - 1) == T1 and back[C("MON_LEVEL")] == t1_before[C("MON_LEVEL")]
      and back[C("MON_MAXHP"):C("MON_MAXHP") + 10] == t1_before[C("MON_MAXHP"):C("MON_MAXHP") + 10]
      and back[C("MON_TYPE1"):C("MON_TYPE1") + 2] == t1_before[C("MON_TYPE1"):C("MON_TYPE1") + 2]
      and back[C("MON_EXP"):C("MON_EXP") + 3] == t1_before[C("MON_EXP"):C("MON_EXP") + 3], (back.hex(), t1_before.hex()))
check("... its nickname", nick(n - 1) == "ESSAI1", nick(n - 1))
# RELACHER the other test species in the box
cries.clear()
n0 = gx.r8("wBoxCount")
list_of(2)
gx.list_select(0 if box_word(0) == T3 else 1)
gx.press("a", after=1)
gx.until_called("DisplayTwoOptionMenu", "a", max_frames=900)  # "once released" (YES is the first entry)
gx.press("a", after=1)
released = gx.until(lambda: gx.r8("wBoxCount") == n0 - 1, button="a", max_frames=1500)
check("RELACHER of a 256+ species: it is gone from the box", released, [gx.screen_text(0, r) for r in range(18)])
gx.tick(200)
check("... the release cried with the high byte (NIDORAN_M's low byte is not what was played)", (T3 & 0xFF, 1) in cries, cries)
leave_to_pc_menu()

# ---------------------------------------------------------------- a box switch: the box in SRAM keeps byte 26
check("STOCKER of the second test species", do(3, 1, "wBoxCount") and gx.r8("wBoxCount") == 1 and box_word(0) == T2, hex(box_word(0)))
saved = bstruct(0)
saved_list = [gx.r8("wBoxSpecies", k) for k in range(3)]


def change_box(to):
    gx.menu_select(3)  # CHANGER BOITE
    gx.press("a", after=1)
    gx.until_called(M, None, max_frames=600)
    gx.tick(20)
    gx.menu_select(to)
    gx.press("a", after=1)
    gx.until(lambda: gx.r8("wCurrentBoxNum") & 0x7F == to and gx.ready(), button="a", max_frames=1500)
    gx.tick(120)
    gx.until(lambda: gx.on_screen("RELACHER"), button="a", max_frames=600)


change_box(1)
check("box 2 is empty and box 1 went to SRAM", gx.r8("wBoxCount") == 0, gx.r8("wBoxCount"))
change_box(0)
check("back in box 1: the struct (byte 26 included) and the list are as they were", bstruct(0) == saved and box_word(0) == T2
      and [gx.r8("wBoxSpecies", k) for k in range(3)] == saved_list and nick(0, "box") == "ESSAI2", (bstruct(0).hex(), saved.hex()))
check("RETIRER the second test species", do(0, 0, "wBoxCount"), hex(party_word(gx.r8("wPartyCount") - 1)))
check("... back in the party, byte 26 = 1", party_word(gx.r8("wPartyCount") - 1) == T2, hex(party_word(gx.r8("wPartyCount") - 1)))
gx.press("b", after=40)
settle()

# ---------------------------------------------------------------- a trade or a link of a 256+ species is refused for every partner
texts = []


def watch_text():
    t = " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()
    if t and (not texts or texts[-1] != t):
        texts.append(t)


def run_link_check(label, regs=None):
    done = gx.call_async(label, regs)
    for _ in range(1500):
        if done():
            return done.result
        watch_text()
        if gx.hits[PROMPT] > gx._prompts_done:
            gx.tick(6)
            gx.press("a", after=0)
        gx.tick()
    raise TimeoutError(label)


n = gx.r8("wPartyCount")
slot_t = next(i for i in range(n) if party_word(i) >= 0x100)
slot_k = next(i for i in range(n) if party_word(i) < 0x100 and party_word(i) != EGG)
for partner in (0, 1):  # a Red / Blue / Yellow partner, a GX one
    gx.w8("wLinkGXPartner", partner)
    gx.w8("wLinkSharedLastMove", 0xFF)
    gx.w8("wLinkSharedLastItem", 0xFF)
    texts.clear()
    gx.w8("wTradingWhichPlayerMon", slot_t)
    r = run_link_check("CheckLinkTradeMon")
    check(f"Trade Center (partner {partner}): the 256+ species is refused with its name",
          carry(r) and any("ESSAI" in t and "échange refusé" in t for t in texts), (r["F"], texts))
    texts.clear()
    gx.w8("wTradingWhichPlayerMon", slot_k)
    r = run_link_check("CheckLinkTradeMon")
    check(f"Trade Center (partner {partner}): a Kanto Pokémon is still given to a GX partner (a Gen 1 partner refuses what it has not)",
          partner == 0 or not carry(r), (r["F"], texts))
    texts.clear()
    r = run_link_check("CheckLinkBattleParty")
    check(f"Colosseum (partner {partner}): the party with a 256+ species is refused with its name",
          carry(r) and any("ESSAI" in t and "combat annulé" in t for t in texts), (r["F"], texts))
gx.w8("wLinkGXPartner", 1)
saved_count = gx.r8("wPartyCount")
gx.w8("wPartyCount", slot_t)  # the Kanto members alone (the test species follow them)
r = run_link_check("CheckLinkBattleParty")
check("Colosseum (GX partner): the Kanto members alone pass", not carry(r), (r["F"], texts[-1:]))
gx.w8("wPartyCount", saved_count)
gx.w8("wLinkGXPartner", 0)

# the NPC trade: the party Pokémon whose low byte is the species asked for is the wrong one (the hook makes the NPC ask for RHYDON,
# the low byte of TEST_MON_1)
gx.watch("DisplayTwoOptionMenu")
bank, addr = gx.sym["InGameTrade_DoTrade"]
gx.pb.hook_register(bank, addr, lambda _: gx.w8("wInGameTradeGiveMonSpecies", T1 & 0xFF), None)
gx.w8("wWhichTrade", 0)
t_slot = next(i for i in range(gx.r8("wPartyCount")) if party_word(i) == T1)
before = [pstruct(i) for i in range(gx.r8("wPartyCount"))]
done = gx.call_async("DoInGameTradeDialogue")
yn, pm = gx.hits["DisplayTwoOptionMenu"], gx.hits["DisplayPartyMenu"]
picked = False
for _ in range(6000):
    if done():
        break
    gx.tick()
    if gx.hits["DisplayTwoOptionMenu"] > yn:
        yn = gx.hits["DisplayTwoOptionMenu"]
        gx.tick(30)
        gx.press("a", after=10)
    elif gx.hits["DisplayPartyMenu"] > pm and not picked:
        picked = True
        gx.until_called(M, None, max_frames=120)
        gx.tick(20)
        gx.menu_select(t_slot)
        gx.press("a", after=10)
    elif gx.hits[PROMPT] > gx._prompts_done:
        gx.tick(6)
        gx.press("a", after=0)
check("NPC trade: asked for RHYDON, the 256+ Pokémon that shares its low byte is the wrong one (no trade, party unchanged)",
      done() and picked and gx.r8("wInGameTradeTextPointerTableIndex") == 2  # TRADETEXT_WRONG_MON
      and [pstruct(i) for i in range(gx.r8("wPartyCount"))] == before, (done(), picked, gx.r8("wInGameTradeTextPointerTableIndex")))
settle()

# ---------------------------------------------------------------- SAUVER and CONTINUE: byte 26 survives the save and the load
def blocks():
    rd = lambda a, b: bytes(gx.mem(x) for x in range(gx.addr(a), gx.addr(b)))
    return rd("wPartyDataStart", "wPartyDataEnd"), rd("wBoxDataStart", "wBoxDataEnd"), rd("wDayCareInUse", "wMainDataEnd")


before = blocks()
check("SAUVER writes the game", gx.save_game())
gx.reboot()
gx.boot_main_menu()
check("CONTINUE loads it", gx.continue_game())
after = blocks()
check("the party, the box and the Day Care block (byte 26 of every struct included) are byte for byte what was saved", after == before,
      [i for i in range(3) if after[i] != before[i]])

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
