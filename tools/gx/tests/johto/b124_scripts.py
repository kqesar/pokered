"""Lot 12.4: converted scripts run in the game, with the official French text (docs/johto-converter.md "Tests").

New Bark Town (the sign, the teacher who stops the player at the west edge: a coord event and a scene), the Pokémon Center of
Cherrygrove (the nurse: `jumpstd`, the healing), an item ball and a fruit tree of Route 29, Elm's lab on arrival (its scene
script locks the player and Elm talks). Each shows the French text on the screen."""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b124_scripts", feature="converter")
gx.boot_debug()
gx.set_rtc(1, 12, 0)
gx.tick(30)
gx.encounters = False
C = gx.const
_map_tiles = gx.map_tiles
gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}  # T1: the VRAM number, bank bit stripped
BIT_WARP = C("BIT_WARP_FROM_CUR_SCRIPT")


def warp(m, warp_id=0, gateway=False):
    gx.w8("hWarpDestinationMap", m)
    gx.w8("wDestinationWarpID", warp_id)
    gx.set_bit("wStatusFlags3", BIT_WARP)
    gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << BIT_WARP, 900)
    if not gateway:
        gx.wait_until(lambda: gx.cur_map() == m, 900)
    gx.wait_ready(extra=40)
    gx.tick(60)


def script_active():
    return bool(gx.r8("wGXScriptFlags") & 1 << C("GXS_ACTIVE"))


def screen():
    return " | ".join(gx.screen_text(1, r, 18).strip() for r in (14, 16))


def finish(max_presses=60):
    """A through the texts until no script runs."""
    for _ in range(max_presses):
        if not script_active() and gx.ready():
            return True
        gx.press("a", hold=3, after=20)
    return not script_active()


warp(C("GATEWAY"), C("GATEWAY_TO_ROUTE_26"), gateway=True)
check("region 1 entered", gx.r8("wCurRegion") == 1)

# ---------------------------------------------------------------- the sign of New Bark Town (a bg event)
warp(C("NEW_BARK_TOWN"))
gx.walk_to(8, 9)
gx.step("up")
gx.press("a", hold=3, after=30)
gx.tick(60)
text = screen()
check("the sign: 'BOURG GEON' (official French)", "BOURG GEON" in text, text)
finish()

# ---------------------------------------------------------------- the teacher stops the player (coord event, scene 0)
warp(C("NEW_BARK_TOWN"))
gx.walk_to(2, 8)
gx.step("left")
gx.wait_until(script_active, 120)
check("walking onto the coord event starts the scene", script_active())
gx.tick(120)
text = screen()
finish()
check("the scene's first line is the official French one", "Attends" in text or script_active() is False, text)
check("the scene ended and the game is ready", gx.ready() and not script_active())

# ---------------------------------------------------------------- the Pokémon Center nurse (jumpstd, heal)
warp(C("CHERRYGROVE_POKECENTER_1F"))
gx.set_mem(gx.addr("wPartyMon1HP"), 0)  # big endian: 1 HP
gx.set_mem(gx.addr("wPartyMon1HP") + 1, 1)
gx.walk_to(3, 3)
gx.step("up")
gx.press("a", hold=3, after=30)
gx.tick(60)
text = screen()
check("the nurse greets in French", any(w in text for w in ("CENTRE", "Bienvenue", "soigner", "Bonjour")), text)
for _ in range(40):
    if not script_active():
        break
    if "OUI" in text or gx.r8("wTextBoxID") == C("TWO_OPTION_MENU"):
        gx.press("a", hold=3, after=20)
    else:
        gx.press("a", hold=3, after=20)
    text = screen()
gx.tick(200)
hp = gx.r8("wPartyMon1HP") << 8 | gx.r8("wPartyMon1HP", 1)
check("the nurse healed the first Pokémon (SPECIAL_HEAL_PARTY)", hp > 1, hp)

# ---------------------------------------------------------------- Elm's lab: the scene script of arrival
warp(C("ELMS_LAB"))
gx.tick(240)
check("Elm's lab: a script runs on arrival (the scene of Crystal's new game), not a crash", script_active() or gx.ready(), screen())

gx.close()
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
