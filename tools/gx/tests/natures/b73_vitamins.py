"""B7.3: vitamins and ZINC add EVs (docs/natures.md, "EV gain and vitamins"), from the real bag and party menus.

  - PV PLUS (HP_UP), PROTEINE, FER, CARBONE, CALCIUM, ZINC each add 10 EVs to HP, Atk, Def, Spe, Sp. Atk, Sp. Def
    (ZINC: the sixth EV, only Sp. Def); the stored stats are recalculated with the EV (Python model); the message
    is French, in the game's style: "<stat> de <NOM> augmente." with VIE / FOR / DEF / VIT / ATQ.SPE / DEF.SPE
    (SPE for CALCIUM with the GEN 1 rules);
  - a partial gain (245 EVs: +7) is a use (the message, the item consumed), the stat stops at 252;
  - a stat at 252 EVs, a total of 510 or more (a migrated 1 512 too): "Ca ne marche pas.", nothing consumed,
    nothing changed; at a total of 505 the gain is 5;
  - the Sp. Def (CalcSpDef, base Sp. Def table, the Special DV, its own EV) follows ZINC, not CALCIUM;
  - ZINC is in the party-menu list of usable items, the use table points at the vitamin routine, and the
    Celadon Dept. Store 5F clerk sells it (¥9 800)."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import breeding_tools as B
import nature_tools as N

gx = GX("b73_vitamins", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True
LIST, MENU, PARTY = "DisplayListMenuID", "HandleMenuInput", "DisplayPartyMenu"
gx.watch(LIST, MENU, PARTY)
rom = B.Rom(gx)
KADABRA = 3  # slot of the debug party: not a battle mon, level 50-ish, plenty of room


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def need(cond, what):
    if not cond:
        gx.snap("fail")
        raise SystemExit(f"FAIL {what}")


def bag_clear():
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)


def text_lines():
    return " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()


def use(item, slot, evs):
    """Put `evs` on the mon, give 2 of the item, USE it on the mon from the menus: returns (the text shown, the
    EVs after, the quantity left in the bag, the EVs of the other mons untouched)."""
    bag_clear()
    gx.set_evs(slot, evs)
    index = gx.give_item(item, 2)
    others = [gx.evs(s) for s in range(6)]
    gx.start_menu("OBJET")
    need(gx.until_called(LIST, None), "bag")
    gx.list_select(index)
    gx.press("a")
    need(gx.until_called(MENU, None), "USE / TOSS")
    gx.press("a")
    need(gx.until_called(PARTY, None), "party menu")
    gx.until_called(MENU, None, max_frames=120)
    gx.menu_select(slot)
    gx.press("a")
    text = ""
    for _ in range(400):
        gx.tick()
        t = text_lines()
        if " de " in t or "marche" in t:  # "<stat> de <NOM>" (then, after A, "augmente."), or the refusal
            text = t
            gx.tick(10)
            break
    gx.snap(f"{item}_{evs[0]}")
    if "marche" not in text:
        gx.press("a", after=1)
        for _ in range(60):  # the second page of the message
            gx.tick()
            t = text_lines()
            if "augmente" in t:
                text += " " + t
                break
    gx.press("a", after=60)
    gx.settle(stable=30, button="b")
    qty = gx.r8("wBagItems", 1) if gx.r8("wNumBagItems") else 0
    same = all(gx.evs(s) == others[s] for s in range(6) if s != slot)
    return text, gx.evs(slot), qty, same


def party_stats(slot):
    return [gx.r16("wPartyMon1MaxHP", slot * 44 + 2 * k) for k in range(5)]


def model_stats(slot):
    sp = gx.r8("wPartySpecies", slot)
    base = rom.base_stats(sp)
    dv = gx.mem(gx.mon_addr(slot) + 27) << 8 | gx.mem(gx.mon_addr(slot) + 28)
    atk, de, spd, spc = dv >> 12, dv >> 8 & 15, dv >> 4 & 15, dv & 15
    hpdv = (atk & 1) << 3 | (de & 1) << 2 | (spd & 1) << 1 | (spc & 1)
    ev, lv, nat = gx.evs(slot), gx.r8("wPartyMon1Level", slot * 44), gx.nature_byte(slot)
    return [N.stat(base[0], hpdv, ev[0], lv, True), N.stat(base[1], atk, ev[1], lv, False, nat, 0), N.stat(base[2], de, ev[2], lv, False, nat, 1),
            N.stat(base[3], spd, ev[3], lv, False, nat, 2), N.stat(base[4], spc, ev[4], lv, False, nat, 3)]


def spdef(slot):
    sp, lv = gx.r8("wPartySpecies", slot), gx.r8("wPartyMon1Level", slot * 44)
    r = gx.call("CalcSpDef", {"D": sp, "E": lv, "B": 1, "HL": gx.mon_addr(slot) + C("MON_EVS") - 1})
    got = r["B"] << 8 | r["C"]
    base = rom.rom[rom.off("BaseSpecialDefense", rom.dex(sp) - 1)]
    dv = gx.mem(gx.mon_addr(slot) + 28) & 15
    return got, N.stat(base, dv, gx.evs(slot)[5], lv, False, gx.nature_byte(slot), 4)


# the stored stats are those of the formula before any vitamin
check("before: the party stats are the model's (EVs 0 here)", (gx.set_evs(KADABRA, [0] * 6), party_stats(KADABRA) == model_stats(KADABRA))[1],
      (party_stats(KADABRA), model_stats(KADABRA)))
VITAMINS = (("HP_UP", 0, "VIE"), ("PROTEIN", 1, "FOR"), ("IRON", 2, "DEF"), ("CARBOS", 3, "VIT"),
            ("CALCIUM", 4, "ATQ.SPE"), ("ZINC", 5, "DEF.SPE"))
name = gx.species[gx.r8("wPartySpecies", KADABRA)]
for item, idx, label in VITAMINS:
    start = [0, 7, 14, 21, 28, 35]
    text, evs, qty, same = use(item, KADABRA, start)
    want = list(start)
    want[idx] += 10
    check(f"{item}: +10 EVs on {label}", evs == want, (evs, want))
    check(f"{item}: message '{label} de {name} augmente.'", f"{label} de" in text and name in text and "augmente" in text, text)
    check(f"{item}: one used, the other mons untouched", qty == 1 and same, (qty, same))
    check(f"{item}: the stored stats follow the EV", party_stats(KADABRA) == model_stats(KADABRA), (party_stats(KADABRA), model_stats(KADABRA)))
    got, want_sd = spdef(KADABRA)
    check(f"{item}: Sp. Def (CalcSpDef) = the model with its own EV", got == want_sd, (got, want_sd))
    check(f"{item}: structs v4", gx.assert_v4_structs())

# only ZINC moves the Sp. Def, only CALCIUM the Sp. Atk
use("ZINC", KADABRA, [0] * 6)
sa, sd = party_stats(KADABRA)[4], spdef(KADABRA)[0]
use("CALCIUM", KADABRA, [0, 0, 0, 0, 0, 40])
sa2, sd2 = party_stats(KADABRA)[4], spdef(KADABRA)[0]
check("CALCIUM raises the Sp. Atk (the stored Special) and not the Sp. Def", sa2 >= sa and spdef(KADABRA)[1] == sd2, (sa, sa2, sd, sd2))

# partial gain, caps
for item, idx, label in VITAMINS:
    start = [0] * 6
    start[idx] = 245
    text, evs, qty, same = use(item, KADABRA, start)
    want = list(start)
    want[idx] = 252
    check(f"{item} at 245: +7 to 252, still a use", evs == want and qty == 1 and "augmente" in text, (evs, qty, text))
    start[idx] = 252
    text, evs, qty, same = use(item, KADABRA, start)
    check(f"{item} at 252: 'Ca ne marche pas.', nothing consumed, nothing changed", "Ca ne marche pas" in text and evs == start and qty == 2, (text, evs, qty))
text, evs, qty, same = use("PROTEIN", KADABRA, [252, 0, 0, 0, 0, 248])
check("total 500 -> +10 allowed up to 510", evs == [252, 10, 0, 0, 0, 248], evs)
text, evs, qty, same = use("PROTEIN", KADABRA, [252, 0, 0, 0, 5, 248])
check("total 505 -> +5 (510)", evs == [252, 5, 0, 0, 5, 248] and qty == 1, (evs, qty))
text, evs, qty, same = use("IRON", KADABRA, [252, 10, 0, 0, 0, 248])
check("total 510: refused ('Ca ne marche pas.'), item kept", "Ca ne marche pas" in text and evs == [252, 10, 0, 0, 0, 248] and qty == 2, (text, evs, qty))
text, evs, qty, same = use("IRON", KADABRA, [200, 200, 200, 200, 200, 200])
check("a migrated 1 200 EVs: refused", "Ca ne marche pas" in text and evs == [200] * 6 and qty == 2, (text, evs, qty))

# GEN 1 rules: CALCIUM says SPE
gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), True)
text, evs, qty, same = use("CALCIUM", KADABRA, [0] * 6)
check("GEN 1 rules: CALCIUM raises 'SPE' (one Special)", "SPE de" in text and "ATQ" not in text and "augmente" in text, text)
gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), False)

# the items
src = (REPO / "data/items/use_party.asm").read_text()
check("ZINC is in UsableItems_PartyMenu", "db ZINC" in src)
check("the Celadon 5F second clerk sells ZINC", "CALCIUM, ZINC" in (REPO / "data/items/marts.asm").read_text())
bank, addr = gx.sym["ItemUsePtrTable"]
base = bank * 0x4000 + (addr - 0x4000 if bank else addr)
ptr = lambda item: rom.rom[base + 2 * (C(item) - 1)] | rom.rom[base + 2 * (C(item) - 1) + 1] << 8
check("ItemUsePtrTable: ZINC -> ItemUseVitamin, as CALCIUM", ptr("ZINC") == ptr("CALCIUM") == gx.sym["ItemUseVitamin"][1],
      (hex(ptr("ZINC")), hex(gx.sym["ItemUseVitamin"][1])))
price = bytes(rom.rom[rom.off("ItemPrices", 3 * (C("ZINC") - 1)):rom.off("ItemPrices", 3 * (C("ZINC") - 1)) + 3]).hex()
check("ZINC costs 9800", price == "009800", price)
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
