#!/usr/bin/env python3
"""Shared scanner of the id-width checkers (`species_width.py`, `move_width.py`), Lot 11.

Species ids become 16 bits in Lot 11.4 (model H: the high byte in struct byte 26) and move ids 9 bits in Lot 11.5 (the
high bit in struct byte 25, bits 4-7). Until a site is converted it reads only the low byte, which is wrong for an id
of 256 or more. This module finds every line of the source that names a symbol carrying such an id, so the two
checkers can count them, list them by file, and fail when the number grows.

A **site** is one line of an `.asm` / `.inc` file that names a symbol of the list, outside a comment, that is not the
definition of the symbol (`name::`) and does not carry the escape marker of its checker (`; species-lo ok`,
`; move-lo ok`: "this 8-bit access is meant"). Directories that only declare things are skipped (`ram/`,
`constants/`, `docs/`, `tools/`, `.claude/`, `.git/`).

The checker keeps a baseline (`tools/gx/<kind>_width_baseline.json`: sites per file). It fails when a file has more
sites than its baseline (a new unconverted access), and reports when a file has fewer (the baseline is refreshed with
`--write`, so the count only goes down). The baseline is meant to reach 0 by the end of Lot 11 (11.4 for species, 11.5
for moves); the failure rule then becomes "any site".
"""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_TOP = {".claude", ".git", "tools", "ram", "constants", "docs", "node_modules"}
IDENT = re.compile(r"[A-Za-z_][\w#@]*")
# an instruction that carries a constant as an operand (`cp PIKACHU`, `ld a, SURF`): for the constant lists (11.1)
INSTR = re.compile(r"^\s*(cp|ld|ldh|sub|add|adc|sbc|and|or|xor|lb|ld_hli_a_string)\b")


def strip_comment(line):
    out, quote = [], False
    for ch in line:
        if ch == '"':
            quote = not quote
        elif ch == ";" and not quote:
            break
        out.append(ch)
    return "".join(out)


def source_files(root=ROOT):
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if rel.parts[0] in SKIP_TOP or path.suffix not in (".asm", ".inc") or not path.is_file():
            continue
        yield path


def scan(is_symbol, marker, root=ROOT, is_const=None, converted=None):
    """[(file, line number, symbol, text)]: one entry per site of the source. `is_const` (optional): a name that is a
    constant carrying an id (`PIKACHU`, `SURF`); it counts only as an operand of an instruction (INSTR), because a `db`
    or `dw` of a data table is a format decision of its own (11.4 and 11.5), not an access. `converted` (optional,
    11.4): `converted(lines, index, name)` is true when the site is the low half of an access that handles its
    high byte too (a high-byte symbol next to it); such a line is not a site."""
    sites = []
    for path in source_files(root):
        rel = str(path.relative_to(root))
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for no, raw in enumerate(lines, 1):
            if marker in raw:
                continue
            code = strip_comment(raw)
            instr = bool(is_const) and bool(INSTR.match(code))
            for m in IDENT.finditer(code):
                name = m.group(0)
                if (is_symbol(name) or (instr and is_const(name))) and not code[m.end():m.end() + 1] == ":":
                    if converted and converted(lines, no - 1, name):
                        break
                    sites.append((rel, no, name, raw.strip()))
                    break              # one site per line
    return sites


def main(kind, title, is_symbol, marker, argv, baseline_path, is_const=None, converted=None):
    args = list(argv)
    sites = scan(is_symbol, marker, is_const=is_const, converted=converted)
    counts = Counter(s[0] for s in sites)
    if "--list" in args:
        for rel, no, name, text in sites:
            print(f"{rel}:{no}: {name}: {text}")
        return 0
    if "--files" in args:
        for rel, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            print(f"{n:4d} {rel}")
        return 0
    if "--write" in args:
        data = {"sites": len(sites), "files": dict(sorted(counts.items()))}
        baseline_path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
        print(f"{kind}_width: baseline written: {len(sites)} sites in {len(counts)} files")
        return 0
    base = json.loads(baseline_path.read_text(encoding="utf-8")) if baseline_path.exists() else {"sites": 0, "files": {}}
    grown = {f: (base["files"].get(f, 0), n) for f, n in counts.items() if n > base["files"].get(f, 0)}
    fewer = sum(old - counts.get(f, 0) for f, old in base["files"].items() if counts.get(f, 0) < old)
    print(f"{kind}_width: {len(sites)} {title} sites in {len(counts)} files "
          f"(baseline {base['sites']}; target 0 at the end of Lot 11)")
    if fewer and not grown:
        print(f"{kind}_width: {fewer} fewer than the baseline: refresh it with --write")
    for f, (old, new) in sorted(grown.items()):
        print(f"{kind}_width: FAIL {f}: {new} sites, baseline {old} (a new unconverted access: convert it, or mark "
              f"an 8-bit access that is meant with `{marker}`)")
    return 1 if grown else 0
