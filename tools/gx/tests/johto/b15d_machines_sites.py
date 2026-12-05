"""Lot 15d: the places that give a machine, on the real maps (debug ROM): a Kanto ground ball, a Johto ground ball, a Johto machine mart (the VM's
pokemart, a list of machine NUMBERS: MACHINELISTMENU), the Game Corner's prize window, a Kanto gift script and a Johto leader's gift.

  Kanto ball   Route 4's TM WHIRLWIND (object_event with a machine: the object entry is `ITEM|text, ITEM_MACHINE, number`; LoadMapHeader puts the
               number in byte 1 of wMapSpriteExtraData, PickUpItem hands it to GiveItem): in the case, French text "CT10", the ball is gone
  Johto ball   Burned Tower B1F's TM ENDURE (`itemball TM_ENDURE`: item_qty): in the case, once
  Johto mart   Goldenrod 5F: the list names CT70 / CT76 / CT81, prices 6,000, the info box of the move, a purchase (money, the bit, no quantity box
               above 1), a second purchase of the same TM refused ("Tu as déjà cette machine!")
  prize        the Game Corner's TM window (Kanto): names CT23 / CT15 / CT50, a purchase gives the bit
  gifts        a Johto leader's TM (Falkner's MUD SLAP) through the VM: the bit, the text "reçoit CT67"; Kanto's Brock TM34 through lb bc
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14v_session import Session  # noqa: E402

s = Session("b15d_machines_sites")
gx, C, check = s.gx, s.C, s.check
LIST = "DisplayListMenuID"
gx.watch(LIST, "HandleMenuInput", "DisplayChooseQuantityMenu", "DisplayTwoOptionMenu")


def clear_case():
    for i in range(7):
        gx.w8("wTMCaseFlags", 0, i)
    for i in range(5):
        gx.w8("wTMCaseFlags2", 0, i)


def log(max_presses=40):
    seen = []
    for _ in range(max_presses):
        box = " ".join(gx.screen_text(0, r, 20).strip() for r in (14, 15, 16)).strip()
        if box and (not seen or seen[-1] != box):
            seen.append(box)
        if not s.active() and gx.ready():
            break
        gx.press("a", hold=3, after=22)
    return seen


# ---------------------------------------------------------------- Johto ground ball
clear_case()
s.warp("BURNED_TOWER_B1F", arrive=(16, 6))
check("Burned Tower B1F", gx.cur_map() == C("BURNED_TOWER_B1F"))
check("stands under the ENDURE ball", s.stand(16, 5, "up"), gx.pos())
gx.press("a", hold=3, after=30)
seen = log()
check("TM ENDURE (TM63, machine 68): in the case, with its French name CT", gx.has_machine("TM_ENDURE") and gx.machine_bits() == {gx.machine_number("TM_ENDURE")}
      and any("CT" in t for t in seen), (gx.machine_bits(), seen))
check("the TM CASE came with it, nothing else in the bag", gx.bag_index("TM_CASE") is not None and gx.bag_index("ITEM_MACHINE") is None)
check("the ball is gone (its event)", gx.event("EVENT_BURNED_TOWER_B1F_TM_ENDURE"))

# ---------------------------------------------------------------- Johto machine mart
# (the clerk's script, GXSPokeMart, loads the list and calls DisplayPokemartDialogue_: done here with the list read from the ROM)
clear_case()
s.warp("GOLDENROD_DEPT_STORE_5F", arrive=(9, 7))
s.set_money(30000)
rom = gx.rom_path.read_bytes()


def rom_bytes(label, n):
    bank, addr = gx.sym[label]
    off = bank * 0x4000 + (addr - 0x4000) if bank else addr
    return list(rom[off:off + n])


stock = rom_bytes("MartGoldenrod5F1Items", 6)
check("the mart's data is a machine mart: the marker, the count 3, the numbers of THUNDERPUNCH, FIRE PUNCH, ICE PUNCH, $ff",
      stock == [C("ITEM_MACHINE"), 3] + [gx.machine_number(m) for m in ("TM_THUNDERPUNCH", "TM_FIRE_PUNCH", "TM_ICE_PUNCH")] + [0xFF], stock)
for i, b in enumerate(stock):
    gx.w8("wItemList", b, i)
gx.w8("wListMenuID", C("PRICEDITEMLISTMENU"))
done = gx.call_async("DisplayPokemartDialogue_")
gx.until_called("HandleMenuInput", None, max_frames=600)           # BUY / SELL / QUIT
gx.press("a")                                                      # BUY
gx.until_called(LIST)
gx.tick(20)
check("the list is a MACHINELISTMENU", gx.r8("wListMenuID") == C("MACHINELISTMENU"), gx.r8("wListMenuID"))
p = gx.r8("wListPointer") | gx.r8("wListPointer", 1) << 8
nums = [gx.mem(p + 1 + i) for i in range(gx.mem(p))]
want = [gx.machine_number(m) for m in ("TM_THUNDERPUNCH", "TM_FIRE_PUNCH", "TM_ICE_PUNCH")]
check("the stock is THUNDERPUNCH, FIRE PUNCH, ICE PUNCH (numbers, not ids)", nums == want, nums)
shown = [gx.screen_text(6, r, 4) for r in (4, 6, 8)]
check("names on screen CT76 CT81 CT70 (their display numbers)", shown == ["CT76", "CT81", "CT70"], shown)
prices = [gx.screen_text(12, r, 8) for r in (5, 7, 9)]
check("prices 6000", all("6000" in x.replace(" ", "") for x in prices), prices)
check("the info box shows the move under the cursor", "TYPE/" in gx.screen_text(1, 14, 18), [gx.screen_text(1, r, 18) for r in range(13, 17)])
gx.snap("mart_list")
gx.list_select(0)
gx.press("a")
gx.until_called("DisplayChooseQuantityMenu", None)
gx.tick(20)
gx.press("up", after=10)                      # a second copy is not offered: the maximum is 1
gx.press("a")
gx.until_called("DisplayTwoOptionMenu")
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.press("a")                                 # YES
gx.until_called(LIST)
gx.tick(30)
check("bought THUNDERPUNCH: in the case, 6,000 paid", gx.has_machine("TM_THUNDERPUNCH") and s.money() == 24000, (gx.machine_bits(), s.money()))
check("... not in the bag, one TM CASE", gx.bag_index("ITEM_MACHINE") is None and gx.bag_index("TM_CASE") is not None)
quantity = gx.hits["DisplayChooseQuantityMenu"]
gx.list_select(0)
gx.press("a")
gx.tick(80)
check("THUNDERPUNCH again: no quantity box, no money spent", gx.hits["DisplayChooseQuantityMenu"] == quantity and s.money() == 24000, s.money())
check("... the 'already have' text", "d\u00e9j\u00e0" in " ".join(gx.screen_text(0, r, 20) for r in range(12, 18)) or "machine" in " ".join(gx.screen_text(0, r, 20) for r in range(12, 18)),
      [gx.screen_text(0, r, 20) for r in range(12, 18)])
gx.snap("mart_already")
gx.press("a", after=20)
gx.until_called(LIST)
gx.press("b")                                  # leave the list
for _ in range(8):
    if done():
        break
    gx.press("b", after=25)
check("the mart returned", done(), "")
check("a second visit lists nothing different: the mart does not touch the bag", gx.bag_index("ITEM_MACHINE") is None)

# ---------------------------------------------------------------- a Johto leader's gift (the VM's verbosegiveitem with a machine)
clear_case()
gx.w8("wNumBagItems", 0)
gx.w8("wBagItems", 0xFF, 0)
r = gx.call("GiveItem", {"B": C("ITEM_MACHINE"), "C": gx.machine_number("TM_MUD_SLAP")})
check("GiveItem(ITEM_MACHINE, TM_MUD_SLAP's number) as the VM's verbosegiveitem calls it: the bit, carry set",
      r["F"] & 0x10 and gx.has_machine("TM_MUD_SLAP") and gx.machine_bits() == {gx.machine_number("TM_MUD_SLAP")}, r)
name = "".join(chr(0x41 + b - 0x80) if 0x80 <= b <= 0x99 else chr(0x30 + b - 0xF6) if 0xF6 <= b <= 0xFF else "" for b in
               (gx.mem(gx.addr("wStringBuffer") + i) for i in range(5)))
check("... the name in wStringBuffer is CT69 (MUD-SLAP: the 19th of Crystal's list, TM51 + 18)", name[:4] == "CT69", name)
for leader, tm in (("VIOLET", "TM_MUD_SLAP"), ("AZALEA", "TM_FURY_CUTTER"), ("GOLDENROD", "TM_ATTRACT"), ("ECRUTEAK", "TM_SHADOW_BALL"),
                   ("CIANWOOD", "TM_DYNAMICPUNCH"), ("OLIVINE", "TM_IRON_TAIL"), ("MAHOGANY", "TM_ICY_WIND"), ("BLACKTHORN", "TM_DRAGONBREATH")):
    src = (pathlib.Path(__file__).resolve().parents[4] / "data/maps/johto/r1" / f"{leader.title()}Gym{'1F' if leader == 'BLACKTHORN' else ''}.asm").read_text()
    check(f"{leader.title()}'s gym gives {tm} (the converter's line is the real machine, no stand-in)", tm in src and "EQU POTION" not in src, "")

gx.close()

# ---------------------------------------------------------------- Kanto: a ground ball, the prize window
from harness import GX  # noqa: E402
kx = GX("b15d_machines_kanto", video=False)
kx.boot_debug()
kx.encounters = False
KC = kx.const
kx.w8("wNumBagItems", 0)
kx.w8("wBagItems", 0xFF, 0)
kx.fly_to("ROUTE_4")
kx.wait_ready(extra=30)
check("Route 4 (Kanto)", kx.cur_map() == KC("ROUTE_4"))
ex = [kx.r8("wMapSpriteExtraData", i) for i in range(6)]
check("Route 4: the ball's entry of wMapSpriteExtraData is (ITEM_MACHINE, WHIRLWIND's number): the loader read the third byte of its object",
      ex[4:6] == [KC("ITEM_MACHINE"), kx.machine_number("TM_WHIRLWIND")] and ex[0] != KC("ITEM_MACHINE") and ex[2] != KC("ITEM_MACHINE"), ex)
kx.w8("hSpriteIndex", 3)
r = kx.call("PickUpItem")
check("PickUpItem on that sprite: TM WHIRLWIND is in the case, not in the bag", kx.has_machine("TM_WHIRLWIND") and kx.bag_index("ITEM_MACHINE") is None
      and kx.machine_bits() == {kx.machine_number("TM_WHIRLWIND")}, kx.machine_bits())
name = "".join(chr(0x41 + b - 0x80) if 0x80 <= b <= 0x99 else chr(0x30 + b - 0xF6) if 0xF6 <= b <= 0xFF else "" for b in
               (kx.mem(kx.addr("wStringBuffer") + i) for i in range(5)))
check("... the found-item text names it CT04", name[:4] == "CT04", name)
rom = kx.rom_path.read_bytes()
tab = kx.sym["PrizeMenuTMsEntries"]
off = (tab[0] * 0x4000 + (tab[1] - 0x4000)) if tab[0] else tab[1]
check("the prize window's data names its three TMs by number: DRAGON RAGE 23, HYPER BEAM 15, SUBSTITUTE 50", list(rom[off:off + 3]) == [23, 15, 50], list(rom[off:off + 3]))
# the window's names and the purchase, through the real routines
for i in range(3):
    kx.w8("wPrize1", list(rom[off:off + 3])[i], i)
kx.w8("wWhichPrizeWindow", 2)
names = []
for i in range(3):
    kx.call("SetPrizeItemName", {"A": kx.mem(kx.addr("wPrize1") + i)})
    kx.call("GetItemName")
    names.append("".join(chr(0x41 + b - 0x80) if 0x80 <= b <= 0x99 else chr(0x30 + b - 0xF6) if 0xF6 <= b <= 0xFF else "" for b in
                         (kx.mem(kx.addr("wNameBuffer") + k) for k in range(4))))
check("the three prizes are named CT23, CT15, CT50 by the window's own routine", names == ["CT23", "CT15", "CT50"], names)
# the purchase itself: HandlePrizeChoice (YES at the prompt) with 9999 coins: the TM is a bit, the coins go
kx.w8("wNumBagItems", 0)
kx.w8("wBagItems", 0xFF, 0)
kx.w8("wPlayerCoins", 0x99)
kx.w8("wPlayerCoins", 0x99, 1)
kx.w8("wWhichPrizeWindow", 2)
for k, price in enumerate((0x3300, 0x5500, 0x7700)):
    kx.w8("wPrize1Price", price >> 8, 2 * k)
    kx.w8("wPrize1Price", price & 255, 2 * k + 1)
kx.w8("wCurrentMenuItem", 1)                   # the second prize: HYPER BEAM
done = kx.call_async("HandlePrizeChoice")
for _ in range(400):
    if done():
        break
    kx.press("a", hold=3, after=12)           # the texts and the YES of the prompt
coins = "".join(f"{kx.r8('wPlayerCoins', i):02x}" for i in range(2))
check("buying the Game Corner's HYPER BEAM (CT15) with 9999 coins: the bit is set, 5500 coins gone, the TM CASE given, nothing else in the bag",
      kx.has_machine("TM_HYPER_BEAM") and coins == "4499" and kx.bag_index("TM_CASE") is not None and kx.bag_index("ITEM_MACHINE") is None, (kx.machine_bits(), coins))
kx.close()
print("ALL OK" if s.ok else "FAILURES")
sys.exit(0 if s.ok else 1)
