"""Lot 14a, Azalea Town: the Slowpoke Well, Silver and Bugsy for a Kanto champion (docs/johto-story-a.md), the debug ROM.

  well      Jessie, James and Meowth in the north-west room instead of four grunts: the old trainer objects are gone, the three are
            objects of the trio, the third Slowpoke is there; the step onto row 5 plays the ambush (the French lines, Meowth's cry), the
            battle (class JESSIE JAMES, party 5: Meowth, Koffing, Wobbuffet, Arbok at Johto levels, the win text), the blast-off, Kurt's
            scene of Crystal, the warp to his house, the events of the well and of Azalea's scene
  silver    Azalea Town: Silver's second fight after the well, his lines say the Rockets are the ones his father left
  bugsy     the Azalea gym: the Hive badge (bit 1 of the Johto byte, the Zephyr one stays), CONTINUE keeps both
One battle a session (the harness cannot win a second one): three sessions."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14a_session import Story  # noqa: E402

ok_all = True


def after(s):
    global ok_all
    ok_all &= s.ok
    s.gx.close()


def story_state(gx, with_zephyr=True):
    gx.w8("wPartyCount", 3)
    for e in ("EVENT_GOT_A_POKEMON_FROM_ELM", "EVENT_GOT_CYNDAQUIL_FROM_ELM", "EVENT_GOT_MYSTERY_EGG_FROM_MR_POKEMON",
              "EVENT_GAVE_MYSTERY_EGG_TO_ELM", "EVENT_NEW_BARK_ARRIVAL_GREETED", "EVENT_BEAT_FALKNER"):
        gx.set_event(e)
    gx.w8("wJohtoBadges", 1 if with_zephyr else 0)


# ====================================================================================== the Slowpoke Well
s = Story("b14a_well")
gx, C, check = s.gx, s.C, s.check
story_state(gx)
s.region.set_arrival("SlowpokeWellB1F", 6, 6, 0, "SLOWPOKE_WELL_B1F")
s.raw_warp(C("SLOWPOKE_WELL_B1F"), 0)
check("the well, B1F", gx.cur_map() == C("SLOWPOKE_WELL_B1F"))
bank, addr = gx.sym["SlowpokeWellB1F_Object"]
mem = gx.pb.memory
nw = mem[bank, addr + 1]
n_obj = mem[bank, addr + 3 + 4 * nw]
rows = [tuple(mem[bank, addr + 4 + 4 * nw + 6 * i + k] for k in range(3)) for i in range(n_obj)]  # (sprite, y + 4, x + 4)
objs = [(sp, x - 4, y - 4) for sp, y, x in rows]
sprites = [o[0] for o in objs]
check("no Rocket grunt is left: no object has the grunt pictures", C("SPRITE_R1_ROCKET") not in sprites and C("SPRITE_R1_ROCKET_GIRL") not in sprites, objs)
check("Jessie, James and Meowth are objects of the room, at their cells",
      sorted(objs[:4]) == sorted([(C("SPRITE_R1_JESSIE"), 5, 2), (C("SPRITE_R1_JAMES"), 7, 3), (C("SPRITE_R1_MEOWTH"), 6, 4), (C("SPRITE_R1_SLOWPOKE"), 10, 4)]), objs[:4])
s.snap("well_trio_room")
gx.step("up")  # (6, 5): row 5
gx.wait_until(s.active, 200)
check("stepping onto row 5 starts the ambush", s.active(), gx.pos())
s.seen.clear()
check("the fight is won", s.fight(max_presses=90), s.seen[-5:])
check("Jessie speaks first, with the French of the game (the BOSS has left)", s.said("JESSIE: Tiens") and s.said("départ du BOSS"), s.seen[:12])
check("... James, Meowth, the motto", s.said("JAMES: Mais c'est") and s.said("MIAOUSS: Ca tombe") and s.said("avoir des"), s.seen[:20])
check("the blast-off", s.said("La TEAM ROCKET...") and s.said("la lumière"), s.seen[-6:])
check("Kurt's scene of Crystal follows (the official line)", s.said("Bravo,") and s.said("décampé"), s.seen[-6:])
check("EVENT_CLEARED_SLOWPOKE_WELL", gx.event("EVENT_CLEARED_SLOWPOKE_WELL"))
check("the script warped to Kurt's house", gx.cur_map() == C("KURTS_HOUSE"), gx.cur_map())
scene = gx.sram(1, C("GXJOHTO_PLAY") + 1 + C("SCENE_SLOT_AZALEA_TOWN"), 1)[0]
check("Azalea's scene is now Silver's battle (the well's end set it)", scene == C("SCENE_AZALEATOWN_RIVAL_BATTLE"), scene)
s.snap("well_after")
after(s)

# ---- talking to one of the trio (a player who comes round the boulder, or talks first) plays the same ambush
s = Story("b14a_well_talk")
gx, C, check = s.gx, s.C, s.check
story_state(gx)
s.region.set_arrival("SlowpokeWellB1F", 5, 3, 0, "SLOWPOKE_WELL_B1F")
s.raw_warp(C("SLOWPOKE_WELL_B1F"), 0)
s.seen.clear()
check("under Jessie", s.stand(5, 3, "up"), gx.pos())
gx.press("a", hold=3, after=40)
gx.tick(30)
s.talk_through(6)
check("talking to Jessie plays the ambush", s.said("JESSIE: Tiens"), s.seen)
after(s)

# ====================================================================================== Silver in Azalea
s = Story("b14a_silver")
gx, C, check = s.gx, s.C, s.check
story_state(gx)
gx.set_event("EVENT_CLEARED_SLOWPOKE_WELL")
s.set_scene("SCENE_SLOT_AZALEA_TOWN", C("SCENE_AZALEATOWN_RIVAL_BATTLE"))
gx.set_event("EVENT_RIVAL_AZALEA_TOWN", False)
s.warp("AZALEA_TOWN", arrive=(6, 10))
gx.step("left")
gx.wait_until(s.active, 200)
check("on (5, 10) Silver comes (the scene of the well's end)", s.active(), gx.pos())
s.seen.clear()
check("the battle is won", s.fight(max_presses=90), s.seen[:4])
check("his question about the Rockets is Crystal's", s.said("TEAM ROCKET est") and s.said("de retour"), s.seen[:12])
check("he links the champion to his father", s.said("CHAMPION de") and s.said("KANTO. Voyons"), s.seen[:12])
check("his last speech: the Rockets are what his father left", s.said("Mon père a laissé") and s.said("ces deux idiots"), s.seen)
check("Silver is gone, the scene is over", gx.event("EVENT_RIVAL_AZALEA_TOWN") and not s.active())
after(s)

# ====================================================================================== Bugsy
s = Story("b14a_bugsy")
gx, C, check = s.gx, s.C, s.check
story_state(gx)
for e in ("EVENT_BEAT_BUG_CATCHER_BENNY", "EVENT_BEAT_BUG_CATCHER_AL", "EVENT_BEAT_BUG_CATCHER_JOSH", "EVENT_BEAT_TWINS_AMY_AND_MAY"):
    gx.set_event(e)
s.warp("AZALEA_GYM", arrive=(5, 9))
s.seen.clear()
check("under Bugsy", s.stand(5, 8, "up"), gx.pos())
gx.press("a", hold=3, after=40)
check("the battle is won", s.fight(), s.seen[-4:])
check("the Hive badge is bit 1, the Zephyr one stays", gx.r8("wJohtoBadges") == 3, gx.r8("wJohtoBadges"))
check("EVENT_BEAT_BUGSY and the Kanto byte", gx.event("EVENT_BEAT_BUGSY") and gx.r8("wObtainedBadges") == 0xFF)
s.finish()
cont = s.save_and_continue("b14a_bugsy")
gx = s.gx
check("continue: both badges are kept", cont and gx.r8("wJohtoBadges") == 3 and gx.cur_map() == C("AZALEA_GYM"), (cont, gx.r8("wJohtoBadges")))
after(s)
print("PASS" if ok_all else "FAIL")
raise SystemExit(0 if ok_all else 1)
