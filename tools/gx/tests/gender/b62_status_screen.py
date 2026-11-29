"""B6.2: gender on the status screen (captures). Page 1 shows ♂ / ♀ at (18,0), next to the shiny
star at (19,0), for a male, a female, a shiny male, a shiny female and a genderless mon (nothing);
the name row below stays clean. The same Pokémon from a battle's party menu."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b62_status_screen", video=False)
gx.boot_debug()
C = gx.const
MENU, WAIT = "HandleMenuInput", "StatusScreenWaitForButton"
gx.watch(MENU, WAIT)
ok = True
MALE, FEMALE, STAR = 0xEF, 0xF5, 0xDF


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def swap_party(i, j):
    for label, size in (("wPartySpecies", 1), ("wPartyMon1", 44), ("wPartyMonOT", 11), ("wPartyMonNicks", 11)):
        a, b = gx.addr(label) + i * size, gx.addr(label) + j * size
        va, vb = [gx.mem(a + k) for k in range(size)], [gx.mem(b + k) for k in range(size)]
        for k in range(size):
            gx.set_mem(a + k, vb[k])
            gx.set_mem(b + k, va[k])


def set_dvs(dvs, slot=0):
    gx.w8("wPartyMon1DVs", dvs[0], slot * 44)
    gx.w8("wPartyMon1DVs", dvs[1], slot * 44 + 1)


def status_screen(label, want_gender, want_star):
    gx.start_menu("POKéMON")
    gx.until_called(MENU, None)
    gx.tick(30)
    gx.press("a")                          # the lead
    gx.until_called(MENU, None)
    gx.press("a")                          # STATS
    if not gx.until_called(WAIT, None):
        print("\n".join(gx.screen_text(0, r) for r in range(18)))
        raise AssertionError("no status screen")
    gx.tick(60)
    gx.snap(label)
    name = gx.screen_text(9, 1, 10).strip()
    check(f"{label}: gender at (18,0)", gx.tile(18, 0) == want_gender, (hex(gx.tile(18, 0)), name))
    check(f"{label}: star at (19,0)", (gx.tile(19, 0) == STAR) == want_star, hex(gx.tile(19, 0)))
    check(f"{label}: nothing else on row 0 from column 9", all(gx.tile(c, 0) in (0x7F,) for c in range(9, 18)),
          [hex(gx.tile(c, 0)) for c in range(9, 20)])
    gx.press("b", after=30)
    gx.settle()


gx.caption = "Genderless"
status_screen("genderless", 0x7F, False)                        # Mewtwo
swap_party(0, 2)                                                # Haunter, F50 (no field move: STATS is first)
gx.caption = "Female"
set_dvs((0x2B, 0x2A))                                           # Attack 2, Speed 2: $22 <= $7f
status_screen("female", FEMALE, False)
gx.caption = "Male"
set_dvs((0x97, 0xC7))                                           # $9c > $7f
status_screen("male", MALE, False)
gx.caption = "Shiny female"
set_dvs((0x2A, 0xAA))                                           # shiny (Def / Spd / Spc 10), Attack 2, Speed 10: $2a
status_screen("shiny_female", FEMALE, True)
gx.caption = "Shiny male"
set_dvs((0xAA, 0xAA))
status_screen("shiny_male", MALE, True)

gx.close()
print("ALL OK" if ok else "FAILURES")
