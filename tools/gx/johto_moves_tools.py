"""Helpers of the 13c tests (tools/gx/tests/moves16/b13c_*.py): a scripted wild battle where both sides know exactly the moves
we give them (9-bit ids), the battle state of the new moves' effects (wPlayerMoveState / wEnemyMoveState), and the move data read from
the source (data/moves/new_moves.asm)."""
import re

import harness
from harness import REPO
from battle16_tools import Battle16
from moves16_tools import Moves16

MS = dict(FLAGS=0, PROTECT=1, PERISH=2, ENCORE=3, ENCORE_MOVE=4, ENCORE_HI=5, ROLLOUT=6, FURY=7, SAFEGUARD=8, SPIKES=9, FUTURE=10,
          FUTURE_DMG=11, MISC=13)
MSF = dict(PROTECTED=0, ENDURING=1, DESTINY_BOND=2, FORESEEN=3, NIGHTMARE=4, CURSED=5, TRAPPED=6, LOCKED_ON=7)
MSM = dict(SWITCHED_IN=0, MULTI=1, ACTED=2, FURY_HIT=3, ROLLOUT_ARMED=4)


TEXTS = []


def install_text_capture():
    """Call before GX(...): every text that waits for a button (the battle's messages) is recorded in TEXTS (the lines of the text box
    joined by a space), so that a test can look for "protégé", "PICOTS"... in what a turn printed."""
    orig = harness.GX._hit

    def hit(self, label):
        if label == harness.PROMPT:
            t = " ".join(self.screen_text(1, y, 18).strip() for y in range(13, 18)).strip()
            if t:
                TEXTS.append(" ".join(t.split()))
        orig(self, label)

    harness.GX._hit = hit


class Johto13c:
    def __init__(self, gx):
        self.gx = gx
        self.B = Battle16(gx)
        self.V = Moves16(gx)
        self.C = gx.const

    # ---- battle setup
    def wild(self, player_moves, enemy_moves, enemy="RATTATA", level=30, plevel=50, pp=35, player="PIKACHU", hp=300, ehp=500):
        """The lead (`player`) and the enemy know exactly these moves; both have a lot of HP (so a test sees the effect, not a faint)."""
        gx, C = self.gx, self.C
        self.B.make_party((C(player), plevel))
        self.V.set_party_moves(0, [self.mv(m) for m in player_moves], pp)
        gx.w16("wPartyMon1HP", hp)
        gx.w16("wPartyMon1MaxHP", hp)
        self.B.start_wild(C(enemy), level)
        gx.w16("wEnemyMonHP", ehp)
        gx.w16("wEnemyMonMaxHP", ehp)
        gx.w8("wEnemyMonItem", 0)  # (no LEFTOVERS: a wild enemy's item would hide a small hit)
        gx.w8("wBattleMonItem", 0)
        self.V.set_battle_moves("enemy", [self.mv(m) for m in enemy_moves], pp)

    def use(self, user, move, call="JumpMoveEffect"):
        """Run the effect of `move` for `user` ("player" / "enemy") in the current battle, as the turn does after the move was chosen:
        the move is loaded (GetCurrentMove: the row, the dynamic power), hWhoseTurn is the user's side, then JumpMoveEffect runs."""
        gx = self.gx
        who = "Player" if user == "player" else "Enemy"
        mid = self.mv(move)
        gx.w8(f"w{who}SelectedMove", mid & 0xFF)
        gx.w8(f"w{who}SelectedMoveHi", mid >> 8)
        gx.w8("hWhoseTurn", 0 if user == "player" else 1)
        gx.call("GetCurrentMove")
        gx.w8("hWhoseTurn", 0 if user == "player" else 1)
        gx.call("JDrawMovePower")  # what DisplayUsedMoveText's hook does when the move is used (13c review C1: the load no longer draws)
        gx.w8("hWhoseTurn", 0 if user == "player" else 1)
        gx.call(call, max_frames=3000)

    def mv(self, m):
        return m if isinstance(m, int) else self.C(m)

    def turn(self, slot=0):
        return self.gx.battle_turn(slot)

    def state(self, who, field):
        base = self.gx.addr("wPlayerMoveState" if who == "player" else "wEnemyMoveState")
        return self.gx.mem(base + MS[field])

    def set_state(self, who, field, value):
        base = self.gx.addr("wPlayerMoveState" if who == "player" else "wEnemyMoveState")
        self.gx.set_mem(base + MS[field], value)

    def flag(self, who, name):
        return bool(self.state(who, "FLAGS") >> MSF[name] & 1)

    def hp(self, who):
        return self.gx.r16("wEnemyMonHP") if who == "enemy" else self.gx.r16("wBattleMonHP")

    def stage(self, who, i):
        return self.gx.r8("wEnemyMonStatMods" if who == "enemy" else "wPlayerMonStatMods", i)


def new_move_rows():
    """The rows of data/moves/new_moves.asm: [(const, anim, effect, power, type, accuracy, pp)] in id order ($101...)."""
    rows = []
    for line in (REPO / "data/moves/new_moves.asm").read_text().splitlines():
        m = re.match(r"\tmove (\w+),\s*(\w+),\s*(\d+), (\w+),\s*(\d+),\s*(\d+) ; (\w+)", line)
        if m:
            anim, eff, power, typ, acc, pp, const = m.groups()
            rows.append((const, anim, eff, int(power), typ, int(acc), int(pp)))
    return rows
