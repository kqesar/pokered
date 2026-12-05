"""Lot 11.1, W4: the Johto badge byte (wJohtoBadges, the old wBeatGymFlags, $d736) and the Kanto gym scripts (release ROM).

  A. fixtures/v5_gx100_gym.sav: a 10.0 file in which Brock was beaten by play (the file holds BOULDERBADGE in
     wObtainedBadges AND in $d736). This build migrates it: $d736 is 0 in WRAM and in the file after the load, the Kanto
     badge is untouched, and the Pewter gym guide (which read $d736 before) still knows that Brock was beaten
     ("Je le savais!").
  B. a Kanto gym victory in this build, played for real (fixtures/v5_gx901_types.sav with its badges taken off: the guide
     says the first speech, Brock is fought, his script runs): BOULDERBADGE in wObtainedBadges, $d736 still 0 (no gym script
     writes it any more), the guide now says "Je le savais!", and START > SAUVER writes the badge and a 0 byte to the file.
The 8 gym scripts and the three readers (the Pewter and Vermilion guides, the statues) are checked statically by
tooling/b110_v6_freeze.py (no wBeatGymFlags left)."""
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from harness import GX
import save_tools as S
import v6_tools as V

A = S.A
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b111g_", dir=os.environ.get("GX_WORKDIR")))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}", flush=True)


def boot(tag, name):
    g = GX(f"b111g_{tag}", debug=False, sav=V.FIX / f"{name}.sav", rtc=V.FIX / f"{name}.rtc", feature="save-compat", video=False)
    g.encounters = False
    assert g.continue_game(), f"{tag}: CONTINUE"
    g.settle(stable=20)
    return g


def in_pewter_gym(g):
    g.fly_to("PALLET_TOWN")
    x, y = g.warp_door(0, "PEWTER_GYM", 1)
    g.walk_to(x, y)
    g.wait_ready(extra=30)
    assert g.cur_map() == g.const("PEWTER_GYM"), g.cur_map()


def guide_says(g):
    """Talk to the gym guide (7, 10) from (7, 11); the first lines of what he says."""
    g.walk_to(7, 11)
    g.wait_ready(extra=20)
    g.press("up", after=10)
    g.press("a", after=60)
    lines = g.screen_text(1, 14, 18).rstrip() + "|" + g.screen_text(1, 16, 18).rstrip()
    for _ in range(12):  # out of the speech (and the YES / NO of the first one)
        g.press("b", after=25)
        if g.ready():
            break
    g.settle(stable=30)
    return lines


# ---------------------------------------------------------------------------------------------- A
g = boot("a", "v5_gx100_gym")
check("A: the 10.0 file held the badge twice (fixture JSON: wBeatGymFlags 1)",
      (V.FIX / "v5_gx100_gym.json").read_text().count('"wBeatGymFlags": 1') == 1)
check("A: migrated: version 7 (v6 then the Lot 15d stamp), $d736 is 0, BOULDERBADGE kept", g.r8("wGXSaveVersion") & 0x7F == 7 and g.r8("wJohtoBadges") == 0
      and g.r8("wObtainedBadges") == 1, (g.r8("wJohtoBadges"), g.r8("wObtainedBadges")))
img = V.dump(g)
check("A: the file after the load: $d736 is 0 and the Kanto badge is there", img[V.JOHTO] == 0 and img[V.main_off(A("wObtainedBadges"))] == 1,
      (img[V.JOHTO], img[V.main_off(A("wObtainedBadges"))]))
in_pewter_gym(g)
said = guide_says(g)
check("A: the Pewter gym guide, which read $d736 in 10.0, knows that Brock was beaten", "Je le savais" in said, said)
g.close()

# ---------------------------------------------------------------------------------------------- B
g = boot("b", "v5_gx901_types")
C = g.const
g.w8("wObtainedBadges", 0)
for e in ("EVENT_BEAT_BROCK", "EVENT_GOT_TM34"):
    g.set_event(e, False)
check("B: before: no badge, $d736 = 0", g.r8("wObtainedBadges") == 0 and g.r8("wJohtoBadges") == 0)
in_pewter_gym(g)
said = guide_says(g)
check("B: the guide gives the first speech before the victory", "Salut" in said, said)
for _ in range(12):  # the cooltrainer's line of sight may stop us: win that battle too
    if g.in_battle():
        g.win_battle(max_presses=200)
        g.settle(stable=40)
    if g.pos() == (4, 2):
        break
    g.walk_to(4, 2)
    g.wait_ready(extra=20)
assert g.pos() == (4, 2), g.pos()
g.press("up", after=10)
g.w8("wEnemyMonSpecies", 0)  # (the cooltrainer's last Pokemon is still there: win_battle waits for Brock's first send-out)
for _ in range(120):
    if g.in_battle():
        check("B: Brock is the opponent (11.2: the marker in wCurOpponent, his class in wTrainerClass)",
              g.r8("wCurOpponent") == C("OPPONENT_TRAINER") and g.r8("wTrainerClass") == C("BROCK"),
              (g.r8("wCurOpponent"), g.r8("wTrainerClass")))
        g.win_battle(max_presses=200)
    if g.r8("wObtainedBadges") & 1 and g.ready():
        break
    g.press("a", after=30)
g.settle(stable=40)
check("B: the victory script ran: BOULDERBADGE, TM34 given", g.r8("wObtainedBadges") == 1 and g.event("EVENT_BEAT_BROCK"),
      g.r8("wObtainedBadges"))
check("B: $d736 stays 0 (no gym script writes it)", g.r8("wJohtoBadges") == 0, g.r8("wJohtoBadges"))
said = guide_says(g)
check("B: the guide, reading wObtainedBadges, now says Brock was beaten", "Je le savais" in said, said)
check("B: START > SAUVER", g.save_game())
img = V.dump(g)
check("B: the file: the Kanto badge written, $d736 is 0, version 7, keyed checksum",
      img[V.main_off(A("wObtainedBadges"))] == 1 and img[V.JOHTO] == 0 and S.version(bytearray(img)) == 7
      and S.main_sum_kind(bytearray(img)) == "keyed")
g.close()
shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
