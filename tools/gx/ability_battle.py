"""Scripted battles for the ability tests (B9.8, docs/abilities.md "In battle"): the held-item battle runner
(held_battle.BattleRun: one build, the battle menu of a wild and of a trainer battle as saved states, both active
Pokémon overwritten, a turn of FIGHT played) plus the ability cache. The caches wPlayerAbility / wEnemyAbility are
written after the Pokémon are, so a test names the ability of each side without the species having it.

Every draw of an ability routine (BattleRandom through its hook, from the section of held_items.asm, see
held_battle.BattleRun._random) comes from `held_rnd`, like the item draws; the other draws follow the fixed sequence."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from held_battle import BattleRun


BIG = 999
SIDES = (0, 1)


def clean(texts):
    return [t.replace("▼", "").strip() for t in texts]


class AbilityRun(BattleRun):
    def ab(self, name):
        return 0 if not name else (name if isinstance(name, int) else self.C("ABILITY_" + name))

    def setup_ab(self, kind, modern, p_ab=0, e_ab=0, **kw):
        """setup + the ability caches (and the battle flags cleared)."""
        self.setup(kind, modern, **kw)
        gx = self.gx
        gx.w8("wPlayerAbility", self.ab(p_ab))
        gx.w8("wEnemyAbility", self.ab(e_ab))
        gx.w8("wBattleGXFlags", 0)
        gx.w8("wBattleGXFlags2", 0)
        gx.w8("wBattleGXFlags3", 0)
        gx.w8("wBattleGXFlags4", 0)

    def stage(self, side, stat):
        return self.gx.r8(("wPlayerMon" if side == 0 else "wEnemyMon") + stat + "Mod")

    def status(self, side):
        return self.gx.r8("wBattleMonStatus" if side == 0 else "wEnemyMonStatus")

    def play(self, kind, side, ab, atk=None, move="TACKLE", foe_ab=0, seed=0, held_rnd=(), foe_move="SPLASH", modern=True, paint=False, before=None, stop=True, **kw):
        """The holder (`side`, ability `ab`) and its foe (ability `foe_ab`). `atk` is the side that attacks with `move`
        (None: the foe attacks the holder, so atk = 1 - side); the other side uses `foe_move` (SPLASH: no effect).
        `before(gx)` runs after the setup, before the turn (a substitute, a flag...).
        `stop` False: the turn plays on after a faint (the KO reactions run after the hit).
        Returns an object with the HP, status, stage and text of the turn."""
        atk = 1 - side if atk is None else atk
        ab_of = {side: ab, 1 - side: foe_ab}
        args = {"p_ab": ab_of[0], "e_ab": ab_of[1]}
        for s in SIDES:
            pre = "p_" if s == 0 else "e_"
            args[pre + "moves"] = (move if s == atk else foe_move,)
            args[pre + "speed"] = 200 if s == atk else 50
            args[pre + "max"] = args[pre + "hp"] = 300 if s == side else BIG
            args[pre + "types"] = ("NORMAL", "NORMAL")
            args[pre + "attack"] = args[pre + "special"] = 300
            args[pre + "level"] = 50
        args.update(kw)
        self.setup_ab(kind, modern, **args)
        if before:
            before(self.gx)
        if paint:
            self.gx.stack_paint()
        res = type("R", (), {})()
        res.hp0 = (self.hp(0), self.hp(1))
        res.texts, res.alive = self.turn(held_rnd=held_rnd, seed=seed, stop_on_faint=stop, end_on_switch=not stop)
        res.texts = clean(res.texts)
        res.hp = (self.hp(0), self.hp(1))
        res.status = (self.status(0), self.status(1))
        res.draws = list(self.held_draws)
        res.mods = {}
        for s in SIDES:
            pre = "wPlayerMon" if s == 0 else "wEnemyMon"
            res.mods[s] = [self.gx.r8(pre + n + "Mod") for n in ("Attack", "Defense", "Speed", "Special", "Accuracy", "Evasion", "SpDef")]
        res.stack_low = self.gx.stack_low()
        res.gx = self.gx.r8("wBattleGXFlags")
        res.dmg = lambda s: res.hp0[s] - res.hp[s]
        res.said = lambda frag: any(frag in t for t in res.texts)
        return res
