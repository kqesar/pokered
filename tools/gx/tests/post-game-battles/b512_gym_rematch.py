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
    ("PEWTER_GYM", "EVENT_BEAT_BROCK", "TM_BIDE", "wPewterGymCurScript", 1, "BROCK", 1),
    ("CERULEAN_GYM", "EVENT_BEAT_MISTY", "TM_BUBBLEBEAM", "wCeruleanGymCurScript", 2, "MISTY", 1),
    ("VERMILION_GYM", "EVENT_BEAT_LT_SURGE", "TM_THUNDERBOLT", "wVermilionGymCurScript", 3, "LT_SURGE", 1),
    ("CELADON_GYM", "EVENT_BEAT_ERIKA", "TM_MEGA_DRAIN", "wCeladonGymCurScript", 4, "ERIKA", 1),
    ("FUCHSIA_GYM", "EVENT_BEAT_KOGA", "TM_TOXIC", "wFuchsiaGymCurScript", 5, "KOGA", 1),
    ("SAFFRON_GYM", "EVENT_BEAT_SABRINA", "TM_PSYWAVE", "wSaffronGymCurScript", 6, "SABRINA", 1),
    ("CINNABAR_GYM", "EVENT_BEAT_BLAINE", "TM_FIRE_BLAST", "wCinnabarGymCurScript", 7, "BLAINE", 1),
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
          gx.r8("wCurOpponent") == C("OPPONENT_TRAINER") and gx.r8("wTrainerClass") == C(opp) and gx.r8("wTrainerNo") == team + 1 and gx.r8("wGymLeaderNo") == number,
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

# ---------------------------------------------------------------- Giovanni (B8.5)
# He leaves the gym after his first defeat (his object is hidden). Once the League is beaten the gym script
# (ViridianGymShowGiovanni) shows him again, at his tile (2, 1) facing down, with his own challenge / end text.
GIO_CHALLENGE = ["Fwahaha! Te voilà,", "NINTEN.", "Retiré, mais pas", "fini! Mes POKéMON", "se sont endurcis.",
                 "Voyons si tu es", "un vrai CHAMPION!"]
GIO_TOGGLE = C("TOGGLE_VIRIDIAN_GYM_GIOVANNI")


def giovanni_hidden():
    return bool(gx.r8("wToggleableObjectFlags", GIO_TOGGLE // 8) >> (GIO_TOGGLE % 8) & 1)


def enter_viridian_gym(league):
    gx.set_event("EVENT_BEAT_ELITE_FOUR", league)
    gx.set_event("EVENT_BEAT_VIRIDIAN_GYM_GIOVANNI", True)
    gx.set_event("EVENT_GOT_TM27", True)
    gx.set_event("EVENT_GIOVANNI_LEFT_GYM", False)
    gx.w8("wToggleableObjectFlags", gx.r8("wToggleableObjectFlags", GIO_TOGGLE // 8) | 1 << (GIO_TOGGLE % 8), GIO_TOGGLE // 8)
    gx.fly_to("PALLET_TOWN")
    x, y = gx.warp_door(0, "VIRIDIAN_GYM", 1)
    gx.walk_to(x, y)
    gx.wait_ready(extra=60)
    assert gx.cur_map() == C("VIRIDIAN_GYM"), gx.cur_map()


def sprite1():
    """(visible, x, y, facing) of the object 1 (Giovanni)."""
    vis = gx.r8("wSpriteStateData1", 16) != 0  # (a loaded sprite: its image index is $FF while it is off the screen)
    return vis, gx.r8("wSpriteStateData2", 16 + 5) - 4, gx.r8("wSpriteStateData2", 16 + 4) - 4, gx.r8("wSpriteStateData1", 16 + 9)


gx.caption = "Viridian Gym before the League: Giovanni stays away"
enter_viridian_gym(False)
check("before the League: Giovanni stays hidden (flag still set)", giovanni_hidden(), sprite1())
gx.caption = "Viridian Gym after the League: Giovanni is back"
enter_viridian_gym(True)
gx.tick(30)
vis, sx, sy, facing = sprite1()
check("after the League: his hidden flag is reset, his sprite is on the map at (2, 1) facing down",
      not giovanni_hidden() and vis and (sx, sy) == (2, 1) and facing == 0, (giovanni_hidden(), vis, sx, sy, facing, gx.r8("wSpriteStateData1", 16), gx.r8("wSpriteStateData1", 18)))
passable = gx._passable_tiles()
tiles = gx.map_tiles()
# (the player cannot be walked there by the harness: the arrow tiles of the gym throw it back)
check("the tile he is talked to from, (2, 2), is walkable (standing tile)", tiles[(2, 2)] in passable, hex(tiles[(2, 2)]))
gx.snap("giovanni_gym")
seen.clear()
gx.w8("wEnemyMonSpecies", 0)
gx.w8("hSpriteIndex", 1)
done = gx.call_async("DisplayTextID")
check("Giovanni: the battle starts", run(gx.in_battle) and done(), seen)
check("Giovanni: his own challenge, nothing of the first speech", seen == GIO_CHALLENGE, seen)
check("Giovanni: rematch team (4th party), gym leader 8",
      gx.r8("wCurOpponent") == C("OPPONENT_TRAINER") and gx.r8("wTrainerClass") == C("GIOVANNI") and gx.r8("wTrainerNo") == 4 and gx.r8("wGymLeaderNo") == 8,
      (gx.r8("wCurOpponent"), gx.r8("wTrainerNo"), gx.r8("wGymLeaderNo")))
gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
gx.tick(60)
check("Giovanni: the rematch party (NIDOQUEEN first)", gx.r8("wEnemyMonSpecies") == C("NIDOQUEEN"), gx.r8("wEnemyMonSpecies"))
seen.clear()
badges = gx.r8("wObtainedBadges")
for _ in range(3):
    gx.ko_enemy_party()
    run(lambda: not gx.in_battle(), max_frames=1200, press_every=20)
    if not gx.in_battle():
        break
check("Giovanni: battle won", not gx.in_battle())
run(gx.ready, max_frames=1500, press_every=20)
end = seen[[i for i, l in enumerate(seen) if l.endswith(": Superbe!")][0]:][:4] if any(l.endswith(": Superbe!") for l in seen) else seen
check("Giovanni: his end text after his name", end[0].startswith("GIOVANNI") and end[1:] == ["Tu es bien le", "meilleur dresseur", "que j'aie connu."], end)
run(lambda: gx.ready() and gx.r8("wViridianGymCurScript") == 0, max_frames=2500, press_every=20)  # (B10.4: his closing line follows)
check("Giovanni: no badge nor TM again; since B10.4 he says goodbye and leaves, default map script (b104_giovanni_leaves)",
      not any(f in line for line in seen for f in FORBIDDEN) and gx.r8("wObtainedBadges") == badges and giovanni_hidden()
      and "Mon fils..." in seen and gx.event("EVENT_GIOVANNI_LEFT_GYM") and gx.r8("wViridianGymCurScript") == 0,
      (seen, giovanni_hidden(), gx.r8("wViridianGymCurScript")))

# ---------------------------------------------------------------- the TM is given first (review fix M3)
# A TM refused for a full bag leaves EVENT_GOT_TMxx clear. After the League the rematch used to come first and the TM
# was lost for good: now the first talk gives it, the second one starts the rematch. Eight gyms, same path.
TM_GYMS = [  # map, leader event, TM event, TM, Viridian's Giovanni is object 1 like the others
    ("VIRIDIAN_GYM", "EVENT_BEAT_VIRIDIAN_GYM_GIOVANNI", "EVENT_GOT_TM27", "TM_FISSURE"),
    ("PEWTER_GYM", "EVENT_BEAT_BROCK", "EVENT_GOT_TM34", "TM_BIDE"),
    ("CERULEAN_GYM", "EVENT_BEAT_MISTY", "EVENT_GOT_TM11", "TM_BUBBLEBEAM"),
    ("VERMILION_GYM", "EVENT_BEAT_LT_SURGE", "EVENT_GOT_TM24", "TM_THUNDERBOLT"),
    ("CELADON_GYM", "EVENT_BEAT_ERIKA", "EVENT_GOT_TM21", "TM_MEGA_DRAIN"),
    ("FUCHSIA_GYM", "EVENT_BEAT_KOGA", "EVENT_GOT_TM06", "TM_TOXIC"),
    ("SAFFRON_GYM", "EVENT_BEAT_SABRINA", "EVENT_GOT_TM46", "TM_PSYWAVE"),
    ("CINNABAR_GYM", "EVENT_BEAT_BLAINE", "EVENT_GOT_TM38", "TM_FIRE_BLAST"),
]
for gym, beat, got, tm in TM_GYMS:
    gx.caption = f"{gym}: the missed TM, then the rematch"
    gx.set_event("EVENT_BEAT_ELITE_FOUR", True)
    gx.set_event(beat, True)
    gx.set_event(got, False)
    gx.set_event("EVENT_GIOVANNI_LEFT_GYM", False)  # (B10.4: the rematch above made him leave)
    for e in ("EVENT_GOT_TM27", "EVENT_GOT_TM34", "EVENT_GOT_TM11", "EVENT_GOT_TM24", "EVENT_GOT_TM21", "EVENT_GOT_TM06",
              "EVENT_GOT_TM46", "EVENT_GOT_TM38"):
        if e != got:
            gx.set_event(e, True)
    gx.w8("wToggleableObjectFlags", gx.r8("wToggleableObjectFlags", GIO_TOGGLE // 8) & ~(1 << (GIO_TOGGLE % 8)), GIO_TOGGLE // 8)
    gx.fly_to("PALLET_TOWN")
    for _ in range(5):  # a wandering NPC of Pallet can stand on the way to the door (where it stands depends on every Random since the boot)
        x, y = gx.warp_door(0, gym, 1)
        gx.walk_to(x, y)
        gx.wait_ready(extra=60)
        if gx.cur_map() == C(gym):
            break
        gx.tick(240)
    assert gx.cur_map() == C(gym), (gym, gx.cur_map())
    byte, bit = gx._machine_bit(tm)
    gx.w8("wTMCaseFlags", gx.r8("wTMCaseFlags", byte) & ~(1 << bit), byte)
    seen.clear()
    gx.w8("hSpriteIndex", 1)
    done = gx.call_async("DisplayTextID")
    run(lambda: done() and gx.ready(), max_frames=3000, press_every=20)
    check(f"{gym}: first talk after the League gives the missed TM, no battle",
          gx.has_machine(tm) and gx.event(got) and not gx.in_battle(), (gx.has_machine(tm), gx.event(got), gx.in_battle(), seen))
    seen.clear()
    gx.w8("wEnemyMonSpecies", 0)  # (11.4 g: the previous battle's value would end the wait below at once, and ko_enemy_party would run before the send-out)
    gx.w8("hSpriteIndex", 1)
    done = gx.call_async("DisplayTextID")
    check(f"{gym}: second talk starts the rematch", run(gx.in_battle) and done(), seen)
    gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
    gx.tick(60)
    for _ in range(3):                                  # leave the battle: win it
        gx.ko_enemy_party()
        run(lambda: not gx.in_battle(), max_frames=1200, press_every=20)
        if not gx.in_battle():
            break
    run(gx.ready, max_frames=1500, press_every=20)
    gx.settle()

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
