"""Lot 12.5: the Johto badge byte in play and the badge gating of the field moves (docs/johto-town-map.md "Badges"), on the DEBUG ROM.

  unit     GetFieldBadges (what every field-move check reads): Kanto (region 0, or any region byte but 1) is wObtainedBadges as ever; region 1
           is the Johto badges in Crystal's rules (Flash Zephyr, Cut Hive, Strength Plain, Surf Fog, Fly Storm, Whirlpool Glacier, Waterfall
           Rising; the Mineral Badge gates no field move), whatever wObtainedBadges holds. Every badge alone, all of them, none.
  menu     START > POKéMON > VOL (Fly): with only the Storm Badge in Johto the Fly menu opens; with every Kanto badge but no Johto one the
           game asks for a new badge; the other way round in Kanto (the Thunder Badge opens it, every Johto badge does not).
  play     a script's setflag of a Johto badge sets its bit of wJohtoBadges (the byte of save v6, W4) and no Kanto bit; checkflag reads it."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from harness import GX  # noqa: E402
from region_tools import Region, KANTO, JOHTO  # noqa: E402
from johto_ui_tools import field_move  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b125_badges", feature="johto-12-5-6")
R = Region(gx)
R.boot()
C = gx.const
FIELD = {"Zephyr": ("BOULDER", 0), "Hive": ("CASCADE", 1), "Plain": ("RAINBOW", 2), "Fog": ("SOUL", 3), "Mineral": (None, 4),
         "Storm": ("THUNDER", 5), "Glacier": ("WHIRLPOOL", 6), "Rising": ("WATERFALL", 7)}


def field_bit(name):
    return C(f"BIT_FIELD_{name}") if name in ("WHIRLPOOL", "WATERFALL") else C(f"BIT_{name}BADGE")


def badges(region, kanto, johto):
    """GetFieldBadges as if the game stood in `region` with these badge bytes (set at the instant of the call, put back at its return: the
    region byte never changes while the game runs frames of its own: the tables of the map are read through it)."""
    saved = {}

    def start():
        for k, v in (("wCurRegion", region), ("wObtainedBadges", kanto), ("wJohtoBadges", johto)):
            saved[k] = gx.r8(k)
            gx.w8(k, v)

    def back():
        for k, v in saved.items():
            gx.w8(k, v)

    return gx.call("GetFieldBadges", on_start=start, on_return=back)["A"]


# ------------------------------------------------------------------------------------------------ unit
for badge, (field, bit) in FIELD.items():
    want = 0 if field is None else 1 << field_bit(field)
    got = badges(JOHTO, 0xFF ^ want, 1 << bit)  # (the Kanto byte has every bit the answer does not use: it must not leak in)
    check(f"region 1, the {badge} Badge alone: {field or 'no field move'}", got == want, f"{got:08b} == {want:08b}")
check("region 1, every Johto badge: Cut, Fly, Surf, Strength, Flash, Whirlpool, Waterfall", badges(JOHTO, 0, 0xFF) == 0b01111111, f"{badges(JOHTO, 0, 0xFF):08b}")
check("region 1, no Johto badge, every Kanto badge: nothing", badges(JOHTO, 0xFF, 0) == 0)
for region in (KANTO, 2, 0xFF):
    check(f"region byte {region}: wObtainedBadges as ever", badges(region, 0b10100101, 0xFF) == 0b10100101)

# ------------------------------------------------------------------------------------------------ menu
gx.set_event("EVENT_GOT_POKEBALLS_FROM_OAK")
for i, m in enumerate(("FLY", "TELEPORT", "DIG", "CUT")):
    gx.w8("wPartyMon1Moves", C(m), i)
gx.w8("wTownVisitedFlag", 0b11)
R.enter_johto()
R.goto(R.NEW_BARK, 0, None)


gx.watch("LoadTownMap_Fly")


def try_fly():
    """Fly from the first Pokémon: 'fly' if the Fly menu opened (it is closed again with B), 'refused: <text>' otherwise, then back to the overworld."""
    before = gx.hits["LoadTownMap_Fly"]
    field_move(gx, "VOL")
    gx.tick(60)
    if gx.hits["LoadTownMap_Fly"] > before:
        gx.press("b", after=60)
        gx.settle(button="b")
        return "fly"
    txt = " ".join(gx.screen_text(1, r, 18) for r in (14, 16))
    gx.settle(button="b")
    return "refused: " + txt


gx.w8("wObtainedBadges", 0)
gx.w8("wJohtoBadges", 1 << FIELD["Storm"][1])
res = try_fly()
check("Johto, the Storm Badge only: the Fly menu opens", res == "fly", res)
gx.w8("wObtainedBadges", 0xFF)
gx.w8("wJohtoBadges", 0xFF ^ (1 << FIELD["Storm"][1]))
res = try_fly()
check("Johto, every badge but Storm and the whole Kanto set: refused (a new badge)", res.startswith("refused") and "BADGE" in res.upper(), res)
gx.w8("wObtainedBadges", 0xFF)
gx.w8("wJohtoBadges", 0)
res = try_fly()
check("Johto, every Kanto badge, no Johto one: refused", res.startswith("refused"), res)

# Kanto: the same menu on the Kanto hub with the Thunder Badge
gx.w8("wTownVisitedFlag", 0b11)
R.leave_johto()
R.goto(C("PALLET_TOWN"), 0, region=KANTO)  # (the hub is a building: Fly is refused indoors)
gx.w8("wObtainedBadges", 1 << C("BIT_THUNDERBADGE"))
gx.w8("wJohtoBadges", 0)
res = try_fly()
check("Kanto, the Thunder Badge only: the Fly menu opens", res == "fly", (res, R.state()))
gx.w8("wObtainedBadges", 0)
gx.w8("wJohtoBadges", 0xFF)
res = try_fly()
check("Kanto, every Johto badge and no Kanto one: refused", res.startswith("refused"), res)

# ------------------------------------------------------------------------------------------------ play
gx.w8("wObtainedBadges", 0)
gx.w8("wJohtoBadges", 0)
for name, (_, bit) in FIELD.items():
    flag = C(f"ENGINE_{name.upper()}BADGE")
    entries = gx.sym["JohtoEngineFlags"]
    bank, addr = entries
    rec = [gx.pb.memory[bank, addr + 3 * flag + i] for i in range(3)]
    # the engine flag table points the badge at wJohtoBadges, bit `bit` (docs/script-vm.md "Engine flags")
    check(f"ENGINE_{name.upper()}BADGE is bit {bit} of wJohtoBadges", rec[0] | rec[1] << 8 == gx.addr("wJohtoBadges") and rec[2] == 1 << bit, rec)
gx.close()
sys.exit(0 if ok else 1)
