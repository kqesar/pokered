"""Yellow in the Viridian Forest (docs/yellow.md): the "boy" before the League, the girl after it.

Played through the real map script and text script (the debug ROM, the player walking to her cell):
  object   SPRITE_YELLOW at the cell of the table
  before   first talk: the long greeting once (EVENT_YELLOW_MET), then the menu SOIGNER / PENSEES / RETOUR (no COMBAT),
           the greeting is the short one afterwards; her lines are those of a boy (no feminine agreement)
  minds    PENSEES: for each of the 6 Pokémon its name, its nature (the name of the status screen's table) and the happiness
           text of the Fan Club rater for the tier of its happiness (a value on both sides of every limit and 255); an egg
           gets its own line; a struct without the nature marker reads HARDI
  heal     SOIGNER: hurt, poisoned, PP-less party fully healed (HP, status, PP)
  after    the League: the secret first (she is a girl, EVENT_YELLOW_REVEALED), the menu has COMBAT; told once
  fight    COMBAT: the team of the table (6 Pokémon, levels 55-60, natures, moves), class YELLOW; the daily flag is set;
           the same day she refuses; two in-game days later she fights again; the flags of the generated battle are
           cleared on the map afterwards, the map script is back to its default
Contact sheet (menu, minds, fight intro) in ~/Images/pokemon-gx-tests/yellow/."""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import yellow_tools as Y
import trainer_tools as T

gx = GX("byel_forest", video=False, feature="yellow")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


Y.fast_text(gx)
F = Y.FOREST
HAPPY = [0, 49, 50, 99, 100, 255]  # both sides of two limits, and the top
LIMITS = [50, 100, 150, 200, 250]
N = gx.r8("wPartyCount")
HP_MAX = [gx.r8("wPartyMon1MaxHP", i * 44) << 8 | gx.r8("wPartyMon1MaxHP", i * 44 + 1) for i in range(N)]


def start(league):
    gx.set_event("EVENT_BEAT_ELITE_FOUR", league)
    for e in ("EVENT_YELLOW_MET", "EVENT_YELLOW_REVEALED", "EVENT_YELLOW_BATTLED"):
        gx.set_event(e, False)
    Y.goto(gx, F["map"], F["warp"])


def tier(h):
    return sum(h >= lim for lim in LIMITS)


yesno = Y.yesno_open


# ------------------------------------------------------------------------------------------------ before the League
start(False)
mine = [n for n in range(1, 16) if gx.r8("wSpriteStateData1", n * 16) == C("SPRITE_YELLOW")]
check("the object: SPRITE_YELLOW is in the forest, once", len(mine) == 1, mine)
cell = (gx.r8("wSpriteStateData2", mine[0] * 16 + 5) - 4, gx.r8("wSpriteStateData2", mine[0] * 16 + 4) - 4) if mine else None
check("the object: at the cell of the table", cell == F["yellow"], cell)

pg = Y.talk(gx, F["talk"], F["face"], until=Y.menu_open)
check("first talk: the long greeting", Y.text_has(pg, "Je suis ici pour", "Ils se confient"), pg[:2])
check("first talk: EVENT_YELLOW_MET is set", gx.event("EVENT_YELLOW_MET"))
check("menu: SOIGNER, PENSEES, RETOUR, no COMBAT", Y.menu_items(gx) == ["SOIGNER", "PENSEES", "RETOUR"], Y.menu_items(gx))
check("her words are a boy's: no feminine agreement before the League",
      not any(w in Y.story(pg) for w in ("fatiguée", "contente", "fière", "une fille")))
gx.snap("forest_menu")

for i in range(N):
    gx.w8("wPartyMon1Happiness", HAPPY[i], i * 44)
nat = [gx.nature(i) for i in range(N)]
mon_names = [gx.species.get(gx.r8("wPartySpecies", i)) for i in range(N)]
Y.choose(gx, "PENSEES")
pg = Y.pages(gx, until=Y.menu_open)
names, tiers = Y.nature_names(), Y.tier_texts()
S = Y.story(pg)
check("minds: the intro, then each Pokémon", "Voyons ce que ressentent tes POKéMON..." in S, S[:80])
found = re.findall(r"Sa nature: ([A-Z]+)\.", S)
check("minds: the nature of each Pokémon, in order, is the name of the status screen's table",
      found == [names[x] for x in nat], (found, [names[x] for x in nat]))
at = sorted((S.find(t), k) for k, t in enumerate(tiers) if t in S)
# the same text can be found twice (tier 2 "C'est trop chou." is inside no other): list every occurrence in order
occ = sorted(m.start() * 10 + k for k, t in enumerate(tiers) for m in re.finditer(re.escape(t), S))
seen = [o % 10 for o in occ]
check("minds: the happiness text of each Pokémon is the rater's for its tier",
      seen == [tier(h) for h in HAPPY[:N]], (seen, [tier(h) for h in HAPPY[:N]]))
gx.snap("forest_minds")
check("minds: the party is unchanged", [gx.nature(i) for i in range(N)] == nat)
check("minds: the menu is back with 'Autre chose?'", Y.menu_open(gx) and "Autre chose" in Y.box_text(gx), Y.box_text(gx))

# an egg, and a struct without the nature marker
gx.w8("wPartySpecies", C("EGG"), 1)
gx.set_mem(gx.mon_addr(2) + C("MON_NATURE"), 0x03)  # nature 3, marker bit clear: reads HARDI, as the status screen does
Y.choose(gx, "PENSEES")
pg = Y.pages(gx, until=Y.menu_open)
S = Y.story(pg)
check("minds: an egg gets its own line (and no happiness text)", "Cet OEUF... J'y entends un petit coeur." in S, S)
found = re.findall(r"Sa nature: ([A-Z]+)\.", S)
check("minds: a nature byte without the marker reads HARDI", found[1] == "HARDI" and len(found) == N - 1, found)
Y.choose(gx, "RETOUR")
Y.pages(gx)
gx.w8("wPartySpecies", C("EXEGGUTOR"), 1)
gx.set_mem(gx.mon_addr(2) + C("MON_NATURE"), 0x80 | nat[2])

# heal
for i in range(N):
    gx.w8("wPartyMon1HP", 0, i * 44)
    gx.w8("wPartyMon1HP", 1, i * 44 + 1)
    gx.w8("wPartyMon1Status", 0x08, i * 44)  # poisoned
    gx.w8("wPartyMon1PP", 0, i * 44)         # no PP left on the first move
pg = Y.talk(gx, F["talk"], F["face"], until=Y.menu_open)
check("later talk: the short greeting", Y.text_has(pg, "Salut,", "Un coup de main"), pg)
Y.choose(gx, "SOIGNER")
pg = Y.pages(gx, until=Y.menu_open)
check("heal: her lines", Y.text_has(pg, "Donne-moi tes POKéMON... Ne bouge pas.", "Voilà! Ils sont en pleine forme!", "les yeux une seconde"), Y.story(pg))
hp = [gx.r8("wPartyMon1HP", i * 44) << 8 | gx.r8("wPartyMon1HP", i * 44 + 1) for i in range(N)]
check("heal: every Pokémon is at full HP", hp == HP_MAX, (hp, HP_MAX))
check("heal: no status", all(gx.r8("wPartyMon1Status", i * 44) == 0 for i in range(N)))
check("heal: PP restored (the first move of each)", all(gx.r8("wPartyMon1PP", i * 44) & 0x3F > 0 for i in range(N)))
Y.choose(gx, "RETOUR")
pg = Y.pages(gx)
check("RETOUR: she says goodbye", Y.text_has(pg, "bientôt! Les POKéMON de la forêt t'attendent."), Y.story(pg))

# ------------------------------------------------------------------------------------------------ after the League
start(True)
pg = Y.talk(gx, F["talk"], F["face"], until=Y.menu_open)
check("after the League: the secret first", Y.text_has(pg, "Je suis", "une fille!", "JAUNE", "CHAMPION"), pg[:6])
check("after the League: EVENT_YELLOW_REVEALED (and MET) set", gx.event("EVENT_YELLOW_REVEALED") and gx.event("EVENT_YELLOW_MET"))
check("menu: SOIGNER, PENSEES, COMBAT, RETOUR", Y.menu_items(gx) == ["SOIGNER", "PENSEES", "COMBAT", "RETOUR"], Y.menu_items(gx))
gx.snap("forest_menu_league")
Y.choose(gx, "RETOUR")
Y.pages(gx)
pg = Y.talk(gx, F["talk"], F["face"], until=Y.menu_open)
check("the secret is told once; then the league greeting", "secret" not in Y.story(pg) and Y.text_has(pg, "Soins, pensées"), pg)

# the fight
gx.w8("wDailyFlags", 0)
gx.w8("wDailyFlagsDay", gx.r8("wCurDay"))
Y.choose(gx, "COMBAT")
pg = Y.pages(gx, until=yesno)
check("fight: the challenge text, then OUI / NON", Y.text_has(pg, "Un combat?") and yesno(gx), pg)
gx.press("a", after=12)  # OUI
check("fight: the battle starts after her 'En avant!'", gx.a_until(gx.in_battle, 60, gap=20), gx.cur_map())
gx.wait_until(lambda: gx.r8("wEnemyPartyCount") > 0, 300)
check("fight: the daily flag is set", gx.r8("wDailyFlags") & 1 << C("BIT_DAILY_YELLOW"))
check("fight: EVENT_YELLOW_BATTLED", gx.event("EVENT_YELLOW_BATTLED"))
check("fight: class YELLOW, party number 1", gx.r8("wTrainerClass") == C("YELLOW") and gx.r8("wTrainerNo") == 1)
team = gx.enemy_party()
P = [p for p in T.parse_parties((REPO / "data/trainers/parties.asm").read_text()) if p["cls"] == "YELLOW"][0]
check("fight: the six Pokémon of the table, at 55-60", team == [(m["species"], m["level"]) for m in P["mons"]]
      and all(55 <= lv <= 60 for _, lv in team), team)
check("fight: the natures and moves of the table", all(
    gx.nature(i, "enemy") == C(P["mons"][i]["nature"]) and
    [gx.r8("wEnemyMon1Moves", i * 44 + k) for k in range(4)] == [C(mv) for mv in P["mons"][i]["moves"]]
    for i in range(6)), [gx.nature(i, "enemy") for i in range(6)])
gx.tick(200)
gx.snap("forest_fight_intro")
gx.win_battle()
gx.settle()
check("after the fight: the generated battle's flags are cleared", gx.r8("wStatusFlags3") & 0b11000000 == 0, f"{gx.r8('wStatusFlags3'):#04x}")
check("after the fight: the map script is back to its default", gx.r8("wViridianForestCurScript") == 0, gx.r8("wViridianForestCurScript"))
check("after the fight: nobody else is fought", not gx.in_battle() and gx.r8("wCurOpponent") == 0)

# the same day: refused; two days later: allowed
Y.talk(gx, F["talk"], F["face"], until=Y.menu_open)
Y.choose(gx, "COMBAT")
pg = Y.pages(gx)
check("the same day: refused, come back tomorrow", Y.text_has(pg, "épuisés", "demain") and not gx.in_battle(), Y.story(pg))
Y.set_clock(gx, Y.DAY, day=5)
Y.talk(gx, F["talk"], F["face"], until=Y.menu_open)
Y.choose(gx, "COMBAT")
Y.pages(gx, until=yesno)
gx.press("a", after=12)
check("a new in-game day: she fights again", gx.a_until(gx.in_battle, 60, gap=20))
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
