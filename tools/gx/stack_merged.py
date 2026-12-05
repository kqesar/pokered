"""Battle stack depth of the deepest entry / bounce paths, measured end to end in real turns (the stack is
$df00-$dfff; B9.8's rule: at least 32 bytes free). Run it on a tree before and after a change that deepens a battle path
(first written for the B9.14 review).

The AI withdrawal is the deepest place an entry ability can run: MainInBattleLoop -> callfar TrainerAI -> (SmartAI: call
SmartAIConsiderSwitch -> jp SwitchEnemyMon) -> callfar EnemySendOut -> HOOK_ABILITY_ENTRY_ENEMY -> AbilityEntryEnemyIV ->
callfar AbilityEntryEnemy -> ... -> the entry effect (Transform animation, weather animation, texts). TrainerAI is
redirected to SwitchEnemyMon for one turn (the SmartAI path is 2 bytes deeper: added). The new Pokemon's ability cache
is written when AbilityEntryEnemyIV is entered. Every scenario paints the stack at the battle menu and plays the turn.
usage: GX_WORKDIR=<scratch dir> GX_VIDEO=0 $GX_PYTHON tools/gx/stack_merged.py   (GX_TREE=<built tree> to measure another checkout;
default: this one, `make` first). Exit 1 when a scenario leaves fewer than 32 bytes free."""
import os
import sys
import pathlib

TREE = pathlib.Path(os.environ.get("GX_TREE") or pathlib.Path(__file__).resolve().parents[2])
sys.path.insert(0, str(TREE / "tools/gx"))
from ability_battle import AbilityRun   # noqa: E402

r = AbilityRun("stack_merged")
gx = r.gx
C = r.C
HAS_WEATHER = "WeatherTick" in gx.sym
NORMAL = ("NORMAL", "NORMAL")
rows = []
ai_bank, ai_addr = gx.sym["TrainerAI"]
sw_bank, sw_addr = gx.sym["SwitchEnemyMon"]
st = {"switch": False, "new_ab": None, "hits": 0}


def force_switch(_):
    if st["switch"]:
        st["switch"] = False
        st["hits"] += 1
        gx.pb.register_file.PC = sw_addr


def on_entry(_):
    if st["new_ab"] is not None:
        gx.w8("wEnemyAbility", st["new_ab"])
        st["new_ab"] = None


gx.pb.hook_register(ai_bank, ai_addr, force_switch, None)
b, a = gx.sym["AbilityEntryEnemyIV"] if "AbilityEntryEnemyIV" in gx.sym else gx.sym["AbilityEntryEnemy"]
gx.pb.hook_register(b, a, on_entry, None)


def set_weather(name, turns=4):
    if HAS_WEATHER:
        gx.w8("wBattleWeather", C("WEATHER_" + name) | turns << 3)


def measure(label, extra=0, turns=1, **kw):
    texts = []
    gx.stack_paint()
    for _ in range(turns):
        try:
            t, alive = r.turn(**kw)
            texts += t
        except TimeoutError as e:
            texts.append(f"timeout {e}")
            break
        if not alive:
            break
    used = 0xE000 - gx.stack_low() + extra
    rows.append((used, label))
    print(f"{'OK  ' if used <= 224 else 'FAIL'} {used:3d} bytes ({256 - used:3d} free)  {label}  | {' # '.join(texts)[-170:]}")


def ai_switch(label, new_species, new_ab, p_ab=0, e_ab=0, weather=None, gas_bit=0, p_species=None):
    r.setup_ab("trainer", True, p_ab=p_ab, e_ab=e_ab, p_moves=("SPLASH",), e_moves=("SPLASH",), p_types=NORMAL,
               e_types=NORMAL, p_speed=200, e_speed=50, p_species=p_species)
    gx.w8("wLinkState", 0)
    gx.w8("wEnemyPartySpecies", C(new_species), 1)
    gx.w8("wEnemyMons", C(new_species), 44)
    gx.w16("wEnemyMons", 200, 44 + 1)
    gx.w8("wBattleGXFlags4", gas_bit) if "wBattleGXFlags4" in gx.sym else None
    if weather:
        set_weather(weather)
    st["switch"] = True
    st["new_ab"] = C("ABILITY_" + new_ab) if new_ab else 0
    measure(label, extra=2)


GAS_E = 1 << 2
ai_switch("AI withdrawal into IMPOSTEUR (DITTO)", "DITTO", "IMPOSTER")
ai_switch("AI withdrawal into IMPOSTEUR, player BATTANT", "DITTO", "IMPOSTER", p_ab="DEFIANT")
ai_switch("AI withdrawal into INTIMIDATION, player BATTANT", "GYARADOS", "INTIMIDATE", p_ab="DEFIANT")
ai_switch("AI withdrawal into INTIMIDATION, player COMPETITIVE", "GYARADOS", "INTIMIDATE", p_ab="COMPETITIVE")
ai_switch("AI withdrawal into FOUILLE", "GYARADOS", "FRISK")
ai_switch("AI withdrawal into PREDICTION", "GYARADOS", "FOREWARN")
ai_switch("AI withdrawal into TELECHARGE", "PORYGON", "DOWNLOAD")
if HAS_WEATHER:
    ai_switch("AI withdrawal into SABLE VOLANT (rain up)", "TYRANITAR", "SAND_STREAM", weather="RAIN")
    ai_switch("AI withdrawal into SECHERESSE", "TYRANITAR", "DROUGHT", weather="RAIN")
    ai_switch("AI withdrawal of the gas: player SECHERESSE reruns", "GYARADOS", 0, p_ab="DROUGHT", e_ab="NEUTRALIZING_GAS", gas_bit=GAS_E)
    ai_switch("AI withdrawal of the gas into SABLE VOLANT, player SECHERESSE reruns", "TYRANITAR", "SAND_STREAM", p_ab="DROUGHT",
              e_ab="NEUTRALIZING_GAS", gas_bit=GAS_E)
ai_switch("AI withdrawal of the gas: player IMPOSTEUR reruns", "GYARADOS", 0, p_ab="IMPOSTER", e_ab="NEUTRALIZING_GAS", gas_bit=GAS_E)
ai_switch("AI withdrawal of the gas: player INTIMIDATION reruns, new foe BATTANT", "GYARADOS", "DEFIANT", p_ab="INTIMIDATE",
          e_ab="NEUTRALIZING_GAS", gas_bit=GAS_E)

# MIROIR MAGIK in real turns
for kind in ("wild", "trainer"):
    for move in ("HYPNOSIS", "TOXIC", "LEECH_SEED", "CONFUSE_RAY", "THUNDER_WAVE", "SCREECH", "ATTRACT", "DISABLE"):
        for atk in (0, 1):
            holder = 1 - atk
            r.setup_ab(kind, True, p_ab="MAGIC_BOUNCE" if holder == 0 else 0, e_ab="MAGIC_BOUNCE" if holder == 1 else 0,
                       p_moves=(move if atk == 0 else "TACKLE",), e_moves=(move if atk == 1 else "TACKLE",),
                       p_types=NORMAL, e_types=NORMAL, p_speed=200 if atk == 0 else 50, e_speed=200 if atk == 1 else 50,
                       p_species="NIDORAN_F", e_species="NIDORAN_M")
            gx.w8("wLinkState", 0)
            gx.w8("wPartyMon1Species", C("NIDORAN_F"))
            gx.w8("wEnemyMonSpecies2", C("NIDORAN_M"))
            measure(f"{kind}: {'player' if atk == 0 else 'enemy'} {move} bounced")

# (the faint replacement is shallower than the AI withdrawal: MainInBattleLoop -> jp HandleEnemyMonFainted -> call
# ReplaceFaintedEnemyMon -> call EnemySendOut, no callfar TrainerAI and no SmartAI frame)

rows.sort(reverse=True)
print(f"deepest: {rows[0][0]} bytes ({rows[0][1]}), {256 - rows[0][0]} free; AI switches forced: {st['hits']}")
gx.close()
sys.exit(1 if rows[0][0] > 224 else 0)
