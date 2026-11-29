"""B6.5: what the two keepers refuse or leave alone (debug ROM). Every case is played with the gentleman
(slot 1) and the old woman (slot 2) and must behave the same, with her own words:
  - the introduction of each keeper, NON, B in the party menu: nothing moves;
  - a mon that knows an HM move, an egg (the menu stays open), a party of one mon, a party of one
    mon and eggs: refused;
  - a withdrawal with a full party, without enough money, and a NON to the price: the mon stays in its
    slot (exp kept, level back to the deposit level) and nothing is paid;
  - a withdrawal right after the deposit: "needs more time", the mon stays, nothing is paid;
  - a slot 2 that cannot be a real one (a damaged block that passed its 8-bit checksum): in use = 2, no
    species, an index past the last species (or EGG), level 0 or 101: the old woman treats it as empty
    (and empties it), a name without terminator is cut at 10 letters."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import daycare_tools as D

gx = GX("b65_edge_cases", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
D.watch(gx)
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


D.enter(gx)
D.set_money(gx, 99999)
KEEPERS = ("gentleman", "granny")
INTRO = {"gentleman": "PENSION", "granny": "Moi aussi"}
BYE = {"gentleman": "A plus tard", "granny": "A la prochaine"}
ALLRIGHT = {"gentleman": "Parfait", "granny": "Très bien"}
HM = {"gentleman": "appris une CS", "granny": "utiliser une CS"}
ONE = {"gentleman": "qu'un", "granny": "qu'un"}
FULL = {"gentleman": "plus de", "granny": "pleine"}
NOMONEY = {"gentleman": "assez d'argent", "granny": "assez d'argent"}
MORE = {"gentleman": "doit rester", "granny": "n'a pas fini"}
party0 = D.party_names(gx)
n0 = gx.r8("wPartyCount")


def untouched(label, who=None):
    check(f"{label}: party and both slots untouched", D.party_names(gx) == party0
          and D.slot1(gx)["in_use"] == 0 and D.slot2(gx)["in_use"] == 0, D.party_names(gx))


for who in KEEPERS:
    t = D.joined(D.converse(gx, who, ["no"]))
    check(f"{who}: introduction, NON", INTRO[who] in t and BYE[who] in t, t[:160])
    untouched(f"{who} NON")
    t = D.joined(D.converse(gx, who, ["yes", None]))
    check(f"{who}: B in the party menu", ALLRIGHT[who] in t, t[:160])
    untouched(f"{who} B")
    t = D.joined(D.converse(gx, who, ["yes", 1]))   # EXEGGUTOR knows FLY, CUT, SURF, STRENGTH
    check(f"{who}: a mon with an HM move is refused", HM[who] in t, t[-160:])
    untouched(f"{who} HM")

# ---------------------------------------------------------------- an egg: refused, the menu stays open
gx.make_egg(1, cycles=20)
for who in KEEPERS:
    t = D.joined(D.converse(gx, who, ["yes", [1, None]]))
    check(f"{who}: an egg is refused, the menu stays open (then B)", "OEUF" in t and ALLRIGHT[who] in t, t[-200:])
    check(f"{who} egg: nothing moved", D.slot1(gx)["in_use"] == 0 and D.slot2(gx)["in_use"] == 0
          and gx.r8("wPartyCount") == n0)
gx.set_mem(gx.addr("wPartySpecies") + 1, gx.mem(gx.addr("wPartyMon1") + 44))   # slot 1 is a mon again
gx.w16("wPartyMon1HP", 100, 44)
party0 = D.party_names(gx)

# ---------------------------------------------------------------- not enough time, not enough money, NON to the price, full party
for who in KEEPERS:
    other = "granny" if who == "gentleman" else "gentleman"
    D.converse(gx, who, ["yes", D.party_names(gx).index("KADABRA")])   # level 100: nothing to grow
    s = D.slot(gx, who)
    check(f"{who}: KADABRA kept", s["in_use"] == 1 and s["species"] == C("KADABRA"))
    # level 100 cannot grow: no level gained, the price is the base 100¥ and the mon comes back
    money0 = D.money(gx)
    t = D.joined(D.converse(gx, who, ["yes"]))
    check(f"{who}: a mon that gained no level comes back for ¥100", D.slot(gx, who)["in_use"] == 0
          and money0 - D.money(gx) == 100, t[-120:])
    D.converse(gx, who, ["yes", D.party_names(gx).index("KADABRA")])
    check(f"{who}: kept again", D.slot(gx, who)["in_use"] == 1)
    # a level 20 mon that is still level 20: needs more time
    box_level = C("MON_BOX_LEVEL")
    lvl20 = (6 * 20 ** 3) // 5 - 15 * 400 + 2000 - 140
    D.set_slot_exp(gx, who, lvl20)
    if who == "gentleman":
        gx.w8("wDayCareMon", 20, box_level)
    else:
        gx.set_sram(1, gx.addr("sGXDayCare2Mon") + box_level, bytes([20]))
    raw = D.slot(gx, who)["raw"]
    money0 = D.money(gx)
    t = D.joined(D.converse(gx, who, []))
    check(f"{who}: needs more time (no level gained)", MORE[who] in t and D.slot(gx, who)["in_use"] == 1
          and D.money(gx) == money0 and D.same_but_exp(gx, D.slot(gx, who)["raw"], raw), t[-160:])

    # grown 10 levels: NON to the price
    D.set_slot_exp(gx, who, (6 * 30 ** 3) // 5 - 15 * 900 + 3000 - 140)
    n = gx.r8("wPartyCount")
    exp0 = D.slot(gx, who)["exp"]
    t = D.joined(D.converse(gx, who, ["no"]))
    s = D.slot(gx, who)
    check(f"{who}: NON to the price: stays, exp kept, level back to the deposit level (20), nothing paid",
          s["in_use"] == 1 and s["level"] == 20 and s["exp"] >= exp0 and D.money(gx) == money0 and gx.r8("wPartyCount") == n
          and "1100¥" in t, (s["level"], s["exp"], t[-120:]))

    # not enough money
    D.set_money(gx, 99)
    t = D.joined(D.converse(gx, who, ["yes"]))
    s = D.slot(gx, who)
    check(f"{who}: not enough money: stays, nothing paid", NOMONEY[who] in t and s["in_use"] == 1 and s["level"] == 20
          and D.money(gx) == 99 and gx.r8("wPartyCount") == n, t[-120:])
    D.set_money(gx, 99999)

    # full party
    saved = (gx.r8("wPartyCount"), [gx.r8("wPartySpecies", i) for i in range(8)])
    gx.w8("wPartyCount", 6)
    gx.w8("wPartySpecies", saved[1][0], 5)
    gx.w8("wPartySpecies", 0xFF, 6)
    t = D.joined(D.converse(gx, who, ["yes"]))
    s = D.slot(gx, who)
    check(f"{who}: full party: stays, nothing paid", FULL[who] in t and s["in_use"] == 1 and s["level"] == 20
          and D.money(gx) == 99999 and gx.r8("wPartyCount") == 6, t[-120:])
    gx.w8("wPartyCount", saved[0])
    for i, v in enumerate(saved[1]):
        gx.w8("wPartySpecies", v, i)

    # leave it: withdrawn for the next keeper's run
    D.converse(gx, who, ["yes"])
    check(f"{who}: withdrawn at last", D.slot(gx, who)["in_use"] == 0 and gx.r8("wPartyCount") == n + 1, D.party_names(gx))
    party0 = D.party_names(gx)

# ---------------------------------------------------------------- one mon, one mon and eggs
saved = (gx.r8("wPartyCount"), [gx.r8("wPartySpecies", i) for i in range(8)])
gx.w8("wPartyCount", 1)
gx.w8("wPartySpecies", 0xFF, 1)
for who in KEEPERS:
    t = D.joined(D.converse(gx, who, ["yes"]))
    check(f"{who}: a party of one mon", ONE[who] in t and gx.r8("wPartyCount") == 1
          and D.slot1(gx)["in_use"] == 0 and D.slot2(gx)["in_use"] == 0, t[-120:])
gx.w8("wPartyCount", saved[0])
for i, v in enumerate(saved[1]):
    gx.w8("wPartySpecies", v, i)
gx.w8("wPartyCount", 6)
PARTY_BYTES = {name: [gx.mem(gx.addr(name) + i) for i in range(n)]
               for name, n in (("wPartySpecies", 8), ("wPartyMon1", 6 * 44), ("wPartyMonNicks", 6 * 11))}
for i in range(1, 6):
    gx.make_egg(i, cycles=20 + i)
for who in KEEPERS:
    t = D.joined(D.converse(gx, who, ["yes"]))
    check(f"{who}: one mon and five eggs counts as one mon", ONE[who] in t and D.slot1(gx)["in_use"] == 0
          and D.slot2(gx)["in_use"] == 0, t[-120:])

# ---------------------------------------------------------------- a slot 2 that cannot be real
for name, data in PARTY_BYTES.items():                  # the eggs are mons again
    for i, v in enumerate(data):
        gx.set_mem(gx.addr(name) + i, v)
gx.w8("wPartyCount", 6)
D.converse(gx, "granny", ["yes", D.party_names(gx).index("KADABRA")])
good = D.slot2(gx)["raw"]
base = gx.addr("sGXDayCare2InUse")
box_level, species = C("MON_BOX_LEVEL"), C("MON_SPECIES")
BAD = {"in use = 2": (0, 2), "no species": (23 + species, 0), "species $C5 (EGG)": (23 + species, C("EGG")),
       "species $FF": (23 + species, 0xFF), "level 0": (23 + box_level, 0), "level 101": (23 + box_level, 101)}
for label, (off, val) in BAD.items():
    raw = bytearray(good)
    raw[off] = val
    gx.set_sram(1, base, bytes(raw))
    t = D.joined(D.converse(gx, "granny", ["no"]))
    check(f"slot 2 with {label}: treated as empty (introduction) and emptied", INTRO["granny"] in t and D.slot2(gx)["in_use"] == 0,
          (t[:60], D.slot2(gx)["in_use"]))
raw = bytearray(good)
raw[1:12] = bytes([0x80 + i for i in range(11)])         # ABCDEFGHIJK, no terminator
raw[12:23] = bytes([0x80] * 11)
gx.set_sram(1, base, bytes(raw))
t = D.joined(D.converse(gx, "granny", ["yes"], max_frames=3000))
check("a name without terminator: cut at 10 letters, the mon comes back", "ABCDEFGHIJ" in t and "ABCDEFGHIJK" not in t, t[-200:])
check("a trainer name without terminator: ends with one in the party's OT", gx.r8("wPartyMonOT", 5 * 11 + 10) == 0x50
      and gx.r8("wPartyMonNicks", 5 * 11 + 10) == 0x50, (gx.r8("wPartyMonOT", 5 * 11 + 10), gx.r8("wPartyMonNicks", 5 * 11 + 10)))

# ---------------------------------------------------------------- moves above NUM_ATTACKS are dropped, the rest moves up with its PP
NA = C("NUM_ATTACKS")
mv, pp = 23 + C("MON_MOVES"), 23 + C("MON_PP")
T, G, S, Q = C("TACKLE"), C("GROWL"), C("SCRATCH"), C("QUICK_ATTACK")


def with_moves(moves, pps):
    raw = bytearray(good)
    raw[mv:mv + 4] = bytes(moves)
    raw[pp:pp + 4] = bytes(pps)
    gx.set_sram(1, base, bytes(raw))
    gx.w8("wPartyCount", 5)
    gx.w8("wPartySpecies", 0xFF, 5)
    t = D.joined(D.converse(gx, "granny", ["yes"], max_frames=3000))
    return t, [gx.r8("wPartyMon1Moves", 5 * 44 + i) for i in range(4)], [gx.r8("wPartyMon1PP", 5 * 44 + i) for i in range(4)]


CASES = [
    ("every move valid", [T, G, S, Q], [35, 40, 35, 30], [T, G, S, Q], [35, 40, 35, 30]),
    ("a bad move in the middle", [T, NA + 1, S, NA + 1], [35, 99, 35, 77], [T, S, 0, 0], [35, 35, 0, 0]),
    ("the first move is bad", [0xFF, G, S, Q], [1, 40, 35, 30], [G, S, Q, 0], [40, 35, 30, 0]),
    ("a hole in the list", [T, 0, S, 0], [35, 12, 35, 12], [T, S, 0, 0], [35, 35, 0, 0]),
    ("three bad moves", [NA + 1, NA + 1, G, 0xFE], [9, 9, 40, 9], [G, 0, 0, 0], [40, 0, 0, 0]),
]
for label, moves, pps, want_m, want_p in CASES:
    t, m, p = with_moves(moves, pps)
    check(f"moves: {label}", m == want_m and p == want_p and gx.r8("wPartyCount") == 6, (m, p))
# no valid move at all: the slot is empty, the mon is lost like any impossible slot
raw = bytearray(good)
raw[mv:mv + 4] = bytes([NA + 1, 0xFF, 0, NA + 2])
gx.set_sram(1, base, bytes(raw))
t = D.joined(D.converse(gx, "granny", ["no"]))
check("moves: none valid: treated as empty and emptied", INTRO["granny"] in t and D.slot2(gx)["in_use"] == 0, t[:60])
gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
