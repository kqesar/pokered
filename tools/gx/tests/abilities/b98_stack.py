"""B9.8: the stack depth of the deepest ability paths (the stack is $df00-$dfff, 256 bytes shared with the whole
game): the contact abilities and SYNCHRONIZE (an infliction inside a hit reaction), the stat chain of COMPETITIVE,
the effect snapshot, the heal, the trap. Each scenario paints the stack, plays the turn and reads the lowest address
written (gx.stack_low); the deepest must leave at least 32 bytes free. The last scenario is the entry path of the
trainer AI's withdrawal (TrainerAI -> SwitchEnemyMon -> EnemySendOut -> INTIMIDATE -> the player's COMPETITIVE): the SP of
TrainerAI is read in a real turn, the depth below SwitchEnemyMon is measured with gx.call and added."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun

r = AbilityRun("b98_stack")
gx = r.gx
C = r.C
ok = True
FREE_MIN = 32
worst = 0xE000

SCEN = (
    ("STATIC hit", dict(ab="STATIC", move="TACKLE", held_rnd=(0,))),
    ("EFFECT SPORE hit", dict(ab="EFFECT_SPORE", move="TACKLE", held_rnd=(0, 100))),
    ("CURSED BODY hit", dict(ab="CURSED_BODY", move="TACKLE", held_rnd=(0,))),
    ("RATTLED hit", dict(ab="RATTLED", move="LICK")),
    ("SYNCHRONIZE thunder wave", dict(ab="SYNCHRONIZE", move="THUNDER_WAVE")),
    ("COMPETITIVE growl", dict(ab="COMPETITIVE", move="GROWL")),
    ("WATER ABSORB heal", dict(ab="WATER_ABSORB", move="SURF", p_hp=150, e_hp=150)),
    ("LIGHTNING ROD", dict(ab="LIGHTNING_ROD", move="THUNDERSHOCK")),
    ("LEVITATE", dict(ab="LEVITATE", move="EARTHQUAKE")),
    ("STURDY survive", dict(ab="STURDY", move="TACKLE", p_attack=2000)),
    ("IMMUNITY block", dict(ab="IMMUNITY", move="POISONPOWDER")),
    ("CLEAR BODY block", dict(ab="CLEAR_BODY", move="GROWL")),
    ("STENCH", dict(ab="STENCH", move="TACKLE", held_rnd=(0,))),
)
for kind in ("wild", "trainer"):
    for side in (0, 1):
        for name, sc in SCEN:
            kw = dict(sc)
            ab = kw.pop("ab")
            move = kw.pop("move")
            held = kw.pop("held_rnd", ())
            atk = side if ab == "STENCH" else 1 - side
            if "p_attack" in kw and side == 1:
                kw["e_attack"] = kw.pop("p_attack")
            res = r.play(kind, side, ab, move=move, atk=atk, held_rnd=held, paint=True, **kw)
            used = 0xE000 - res.stack_low
            worst = min(worst, res.stack_low)
            good = used <= 256 - FREE_MIN
            ok &= good
            print(("OK   " if good else "FAIL ") + f"{kind}, {'player' if side == 0 else 'enemy'} holds {name}: {used} bytes of stack (low ${res.stack_low:04X})")

# ---------------------------------------------------------------- the entry path of the AI's withdrawal
sps = {}


def hook_sp(label):
    bank, addr = gx.sym[label]

    def h(_):
        sps.setdefault(label, gx.pb.register_file.SP)
    gx.pb.hook_register(bank, addr, h, None)
    return bank, addr


r.setup_ab("trainer", True, p_moves=("SPLASH",), e_moves=("SPLASH",))
b, a = hook_sp("TrainerAI")
r.turn()
gx.pb.hook_deregister(b, a)
sp_ai = sps["TrainerAI"]
r.setup_ab("trainer", True, p_ab="COMPETITIVE", p_moves=("SPLASH",), e_moves=("SPLASH",))
n = C("PARTYMON_STRUCT_LENGTH")
base = gx.sym["wEnemyMons"][1]
gx.w8("wEnemyPartyCount", 2)
gx.w8("wEnemyPartySpecies", C("ARBOK"), 1)   # ARBOK: INTIMIDATE in slot 1
gx.w8("wEnemyPartySpecies", 0xFF, 2)
for i in range(n):
    gx.pb.memory[base + n + i] = gx.pb.memory[base + i]
gx.pb.memory[base + n] = C("ARBOK")
gx.w8("wEnemyMonPartyPos", 0)
b, a = hook_sp("SwitchEnemyMon")
gx.stack_paint()
gx.call("SwitchEnemyMon", max_frames=3000)
below = sps["SwitchEnemyMon"] - gx.stack_low()
real_low = sp_ai - 2 - below
good = gx.r8("wEnemyAbility") == C("ABILITY_INTIMIDATE") and gx.r8("wPlayerMonSpecialMod") == 9
ok &= good
print(("OK   " if good else "FAIL ") + f"AI withdrawal: INTIMIDATE entered (enemy ability {gx.r8('wEnemyAbility')}), COMPETITIVE answered (Sp. Atk stage {gx.r8('wPlayerMonSpecialMod')})")
good = 0xE000 - real_low <= 256 - FREE_MIN
ok &= good
worst = min(worst, real_low)
print(("OK   " if good else "FAIL ") + f"AI withdrawal into INTIMIDATE and COMPETITIVE: {0xE000 - real_low} bytes of stack (low ${real_low:04X})")
print(f"deepest: {0xE000 - worst} bytes used, {worst - 0xDF00} free (minimum {FREE_MIN})")
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
