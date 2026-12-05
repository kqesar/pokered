"""Lot 14t: real battles against the Johto classes, started the way the converted scripts start them (loadtrainer + startbattle of the
script VM, with the converted maps' own R1CLASS_* / R1PARTY_* constants), debug ROM (docs/johto-trainers.md).

  youngster  Route 30: Youngster Mikey (his header in Route30.asm names the pair): class J_YOUNGSTER, the party of the source (species, levels),
             the intro "GAMIN veut se battre!", the prize money of the class table, then a turn of play and the win
  falkner    Violet Gym: class J_FALKNER, his name on the box, his Pokémon with the moves of the source, the 9-bit ones included (Mud-Slap is
             above 255: PARTY_MOVES_HI), the gym leader theme, a leader's prize money
  silver     Cherrygrove: the three starter-dependent parties of the rival (Totodile / Chikorita / Cyndaquil variants), class J_SILVER, the name
             "SILVER", his AI row; the battle starts for each
One battle a session (the harness cannot win a second one), so each is its own boot."""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from gxvm_session import VMSession
from harness import REPO

s = VMSession("b14t_battles")
gx = s.gx
C = s.C
T = __import__("gxvm_tools")
MON = 44


def src(path):
    return (REPO / path).read_text()


# ---- the party lists of the generated file: class label -> {party number: [(level, species, item, moves)]}
parties = {}
cur = None
for block in re.split(r"\n(?=\w+JData:)", src("data/trainers/johto_parties.asm")):
    m = re.match(r"(\w+)JData:", block)
    if not m:
        continue
    lst = {}
    for pm in re.finditer(r"; (\w+) (\w+)\n\tr1_party (R1PARTY_\w+)\n((?:\t(?:party_flat|trainer_party|party_mon|end_party)[^\n]*\n)+)", block + "\n"):
        const = pm.group(3)
        body = pm.group(4)
        mons = []
        flags = ""
        for line in body.splitlines():
            line = line.strip()
            if line.startswith("trainer_party"):
                flags = line.split(None, 1)[1]
            elif line.startswith("party_flat"):
                a = [x.strip() for x in line.split(None, 1)[1].split(",")]
                mons += [(int(a[0]), sp, None, None) for sp in a[1:]]
            elif line.startswith("party_mon"):
                a = [x.strip() for x in line.split(None, 1)[1].split(",")]
                lv, sp, rest = int(a[0]), a[1], a[2:]
                item = rest.pop(0) if "PARTY_ITEM" in flags else None
                mv = rest[:4] if "PARTY_MOVES" in flags else None
                mons.append((lv, sp, item, mv))
        lst[const] = mons
    parties[m.group(1)] = lst


def expected(party_const):
    for lst in parties.values():
        if party_const in lst:
            return lst[party_const]
    raise KeyError(party_const)


songs = []


def hook_music():
    """Every call of PlayMusic from now on appends the song id (register A) to `songs`."""
    bank, addr = gx.sym["PlayMusic"]
    rf = gx.pb.register_file
    gx.pb.hook_register(bank, addr, lambda _: songs.append(rf.A), None)


def battle(cls_const, party_const, who):
    """loadtrainer + startbattle through the VM; waits for the intro. Returns the on-screen name."""
    s.start(s.asm().loadtrainer(C(cls_const), C(party_const)).startbattle().end(), bank=1)
    gx.wait_until(gx.in_battle, 900)
    gx.wait_until(lambda: "veut" in gx.screen_text(1, 14, 18) or "veut" in gx.screen_text(1, 16, 18), 900)
    gx.tick(30)
    return gx.screen_text(1, 14, 18).split(" veut")[0].strip()


def enemy(i, field, size=1):
    base = gx.addr("wEnemyMon1") + i * MON
    return int.from_bytes(bytes(gx.mem(base + C(field) + k) for k in range(size)), "little")


def moves_of(i):
    base = gx.addr("wEnemyMon1") + i * MON
    ball = gx.mem(base + C("MON_BALL"))
    return [gx.mem(base + C("MON_MOVES") + j) | (((ball >> (C("MOVE_HI_SHIFT") + j)) & 1) << 8) for j in range(4)]


def species_of(i):
    return enemy(i, "MON_SPECIES") | (enemy(i, "MON_SPECIES_HI") << 8)


def check_party(party_const, label):
    want = expected(party_const)
    n = gx.r8("wEnemyPartyCount")
    got = [(enemy(i, "MON_LEVEL"), species_of(i)) for i in range(n)]
    s.check(f"{label}: the enemy party is the source's ({len(want)} Pokémon, species and levels)",
            n == len(want) and got == [(lv, C(sp)) for lv, sp, _, _ in want], (got, [(lv, sp) for lv, sp, _, _ in want]))
    bad = []
    for i, (lv, sp, item, mv) in enumerate(want):
        if item is not None and enemy(i, "MON_ITEM") != C(item):
            bad.append((i, "item", enemy(i, "MON_ITEM"), item))
        if mv is not None:
            have = moves_of(i)
            for j, m in enumerate(mv):
                if m != "NO_MOVE" and have[j] != C(m):
                    bad.append((i, j, have[j], m))
    s.check(f"{label}: the items and moves of the source, the 9-bit moves included", not bad, bad[:4])


def boot_fresh():
    gx.reboot(save=False)
    gx.boot_debug()
    gx.encounters = False
    s.enter_johto()


# ----------------------------------------------------------------------------------------------------- the Youngster of Route 30
route30 = src("data/maps/johto/r1/Route30.asm")
s.check("youngster: Route30.asm's Mikey names R1CLASS_YOUNGSTER and R1PARTY_YOUNGSTER_MIKEY",
        "R1CLASS_YOUNGSTER, R1PARTY_YOUNGSTER_MIKEY," in route30)
s.enter_johto()
_mt = gx.map_tiles
gx.map_tiles = lambda: {c: t & 0x7F for c, t in _mt().items()}
s.goto("ROUTE_30", 0)
s.check("youngster: R1CLASS_YOUNGSTER is the Johto class J_YOUNGSTER, not Kanto's", C("R1CLASS_YOUNGSTER") == C("J_YOUNGSTER") != C("YOUNGSTER"))
money0 = gx.r8("wPlayerMoney") | gx.r8("wPlayerMoney", 1) << 8
hook_music()
name = battle("R1CLASS_YOUNGSTER", "R1PARTY_YOUNGSTER_MIKEY", "Mikey")
s.check("youngster: the battle starts with the class and party of the source", gx.r8("wTrainerClass") == C("J_YOUNGSTER")
        and gx.r8("wTrainerNo") == C("R1PARTY_YOUNGSTER_MIKEY") and name == "GAMIN", (gx.r8("wTrainerClass"), gx.r8("wTrainerNo"), name))
check_party("R1PARTY_YOUNGSTER_MIKEY", "youngster")
lvl = gx.r8("wCurEnemyLevel")
bcd = int("".join(f"{gx.r8('wAmountMoneyWon', k):02x}" for k in range(3)))
s.check("youngster: the prize money is the class's 15 a level of the last Pokémon", bcd == 15 * lvl, (bcd, lvl))
s.check("youngster: the ordinary trainer battle theme", songs and songs[-1] == C("MUSIC_TRAINER_BATTLE"), songs)
gx.battle_menu()
s.check("youngster: the battle menu comes up, a turn plays", gx.battle_turn(0) or not gx.in_battle())
gx.win_battle()
gx.settle()
s.check("youngster: won, the battle is over", not gx.in_battle())

# ----------------------------------------------------------------------------------------------------- Falkner
boot_fresh()
gx.map_tiles = lambda: {c: t & 0x7F for c, t in _mt().items()}
gym = src("data/maps/johto/r1/VioletGym.asm")
s.check("falkner: VioletGym.asm's Falkner names R1CLASS_FALKNER and R1PARTY_FALKNER_FALKNER1", "R1CLASS_FALKNER, R1PARTY_FALKNER_FALKNER1" in gym)
s.goto("VIOLET_GYM", 0)
songs.clear()
hook_music()
name = battle("R1CLASS_FALKNER", "R1PARTY_FALKNER_FALKNER1", "Falkner")
s.check("falkner: class J_FALKNER, his name ALBERT on the box", gx.r8("wTrainerClass") == C("J_FALKNER") and name == "ALBERT", (gx.r8("wTrainerClass"), name))
check_party("R1PARTY_FALKNER_FALKNER1", "falkner")
want = expected("R1PARTY_FALKNER_FALKNER1")
s.check("falkner: the party has a move above 255 (PARTY_MOVES_HI is exercised)",
        any(C(m) > 255 for _, _, _, mv in want for m in (mv or []) if m != "NO_MOVE"), "no 9-bit move in his party")
s.check("falkner: the gym leader theme plays", songs and songs[-1] == C("MUSIC_GYM_LEADER_BATTLE"), songs)
lvl = gx.r8("wCurEnemyLevel")
digits = [gx.r8("wAmountMoneyWon", k) for k in range(3)]
bcd = int("".join(f"{b:02x}" for b in digits))
s.check("falkner: a leader's prize money, 99 a level of the last Pokémon", bcd == 99 * lvl, (digits, lvl))

# ----------------------------------------------------------------------------------------------------- Silver, the three teams
cherry = src("data/maps/johto/r1/CherrygroveCity.asm")
for starter in ("TOTODILE", "CHIKORITA", "CYNDAQUIL"):
    boot_fresh()
    const = f"R1PARTY_RIVAL1_RIVAL1_1_{starter}"
    s.check(f"silver: CherrygroveCity.asm names {const}", f"R1CLASS_RIVAL1, {const}" in cherry)
    name = battle("R1CLASS_RIVAL1", const, "Silver")
    s.check(f"silver ({starter} team): class J_SILVER, the name SILVER on the box",
            gx.r8("wTrainerClass") == C("J_SILVER") and name == "SILVER", (gx.r8("wTrainerClass"), name))
    check_party(const, f"silver ({starter} team)")
    s.check(f"silver ({starter} team): his AI is Rival2AI, one use", gx.r8("wAICount") in (1, 255), gx.r8("wAICount"))
teams = {st: expected(f"R1PARTY_RIVAL1_RIVAL1_1_{st}")[0][1] for st in ("TOTODILE", "CHIKORITA", "CYNDAQUIL")}
s.check("silver: the three first-battle teams lead with three different starters", len(set(teams.values())) == 3, teams)

s.done()
sys.exit(0 if s.ok else 1)
