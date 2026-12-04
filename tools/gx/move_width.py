#!/usr/bin/env python3
"""Move width checker (skeleton from 11.0, grown in 11.1): every access to a move id that is still 8 bits.

Move ids become 9 bits in 11.5 (docs/save-v6-plan.md): the high bit of each of the four slots is one of bits 4-7 of
struct byte 25, and the battle copies keep it in the transient block. The names below carry a move id: the struct
field `Moves` (`wBattleMonMoves`, `wPartyMon1Moves`...), the selected, used, disabled and charging moves, the
field-move and learn lists, `MON_MOVES`. Since 11.1 also `GetMoveName` and every move constant used as an operand of an instruction (`cp TACKLE`, `ld a, SURF`), not in `db` data.
Name heuristics: they miss `wNamedObjectIndex` used as a move id outside a `GetMoveName` call and reads relative to `hl`; 0 sites does not mean done.
`width_sites.py` has the rules, the baseline and the marker
`; move-lo ok`. `make check` runs it; it fails only when a file gains a site over the baseline.

Usage: move_width.py [--list | --files | --write]
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import width_sites  # noqa: E402

MARKER = "; move-lo ok"
BASELINE = Path(__file__).resolve().parent / "move_width_baseline.json"

EXPLICIT = {
    "MON_MOVES", "wTestBattlePlayerSelectedMove", "wPlayerSelectedMove", "wEnemySelectedMove",
    "wPlayerDisabledMoveNumber", "wEnemyDisabledMoveNumber", "wPlayerUsedMove", "wEnemyUsedMove", "wChargeMoveNum",
    "wLinkSharedLastMove", "wEnemyMoveNum", "wPlayerMoveNum", "wMoveNum", "wMoveData",
    # (11.1) the routine that names a move from wNamedObjectIndex (the review: the symbol is shared with species and items)
    "GetMoveName",
}
LAST_NEW_MOVE_LOW = 0x46                      # the last new move is $146 (constants/move_constants.asm)
NOT_IDS = {"wNumFieldMoves"}                 # a count, not an id
PATTERN = re.compile(r"w\w*Moves")           # struct fields, wMoves, wMonHMoves, wFieldMoves


def _constants():
    """The move constants of constants/move_constants.asm whose id is at most LAST_NEW_MOVE_LOW (11.5), for the constant rule: a new
    move is $101-$146, so only a constant that is also the low byte of one of them can be confused with it (`cp COUNTER` is
    `cp $44`, which a move $144 matches); a constant above, STRUGGLE or EXPLOSION, cannot. NUM_ATTACKS is a count (an 8-bit bound)."""
    names = {"NUM_ATTACKS"}
    src = Path(__file__).resolve().parents[2] / "constants/move_constants.asm"
    value = 0
    if src.exists():
        for line in src.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*const (\w+)", line)
            if m and m.group(1) != "NO_MOVE":
                if value <= LAST_NEW_MOVE_LOW:
                    names.add(m.group(1))
            if m:
                value += 1
            if re.match(r"\s*DEF NUM_ATTACKS", line):
                break  # the animation ids that follow are not move ids
    return names


CONSTANTS = _constants()


def _hi_names():
    """The move high bytes of ram/wram.asm: the labels of wGXMoveReserve that end in Hi, plus wMoveArgHi."""
    names = set()
    src = Path(__file__).resolve().parents[2] / "ram/wram.asm"
    if src.exists():
        on = False
        for line in src.read_text(encoding="utf-8").splitlines():
            if line.startswith("wGXMoveReserve::"):
                on = True
            m = re.match(r"(w\w+Hi)::", line) if on else None
            if m:
                names.add(m.group(1))
            if on and line.startswith("wMoveSpare"):
                break
    return names


HI_NAMES = _hi_names()
# (11.5) the helpers and macros that carry the high bit of a move: a line next to one of them is converted
HELPERS = {"MON_BALL", "MOVE_HI_MASK", "MOVE_HI_SHIFT", "GetMove9Bits", "GetStructMove9", "SetMove9Bits", "SetStructMove9",
           "MoveRowPointer", "LoadMoveRow9", "GetMoveAnimation", "GetBattleMonMove9", "GetEnemyMonMove9", "SetPlayerSelectedMove9",
           "SwapMoveHiBits", "MoveHiMask", "GetTurnMoveNumHi", "SpecialMoveFlagsPointer", "set_move_arg", "ld_move_for_cp",
           "AbilityMoveId"}
WANT = HI_NAMES | HELPERS
WINDOW = 6
LABEL = re.compile(r"^[A-Za-z_]\w*::?")
IDENT_RE = re.compile(r"[A-Za-z_]\w*")


def is_symbol(name):
    return name not in NOT_IDS and name not in HI_NAMES and (name in EXPLICIT or bool(PATTERN.fullmatch(name)))


def converted(lines, i, name):
    """True when the line `i` (0-based) is next to the high bit of the move it reads or writes: a Hi byte or a helper of WANT within
    WINDOW lines of the same routine (no global label in between)."""
    if any(n in WANT for n in IDENT_RE.findall(width_sites.strip_comment(lines[i])) if n != name):
        return True
    for step in (-1, 1):
        j = i
        for _ in range(WINDOW):
            j += step
            if not 0 <= j < len(lines) or LABEL.match(lines[j]):
                break
            if any(n in WANT for n in IDENT_RE.findall(width_sites.strip_comment(lines[j]))):
                return True
    return False


def is_const(name):
    """A move constant as an operand: `cp TACKLE` also matches a new move whose low byte is $21 once ids are 9 bits."""
    return name in CONSTANTS


if __name__ == "__main__":
    sys.exit(width_sites.main("move", "move-id", is_symbol, MARKER, sys.argv[1:], BASELINE, is_const, converted))
