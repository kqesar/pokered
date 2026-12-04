"""10.6b: no new saved byte, and real 9.0.1 saves load into the Crystal nights.

The WRAM layout of the saved region is the 9.0.1 build's: every wram0 / wramx label that both builds define has the same address (the
new variables live in WRAM bank 2, which a save never holds). Then real files made BY the 9.0.1 release ROM (built from the gx-9.0.1 tag
outside the repo, its release SHA1 checked, $GX_REF901_DIR or $GX_WORKDIR/old-gx-9.0.1: skipped without it): the 8.0 fixture is
CONTINUEd by the 9.0.1 ROM, flown to Celadon City and to Pallet Town, the clock set to night / morning, START > SAVE. The release ROM of
this build CONTINUEs each file on the saved map and cell, the period of the clock is the one shown (Crystal's rows of Celadon at night:
yellow windows lit, the roof's night pair; Pallet's morning), and a change to the day fades to the day's colours."""
import os, shutil, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
from tint import *

ok = True
FIX = REPO / "tools/gx/tests/save-compat/fixtures"
sys.path.insert(0, str(REPO / "tools/gx"))
import link_tools as L
ref = L.ref901_dir()  # the gx-9.0.1 tag built once outside the repo, SHA1 checked (None without it: skipped)


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def game_time(g, hour, ticks=100):
    """Set the game's clock to `hour`:30. A loaded save keeps the start time the player set, so the clock the game shows is the
    cartridge's plus an offset: it is read back and removed."""
    g.set_rtc(0, hour, 30)
    g.tick(40)
    off = (g.clock()[1] - hour) % 24
    g.set_rtc(0, (hour - off) % 24, 30)
    g.tick(ticks)


def syms(path):
    out = {}
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and ":" in parts[0]:
            bank, addr = parts[0].split(":")
            a = int(addr, 16)
            if 0xC000 <= a < 0xE000 and parts[1][0] == "w" and "." not in parts[1] and parts[1][1].isupper():
                out[parts[1]] = (int(bank, 16), a)
    return out


if ref is None:
    print("SKIP: no 9.0.1 release build (git archive gx-9.0.1, make) in $GX_REF901_DIR or $GX_WORKDIR/old-gx-9.0.1")
    print("ALL OK")
    sys.exit(0)

new, old = syms(REPO / "pokered.sym"), syms(ref / "pokered.sym")
SAVED = (("wMainDataStart", "wMainDataEnd"), ("wSpriteDataStart", "wSpriteDataEnd"), ("wBoxDataStart", "wBoxDataEnd"))


def saved(table):
    return {n: a for n, (_, a) in table.items() if any(table[s][1] <= a <= table[e][1] for s, e in SAVED)}


s_new, s_old = saved(new), saved(old)
moved = [n for n in sorted(set(s_new) & set(s_old)) if s_new[n] != s_old[n]]
# Lot 11.1 renamed three labels at the SAME addresses (docs/save-v6-plan.md): the PC list became W1's range (wNumBoxItems =
# wGXV6Transient, wBoxItems one byte on) and wBeatGymFlags became wJohtoBadges: "gone" is checked by address, not by name
RENAMED = {"wNumBoxItems": ("wGXV6Transient", 0), "wBoxItems": ("wGXV6Transient", 1), "wBeatGymFlags": ("wJohtoBadges", 0)}
gone = sorted(n for n in set(s_old) - set(s_new)
              if n not in RENAMED or s_old[n] != s_new.get(RENAMED[n][0], -1) + RENAMED[n][1])
check("saved-region layout: every label inside the 3 saved WRAM blocks is at the 9.0.1 address (a spare byte may have been named, none moved; "
      "three renames at the same addresses are allowed)",
      len(s_new) > 300 and not moved and not gone,
      f"{len(s_new)} labels, moved: {moved[:5]}, named since: {sorted(set(s_new) - set(s_old))[:5]}, gone: {gone[:5]}")
check("the saved WRAM blocks end where they ended", all(new[n][1] == old[n][1] for n in ("wMainDataStart", "wMainDataEnd", "wSpriteDataStart",
                                                                                   "wSpriteDataEnd", "wBoxDataStart", "wBoxDataEnd", "wTimeOfDay", "wCurTimeOfDay")))

work = pathlib.Path(os.environ.get("GX_WORKDIR", "/var/tmp")) / "b106b_old_save"
shutil.rmtree(work, ignore_errors=True)
work.mkdir(parents=True)
made = {}
for place, hour in (("CELADON_CITY", 22), ("PALLET_TOWN", 7)):
    g = GX(f"b106b_mk_{place}", debug=False, sav=FIX / "v4_gx80.sav", rtc=FIX / "v4_gx80.rtc", rom_dir=ref, workdir=work / f"mk_{place}")
    g.encounters = False
    assert g.continue_game(), "CONTINUE of the 8.0 file in the 9.0.1 ROM"
    g.settle(stable=20)
    g.fly_to(place)
    game_time(g, hour, 150)
    g.settle(stable=20)
    assert g.save_game(), "START > SAVE in 9.0.1"
    made[place] = (g.cur_map(), g.pos(), work / f"{place}.sav", work / f"{place}.rtc")
    g.stop_save(made[place][2], made[place][3])
    g.close()

for place, hour in (("CELADON_CITY", 22), ("PALLET_TOWN", 7)):
    mp, pos, sav, rtc = made[place]
    g = GX(f"b106b_load_{place}", debug=False, sav=sav, rtc=rtc, workdir=work / f"load_{place}")
    g.encounters = False
    P = Pal(g)
    check(f"{place}: the 9.0.1 file CONTINUEs", g.continue_game())
    g.settle(stable=20)
    game_time(g, hour, 60)
    tod = NITE if hour == 22 else MORN
    check(f"{place}: the saved map and cell", g.cur_map() == mp and g.pos() == pos, (g.cur_map(), g.pos(), mp, pos))
    check(f"{place}: the clock's period", g.r8("wTimeOfDay") == tod == g.r8("wCurTimeOfDay"), (g.r8("wTimeOfDay"), g.r8("wCurTimeOfDay")))
    check(f"{place}: Crystal's rows of the period on screen", P.bg() == P.expect_bg(FILTERS[tod]) and P.spr() == P.expect_spr(FILTERS[tod]) and
          g.pb.memory[2, g.const("W2_PeriodRows")] == (2 if tod == NITE else 1))
    if tod == NITE:
        check(f"{place}: lit windows on screen", rgb(pack(30, 30, 11)) in P.screen_colors())
    g.snap(f"{place.lower()}_from_901")
    game_time(g, 12, 120)
    check(f"{place}: the day after a fade: the day's colours", g.r8("wCurTimeOfDay") == DAY and P.bg() == P.expect_bg(FILTERS[DAY]) and
          g.pb.memory[2, g.const("W2_PeriodRows")] == 0)
    g.close()
shutil.rmtree(work, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
