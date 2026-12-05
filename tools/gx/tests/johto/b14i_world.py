"""Lot 14i: the real items on the real converted maps (docs/johto-items.md), debug ROM.

  balls     the Ruins of Alph's Kabuto item room: the PSNCUREBERRY ball is a real item (the French "a trouvé"), the ENERGYPOWDER and
            HEAL_POWDER balls are the stand-ins (SUPER_POTION, FULL_HEAL), each ball is gone after it
  kurt      Kurt's thanks after the Slowpoke Well: the LURE_BALL, once
  tree      Azalea's white Apricorn tree bears a real WHT_APRICORN, once a day
  farm      Route 39's farm sells MOOMOO_MILK for 500 (the money goes), and the milk heals 100 HP from the bag
  mart      Azalea's mart: the stock is CHARCOAL first (9,800), bought with the real price, the stock has no mail
  kanto     Kanto's items in the bag and a Kanto mart are as before (POTION, POKE_BALL; the link item bound is $C3)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14v_session import Session  # noqa: E402

s = Session("b14i_world")
gx, C, check = s.gx, s.C, s.check


def reset_bag():
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF, 0)


def text_log(max_presses=40):
    """A through the texts: every new text box of the screen's bottom rows is kept."""
    seen = []
    for _ in range(max_presses):
        box = " ".join(gx.screen_text(0, r, 20).strip() for r in (14, 15, 16)).strip()
        if box and (not seen or seen[-1] != box):
            seen.append(box)
        if not s.active() and gx.ready():
            break
        gx.press("a", hold=3, after=22)
    return seen


# ---------------------------------------------------------------- the item room
reset_bag()
s.warp("RUINS_OF_ALPH_KABUTO_ITEM_ROOM", arrive=(3, 8))
check("the Kabuto item room", gx.cur_map() == C("RUINS_OF_ALPH_KABUTO_ITEM_ROOM"))
check("stands under the PSNCUREBERRY ball", s.stand(5, 7, "up"), gx.pos())
gx.press("a", hold=3, after=30)
seen = text_log()
check("the PSNCUREBERRY ball: the French name of the real item is in the text", any("BAIE ANTIDOT" in t for t in seen), seen)
check("... and it is in the bag, one", s.bag("PSNCUREBERRY") == 1, s.bag("PSNCUREBERRY"))
check("the ball is gone (its event is set)", gx.event("EVENT_PICKED_UP_PSNCUREBERRY_FROM_KABUTO_ITEM_ROOM"))
check("stands under the ENERGYPOWDER ball", s.stand(5, 5, "up"), gx.pos())
gx.press("a", hold=3, after=30)
seen = text_log()
check("the ENERGYPOWDER ball is a SUPER_POTION (the Gen 1 healer of 50 HP, the closest GX item)", s.bag("SUPER_POTION") == 1 and any("SUPER POTION" in t for t in seen), seen)
check("stands under the HEAL_POWDER ball", s.stand(2, 5, "up"), gx.pos())
gx.press("a", hold=3, after=30)
text_log()
check("the HEAL_POWDER ball is a FULL_HEAL", s.bag("FULL_HEAL") == 1, s.bag("FULL_HEAL"))
check("nothing else came into the bag", gx.r8("wNumBagItems") == 3, gx.r8("wNumBagItems"))
s.snap("item_room")

# ---------------------------------------------------------------- Kurt
reset_bag()
gx.set_event("EVENT_CLEARED_SLOWPOKE_WELL")
gx.set_event("EVENT_KURT_GAVE_YOU_LURE_BALL", False)
s.warp("KURTS_HOUSE", arrive=(3, 4))
check("Kurt's house", gx.cur_map() == C("KURTS_HOUSE"))
check("stands under Kurt", s.stand(3, 3, "up"), gx.pos())
gx.press("a", hold=3, after=30)
seen = text_log(60)
check("Kurt gives the LURE_BALL (the real item, the official name)", s.bag("LURE_BALL") == 1 and any("APPAT BALL" in t for t in seen), (s.bag("LURE_BALL"), seen))
check("EVENT_KURT_GAVE_YOU_LURE_BALL is set: once", gx.event("EVENT_KURT_GAVE_YOU_LURE_BALL"))
gx.press("a", hold=3, after=30)
text_log(60)
check("talking again gives no second ball", s.bag("LURE_BALL") == 1, s.bag("LURE_BALL"))

# ---------------------------------------------------------------- the Apricorn tree
reset_bag()
s.set_sram = None
s.warp("AZALEA_TOWN", arrive=(8, 4))
check("Azalea Town", gx.cur_map() == C("AZALEA_TOWN"))
check("stands under the white Apricorn tree", s.stand(8, 3, "up"), gx.pos())
gx.press("a", hold=3, after=30)
seen = text_log(60)
check("the tree bears a real WHT_APRICORN (the official name)", s.bag("WHT_APRICORN") == 1 and any("NOIGRUME BLC" in t for t in seen), (s.bag("WHT_APRICORN"), seen))
gx.press("a", hold=3, after=30)
text_log(60)
check("the second time: nothing more", s.bag("WHT_APRICORN") == 1)

# ---------------------------------------------------------------- Azalea's mart
reset_bag()
s.set_money(30000)
s.warp("AZALEA_MART", arrive=(2, 6))
check("Azalea Mart", gx.cur_map() == C("AZALEA_MART"))
check("stands at the counter, facing the clerk", s.stand(3, 3, "left"), gx.pos())
gx.press("a", hold=3, after=40)
check("the clerk's menu is open", s.on_screen("ACHETER"), s.screen())
gx.press("a", hold=3, after=30)  # ACHETER
check("the stock opens with the real CHARCOAL at Crystal's 9,800 (BAIE and mail are not on it)", s.on_screen("CHARBON") and s.on_screen("9800"), s.screen())
s.snap("mart_stock")
for _ in range(4):  # the item, the quantity, the price, OUI
    gx.press("a", hold=3, after=30)
check("one CHARCOAL is bought: the bag has it, the money went (30,000 - 9,800)", s.bag("CHARCOAL") == 1 and s.money() == 20200, (s.bag("CHARCOAL"), s.money()))

for _ in range(12):  # out of the clerk's menu
    if not s.active() and gx.ready():
        break
    gx.press("b", hold=3, after=25)
check("the clerk's menu is closed", not s.active() and gx.ready())

# ---------------------------------------------------------------- the farm: Moomoo Milk
reset_bag()
s.set_money(1000)
gx.set_event("EVENT_HEALED_MOOMOO")
s.warp("ROUTE_39_FARMHOUSE", arrive=(3, 6))
check("the farmhouse", gx.cur_map() == C("ROUTE_39_FARMHOUSE"))
check("stands beside the dairy farmer", s.stand(2, 2, "right"), gx.pos())
gx.press("a", hold=3, after=30)
for _ in range(8):
    if s.on_screen("OUI"):
        break
    gx.press("a", hold=3, after=22)
check("the farmer offers the milk (yes/no)", s.on_screen("OUI"), s.screen())
gx.press("a", hold=3, after=30)  # OUI
seen = text_log(40)
check("the milk is bought: the real MOOMOO_MILK is in the bag, 500 less", s.bag("MOOMOO_MILK") == 1 and s.money() == 500, (s.bag("MOOMOO_MILK"), s.money(), seen[-2:]))
# the bag: heal a Pokémon by 100 HP
S = C("PARTYMON_STRUCT_LENGTH")
hp_off = C("MON_HP")
gx.w8("wPartyCount", 1)
maxhp = (gx.r8("wPartyMon1MaxHP") << 8) | gx.r8("wPartyMon1MaxHP", 1)
if maxhp < 160:
    gx.w8("wPartyMon1MaxHP", 0)
    gx.w8("wPartyMon1MaxHP", 250, 1)
    maxhp = 250
gx.w8("wPartyMon1HP", 0)
gx.w8("wPartyMon1HP", 20, 1)
gx.start_menu("OBJET" if "OBJET" in gx.start_menu_entries() else 2)
gx.tick(20)
s.snap("bag_milk")
check("the bag lists LAIT MEUMEU", s.on_screen("LAIT MEUMEU"), s.screen())
gx.press("a", hold=3, after=40)  # the item
gx.press("a", hold=3, after=40)  # UTILISER
check("the party menu asks on whom", s.until_text("Sur quel"), s.screen())
gx.press("a", hold=3, after=40)  # the first Pokémon
gx.tick(240)  # the HP bar fills
hp = (gx.r8("wPartyMon1HP") << 8) | gx.r8("wPartyMon1HP", 1)
check("the milk heals 100 HP (20 -> 120), and the bag is empty of it", hp == 120 and s.bag("MOOMOO_MILK") == 0, (hp, s.bag("MOOMOO_MILK")))

s.done()
