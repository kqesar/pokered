"""Lot 13c: Kanto parity. Stage V moved ABILITY_LAST_ACTIVE from 127 to 144 and edited a few stage I-IV routines (the type
immunity rows, AbilityChangeStat, AbilityHitTest_, AbilityEffectBlocked, AbilityAfterDamage, AbilityEndTurn, AbilityResidual,
AbilityDamageII, WeatherFreeze, the berry record). The abilities of stages I-IV and the Kanto species must behave as before:

 - the ability every Kanto species gets from GetSpeciesAbility (slots 1, 2, hidden) is the same as in the base build;
 - the same scripted turns, with a sample of 24 abilities of every stage on each side, give the same HP, stages, status, items
   and texts in this build and in the base (GX_BASE_DIR: a build of the commit before this lot's ability work, default
   /var/tmp/gx/13c-abil/base).
Both builds are played in this process, one after the other."""
import os
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


BASE = os.environ.get("GX_BASE_DIR", "/var/tmp/gx/13c-abil/base")
# a sample of every stage (ids by name, so the two builds agree)
ABILITIES = ("WATER_ABSORB", "LEVITATE", "FLASH_FIRE", "STATIC", "STURDY", "MAGIC_GUARD", "INTIMIDATE", "GUTS", "TECHNICIAN", "DEFIANT",
             "WEAK_ARMOR", "CURSED_BODY", "MOXIE", "HARVEST", "SHED_SKIN", "UNBURDEN", "COMPETITIVE", "CLEAR_BODY", "LIMBER",
             "STICKY_HOLD", "MAGIC_BOUNCE", "PARENTAL_BOND", "NEUTRALIZING_GAS", "HEAVY_METAL")
# (kind, who attacks: 'foe' or 'holder', move)
SCENES = (("trainer", "foe", "TACKLE"), ("trainer", "holder", "EMBER"), ("trainer", "foe", "THUNDERSHOCK"), ("trainer", "foe", "GROWL"),
          ("trainer", "holder", "SWORDS_DANCE"), ("wild", "foe", "SING"))


def run(rom_dir, name):
    r = AbilityRun(name, rom_dir=rom_dir)
    gx = r.gx
    out = {}
    # the species table
    sp = [n for n in range(1, 0xC5)]
    for slot in (1, 2, 3):
        res = []
        for s in sp:
            gx.w8("wCurSpeciesHi", 0)
            regs = gx.call("GetSpeciesAbility", regs={"B": s, "C": slot})
            res.append(regs["A"])
        out[("species", slot)] = res
    for ab in ABILITIES:
        for side in (0, 1):
            for kind, who, move in SCENES:
                atk = side if who == "holder" else 1 - side
                got = r.play(kind, side, ab, atk=atk, move=move, p_item="BERRY", e_item="BERRY")
                out[(ab, side, kind, who, move)] = (got.hp, tuple(map(tuple, got.mods.values())), got.status, (r.item(0), r.item(1)),
                                                   tuple(got.texts), got.alive)
    return out


new = run(None, "b13c_parity_new")
base = run(BASE, "b13c_parity_base")
bad = [k for k in new if new[k] != base.get(k)]
report(not bad, f"{len(new)} turns / tables compared with the base build: {len(bad)} differ {bad[:3]}")
for k in bad[:6]:
    print("  ", k, "\n     new ", new[k], "\n     base", base.get(k))
# every Kanto species' ability is the base's one, and none is a stage V ability
kanto = all(new[("species", s)] == base[("species", s)] for s in (1, 2, 3))
report(kanto, "the 193 Kanto species have the same ability in slots 1, 2 and hidden as in the base")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
