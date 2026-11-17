"""Gym leader rematches after the League (B5.12 polish). The seven gym leaders one can
talk to again: a short French challenge instead of the first speech, the rematch team
(the trainer number after the first one), the gym leader music / number, a short end
text, and nothing after it: no badge text, no TM again, the map script stays the default
one. The rematch used to replay the first speech plus the advice text before the battle,
then the badge and TM texts after it (and gave the TM again)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b512_gym_rematch")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# map, leader event, TM given at the first win, map script variable, gym leader number,
# opponent class, first team number (object_event)
GYMS = [
    ("PEWTER_GYM", "EVENT_BEAT_BROCK", "TM_BIDE", "wPewterGymCurScript", 1, "OPP_BROCK", 1),
    ("CERULEAN_GYM", "EVENT_BEAT_MISTY", "TM_BUBBLEBEAM", "wCeruleanGymCurScript", 2, "OPP_MISTY", 1),
    ("VERMILION_GYM", "EVENT_BEAT_LT_SURGE", "TM_THUNDERBOLT", "wVermilionGymCurScript", 3, "OPP_LT_SURGE", 1),
    ("CELADON_GYM", "EVENT_BEAT_ERIKA", "TM_MEGA_DRAIN", "wCeladonGymCurScript", 4, "OPP_ERIKA", 1),
    ("FUCHSIA_GYM", "EVENT_BEAT_KOGA", "TM_TOXIC", "wFuchsiaGymCurScript", 5, "OPP_KOGA", 1),
    ("SAFFRON_GYM", "EVENT_BEAT_SABRINA", "TM_PSYWAVE", "wSaffronGymCurScript", 6, "OPP_SABRINA", 1),
    ("CINNABAR_GYM", "EVENT_BEAT_BLAINE", "TM_FIRE_BLAST", "wCinnabarGymCurScript", 7, "OPP_BLAINE", 1),
]
CHALLENGE = ["Te revoilà,", "NINTEN!", "Mes POKéMON se", "sont entraînés.", "En garde!"]
FORBIDDEN = ("BADGE", "reçoit", "CT", "Attends", "CHAMPION d", "Je suis")

seen = []


def sample():
    """The text box lines seen so far, each once, in order (the ▼ cut off)."""
    for r in (14, 16):
        line = gx.screen_text(1, r, 18).replace("▼", "").rstrip()
        if any(c.isalpha() for c in line) and "?" not in line and line not in seen:
            seen.append(line)


def run(cond, max_frames=6000, press_every=0):
    """Tick until cond(), A at each text wait (or every `press_every` frames), sampling the
    text box rows."""
    for i in range(max_frames):
        if cond():
            return True
        sample()
        if press_every and i % press_every == press_every - 1:
            gx.press("a", after=0)
        elif not press_every and gx.hits["WaitForTextScrollButtonPress"] > gx._prompts_done:
            gx.tick(6)
            gx.press("a", after=0)
        gx.tick()
    return cond()


gx.set_event("EVENT_BEAT_ELITE_FOUR", True)
for gym, beat, tm, script, number, opp, team in GYMS:
    gx.caption = f"{gym} rematch"
    gx.set_event(beat, True)
    for e in ("EVENT_GOT_TM34", "EVENT_GOT_TM11", "EVENT_GOT_TM24", "EVENT_GOT_TM21", "EVENT_GOT_TM06",
              "EVENT_GOT_TM46", "EVENT_GOT_TM38"):
        gx.set_event(e, True)
    gx.fly_to("PALLET_TOWN")
    x, y = gx.warp_door(0, gym, 1)
    gx.walk_to(x, y)
    gx.wait_ready(extra=30)
    assert gx.cur_map() == C(gym), (gym, gx.cur_map())
    byte, bit = gx._machine_bit(tm)                     # the TM out of the case: a new copy would show
    gx.w8("wTMCaseFlags", gx.r8("wTMCaseFlags", byte) & ~(1 << bit), byte)
    badges = gx.r8("wObtainedBadges")
    seen.clear()
    gx.w8("wEnemyMonSpecies", 0)                       # (set again by the first send-out)
    gx.w8("hSpriteIndex", 1)                         # talk to the leader (object 1)
    done = gx.call_async("DisplayTextID")
    check(f"{gym}: the battle starts", run(gx.in_battle) and done(), seen)
    check(f"{gym}: the short challenge, nothing of the first speech or the advice", seen == CHALLENGE, seen)
    check(f"{gym}: rematch team, gym leader {number}",
          gx.r8("wCurOpponent") == C(opp) and gx.r8("wTrainerNo") == team + 1 and gx.r8("wGymLeaderNo") == number,
          (gx.r8("wCurOpponent"), gx.r8("wTrainerNo"), gx.r8("wGymLeaderNo")))
    if gym == "PEWTER_GYM":
        gx.until(lambda: gx.r8("wEnemyMonSpecies") != 0, max_frames=1500)
        gx.tick(60)
        gx.snap("pewter_battle")
    gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
    gx.tick(60)
    seen.clear()
    for _ in range(3):                                  # the AI may heal: faint the party again
        gx.ko_enemy_party()
        run(lambda: not gx.in_battle(), max_frames=1200, press_every=20)
        if not gx.in_battle():
            break
    check(f"{gym}: battle won", not gx.in_battle())
    run(gx.ready, max_frames=1500, press_every=20)
    end = seen[seen.index("Tu mérites bien") - 1:][:4] if "Tu mérites bien" in seen else seen
    check(f"{gym}: the short end text after the leader's name", end[0].endswith(": Bravo!")
          and end[1:] == ["Tu mérites bien", "ton titre de", "CHAMPION!"], end)
    check(f"{gym}: no badge nor TM text after the battle", not any(f in line for line in seen for f in FORBIDDEN), seen)
    check(f"{gym}: badges and TM unchanged, default map script",
          gx.r8("wObtainedBadges") == badges and not gx.has_machine(tm) and gx.r8(script) == 0,
          (hex(gx.r8("wObtainedBadges")), gx.has_machine(tm), gx.r8(script)))
    if gym == "PEWTER_GYM":
        gx.snap("pewter_after")
    gx.settle()

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
