"""Lot 13c: the stack depth of the deepest paths the stage V abilities add (the stack is $df00-$dfff, 256 bytes shared with the
whole game; the margin of the merged battle code was 61 bytes, so the deepest path of this lot must leave at least 32 free and
is compared to the deepest known path, the AI withdrawal into an entry ability, in the report line).

 - ARMURE CAUDAL: the hit test asks the Johto Moves bank for the move's priority (HOOK_ABILITY_MOVE_PRIORITY inside
   HOOK_ABILITY_HIT_TEST); the status-move case runs it inside JumpMoveEffect's hook;
 - CONTESTATION against a foe's stat drop: the effect hook runs MoveHitTest itself (callfar), which runs the hit-test hooks;
 - PICKPOCKET (after the hit: announce, item moves, text), RUMINANT (the miracle berry: HeldMiracleBerry from the end of the turn),
   LUNATIQUE (two stat changes), SOIN POISON, FARCEUR's PriorityV.
Each scenario paints the stack, plays the turn and reads the lowest address written (gx.stack_low)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun

r = AbilityRun("b13c_stack")
gx = r.gx
C = r.C
ok = True
FREE_MIN = 32
rows = []


def scene(name, kind, side, ab, move, atk, foe_ab=0, **kw):
    global ok
    res = r.play(kind, side, ab, move=move, atk=atk, foe_ab=foe_ab, paint=True, **kw)
    used = 0xE000 - res.stack_low
    good = used <= 256 - FREE_MIN
    ok &= good
    rows.append((used, name))
    print(("OK   " if good else "FAIL ") + f"{used:3d} bytes ({256 - used:3d} free)  {kind}, holder {('player', 'enemy')[side]}: {name}")


for kind in ("wild", "trainer"):
    for side in (0, 1):
        foe = 1 - side
        scene("ARMURE CAUDAL stops QUICK ATTACK", kind, side, "ARMOR_TAIL", "QUICK_ATTACK", foe)
        scene("ARMURE CAUDAL stops FARCEUR's GROWL", kind, side, "ARMOR_TAIL", "GROWL", foe, foe_ab="PRANKSTER")
        scene("FARCEUR's GROWL goes first", kind, side, "PRANKSTER", "TACKLE", foe, foe_move="GROWL")
        scene("PARE-BALLES stops EGG BOMB", kind, side, "BULLETPROOF", "EGG_BOMB", foe)
        scene("HERBIVORE absorbs VINE WHIP", kind, side, "SAP_SIPPER", "VINE_WHIP", foe)
        scene("HERBIVORE absorbs LEECH SEED", kind, side, "SAP_SIPPER", "LEECH_SEED", foe)
        scene("CONTESTATION: GROWL raises", kind, side, "CONTRARY", "GROWL", foe)
        scene("CONTESTATION: SWORDS DANCE lowers", kind, side, "CONTRARY", "SWORDS_DANCE", side)
        scene("CONTESTATION: PSYCHIC's side effect", kind, side, "CONTRARY", "PSYCHIC_M", foe, seed=3)
        scene("PICKPOCKET steals the berry", kind, side, "PICKPOCKET", "TACKLE", foe, p_item="BERRY", e_item="BERRY")
        scene("LUNATIQUE", kind, side, "MOODY", "SPLASH", side, held_rnd=[2, 5])
        scene("TURBO", kind, side, "SPEED_BOOST", "SPLASH", side)
        scene("SOIN POISON", kind, side, "POISON_HEAL", "SPLASH", foe, **{("p_status" if side == 0 else "e_status"): 1 << C("PSN"),
                                                                       ("p_hp" if side == 0 else "e_hp"): 150})
        scene("VENTOUSE stops ROAR", kind, side, "SUCTION_CUPS", "ROAR", foe)
        scene("ARMUMAGMA: ICE BEAM", kind, side, "MAGMA_ARMOR", "ICE_BEAM", foe)
        scene("COLOFORCE", kind, side, "HUGE_POWER", "TACKLE", side)

rows.sort(reverse=True)
print(f"deepest of this lot: {rows[0][0]} bytes ({rows[0][1]}), {256 - rows[0][0]} free")
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
