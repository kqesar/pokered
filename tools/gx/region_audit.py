#!/usr/bin/env python3
"""The wCurMap audit of Lot 12.1 (docs/regions.md, "The wCurMap audit"), as a static check.

A region-1 map id aliases a Kanto one (NEW_BARK_TOWN and PALLET_TOWN are both 0), so every place that reads wCurMap must
either know the region or say why it does not need to. Each code line that names wCurMap carries a `region:` tag, in
its own comment or in the comment line right above it:

    region: aware, <how>            the code tells the regions apart (a region table, a region test above, a bank switch)
    region: Kanto id (<what>)       a comparison with Kanto's ids, written with the ld_kanto_map macro (NO_KANTO_MAP in region 1)
    region: Kanto-only, <why>       code only the Kanto maps can reach, or a table only they have

A use of the ld_kanto_map macro is a reader of the second kind. Lines in ram/ (the definition) and comments are not readers. Exit status 1 and the offending lines if one has no tag.

usage: region_audit.py [--root DIR] [--list]
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {".git", ".claude", "build", "docs", "tools", "ram", "gfx", "audio", "text", "maps"}  # .claude: agent worktrees
READER = re.compile(r"\bwCurMap\b")
MACRO_USE = re.compile(r"^\s*ld_kanto_map\b")
TAG = re.compile(r"region:\s*(aware|Kanto id|Kanto-only)")


def code_part(line):
    """The line without its comment (a `;` inside a string is not a comment: text lines never name wCurMap)."""
    return line.split(";", 1)[0]


def scan(root):
    """[(path, line number, text, tag kind or None)] for every code line that names wCurMap."""
    found = []
    for path in sorted(root.rglob("*.asm")):
        rel = path.relative_to(root)
        if rel.parts[0] in SKIP_DIRS:
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
        for n, line in enumerate(lines, 1):
            if MACRO_USE.match(line):  # the macro is the tag: a Kanto id read through GetKantoMap
                found.append((rel, n, line.strip(), "Kanto id"))
                continue
            if not READER.search(code_part(line)):
                continue
            m = TAG.search(line)
            if not m and n >= 2 and lines[n - 2].lstrip().startswith(";"):
                m = TAG.search(lines[n - 2])
            found.append((rel, n, line.strip(), m.group(1) if m else None))
    return found


def main(argv):
    root = ROOT
    if "--root" in argv:
        root = Path(argv[argv.index("--root") + 1])
    found = scan(root)
    bad = [f for f in found if f[3] is None]
    files = {f[0] for f in found}
    kinds = {}
    for f in found:
        kinds[f[3]] = kinds.get(f[3], 0) + 1
    if "--list" in argv:
        for rel, n, text, kind in found:
            print(f"{rel}:{n}: [{kind}] {text}")
    print(f"region_audit: {len(found)} readers of wCurMap in {len(files)} files: "
          + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items(), key=lambda kv: str(kv[0]))))
    for rel, n, text, _ in bad:
        print(f"UNMARKED {rel}:{n}: {text}")
    if bad:
        print(f"region_audit: {len(bad)} unmarked reader(s): convert them (ld_kanto_map, a region table) or tag them "
              f"`; region: ...` with the reason (docs/regions.md)")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
