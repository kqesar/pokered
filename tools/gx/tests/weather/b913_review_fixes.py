"""B9.13 review fixes (docs/weather.md "The arrived bits", "The tick"):
C1  both Game Boys of a cable battle mark a replacement "arrived" (the owner's LoadBattleMonFromParty, the partner's link
    LoadEnemyMonData -> LoadEnemyMonFromParty), so its HP agrees after the tick;
I1  what the tick did to the player's Pokemon (sand, HYDRATATION) is in the party struct (running away keeps it);
I2  the trainer AI's voluntary switch is not "arrived" (it takes the sand; a setter gets 4 turns);
I3  the arrived bits live in wBattleGXFlags3, wBattleGXFlags2 is left alone, InitBattleVariables clears the byte;
M1  a stale arrived bit is cleared before a Mega setter reads it;
M2  a Speed tie after a doubler is drawn (both outcomes happen);
M3  THUNDER in the sun scales the stage-adjusted accuracy by 5/7."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from weather_battle import WeatherRun

ok = True
CARRY = 0x10


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = WeatherRun("b913_review_fixes")
gx = r.gx
C = r.C
NORMAL = ("NORMAL", "NORMAL")
PENDING = 1 << C("BIT_WEATHER_TICK_PENDING")
P_ARR = 1 << C("BIT_BATTLE3_PLAYER_ARRIVED")
E_ARR = 1 << C("BIT_BATTLE3_ENEMY_ARRIVED")


def call(label, rnd=(), **regs):
    r.held_rnd = list(rnd)
    return gx.call(label, regs=regs or None, max_frames=1500)


# ---------------------------------------------------------------- C1 + I3: both load paths of the same replacement
def live_link():
    r.setup_ab("trainer", False, p_types=NORMAL, e_types=NORMAL)
    gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
    gx.w8("hWhoseTurn", 0)
    gx.w8("wWhichPokemon", 0)
    r.set_weather("SAND", 4)
    gx.w8("wBattleWeather", gx.r8("wBattleWeather") | PENDING)   # a faint during the turn: the tick is pending


def hp160():
    for pre in ("wBattleMon", "wEnemyMon"):
        gx.w16(pre + "HP", 160)
        gx.w16(pre + "MaxHP", 160)
        gx.w8(pre + "Type1", C("NORMAL"))
        gx.w8(pre + "Type2", C("NORMAL"))


live_link()
gx.call("LoadBattleMonFromParty", max_frames=600)
a_flags, a_flags2 = gx.r8("wBattleGXFlags3"), gx.r8("wBattleGXFlags2")
hp160()
gx.call("WeatherTick", max_frames=1500)
a_hp = gx.r16("wBattleMonHP")
live_link()
gx.call("LoadEnemyMonData", max_frames=600)
b_flags, b_flags2 = gx.r8("wBattleGXFlags3"), gx.r8("wBattleGXFlags2")
hp160()
gx.call("WeatherTick", max_frames=1500)
b_hp = gx.r16("wEnemyMonHP")
report(a_flags == P_ARR and b_flags == E_ARR, f"C1: the replacement is 'arrived' on both Game Boys: {a_flags:#x} / {b_flags:#x}")
report(a_hp == b_hp == 160, f"C1: its HP after the tick: {a_hp} on its owner's Game Boy, {b_hp} on the partner's (want 160 / 160)")
report(a_flags2 == 0 and b_flags2 == 0, f"I3: wBattleGXFlags2 is not touched: {a_flags2:#x} {b_flags2:#x}")
gx.w8("wBattleGXFlags3", 3)
call("InitBattleVariables")
report(gx.r8("wBattleGXFlags3") == 0, "I3: InitBattleVariables clears wBattleGXFlags3")


# ---------------------------------------------------------------- I1: the tick's effects are in the party struct
def start(kind, weather, ab=0):
    r.setup_ab(kind, True, p_ab=ab, p_moves=("SPLASH",), e_moves=("SPLASH",), p_types=NORMAL, e_types=NORMAL,
               p_speed=200, e_speed=50, p_max=320, e_max=320)
    gx.w8("wLinkState", 0)
    gx.w16("wPartyMon1HP", 320)
    gx.w16("wPartyMon1MaxHP", 320)
    gx.w8("wPlayerMonNumber", 0)
    r.set_weather(weather, 4)


start("wild", "SAND")
r.turn()
b, p = gx.r16("wBattleMonHP"), gx.r16("wPartyMon1HP")
report(b == p == 300, f"I1: sand, at the battle menu: battle HP {b}, party HP {p} (want 300 / 300)")
gx.run_away()
report(gx.r16("wPartyMon1HP") == 300, f"I1: sand, after running away: party HP {gx.r16('wPartyMon1HP')} (want 300)")

start("wild", "RAIN", ab="HYDRATION")
gx.w8("wBattleMonStatus", 1 << C("PSN"))
gx.w8("wPartyMon1Status", 1 << C("PSN"))
r.turn()
b, p = gx.r8("wBattleMonStatus"), gx.r8("wPartyMon1Status")
report(b == p == 0, f"I1: HYDRATATION, at the battle menu: battle status {b:#x}, party status {p:#x} (want 0 / 0)")
gx.run_away()
report(gx.r8("wPartyMon1Status") == 0, f"I1: HYDRATATION, after running away: party status {gx.r8('wPartyMon1Status'):#x} (want 0)")

# ---------------------------------------------------------------- I2: the AI's voluntary switch is not "arrived"
ai_bank, ai_addr = gx.sym["TrainerAI"]
sw_bank, sw_addr = gx.sym["SwitchEnemyMon"]
assert ai_bank == sw_bank
state = {"on": False, "hits": 0}


def force_switch(_):
    if state["on"]:
        state["on"] = False
        state["hits"] += 1
        gx.pb.register_file.PC = sw_addr


gx.pb.hook_register(ai_bank, ai_addr, force_switch, None)


def start_switch(weather, species):
    r.setup_ab("trainer", True, p_moves=("SPLASH",), e_moves=("SPLASH",), p_types=NORMAL, e_types=NORMAL,
               p_speed=200, e_speed=50, p_max=320, e_max=320)
    gx.w8("wLinkState", 0)
    assert gx.r8("wEnemyPartyCount") >= 2
    gx.w8("wEnemyPartySpecies", C(species), 1)
    gx.w8("wEnemyMons", C(species), 44)
    gx.w16("wEnemyMons", 30, 44 + 1)
    r.set_weather(weather, 4)
    state["on"] = True


start_switch("SAND", "RATTATA")
r.turn()
mx, hp = gx.r16("wEnemyMonMaxHP"), gx.r16("wEnemyMonHP")
report(state["hits"] == 1 and hp == 30 - mx // 16, f"I2: the RATTATA the AI switched in takes the sand: HP {hp} (want {30 - mx // 16}), switches {state['hits']}")
start_switch("RAIN", "TYRANITAR")
r.turn()
w = r.weather()
report(w[0] == "SAND" and w[1] == 4, f"I2: a setter switched in by the AI: sand with {w[1]} turns left after the tick (want 4)")

# ---------------------------------------------------------------- M1: the stale bit is cleared before a Mega setter reads it
bank, addr = gx.sym["WeatherTurnStart"]


mega = {"on": True}


def choose_mega(_):
    if mega["on"]:
        gx.w8("wPlayerMegaChoice", C("MEGA_CHARIZARD_Y"))


gx.pb.hook_register(bank, addr, choose_mega, None)
r.setup_ab("wild", True, p_ab="BLAZE", p_species="CHARIZARD", p_moves=("SPLASH",), e_moves=("SPLASH",),
           p_types=("FIRE", "FLYING"), e_types=NORMAL, p_speed=200, e_speed=50)
gx.w8("wLinkState", 0)
for f in ("wMegaFlags", "wPlayerMegaSlot", "wPlayerMegaForm"):
    gx.w8(f, 0)
gx.w8("wNumBagItems", 1)
gx.w8("wBagItems", C("KEY_STONE"), 0)
gx.w8("wBagItems", 1, 1)
gx.w8("wBagItems", 0xFF, 2)
gx.w8("wBattleGXFlags3", P_ARR)   # left by a replacement after a faint last turn
r.set_weather("NONE")
r.turn()
w = r.weather()
report(gx.r8("wPlayerMegaForm") != 0 and w[:2] == ("SUN", 4), f"M1: Mega DRACAUFEU Y the turn after a replacement: sun, {w[1]} left (want 4)")
mega["on"] = False

# ---------------------------------------------------------------- M2: a Speed tie after a doubler is drawn
r.setup_ab("trainer", True, p_ab="SWIFT_SWIM", p_types=NORMAL, e_types=NORMAL, p_speed=100, e_speed=200)
gx.w8("wLinkState", 0)
r.set_weather("RAIN", 4)
res = {d: call("AbilitySpeedOrder", rnd=[d])["A"] for d in (0, 255)}
report(sorted(res.values()) == [1, 2], f"M2: 100 x2 against 200: the tie is drawn, both sides can win {res}")

# the merge with B9.10: one effective Speed per side (CHLOROPHYLLE x2 = 240 against DELESTAGE x2 = 200: the player first)
r.setup_ab("wild", True, p_ab="CHLOROPHYLL", e_ab="UNBURDEN", p_speed=120, e_speed=100)
gx.w8("wLinkState", 0)
r.set_weather("SUN", 3)
gx.w8("wBattleGXFlags", 1 << C("BIT_BATTLE_UNBURDEN_ENEMY"))
got = call("AbilitySpeedOrder")["A"]
report(got == 1, f"merge: CHLOROPHYLLE 120 x2 in the sun against DELESTAGE 100 x2: the player first, not chained: {got} (want 1)")
r.set_weather("NONE")
report(call("AbilitySpeedOrder")["A"] == 2, "merge: without the sun the DELESTAGE foe (200) is first")

# ---------------------------------------------------------------- M3: THUNDER in the sun, x5/7 after the stages
r.setup_ab("trainer", True, p_types=NORMAL, e_types=NORMAL)
r.set_weather("SUN", 4)
gx.w8("hWhoseTurn", 0)
gx.w8("wPlayerMoveNum", C("THUNDER"))
for acc, want in ((178, 127), (133, 95), (255, 182), (100, 71)):
    out = call("WeatherAccuracy", B=acc)
    report(not out["F"] & CARRY and out["B"] == want, f"M3: THUNDER in the sun, accuracy {acc}: {out['B']} (want {want})")
r.set_weather("NONE")
report(call("WeatherAccuracy", B=133)["B"] == 133, "M3: without the sun: unchanged")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
