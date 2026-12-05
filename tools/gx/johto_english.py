"""The converted Johto text blocks that keep Crystal's English (no official French exists for them: unused, phone and Pokecom texts).

data/johto/english_texts.txt lists them (map, label), written by the converter. The French text tests (b52, b54, b5p) skip their lines.
"""
import re
from pathlib import Path


def english_lines(repo):
    """{(relative path, line number)} of every line of those blocks (the label to the next label)."""
    repo = Path(repo)
    lst = repo / "data/johto/english_texts.txt"
    if not lst.exists():
        return set()
    out = set()
    for entry in lst.read_text().splitlines():
        if not entry or entry.startswith("#"):
            continue
        mapname, label = entry.split()
        rel = f"data/maps/johto/r1/{mapname}.asm"
        lines = (repo / rel).read_text(encoding="utf-8").splitlines()
        start = next(i for i, l in enumerate(lines) if l.startswith(label + ":"))
        end = next((i for i in range(start + 1, len(lines)) if re.match(r"^\w+:", lines[i])), len(lines))
        out |= {(rel, n) for n in range(start + 1, end + 1)}
    return out
