"""B9.14: ATTRACTION and infatuation (docs/abilities.md "Attract and infatuation").

  - the move: opposite genders only, not on a genderless Pokémon, not twice, BENET stops it (MODERN rules only);
    works under both rule sets
  - the turn of a Pokémon in love: a text and a 50 % draw that costs the turn (the draw is held_rnd's first value)
  - JOLI SOURIRE: a contact move, 30 %, the same conditions
  - the love ends when the foe's Pokémon is replaced
  - the AI: HOOK_ABILITY_AI rates ATTRACTION as useless exactly when the move would fail"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b914_attract")
gx = r.gx
C = r.C
CARRY = 0x10
LOVE = 1 << C("INFATUATED")
MALE, FEMALE, NONE = "NIDORAN_M", "NIDORAN_F", "MAGNEMITE"


def genders(p, e):
    """The species of both active Pokémon (the player's in its party struct too: IvGender reads it there)."""
    gx.w8("wPartyMon1Species", C(p))
    gx.w8("wPlayerMonNumber", 0)
    gx.w8("wBattleMonSpecies", C(p))
    gx.w8("wEnemyMonSpecies", C(e))
    gx.w8("wEnemyMonSpecies2", C(e))


def love(side):
    return bool(gx.r8("wPlayerBattleStatus2" if side == 0 else "wEnemyBattleStatus2") & LOVE)


def turn(kind, p, e, move="ATTRACT", atk=0, ab=0, foe_ab=0, modern=True, held_rnd=(), foe_move="SPLASH", before=None):
    def b(g):
        genders(p, e)
        if before:
            before(g)
    return r.play(kind, 1 - atk, foe_ab, atk=atk, move=move, foe_ab=ab, held_rnd=held_rnd, foe_move=foe_move,
                  modern=modern, before=b)


# ---------------------------------------------------------------- the move
res = turn("wild", FEMALE, MALE)
report(love(1) and res.said("amoureux"), f"female ATTRACTION on a male: in love ({love(1)}) {res.texts}")
res = turn("wild", MALE, FEMALE, atk=1, move="ATTRACT")
report(love(0) and res.said("amoureux"), f"male foe attracts the female player: in love ({love(0)})")
for what, p, e in (("same gender (female)", FEMALE, FEMALE), ("same gender (male)", MALE, MALE),
                   ("genderless user", NONE, MALE), ("genderless target", FEMALE, NONE)):
    res = turn("wild", p, e)
    report(not love(1) and res.said("échoue"), f"{what}: it fails ({love(1)}) {res.texts}")
res = turn("wild", FEMALE, MALE, before=lambda g: g.w8("wEnemyBattleStatus2", LOVE))
report(res.said("échoue") and love(1), f"already in love: it fails {res.texts}")
res = turn("wild", FEMALE, MALE, foe_ab="OBLIVIOUS")
report(not love(1) and res.said("insensible"), f"BENET: no love, the text says why {res.texts}")
res = turn("wild", FEMALE, MALE, foe_ab="OBLIVIOUS", ab="MOLD_BREAKER")
report(love(1), "BENET is breakable: BRISE MOULE attracts it anyway")
res = turn("wild", FEMALE, MALE, foe_ab="OBLIVIOUS", modern=False)
report(love(1), "GEN 1 rules: BENET does nothing, the move works")

# ---------------------------------------------------------------- the turn of a Pokémon in love
res_held = turn("wild", MALE, FEMALE, move="TACKLE", atk=0, held_rnd=[255],
                before=lambda g: g.w8("wPlayerBattleStatus2", LOVE))
report(res_held.dmg(1) > 0 and res_held.said("ne pense qu'à"),
       f"a player in love with a draw of 255 attacks: damage {res_held.dmg(1)}, {res_held.texts}")
for draw, hits in ((0, False), (126, False), (127, True), (255, True)):
    res = turn("wild", MALE, FEMALE, move="TACKLE", atk=0, held_rnd=[draw],
               before=lambda g: g.w8("wPlayerBattleStatus2", LOVE))
    report((res.dmg(1) > 0) == hits and res.said("paralyse") == (not hits),
           f"player in love, draw {draw}: damage {res.dmg(1)} (attacks: {hits}), {res.texts}")
    res = turn("wild", FEMALE, MALE, move="TACKLE", atk=1, held_rnd=[draw],
               before=lambda g: g.w8("wEnemyBattleStatus2", LOVE))
    report((res.dmg(0) > 0) == hits, f"enemy in love, draw {draw}: damage {res.dmg(0)} (attacks: {hits})")
res = turn("wild", MALE, FEMALE, move="TACKLE", atk=0, held_rnd=[0],
           before=lambda g: g.w8("wPlayerBattleStatus2", LOVE))
report(love(0), "the love lasts: the bit is still set after a lost turn")

# ---------------------------------------------------------------- JOLI SOURIRE
for draw, want in ((0, True), (76, True), (77, False), (255, False)):
    res = turn("wild", MALE, FEMALE, move="TACKLE", atk=0, foe_ab="CUTE_CHARM", held_rnd=[draw])
    report(love(0) == want, f"JOLI SOURIRE, draw {draw}: the attacker is in love {love(0)} (want {want}) {res.texts}")
res = turn("wild", MALE, MALE, move="TACKLE", atk=0, foe_ab="CUTE_CHARM", held_rnd=[0])
report(not love(0), "JOLI SOURIRE: not on the same gender")
res = turn("wild", MALE, FEMALE, move="TACKLE", atk=0, foe_ab="CUTE_CHARM", ab="OBLIVIOUS", held_rnd=[0])
report(not love(0) and res.said("insensible"), f"JOLI SOURIRE: BENET of the attacker stops it {res.texts}")
res = turn("wild", MALE, FEMALE, move="TACKLE", atk=0, foe_ab="CUTE_CHARM", held_rnd=[0], modern=False)
report(not love(0), "JOLI SOURIRE: nothing under GEN 1 rules")
res = turn("wild", MALE, FEMALE, move="SWIFT", atk=0, foe_ab="CUTE_CHARM", held_rnd=[0])
report(not love(0), "JOLI SOURIRE: SWIFT does not make contact")

# ---------------------------------------------------------------- the love ends when the foe is replaced
for ko, want in ((True, False), (False, True)):
    def before(g, ko=ko):
        genders(MALE, FEMALE)
        g.w8("wPlayerBattleStatus2", LOVE)
        if ko:
            g.w16("wEnemyMonHP", 1)
    r.setup_ab("trainer", True, p_moves=("TACKLE",), e_moves=("SPLASH",), p_speed=200, e_speed=50, p_attack=300,
               e_hp=300 if not ko else 1, e_max=300)
    before(gx)
    gx.w8("wLinkState", 0)
    gx.set_bit("wOptions", C("BIT_BATTLE_SHIFT"), True)   # "SET" style: no "will you change POKéMON?" question
    texts, alive = r.turn(held_rnd=[255], seed=0)
    report(alive and love(0) == want,
           f"trainer: the enemy Pokémon {'faints and is replaced' if ko else 'stays'}: the player's love is "
           f"{'kept' if want else 'gone'} ({love(0)})")

# ---------------------------------------------------------------- the AI


def ai(p, e, p_ab=0, e_ab=0, status=0, modern=True):
    r.setup_ab("trainer", modern, p_ab=p_ab, e_ab=e_ab)
    genders(p, e)
    gx.w8("wPlayerBattleStatus2", status)
    gx.w8("wEnemyMoveEffect", C("ATTRACT_EFFECT"))
    gx.w8("wEnemyMoveNum", C("ATTRACT"))
    gx.w8("hWhoseTurn", 1)
    return bool(gx.call("AbilityAIIV")["F"] & CARRY)


for what, args, want in (("a female enemy against a male player", (MALE, FEMALE), False),
                         ("the same gender", (FEMALE, FEMALE), True),
                         ("a genderless player", (NONE, FEMALE), True),
                         ("a player already in love", (MALE, FEMALE, 0, 0, LOVE), True),
                         ("a player with BENET", (MALE, FEMALE, "OBLIVIOUS"), True)):
    got = ai(*args)
    report(got == want, f"AI: ATTRACTION against {what}: useless {got} (want {want})")
report(not ai(MALE, FEMALE, "OBLIVIOUS", modern=False), "AI: BENET is not seen under GEN 1 rules")
report(ai(MALE, FEMALE, "MAGIC_BOUNCE"), "AI: ATTRACTION into the player's MIROIR MAGIK is useless (it would infatuate the AI)")
report(not ai(MALE, FEMALE, "MAGIC_BOUNCE", modern=False), "AI: MIROIR MAGIK is not seen under GEN 1 rules")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
