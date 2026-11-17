"""B5 polish: the in-game trade dialogue in French, played with the real trader (the kid of
the Route 2 trade house, TRADE_FOR_MARCEL: ABRA for M.MIME, TRADE_DIALOGSET_CASUAL).

Four talks: NO to the offer ("Bon.... Tant pis..."), YES with the wrong mon ("Mais c'est
pas un ABRA!"), YES with the ABRA (the cable text, the trade animation, "<PLAYER> échange
ABRA contre M.MIME!", "Merciiii!"), then the after-trade line ("Il est cool mon M.MIME,
hein?"). The received mon: M.MIME, nicknamed MARCEL, happiness 70. Captures in
~/Images/pokemon-gx-tests/french/b5p_trade_dialogue_*.png."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b5p_trade_dialogue")
gx.boot_debug()
gx.encounters = False
C = gx.const
PARTY = "DisplayPartyMenu"
gx.watch("DisplayTwoOptionMenu", "HandleMenuInput", "WaitForTextScrollButtonPress", PARTY)
ok = True
ABRA_SLOT = 3


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def rows():
    return [gx.screen_text(1, r, 18).rstrip() for r in (14, 16)]


def read(label, answer=None, party_slot=None, max_presses=120):
    """Play the open dialogue: sample the two text rows every few frames, A at each wait.
    The OUI / NON menu is answered with `answer` ("a" = OUI, "b" = NON), the party menu
    with `party_slot`. Returns the distinct lines seen, one per row."""
    seen, shot = [], 0
    party = gx.hits[PARTY]
    for _ in range(max_presses):
        for _ in range(8):
            gx.tick(6)
            for r in rows():
                if r and (not seen or seen[-1] != r):
                    seen.append(r)
        if answer and gx.r8("wTextBoxID") == C("TWO_OPTION_MENU"):
            gx.snap(f"{label}_{shot}")
            shot += 1
            gx.press(answer, after=30)
            answer = None
            continue
        if party_slot is not None and gx.hits[PARTY] > party:
            gx.tick(40)
            gx.menu_select(party_slot)
            gx.snap(f"{label}_party")
            gx.press("a", after=20)
            party_slot = None
            continue
        if gx.ready():
            break
        if shot < 10:
            gx.snap(f"{label}_{shot}")
            shot += 1
        gx.press("a", after=4)
    gx.settle(stable=20)
    return "\n".join(seen)


def phrases(name, text, *needles):
    missing = [n for n in needles if n not in text]
    check(name, not missing, f"missing {missing}\n{text}" if missing else f"{len(needles)} phrases")


def talk():
    gx.walk_to(4, 2)                     # the kid stands at (4, 1), facing down
    gx.press("up")
    gx.press("a", after=20)


gx.w8("wPartySpecies", C("ABRA"), ABRA_SLOT)
gx.w8("wPartyMon1Species", C("ABRA"), ABRA_SLOT * 44)
gx.w8("wCompletedInGameTradeFlags", 0)
gx.w8("wCompletedInGameTradeFlags", 0, 1)
others = [gx.r8("wPartySpecies", i) for i in range(6) if i != ABRA_SLOT]
x, y = gx.warp_door(0, "ROUTE_2_TRADE_HOUSE", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
check("in the Route 2 trade house", gx.r8("wCurMap") == C("ROUTE_2_TRADE_HOUSE"), gx.r8("wCurMap"))

gx.caption = "offer, NON"
talk()
t = read("1_no", answer="b")
phrases("offer: the casual French text", t, "Je cherche un", "ABRA", "contre un", "M.MIME, OK?")
phrases("NON: 'Bon.... Tant pis...'", t, "Bon....", "Tant pis...")

gx.caption = "offer, OUI, wrong mon"
talk()
t = read("2_wrong", answer="a", party_slot=0)
phrases("wrong mon: 'Mais c'est pas un ABRA! Reviens m'en apporter un!'", t,
        "Mais c'est pas un", "ABRA!", "Reviens m'en", "apporter un!")
check("wrong mon: no trade", gx.r8("wPartySpecies", ABRA_SLOT) == C("ABRA"), gx.species.get(gx.r8("wPartySpecies", ABRA_SLOT)))

gx.caption = "offer, OUI, ABRA"
talk()
t = read("3_trade", answer="a", party_slot=ABRA_SLOT, max_presses=200)
phrases("trade: cable, traded-for and thanks texts", t, "OK! Branche le", "câble comme ça!",
        "échange", "ABRA contre", "M.MIME!", "Merciiii!")
species = [gx.species.get(gx.r8("wPartySpecies", i)) for i in range(6)]
check("trade: ABRA given, MR_MIME received", "MR_MIME" in species and "ABRA" not in species, species)
idx = species.index("MR_MIME") if "MR_MIME" in species else 5
nick_bytes = [gx.mem(gx.addr("wPartyMonNicks") + idx * 11 + k) for k in range(11)]
gx.screen_text(0, 0)  # loads the charmap (gx._chars)
nick = "".join(gx._chars.get(b, "?") for b in nick_bytes[:nick_bytes.index(0x50)]) if 0x50 in nick_bytes else "?"
check("trade: the received mon is nicknamed MARCEL", nick == "MARCEL", nick)
check("trade: the received mon starts at happiness 70", gx.r8("wPartyMon1Happiness", idx * 44) == 70,
      gx.r8("wPartyMon1Happiness", idx * 44))

gx.caption = "after the trade"
talk()
t = read("4_after")
phrases("after: 'Il est cool mon M.MIME, hein?'", t, "Il est cool mon", "M.MIME, hein?")
check("after: no new offer", "Je cherche un" not in t, t.splitlines()[:2])

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
