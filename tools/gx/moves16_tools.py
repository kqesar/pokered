"""Helpers of the 11.5 tests (tools/gx/tests/moves16/b115*.py): 9-bit moves in the party structs and the battle copies, the debug
ROM's test moves ($101-$146: ESSAI01-ESSAI70, a row for each id, a clone of the Kanto move 1-70) and the reads of the move data
of a ROM built from the source (the clone rows of data/moves/moves.asm)."""
import re

from harness import REPO


def M(k):
    """The 9-bit id of the k-th new move (k = 1..70): $100 + k (SKETCH is 1, BEAT UP 70). Since Lot 13c these are the real moves; the test
    moves of 11.5 (ESSAI01-70, clones of the Kanto moves 1-70) are gone, but the ids are the same: M(k) still has the low byte k, so a
    test that needs "a move whose low byte is CUT's" (k = 15) finds REVERSAL."""
    return 0x100 + k


def name_of(k):
    """The French name of the k-th new move (data/moves/new_names.asm)."""
    names = re.findall(r'li "([^"]+)"', (REPO / "data/moves/new_names.asm").read_text())
    return names[k - 1]


class Moves16:
    def __init__(self, gx):
        self.gx = gx
        self.C = gx.const
        self.S = self.C("PARTYMON_STRUCT_LENGTH")
        self.MOVES = self.C("MON_MOVES")
        self.BALL = self.C("MON_BALL")
        self.PP = self.C("MON_PP")
        self.SHIFT = self.C("MOVE_HI_SHIFT")

    # ---- structs (party, box, daycare): the low byte at MON_MOVES + j, the high bit at bit 4 + j of MON_BALL
    def set_struct_moves(self, base, moves, pp=35):
        gx = self.gx
        ball = gx.mem(base + self.BALL) & 0x0F
        for j in range(4):
            mv = moves[j] if j < len(moves) else 0
            gx.set_mem(base + self.MOVES + j, mv & 0xFF)
            gx.set_mem(base + self.PP + j, pp if mv else 0)
            ball |= (mv >> 8 & 1) << (self.SHIFT + j)
        gx.set_mem(base + self.BALL, ball)

    def struct_moves(self, base):
        gx = self.gx
        hi = gx.mem(base + self.BALL)
        return [gx.mem(base + self.MOVES + j) | (hi >> (self.SHIFT + j) & 1) << 8 for j in range(4)]

    def party_moves(self, slot=0):
        return self.struct_moves(self.gx.mon_addr(slot))

    def set_party_moves(self, slot, moves, pp=35):
        self.set_struct_moves(self.gx.mon_addr(slot), moves, pp)

    # ---- the battle copies
    def battle_moves(self, who="player"):
        gx = self.gx
        lo, hi = ("wBattleMonMoves", "wBattleMonMovesHi") if who == "player" else ("wEnemyMonMoves", "wEnemyMonMovesHi")
        bits = gx.r8(hi)
        return [gx.r8(lo, j) | (bits >> (self.SHIFT + j) & 1) << 8 for j in range(4)]

    def set_battle_moves(self, who, moves, pp=35):
        gx = self.gx
        lo, hi, ppn = (("wBattleMonMoves", "wBattleMonMovesHi", "wBattleMonPP") if who == "player"
                       else ("wEnemyMonMoves", "wEnemyMonMovesHi", "wEnemyMonPP"))
        bits = 0
        for j in range(4):
            mv = moves[j] if j < len(moves) else 0
            gx.w8(lo, mv & 0xFF, j)
            gx.w8(ppn, pp if mv else 0, j)
            bits |= (mv >> 8 & 1) << (self.SHIFT + j)
        gx.w8(hi, bits)

    def word(self, lo, hi):
        return self.gx.r8(lo) | self.gx.r8(hi) << 8

    def current(self, who="player"):
        n = "Player" if who == "player" else "Enemy"
        return self.word(f"w{n}MoveNum", f"w{n}MoveNumHi")

    def selected(self, who="player"):
        n = "Player" if who == "player" else "Enemy"
        return self.word(f"w{n}SelectedMove", f"w{n}SelectedMoveHi")

    def used(self, who="player"):
        n = "Player" if who == "player" else "Enemy"
        return self.word(f"w{n}UsedMove", f"w{n}UsedMoveHi")

    def disabled(self, who="player"):
        n = "Player" if who == "player" else "Enemy"
        return self.word(f"w{n}DisabledMoveNumber", f"w{n}DisabledMoveHi")


# ---- the move data of the source: rows of data/moves/moves.asm (the Kanto table) as (anim, effect, power, type, accuracy, pp) names
def kanto_rows():
    rows = []
    for line in (REPO / "data/moves/moves.asm").read_text().splitlines():
        m = re.match(r"\tmove (\w+),\s*(\w+),\s*(\d+),\s*(\w+),\s*(\d+),\s*(\d+)", line)
        if m:
            rows.append(m.groups())
        if line.strip().startswith("assert_table_length NUM_ATTACKS"):
            break
    return rows
