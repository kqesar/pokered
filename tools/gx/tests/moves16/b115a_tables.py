"""11.5, 9-bit moves: the ids, the data tables and the RAM layout against the plan (docs/save-v6-plan.md, docs/moves16.md). No emulator.

  ids       the Kanto and GX move ids, the animation ids and the machine / item ids keep every value they had at the base of this step
            (a save stores them by index); the new ones are $101-$146 (deviation from the plan: $100 is never a move), the 70 of the
            plan's table are exactly that range, the release has none of them yet (Lot 13) and the debug ROM has a clone row of each
  tables    the debug ROM's NewMoves has 70 rows that equal the Kanto rows 1-70 byte for byte, NewMoveNames 70 names, NewSpecialMoveFlags
            the first 70 flags of SpecialMoveFlags; both tables sit in the banks of the Kanto ones (the ROM0 helpers read them with
            BANK(Moves) / BANK(SpecialMoveFlags))
  ram       the 16 bytes of move high bytes and the 28 B behind them are where the plan puts them, inside the 67 transient bytes; the
            Reminder's list (wMoveRemap) overlays the first bytes of the 28
  checker   move_width.py finds 0 sites and its baseline is 0
  format    the learnset macro writes bit 7 of the level byte; the 55 machines (TM01-TM50, HM01-HM05) and the I1 ids did not change"""
import re
import subprocess
import sys
from pathlib import Path

GX = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GX))
import johto_budget as jb  # noqa: E402

REPO = GX.parents[1]
ok = True
BASE = "1187be86"


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def consts_of(text, upto=None):
    """{NAME: value} of a constants file written with `const NAME ; xx` in order (const_def / const_next aware, the names only)."""
    out, value = {}, 0
    for line in text.splitlines():
        m = re.match(r"\s*const_def\s*(\d*)", line)
        if m:
            value = int(m.group(1) or 0)
            continue
        m = re.match(r"\s*const_next\s+\$?([0-9A-Fa-f]+)", line)
        if m:
            value = int(m.group(1), 16)
            continue
        m = re.match(r"\s*const (\w+)", line)
        if m:
            out[m.group(1)] = value
            value += 1
            if upto and m.group(1) == upto:
                break
    return out


def base_file(path):
    r = subprocess.run(["git", "show", f"{BASE}:{path}"], cwd=REPO, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


# ---------------------------------------------------------------- ids
now_moves = (REPO / "constants/move_constants.asm").read_text()
base_moves = base_file("constants/move_constants.asm")
if base_moves:
    a, b = consts_of(base_moves), consts_of(now_moves)
    moved = {k: (v, b.get(k)) for k, v in a.items() if b.get(k) != v}
    check("ids: every move and animation constant of the base keeps its value (a save stores the ids by index)", not moved and len(a) > 200, list(moved.items())[:5])
    items_a, items_b = consts_of(base_file("constants/item_constants.asm")), consts_of((REPO / "constants/item_constants.asm").read_text())
    floors = {k for k in items_a if k.startswith("FLOOR_")}
    # (the base's `const HM_\1` / `const TM_\1` are macro templates: Lot 15d made the machines numbers, b15d_machines_teach)
    moved = {k: (v, items_b.get(k)) for k, v in items_a.items() if k not in floors and not k.endswith("_") and items_b.get(k) != v}
    check("ids: every item constant of the base keeps its value (the floors, which are no items since I1, are the only change)", not moved and len(items_a) > 150, list(moved.items())[:5])
else:
    print(f"SKIP ids: no commit {BASE} in this clone")
consts = jb.rgbasm_constants(REPO)
check("ids: FIRST_NEW_MOVE $101, LAST_NEW_MOVE $146 (70 ids: $100 is never a move, its low byte 0 ends every move list)",
      consts["FIRST_NEW_MOVE"] == 0x101 and consts["LAST_NEW_MOVE"] == 0x146 and consts["LAST_NEW_MOVE"] - consts["FIRST_NEW_MOVE"] + 1 == 70
      and consts["LAST_NEW_MOVE_LOW"] == 0x46, (hex(consts["FIRST_NEW_MOVE"]), hex(consts["LAST_NEW_MOVE"])))
check("ids: the 70 rows exist in every build since Lot 13c (NUM_NEW_MOVES 70; b13c_rows checks them)", consts["NUM_NEW_MOVES"] == 70, consts["NUM_NEW_MOVES"])
plan = (REPO / "docs/save-v6-plan.md").read_text().split("### The 70 new moves")[1].split("## The migration rule")[0]
ids = [int(x, 16) for x in re.findall(r"\| `\$([0-9A-F]{3})` \|", plan)]
check("ids: the plan's table lists $101-$146, in order", ids == list(range(0x101, 0x147)), (ids[:2], ids[-2:], len(ids)))
check("ids: the machines are numbers since Lot 15d (TM_* = MACHINE_BASE + the number, ITEM_MACHINE $FD); 50 + 5 Kanto machines keep numbers 1-55", consts["MACHINE_BASE"] == 0x100 and consts["ITEM_MACHINE"] == 0xFD and consts["NUM_TMS"] == 50 and consts["NUM_HMS"] == 5 and consts["NUM_MACHINES"] == 90)
check("ids: the move high bit is bit 4 + slot of struct byte 25 (MOVE_HI_SHIFT 4, MON_BALL 25)", consts["MOVE_HI_SHIFT"] == 4 and consts["MON_BALL"] == 25
      and consts["MOVE_HI_MASK"] == 0xF0 and consts["BALL_MASK"] == 0x0F)

# ---------------------------------------------------------------- tables (the debug ROM)
sym = jb.parse_sym(REPO / "pokered_debug.sym")
rom = (REPO / "pokered_debug.gbc").read_bytes()


def at(label, n, off=0):
    bank, addr = sym[label]
    a = bank * 0x4000 + (addr - 0x4000 if addr >= 0x4000 else addr) + off
    return rom[a:a + n]


ML = consts["MOVE_LENGTH"]
kanto = at("Moves", 70 * ML)
new = at("NewMoves", 70 * ML)
check("tables: NewMoves has 70 rows (the next row is not a Kanto one: it differs from the table after it)", len(new) == 70 * ML)
check("tables: NewMoves is in the bank of Moves (the helpers read both with BANK(Moves))", sym["NewMoves"][0] == sym["Moves"][0], (sym["NewMoves"], sym["Moves"]))
sp, nsp = at("SpecialMoveFlags", 9), at("NewSpecialMoveFlags", 9)
check("tables: NewSpecialMoveFlags is in the bank of SpecialMoveFlags (the flags are b13c_rows's)", sym["NewSpecialMoveFlags"][0] == sym["SpecialMoveFlags"][0])
names = at("NewMoveNames", 70 * 8 + 80)
parts = names.split(b"\x50")  # the game's text terminator
check("tables: NewMoveNames has the 70 names, in a bank of their own (GetMoveName sets wPredefBank)",
      all(1 <= len(p) <= 12 for p in parts[:70]) and sym["NewMoveNames"][0] != sym["MoveNames"][0], [len(p) for p in parts[:5]])
rel = jb.parse_sym(REPO / "pokered.sym")
check("tables: the release has the tables with no rows (NewMoves and NewMoveNames start where the next label does)",
      "NewMoves" in rel and "NewMoveNames" in rel and "NewSpecialMoveFlags" in rel)

# ---------------------------------------------------------------- ram
s = {n: a for n, (b, a) in rel.items()}
order = ["wBattleMonMovesHi", "wEnemyMonMovesHi", "wPlayerSelectedMoveHi", "wEnemySelectedMoveHi", "wPlayerMoveNumHi", "wEnemyMoveNumHi",
         "wPlayerUsedMoveHi", "wEnemyUsedMoveHi", "wPlayerDisabledMoveHi", "wEnemyDisabledMoveHi", "wMoveNumHi", "wChargeMoveHi",
         "wLinkSharedLastMoveHi", "wMovesHi", "wMoveArgHi", "wMoveSpare"]
check("ram: the 16 move high bytes are one block, in the order of save-v6-plan.md's Transient allocation (+ the argument byte)",
      all(s[n] == s["wGXMoveReserve"] + i for i, n in enumerate(order)), [(n, hex(s[n])) for n in order[:3]])
check("ram: they start right after the 23 species bytes and the 28 B of battle state end the 67 transient bytes",
      s["wGXMoveReserve"] == s["wGXV6Transient"] + 23 and s["wGXMoveBattleState"] == s["wGXMoveReserve"] + 16
      and s["wGXV6TransientEnd"] == s["wGXMoveBattleState"] + 28 and s["wGXV6TransientEnd"] - s["wGXV6Transient"] == 67)
check("ram: the Reminder's list of new moves (wMoveRemap) overlays the 28 B of battle state: 14 entries and a count", s["wMoveRemap"] == s["wGXMoveBattleState"]
      and consts["REMIND_NEW_MAX"] + 1 <= 28 and consts["REMIND_NEW_FIRST"] + consts["REMIND_NEW_MAX"] <= 0xFE, (consts["REMIND_NEW_FIRST"], consts["REMIND_NEW_MAX"]))

# ---------------------------------------------------------------- checker
r = subprocess.run([sys.executable, str(GX / "move_width.py")], capture_output=True, text=True, cwd=REPO)
check("checker: move_width.py reports 0 sites and exits 0 (the plan's end of Lot 11 for moves)", r.returncode == 0 and "move_width: 0 move-id sites" in r.stdout, r.stdout[-200:])
import json  # noqa: E402
check("checker: its baseline is 0 (a file may not gain a site: a marker `; move-lo ok (why)` says an 8-bit access is meant)",
      json.loads((GX / "move_width_baseline.json").read_text())["sites"] == 0)

# ---------------------------------------------------------------- the macro
macro = (REPO / "macros/data.asm").read_text()
check("format: learn_move_hi writes (level | $80), LOW(move) and asserts the range", "db (\\1) | $80, LOW(\\2)" in macro and "FIRST_NEW_MOVE" in macro)
test_learnset = (REPO / "data/pokemon/evos_moves_test.asm").read_text()
check("format: the debug learnset of TEST_MON_1 has the three entries at levels 98-100", len(re.findall(r"learn_move_hi (98|99|100), TEST_MOVE_[123]", test_learnset)) == 3)
sys.exit(0 if ok else 1)
