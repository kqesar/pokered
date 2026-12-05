"""Lot 12.4: the raw pokecrystal map files read as sections, with the official French text swapped in by label.

A Crystal map file is: `object_const_def` + `const` lines, `<Map>_MapScripts:` (scene scripts and callbacks), the labelled
blocks (scripts, texts, movements, data), then `<Map>_MapEvents:` (warps, coord events, bg events, objects). The converter
(r1.py) rewrites the first and last parts from the parsed events (header_v2.Corpus) and passes the blocks through, line by
line, to the rules of r1_script.py. This module only splits and reads; it writes nothing.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

from .scripts import COMMENT, LABEL, TEXT_MACROS, MOVEMENT_MACROS, macro_names

GLABEL = re.compile(r"^(\.?[A-Za-z_]\w*)::?\s*(;.*)?$")  # a label, a comment may follow
DIRECTIVES = {"if", "else", "elif", "endc"}
TEXT_FIRST = TEXT_MACROS | {"text", "line", "para", "cont", "done", "prompt"}


@dataclass
class Block:
    """One global label and the lines that follow it up to the next global label (local labels stay inside)."""
    label: str
    lines: list = field(default_factory=list)  # raw lines, comments kept
    kind: str = "data"                          # script, text, movement or data


@dataclass
class RawMap:
    name: str
    consts: list = field(default_factory=list)
    scene_lines: list = field(default_factory=list)
    scene_order: list = field(default_factory=list)  # the scene constants in order (scene_script and scene_const lines)
    callback_lines: list = field(default_factory=list)
    blocks: list = field(default_factory=list)
    pre_lines: list = field(default_factory=list)   # macros and DEFs before the first const (one map has them)
    local_macros: set = field(default_factory=set)


def _code(line):
    return line if '"' in line else COMMENT.sub("", line)


def parse_map(path, crystal_cmds):
    """Split one map file. `crystal_cmds` is the set of Crystal's script command names (macros/scripts/events.asm)."""
    raw = RawMap(Path(path).stem)
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    mode = "pre"
    cur = None
    in_events = False
    for line in lines:
        s = line.strip()
        if in_events:
            continue
        if re.match(r"\w+_MapEvents:", s):
            in_events = True
            continue
        if mode == "pre":
            if s == "object_const_def":
                continue
            m = re.match(r"const (\w+)", s)
            if m:
                raw.consts.append(m.group(1))
                continue
            if re.match(r"\w+_MapScripts:", s):
                mode = "scripts"
            elif s:
                raw.pre_lines.append(line.rstrip())
                m = re.match(r"MACRO\??\s+(\w+)", s)
                if m:
                    raw.local_macros.add(m.group(1))
            continue
        if mode == "scripts":
            if s.startswith("scene_script"):
                raw.scene_lines.append(s)
                a = [x.strip() for x in s.split(None, 1)[1].split(";")[0].split(",")]
                raw.scene_order.append(a[1] if len(a) > 1 else None)
                continue
            if s.startswith("scene_const"):
                raw.scene_order.append(s.split()[1])
                continue
            if s.startswith("callback "):
                raw.callback_lines.append(s)
                continue
            if s in ("def_scene_scripts", "def_callbacks", "") or s.startswith(";"):
                continue
            mode = "blocks"
        # blocks
        m = GLABEL.match(s) if line and not line[0].isspace() else None
        if m and not m.group(1).startswith("."):
            cur = Block(m.group(1))
            raw.blocks.append(cur)
            continue
        if cur is None:
            continue
        cur.lines.append(line)
    for b in raw.blocks:
        b.kind = _kind(b, crystal_cmds)
    return raw


def _kind(block, crystal_cmds):
    for line in block.lines:
        code = _code(line).strip()
        if not code or LABEL.match(code):
            continue
        tok = code.split(None, 1)[0]
        if tok.lower() in DIRECTIVES:
            continue
        if tok in crystal_cmds:
            return "script"
        if tok in TEXT_FIRST:
            return "text"
        if tok in MOVEMENT_MACROS:
            return "movement"
        return "data"
    return "data"


MENU_DATA_TOKENS = {"db", "dw", "dn", "dba", "dbw", "menu_coords"}


def menu_runs(lines):
    """The menus inside a block: (first line, last line + 1) of each run that starts at `db MENU_BACKUP_TILES` (a menu header, Lot 14v)
    and goes on through the header, its data and the strings, local labels included, up to the first line that is none of those."""
    runs, i = [], 0
    while i < len(lines):
        if re.match(r"\s*db MENU_BACKUP_TILES\b", lines[i]):
            j, end = i + 1, i + 1
            while j < len(lines):
                code = _code(lines[j]).strip()
                tok = code.split(None, 1)[0] if code else ""
                if code and (re.fullmatch(r"\.\w+:", code) or tok in MENU_DATA_TOKENS):
                    j += 1
                    end = j
                elif not code:
                    j += 1  # a blank line between the header and its data
                else:
                    break
            runs.append((i, end))
            i = end
        else:
            i += 1
    return runs


class FrenchText:
    """Label -> text lines of pokecrystal-mobile-fra, from every map file and its text data files; and the menu runs of its other blocks."""

    def __init__(self, fra_root, crystal_cmds):
        self.by_label = {}
        self.menus = {}  # block label -> the lines of each of its menus (header and data), in order
        root = Path(fra_root).expanduser()
        for path in sorted((root / "maps").glob("*.asm")):
            for b in parse_map(path, crystal_cmds).blocks:
                if b.kind == "text":
                    self.by_label[b.label] = b.lines
                else:
                    runs = menu_runs(b.lines)
                    if runs:
                        self.menus[b.label] = [b.lines[i:j] for i, j in runs]

    def get(self, label):
        return self.by_label.get(label)

    def with_menus(self, label, lines):
        """`lines` of a block of the English map with its menus (headers and data) replaced by the official French ones (same block label,
        same order); the menu coordinates come with them, the French strings are not the English ones' width."""
        fr = self.menus.get(label)
        runs = menu_runs(lines)
        if not fr or len(fr) != len(runs):
            return lines
        out, pos = [], 0
        for (i, j), new in zip(runs, fr):
            out += lines[pos:i] + new
            pos = j
        return out + lines[pos:]
