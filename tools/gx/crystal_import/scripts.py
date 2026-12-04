"""How much of pokecrystal's script corpus the script VM (docs/script-vm.md) can take as it is. REPORT ONLY: nothing is
written, nothing is converted yet (that is 10.6's job); this is the sketch of the front end (classify, tokenise, check)
and the numbers that decide what the VM must still learn.

  python3 -m crystal_import.scripts [--pokecrystal ~/wd/pokecrystal] [--json out.json]     (run from tools/gx/)

A map file is a list of labelled blocks. A block is a script when its first command is a Crystal script command (the
MACRO names of macros/scripts/events.asm); text and movement blocks are told apart by their macros, everything else
(object events, headers, tables) is data and ignored. A script is fully convertible when every command it uses exists in
the VM (the MACRO names of macros/scripts/gx_script.asm, so this cannot drift from the VM) and its arguments are in
the VM's reach (`special` names, `warp`). The ladder shows how the convertible share grows as the missing commands are
added, most blocking first.
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
COMMENT = re.compile(r";.*$")
LABEL = re.compile(r"^(\.?[A-Za-z_]\w*)::?\s*$")
MACRO_DEF = re.compile(r"^\s*MACRO\s+(\w+)")

# the `special` routines the VM has (Crystal's names); anything else is a missing command of its own ("special X")
VM_SPECIALS = {"RestartMapMusic", "HealParty", "FadeBlackQuickly", "FadeOutToBlack"}
# commands the VM has by name, but never with Crystal's arguments: a script that uses them is not convertible as it is
ARGUMENT_BLOCKED = {
    "warp": "warp: Crystal gives map and coordinates; the VM warps by pokered warp id (10.6 maps them per map)",
}
TEXT_MACROS = {"text", "line", "para", "cont", "done", "prompt", "text_far", "text_asm", "text_ram", "text_decimal",
               "text_promptbutton", "text_waitbutton", "text_dots", "text_pause", "text_end", "text_start",
               "text_low", "text_scroll", "text_bcd", "text_move", "text_box", "text_linebreak", "sound_dex_fanfare_50_79",
               "sound_item", "sound_caught_mon", "sound_dex_fanfare_20_49", "sound_dex_fanfare_80_109",
               "sound_dex_fanfare_70_79", "sound_levelup", "sound_slot_machine_start", "sound_regain_hp", "sound_unknown",
               "start_asm", "ctext"}
MOVEMENT_MACROS = {"step", "turn_head", "slow_step", "big_step", "step_end", "turn_step", "jump_step", "fix_facing",
                   "remove_fixed_facing", "step_sleep", "step_wait", "teleport_from", "teleport_to", "skyfall",
                   "run_step", "hide_object", "show_object", "turn_away", "turn_in", "slow_slide_step", "fast_slide_step",
                   "return_dig", "tree_shake", "fast_jump_step", "step_dig", "step_bump", "slow_jump_step",
                   "rock_smash", "fish_got_bite", "fish_cast_rod", "step_resume", "remove_sliding", "slide_step",
                   "turn_waterfall", "jump_step_far", "step_loop", "step_end_ram", "movement_loop", "slow_step_wait",
                   "teleport_to_far", "jump_step_wait", "turn_head_wait", "run_step_wait", "step_wait_far"}


VM_MOVES = ("turn_head", "slow_step", "step", "big_step", "step_end")


def macro_names(path):
    return {m.group(1) for line in path.read_text(encoding="utf-8").splitlines() if (m := MACRO_DEF.match(line))}


def tokens(path):
    """(global label, first token, argument text) for every code line, labels folded to their global block."""
    cur = None
    out = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = COMMENT.sub("", raw) if '"' not in raw else raw
        if not line.strip():
            continue
        m = LABEL.match(line.strip()) if not line.startswith((" ", "\t")) or line.lstrip().startswith(".") else None
        if m:
            if not m.group(1).startswith("."):
                cur = m.group(1)
            continue
        if cur is None:
            continue
        parts = line.strip().split(None, 1)
        out.append((cur, parts[0], parts[1] if len(parts) > 1 else ""))
    return out


def classify(crystal_cmds, toks):
    """Per global block: "script", "text", "movement" or "data", from its first line."""
    first = {}
    for label, tok, _ in toks:
        first.setdefault(label, tok)
    kind = {}
    for label, tok in first.items():
        if tok in crystal_cmds:
            kind[label] = "script"
        elif tok in TEXT_MACROS:
            kind[label] = "text"
        elif tok in MOVEMENT_MACROS:
            kind[label] = "movement"
        else:
            kind[label] = "data"
    return kind


def survey(crystal_root, vm_macros=None):
    crystal_root = Path(crystal_root).expanduser()
    crystal_cmds = macro_names(crystal_root / "macros/scripts/events.asm")
    vm_cmds = vm_macros if vm_macros is not None else macro_names(REPO / "macros/scripts/gx_script.asm")
    scripts = {}  # (map, label) -> list of (token, args)
    kinds = Counter()
    text_macros = Counter()
    movements = {}  # (map, label) -> the movement macros it uses
    maps = sorted((crystal_root / "maps").glob("*.asm"))
    for path in maps:
        toks = tokens(path)
        kind = classify(crystal_cmds, toks)
        for label, k in kind.items():
            kinds[k] += 1
        for label, tok, args in toks:
            k = kind.get(label)
            if k == "script" and tok in crystal_cmds:
                scripts.setdefault((path.stem, label), []).append((tok, args))
            elif k == "text":
                text_macros[tok] += 1
            elif k == "movement":
                movements.setdefault((path.stem, label), []).append(tok)
    return maps, crystal_cmds, vm_cmds, scripts, kinds, text_macros, movements


def missing_of(commands, vm_cmds):
    """The reasons a script is not convertible as it stands."""
    out = set()
    for tok, args in commands:
        if tok in ARGUMENT_BLOCKED:
            out.add(ARGUMENT_BLOCKED[tok].split(":")[0] + " (coordinates)")
        elif tok == "special":
            name = args.split(",")[0].strip()
            if name not in VM_SPECIALS:
                out.add("special " + name)
        elif tok not in vm_cmds:
            out.add(tok)
    return out


def report(crystal_root, top=40):
    maps, crystal_cmds, vm_cmds, scripts, kinds, text_macros, movements = survey(crystal_root)
    vm_moves = vm_cmds & MOVEMENT_MACROS
    move_missing = Counter(t for toks in movements.values() for t in toks if t not in vm_moves)
    move_ok = sum(1 for toks in movements.values() if all(t in vm_moves for t in toks))
    per_script = {key: missing_of(cmds, vm_cmds) for key, cmds in scripts.items()}
    total = len(scripts)
    ok = sum(1 for m in per_script.values() if not m)
    used = Counter()  # occurrences of each missing command
    blocking = Counter()  # scripts each missing command keeps from converting
    for key, cmds in scripts.items():
        for tok, args in cmds:
            if tok == "special":
                name = args.split(",")[0].strip()
                if name not in VM_SPECIALS:
                    used["special " + name] += 1
            elif tok in ARGUMENT_BLOCKED:
                used[ARGUMENT_BLOCKED[tok].split(":")[0] + " (coordinates)"] += 1
            elif tok not in vm_cmds:
                used[tok] += 1
        for m in per_script[key]:
            blocking[m] += 1
    # ladder: add the command that unlocks the most scripts, recompute
    remaining = {k: set(v) for k, v in per_script.items() if v}
    done = ok
    ladder = []
    while remaining and len(ladder) < top:
        gain = Counter()
        for miss in remaining.values():
            if len(miss) == 1:
                gain.update(miss)
        # commands that unlock nothing alone still matter in groups: take the most blocking one when no single unlocks
        pick = gain.most_common(1)[0][0] if gain else Counter(c for m in remaining.values() for c in m).most_common(1)[0][0]
        for k in list(remaining):
            remaining[k].discard(pick)
            if not remaining[k]:
                del remaining[k]
                done += 1
        ladder.append((pick, done))
    cmds_total = sum(len(c) for c in scripts.values())
    cmds_ok = sum(len(c) for k, c in scripts.items() if not per_script[k])
    vm_used = Counter(tok for cmds in scripts.values() for tok, _ in cmds if tok in vm_cmds)
    return {
        "maps": len(maps),
        "blocks": dict(kinds),
        "scripts": total,
        "fully_convertible": ok,
        "fully_convertible_pct": round(100 * ok / total, 1),
        "commands_total": cmds_total,
        "commands_in_convertible_scripts": cmds_ok,
        "crystal_commands": len(crystal_cmds),
        "vm_commands_that_crystal_has": len(vm_cmds & crystal_cmds),
        "missing_by_occurrence": used.most_common(top),
        "missing_by_scripts_blocked": blocking.most_common(top),
        "ladder": [{"add": c, "convertible": n, "pct": round(100 * n / total, 1)} for c, n in ladder],
        "vm_commands_by_use": vm_used.most_common(),
        "text_macros": text_macros.most_common(12),
        "movement_blocks": len(movements),
        "movement_fully_convertible": move_ok,
        "movement_fully_convertible_pct": round(100 * move_ok / max(1, len(movements)), 1),
        "movement_missing": move_missing.most_common(12),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pokecrystal", default="~/wd/pokecrystal")
    ap.add_argument("--json")
    ap.add_argument("--top", type=int, default=30)
    args = ap.parse_args()
    r = report(args.pokecrystal, args.top)
    if args.json:
        Path(args.json).write_text(json.dumps(r, indent=1), encoding="utf-8")
    print(f"{r['maps']} maps, {r['scripts']} scripts ({r['commands_total']} commands); blocks {r['blocks']}")
    print(f"fully convertible with the VM as it stands: {r['fully_convertible']} = {r['fully_convertible_pct']} %")
    print(f"commands inside those scripts: {r['commands_in_convertible_scripts']} of {r['commands_total']}")
    print(f"movement blocks: {r['movement_blocks']}, expressible with the VM's {len(VM_MOVES)} movement macros: "
          f"{r['movement_fully_convertible']} = {r['movement_fully_convertible_pct']} %; missing {r['movement_missing']}")
    print("\nmissing, by occurrences:")
    for c, n in r["missing_by_occurrence"]:
        print(f"  {n:5d}  {c}")
    print("\nmissing, by scripts blocked:")
    for c, n in r["missing_by_scripts_blocked"]:
        print(f"  {n:5d}  {c}")
    print("\nladder (add the command that unlocks the most scripts):")
    for step in r["ladder"]:
        print(f"  + {step['add']:34s} -> {step['convertible']:5d} scripts = {step['pct']} %")


if __name__ == "__main__":
    main()
