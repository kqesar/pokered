"""B6.6: the old man of Route 5 and the Day Care's breeding state through the real scripts (debug ROM).

  - the old man stands at (11, 22), next to the Day Care's door (10, 21), and is talked to from (10, 22);
  - no egg: with no pair he explains the Day Care; with a pair he says how the two get along (compatibility
    255 / 0 / 254 / 177 and 128 / 51: five different remarks), and nothing changes;
  - an egg is ready: NON: "I keep it", the egg stays; OUI with a full party: "no room", the egg stays; OUI: the egg is
    in the party (EGG in the list, hatches as the base species, 0 HP, the cycles in the happiness byte, OEUF), the
    jingle SFX_GET_EGG plays once, "egg ready" is off and the next draw runs (150-255 steps) for a pair that still breeds;
    a second talk gives the remark, not another egg;
  - the keepers: a deposit that makes a pair that can breed starts the draw (steps 150-255, the compatibility cached),
    a withdrawal stops it; while an egg waits both keepers refuse to give a Pokémon back and nothing is paid;
  - the whole flow: two Pokémon kept (one with each keeper), 3 steps (`Random` forced), the egg is ready after the
    third step and not before; the old man gives it; the pair is still in its slots and the draw runs again;
  - captures for the review sheet b66_review_sheet.png."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image, ImageDraw
from harness import GX
import breeding_tools as B
import daycare_tools as D

gx = GX("b66_old_man", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
D.watch(gx)
C = gx.const
ok = True
shots = []


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def shot(caption, label):
    shots.append((caption, gx.out_dir / f"b66_old_man_{label}.png"))


male, female = (0xFF, 0xFF), (0x00, 0x00)
sounds = []
armed = {}
sbank, saddr = gx.sym["PlaySound"]


def on_sound(_):
    a = gx.pb.register_file.A
    sounds.append(a)
    if a == C("SFX_GET_EGG") and "label" in armed:
        armed["left"] = 40      # frames later the text "reçoit un OEUF" is stable on screen


gx.pb.hook_register(sbank, saddr, on_sound, None)
_tick = gx.tick


def tick(n=1):
    for _ in range(n):
        _tick(1)
        if armed.get("left"):
            armed["left"] -= 1
            if armed["left"] == 0:
                gx.snap(armed.pop("label"))


gx.tick = tick

D.enter(gx)
D.set_money(gx, 99999)
x0, y0 = gx.pos()
D.go_outside(gx)
check("outside: Route 5 at (10, 22)", gx.cur_map() == C("ROUTE_5") and gx.pos() == (10, 22), (gx.cur_map(), gx.pos()))
gx.snap("route5")
shot("Route 5: the old man next to the Day Care's door", "route5")


def talk(answers=(), shots_=None, **kw):
    return D.joined(D.converse(gx, "oldman", answers, shots=shots_, learn_wait=False, **kw))


def mons():
    return [gx.r8("wPartySpecies", i) for i in range(gx.r8("wPartyCount"))]


def pair(s1="PIDGEY", d1=male, s2="PIDGEY", d2=female, i2=0x2222, update=True):
    B.clear_slots(gx)
    B.put_slot(gx, 1, s1, dvs=d1, otid=0x1111)
    B.put_slot(gx, 2, s2, dvs=d2, otid=i2)
    if update:
        gx.call("BreedingUpdate")


# ---------------------------------------------------------------- no egg: the remarks
B.clear_slots(gx)
n0, party0, state0 = gx.r8("wPartyCount"), mons(), B.flags(gx)
t = talk(shots_={"Ma femme": "nopair"})
check("no mon in the Day Care: he explains it", "Ma femme et moi" in t and "OEUF peut" in t, t)
shot("no mon kept", "nopair")
B.put_slot(gx, 1, "PIDGEY", dvs=male)
t = talk()
check("one mon only: the same", "Ma femme et moi" in t, t)
REMARKS = [("inbred (Defense and Special alike)", dict(d1=female, d2=(0xF0, 0xF0)), "débordent", 255, "inbred"),
           ("two mons that cannot breed (Pidgey, Rattata)", dict(s2="RATTATA"), "ne s'intéressent", 0, "none"),
           ("the same species, two trainers", dict(), "semblent très", 254, "care"),
           ("the same species, the same trainer", dict(i2=0x1111), "amicaux", 177, "friendly"),
           ("two species, two trainers", dict(s2="PIDGEOTTO"), "amicaux", 128, "friendly2"),
           ("two species, the same trainer", dict(s2="PIDGEOTTO", i2=0x1111), "peu d'intérêt", 51, "interest")]
for label, kw, key, compat, tag in REMARKS:
    pair(**kw)
    f = B.flags(gx)
    t = talk(shots_={key: f"remark_{tag}"} if tag in ("care", "inbred", "interest", "none") else None)
    check(f"{label}: compatibility {compat}, the remark has \"{key}\", no egg mentioned", f[3] == compat and key in t and "te voilà" not in t, (f[3], t[:90]))
    check(f"{label}: nothing changed (party, flags, steps)", gx.r8("wPartyCount") == n0 and B.flags(gx) == f, (B.flags(gx), f))
for tag, cap in (("care", "254: they get along well"), ("inbred", "255: inbred"), ("interest", "51: some interest"), ("none", "0: cannot breed")):
    shot(f"the remark, compatibility {cap}", f"remark_{tag}")

# ---------------------------------------------------------------- an egg is ready
pair()
B.set_flags(gx, egg=True, compatible=False, steps=0, compat=254)
shotkeys = {"Ah, te voil": "egg_found"}
t = talk(["no"], shotkeys)
check("an egg is ready, NON: 'I keep it', no egg given, still ready", "eu un OEUF" in t and "je le garde" in t and gx.r8("wPartyCount") == n0
      and B.flags(gx)[0], t[-140:])
shot("an egg is ready: the question", "egg_found")
sounds.clear()
B.set_party_size(gx, 6)
t = talk(["yes"], {"plus de": "noroom"})
check("OUI with a full party: 'no room', no egg given, still ready, no jingle", "plus de" in t and gx.r8("wPartyCount") == 6 and B.flags(gx)[0]
      and C("SFX_GET_EGG") not in sounds, (t[-120:], sounds))
shot("a full party", "noroom")
B.set_party_size(gx, 5)
species5 = gx.r8("wPartySpecies", 4)
B.set_flags(gx, egg=True, compatible=False, steps=0, compat=254)
sounds.clear()
armed["label"] = "received"
t = talk(["yes"], {"Prends-en": "care"})
egg = B.party_mon(gx, 5)
check("OUI: the party has 6 mons, the last is an egg that hatches as PIDGEY with 0 HP and 15 cycles",
      gx.r8("wPartyCount") == 6 and gx.r8("wPartySpecies", 5) == C("EGG") and gx.r8("wPartySpecies", 6) == 0xFF
      and egg[0] == C("PIDGEY") and egg[1:3] == b"\0\0" and egg[C("MON_HAPPINESS")] == 15, (gx.r8("wPartySpecies", 5), egg.hex()))
check("the text: 'reçoit un OEUF', then 'Prends-en bien soin'", "reçoit" in t and "un OEUF!" in t and "Prends-en bien soin" in t, t)
check("the jingle SFX_GET_EGG played exactly once", sounds.count(C("SFX_GET_EGG")) == 1, [hex(s) for s in sounds])
egg_flag, comp, steps, c = B.flags(gx)
check("egg ready is off, the draw runs again (the pair still breeds): 150-255 steps, 254 cached", not egg_flag and comp and 150 <= steps <= 255 and c == 254,
      B.flags(gx))
shot("the egg is given: the jingle plays", "received")
shot("the old man: take good care of it", "care")
check("both parents are still in their slots", D.slot1(gx)["in_use"] == 1 and D.slot2(gx)["in_use"] == 1)
gx.start_menu("POKéMON")
gx.until_called(D.MENU, None, max_frames=120)
gx.tick(30)
gx.snap("party")
shot("START > POKéMON: the new egg", "party")
gx.press("b", after=20)
gx.press("b", after=20)
gx.settle()
n = gx.r8("wPartyCount")
t = talk()
check("a second talk: the remark, no second egg", "voilà" not in t and "semblent très bien" in t and gx.r8("wPartyCount") == n, t[:100])
check("the egg's name is OEUF in the party list", gx.screen_text(0, 0, 1) is not None and bytes(gx.mem(gx.addr("wPartyMonNicks") + 5 * 11 + i) for i in range(5)) == bytes([0x8E, 0x84, 0x94, 0x85, 0x50]))

# ---------------------------------------------------------------- the egg ready, the pair gone: nothing to give
B.set_party_size(gx, 5)
B.set_flags(gx, egg=True, compatible=False, steps=0, compat=254)
gx.set_sram(1, gx.addr("sGXDayCare2InUse"), b"\0")      # a damaged save: egg ready, one parent missing
t = talk(["yes"])
check("the egg is ready but a parent is missing (a damaged block): no egg, the flag is cleared", gx.r8("wPartyCount") == 5 and not B.flags(gx)[0]
      and "Ma femme" in t, (B.flags(gx), t[:60]))

# ---------------------------------------------------------------- the keepers refuse while an egg waits
D.go_inside(gx)
pair()
B.set_flags(gx, egg=True, compatible=False, steps=0, compat=254)
money0 = D.money(gx)
for who in ("gentleman", "granny"):
    raw1, raw2 = D.slot1(gx)["raw"], D.slot2(gx)["raw"]
    t = D.joined(D.converse(gx, who, ["yes"], shots={"OEUF": f"wait_{who}"}))
    check(f"{who}: an egg waits: he / she refuses to give the Pokémon back, nothing paid, the slots untouched",
          "OEUF" in t and "dehors" in t and D.money(gx) == money0 and D.same_but_exp(gx, D.slot1(gx)["raw"], raw1)
          and D.same_but_exp(gx, D.slot2(gx)["raw"], raw2) and D.slot1(gx)["in_use"] == D.slot2(gx)["in_use"] == 1,
          (t[:150], D.money(gx), money0, D.slot1(gx)["in_use"], D.slot2(gx)["in_use"]))
    check(f"{who}: the egg is still waiting", B.flags(gx)[0], B.flags(gx))
shot("the gentleman: an egg waits outside", "wait_gentleman")
shot("the old woman: an egg waits outside", "wait_granny")

# ---------------------------------------------------------------- deposits and withdrawals through the real scripts
B.clear_slots(gx)
B.set_party_size(gx, 6)
for i in range(6):          # six plain mons: slot 2 PIDGEY (male), slot 3 PIDGEOTTO (female), nothing with an HM move
    gx.w8("wPartyMon1Moves", C("TACKLE"), i * 44 + 2)
    gx.w8("wPartyMon1Moves", 0, i * 44 + 3)
    gx.w8("wPartyMon1Moves", 0, i * 44 + 4)
    gx.w8("wPartyMon1Moves", 0, i * 44 + 5)
    gx.w8("wPartyMon1PP", 35, i * 44 + 2)
def make_party_mon(i, species, dvs, otid=0x1111):
    gx.w8("wPartySpecies", C(species), i)
    gx.w8("wPartyMon1", C(species), i * 44)
    gx.w8("wPartyMon1DVs", dvs[0], i * 44)
    gx.w8("wPartyMon1DVs", dvs[1], i * 44 + 1)
    gx.w16("wPartyMon1OTID", otid, i * 44)
make_party_mon(2, "PIDGEY", male)
make_party_mon(3, "PIDGEOTTO", female)
D.converse(gx, "gentleman", ["yes", 2])
check("PIDGEY kept by the gentleman: no pair yet, nothing starts", D.slot1(gx)["in_use"] == 1 and B.flags(gx)[:2] == (False, False), B.flags(gx))
D.converse(gx, "granny", ["yes", 2])      # PIDGEOTTO is now the party's row 2 (the list moved up)
check("PIDGEOTTO kept by the old woman: the pair breeds (128 - 77 = 51 cached: the same trainer made both), the draw runs, 150-255 steps",
      D.slot2(gx)["species"] == C("PIDGEOTTO") and B.flags(gx)[1] and B.flags(gx)[3] == 51 and 150 <= B.flags(gx)[2] <= 255, B.flags(gx))
steps0 = B.flags(gx)[2]
D.converse(gx, "granny", ["no"])
check("talking to a keeper again does not restart the draw (steps kept)", B.flags(gx)[1:3] == (True, steps0), B.flags(gx))
D.converse(gx, "gentleman", ["yes"])     # takes PIDGEY back (the level did not grow: needs more time) ...
check("PIDGEY taken back: the draw stops", D.slot1(gx)["in_use"] == 0 and B.flags(gx)[:2] == (False, False), B.flags(gx))
n = gx.r8("wPartyCount")
D.converse(gx, "gentleman", ["yes", D.party_names(gx).index("PIDGEY")])
check("PIDGEY kept again: the draw runs again, new steps", B.flags(gx)[1] and 150 <= B.flags(gx)[2] <= 255, B.flags(gx))

# ---------------------------------------------------------------- the whole flow: 3 steps, then the old man
B.set_flags(gx, egg=False, compatible=True, steps=3, compat=128)
# every draw is 3 (a roll below 30 is an egg at compatibility 128): the egg is ready on the third step exactly
rng = B.ForcedRandom(gx, [3])
rng.__enter__()
rng.on = True
state = []
x, y = gx.pos()
dx = 1 if x < 4 else -1
for i in range(3):
    gx.walk_to(x + (dx if i % 2 == 0 else 0), y)
    state.append(B.flags(gx)[:3])
rng.on = False
rng.__exit__()
check("steps 3 -> 2 -> 1 -> egg: ready exactly after the third step", [s[0] for s in state] == [False, False, True] and state[2][1] is False, state)
check("both Day Care mons are still in their slots", D.slot1(gx)["in_use"] == 1 and D.slot2(gx)["in_use"] == 1)
D.go_outside(gx)
shot("the egg is ready: he is waiting", "route5_ready")
gx.snap("route5_ready")
B.set_party_size(gx, 5)
sounds.clear()
t = talk(["yes"])
check("the old man gives the egg", gx.r8("wPartySpecies", 5) == C("EGG") and "reçoit" in t and C("SFX_GET_EGG") in sounds, (t[-80:], sounds))
check("the draw runs again", B.flags(gx)[1] and not B.flags(gx)[0], B.flags(gx))

gx.close()

# ---------------------------------------------------------------- review sheet
shots[:] = [(c, p) for c, p in shots if p.exists()]
cols, w = 3, 330
rows_n = (len(shots) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (w + 10) + 10, rows_n * (w + 34) + 10), (28, 28, 34))
dr = ImageDraw.Draw(sheet)
for k, (caption, path) in enumerate(shots):
    im = Image.open(path).convert("RGB").crop((0, 0, 480, 432)).resize((w, int(w * 432 / 480)), Image.NEAREST)
    x, y = 10 + (k % cols) * (w + 10), 10 + (k // cols) * (w + 34)
    dr.text((x, y), caption, fill=(255, 224, 140))
    sheet.paste(im, (x, y + 14))
sheet_path = gx.out_dir / "b66_review_sheet.png"
sheet.save(sheet_path)
print("sheet", sheet_path)
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
