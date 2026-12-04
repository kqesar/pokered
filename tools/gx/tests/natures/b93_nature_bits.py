"""B9.3: the ability slot (bits 5-6 of the nature byte) and the new struct bytes, from every writer (debug ROM;
docs/save-v5.md "New Pokémon").

  init      InitMonGXBytes, the routine every new Pokémon goes through (hook HOOK_INIT_MON_GX_BYTES), by origin: a link
            Pokémon keeps the slot it came with; a caught one keeps the battle's slot (0 there: drawn as wild); a boss
            takes the slot of its byte (1 for a slot its species lacks); a trade gets slot 1; a gift draws 1 or 2; a nature
            byte that is not a nature becomes nature 0; bytes 24-26 (item, ball, spare) are written 0 whatever was there
            (the item and ball stubs of B9.5 / B9.7), except a link Pokémon's 24-26 (B9.9, 11.6); the marker is set; de is kept;
  mint      ApplyMint keeps the slot (each of the 4 values) and the marker;
  boss      ReadTrainer of a boss party: the table's natures, each Pokémon with a slot (1-3), the same at a rematch;
  trade     AddPartyMon of an in-game trade (wMonDataLocation $80): slot 1; a gift (0): slot 1 or 2;
  link      _AddEnemyMonToPlayerParty (a Pokémon received by cable) keeps the slot, item and ball of its struct (checked
            by FinishLinkParty), byte 26 written 0; EncodeLinkParty sends every nature byte without its slot ($80-$98, what an 8.0
            takes), the model of link_tools;
  berries   BAIE (+10 HP), BAIE DOREE (+30 HP) and BAIE MIRACLE (cures the poison) used from the real bag on a party
            Pokémon, one used each; PIERRE STASE is no longer a key item (TOSS works)."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import link_tools as L
import nature_tools as N

gx = GX("b93_nature_bits", video=False, feature="natures")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True
LIST, MENU, PARTY = "DisplayListMenuID", "HandleMenuInput", "DisplayPartyMenu"
gx.watch(LIST, MENU, PARTY)


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


ROM = gx.rom_path.read_bytes()
bank, addr = gx.sym["MonAbilities"]
TABLE = ROM[bank * 0x4000 + addr - 0x4000:][:(C("NUM_POKEMON_INDEXES") + 1) * 3]
has2 = lambda sp: bool(TABLE[(sp - 1) * 3 + 1])
WITH2 = next(sp for sp in range(1, C("NUM_POKEMON_INDEXES")) if has2(sp) and TABLE[(sp - 1) * 3])
WITHOUT2 = next(sp for sp in range(1, C("NUM_POKEMON_INDEXES")) if not has2(sp) and TABLE[(sp - 1) * 3])
NAT, ITEM = C("MON_NATURE", "MON_ITEM")
STRUCT = gx.mon_addr(0)
SLOT = lambda b: b >> 5 & 3
saved = bytes(gx.mem(STRUCT + i) for i in range(44))


def init(species, byte, origin):
    """InitMonGXBytes on party struct 1 (species, bytes 24-26 dirtied first): (nature byte, bytes 24-26, de kept)."""
    gx.set_mem(STRUCT, species)
    for k in range(3):
        gx.set_mem(STRUCT + ITEM + k, 0xFF)
    de = STRUCT + NAT
    out = gx.call("InitMonGXBytes", {"A": byte, "C": C(origin), "D": de >> 8, "E": de & 0xFF})
    return gx.mem(de), bytes(gx.mem(STRUCT + ITEM + k) for k in range(3)), (out["D"] << 8 | out["E"]) == de


bad = []
cases = [("NEW_MON_LINK", WITH2, 0x80 | 3 << 5 | 5, {0x80 | 3 << 5 | 5}), ("NEW_MON_LINK", WITH2, 0x80 | 5, {0x85}),
         ("NEW_MON_CAUGHT", WITH2, 0x80 | 2 << 5 | 9, {0x80 | 2 << 5 | 9}), ("NEW_MON_CAUGHT", WITH2, 0x80 | 1 << 5 | 9, {0xA9}),
         ("NEW_MON_BOSS", WITH2, 0x80 | 2 << 5 | 15, {0x80 | 2 << 5 | 15}), ("NEW_MON_BOSS", WITHOUT2, 0x80 | 2 << 5 | 15, {0x80 | 1 << 5 | 15}),
         ("NEW_MON_TRADE", WITH2, 0x80 | 7, {0xA7}), ("NEW_MON_TRADE", WITH2, 0x80 | 2 << 5 | 7, {0xA7}),
         ("NEW_MON_GIFT", WITH2, 0x80 | 11, {0xAB, 0xCB}), ("NEW_MON_CAUGHT", WITH2, 0x80 | 11, {0xAB, 0xCB}),
         ("NEW_MON_GIFT", WITHOUT2, 0x80 | 11, {0xAB}), ("NEW_MON_EGG", WITH2, 0x80 | 4, {0xA4, 0xC4}),
         ("NEW_MON_LINK", WITH2, 0x80 | 3 << 5 | 31, {0x80 | 3 << 5}), ("NEW_MON_TRADE", WITH2, 0x1F, {0xA0}),
         ("NEW_MON_GIFT", WITH2, 0x80 | 24, {0x80 | 1 << 5 | 24, 0x80 | 2 << 5 | 24})]
for origin, sp, byte, want in cases:
    seen = set()
    for _ in range(12 if len(want) > 1 else 1):
        got, rest, de_ok = init(sp, byte, origin)
        seen.add(got)
        want_rest = bytes([0xFF, 0xFF, 0xFF]) if origin == "NEW_MON_LINK" else bytes(3)  # B9.9, 11.6: the cable keeps the item, ball and byte 26 it checked
        if got not in want or rest != want_rest or not de_ok:
            bad.append((origin, hex(byte), hex(got), rest.hex(), de_ok))
    if seen != want:
        bad.append((origin, hex(byte), "seen", sorted(map(hex, seen))))
check("init: InitMonGXBytes by origin (link / caught keep the slot, boss its byte's, trade 1, gift / egg / caught 0 drawn 1-2), "
      "nature validated, marker set, bytes 24-26 = 0 (a cable Pokemon keeps 24-25, B9.9), de kept", not bad, bad[:4])
for i, b in enumerate(saved):
    gx.set_mem(STRUCT + i, b)

# ---------------------------------------------------------------- mint
bad = []
for slot in range(4):
    gx.set_mem(STRUCT + NAT, 0x80 | slot << 5 | C("SERIOUS"))
    gx.w8("wCurItem", C("MINT_ADAMANT"))
    gx.call("ApplyMint", {"D": STRUCT >> 8, "E": STRUCT & 0xFF})
    if gx.mem(STRUCT + NAT) != 0x80 | slot << 5 | C("ADAMANT"):
        bad.append((slot, hex(gx.mem(STRUCT + NAT))))
check("mint: ApplyMint sets the nature and keeps the slot (0-3) and the marker", not bad, bad)
for i, b in enumerate(saved):
    gx.set_mem(STRUCT + i, b)

# ---------------------------------------------------------------- boss
runs = []
for _ in range(2):
    gx.call("ReadTrainer", on_start=lambda: (gx.set_opponent_trainer("LANCE"), gx.w8("wTrainerNo", 2), gx.w8("wLinkState", 0)),
            on_return=lambda: gx.w8("wCurOpponent", 0))
    runs.append([gx.nature_byte(i, "enemy") for i in range(gx.r8("wEnemyPartyCount"))])
check("boss: LANCE 2, each Pokémon has a slot (1-3), the same at a rematch, bytes 25-26 = 0 (byte 24 is the boss item, B9.5)",
      runs[0] == runs[1] and all(SLOT(b) for b in runs[0]) and all(gx.struct33(i, "enemy")[ITEM + 1:ITEM + 3] == bytes(2) for i in range(len(runs[0]))),
      [hex(b) for b in runs[0]])


# ---------------------------------------------------------------- trade, gift
def add_party(location):
    def start():
        gx.w8("wPartyCount", 5)
        gx.w8("wPartySpecies", 0xFF, 5)
        gx.w8("wCurPartySpecies", WITH2)
        gx.w8("wCurEnemyLevel", 5)
        gx.w8("wMonDataLocation", location)
        gx.w8("wIsInBattle", 0)
    with gx.stub("AskName"):
        gx.call("AddPartyMon", on_start=start, on_return=lambda: gx.w8("wMonDataLocation", 0))
    return gx.struct33(5)


raw = add_party(0x80)
check("trade: an in-game trade (wMonDataLocation $80) gets slot 1, bytes 24-26 = 0", SLOT(raw[NAT]) == 1 and raw[ITEM:ITEM + 3] == bytes(3)
      and N.is_v5_struct(raw), hex(raw[NAT]))
slots = {SLOT(add_party(0)[NAT]) for _ in range(16)}
check("gift: a gift (wMonDataLocation 0) draws slot 1 or 2", slots == {1, 2}, slots)
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)

# ---------------------------------------------------------------- link
loaded = gx.addr("wLoadedMon")  # (the trade loads the received struct there, then calls it)
for i in range(44):
    gx.set_mem(loaded + i, saved[i])
gx.set_mem(loaded + NAT, 0x80 | 3 << 5 | 6)
gx.set_mem(loaded + ITEM, 0x0B)  # an item and a ball (FinishLinkParty has checked them), byte 26 dirty
gx.set_mem(loaded + ITEM + 1, 0x02)
gx.set_mem(loaded + ITEM + 2, 0x55)
gx.w8("wCurPartySpecies", saved[0])
with gx.stub("AskName"):
    gx.call("_AddEnemyMonToPlayerParty")
raw = gx.struct33(5)
check("link: _AddEnemyMonToPlayerParty keeps the slot, the item, the ball and byte 26 of the received struct (B9.9; 11.6: byte 26 and the move bits were bounded by FinishLinkParty)",
      gx.r8("wPartyCount") == 6 and raw[NAT] == 0x80 | 3 << 5 | 6 and raw[ITEM:ITEM + 3] == bytes([0x0B, 0x02, 0x55]), (gx.r8("wPartyCount"), hex(raw[NAT]), raw[24:27].hex()))
for s in range(6):
    gx.set_mem(gx.mon_addr(s) + NAT, 0x80 | (s % 4) << 5 | (3 * s + 1))
party = [bytes(gx.mem(gx.mon_addr(s) + i) for i in range(44)) for s in range(6)]
gx.call("EncodeLinkParty")
chan = bytes(gx.mem(gx.addr("wLinkOwnSideChannel") + i) for i in range(35))
want = L.side_channel([L.encode_struct(r)[1] for r in party])
natures = [chan[4 + 5 * s + 1] for s in range(6)]
check("link: EncodeLinkParty sends the natures without their slot ($80-$98), the side channel of the model",
      chan == want and natures == [0x80 | (3 * s + 1) for s in range(6)], [hex(n) for n in natures])
for s in range(6):
    for i, b in enumerate(party[s]):
        gx.set_mem(gx.mon_addr(s) + i, b)
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)


# ---------------------------------------------------------------- berries
def use(item, slot):
    """USE `item` (2 in a bag of its own) on party mon `slot` from the real menus: the quantity left."""
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)
    index = gx.give_item(item, 2)
    gx.start_menu("OBJET")
    assert gx.until_called(LIST, None), "bag"
    gx.list_select(index)
    gx.press("a")
    assert gx.until_called(MENU, None), "USE / TOSS"
    gx.press("a")
    assert gx.until_called(PARTY, None), "party menu"
    gx.until_called(MENU, None, max_frames=120)
    gx.menu_select(slot)
    gx.tick(6)
    gx.press("a")
    for _ in range(300):
        gx.tick(2)
        if gx.screen_text(18, 16, 1) == "▼":
            gx.press("a", after=4)
        if gx.r8("wBagItems", 1) == 1:
            break
    gx.settle(stable=30, button="b")
    return gx.r8("wBagItems", 1) if gx.r8("wNumBagItems") else 0


hp = lambda: (gx.r16("wPartyMon1HP"), gx.r16("wPartyMon1MaxHP"))
maxhp = hp()[1]
for item, gain in (("BERRY", 10), ("GOLD_BERRY", 30)):
    gx.w16("wPartyMon1HP", 1)
    left = use(item, 0)
    check(f"berries: {item} from the bag heals {gain} HP, one used", hp()[0] == min(maxhp, 1 + gain) and left == 1, (hp(), left))
gx.w8("wPartyMon1Status", 1 << C("PSN"))
left = use("MIRACLEBERRY", 0)
check("berries: MIRACLEBERRY from the bag cures the poison, one used", gx.r8("wPartyMon1Status") == 0 and left == 1, (gx.r8("wPartyMon1Status"), left))
gx.w16("wPartyMon1HP", maxhp)
gx.w8("wNumBagItems", 0)
gx.w8("wBagItems", 0xFF)
gx.give_item("EVERSTONE", 1)
regs = gx.call("IsKeyItem", on_start=lambda: gx.w8("wCurItem", C("EVERSTONE")))
check("PIERRE STASE is not a key item (IsKeyItem: wIsKeyItem 0)", gx.r8("wIsKeyItem") == 0, gx.r8("wIsKeyItem"))
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
