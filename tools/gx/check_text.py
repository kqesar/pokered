#!/usr/bin/env python3
"""Text linter: every line of a text box must fit, and a string that ends with text_end needs its \"@\", without an emulator.

A text box has 18 columns (1-18). A line on the bottom row that is followed by a
button wait (cont, para, prompt, text_promptbutton) has 17: the blinking ▼ is drawn
on column 18. Widths come from the charmap ("'s" is one tile) plus the control
characters below; `#` prints "POKé" (4 tiles), <PLAYER> / <RIVAL> up to 7.
Buffers printed with text_ram use the widths of RAM_WIDTHS (unknown ones count 0
and are listed with --verbose).

Known findings of the original game (and buffers whose real content is shorter
than the table says) are listed in check_text_baseline.txt with the reason: they
are only shown with --verbose.

Usage: check_text.py [--verbose] [files or dirs...]   (default: the whole repo)
Exit code 1 when a line is too wide. See docs/tooling.md.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {"tools", ".git", ".claude", "gfx", "audio", "crysaudio"}
# <USER> / <TARGET> print a Pokémon name (10) and, for the enemy, " ennemi" (7): 17 tiles (B9.5 review M1)
SPECIAL = {"#": 4, "<PLAYER>": 7, "<RIVAL>": 7, "<PKMN>": 2, "<USER>": 17, "<TARGET>": 17,
           "<CURRENCY>": 1}
# widest content of the buffers texts print (names are 10 tiles, players 7). Item and move names are 13
# (ITEM_NAME_LENGTH / MOVE_NAME_LENGTH - 1, B8.2): the buffers that can hold one are counted at 13, so a
# dialogue that only fits a 12-letter name fails. Where such a buffer holds a Pokémon name (10) or a stat
# name in a given text, the line is listed in check_text_baseline.txt with the reason.
ITEM_MOVE_NAME = 13
RAM_WIDTHS = {
    "wPlayerName": 7, "wRivalName": 7, "wEnemyMonNick": 10, "wBattleMonNick": 10,
    "wNameBuffer": ITEM_MOVE_NAME, "wStringBuffer": ITEM_MOVE_NAME, "wTempMoveNameBuffer": ITEM_MOVE_NAME,
    "wcd6d": ITEM_MOVE_NAME, "wOaksAideRewardItemName": ITEM_MOVE_NAME,
    "wLearnMoveMonName": 10, "wTrainerName": 13, "wGrassMons": 0,
    "wBoxMonNicks": 10, "wDayCareMonName": 10, "wInGameTradeGiveMonName": 10,
    "wInGameTradeReceiveMonName": 10, "wBoxNumString": 2, "wBuffer": 10,
}
TEXT_W, BOTTOM_WAIT_W = 18, 17


def load_charmap():
    keys = set()
    for line in open(ROOT / "constants/charmap.asm", encoding="utf-8"):
        m = re.match(r'\s*charmap "([^"]+)"', line)
        if m:
            keys.add(m.group(1))
    return sorted(keys, key=len, reverse=True)


CHARMAP = load_charmap()


def width(s):
    """Tiles printed by a text string (stops at '@')."""
    s = re.sub(r"\{d:[A-Za-z0-9_]+\}", "000", s)  # a number the converted Johto text prints (docs/johto-converter.md): 3 digits at most
    w, i = 0, 0
    while i < len(s):
        if s[i] == "@":
            break
        for key in ("<PLAYER>", "<RIVAL>", "<PKMN>", "<USER>", "<TARGET>"):
            if s.startswith(key, i):
                w += SPECIAL[key]
                i += len(key)
                break
        else:
            if s[i] == "#":
                w, i = w + 4, i + 1
                continue
            m = re.match(r"<[^>]*>", s[i:])
            if m:                                   # other control / tile chars
                w += 1 if m.group(0) in ("<PK>", "<MN>", "<LV>", "<to>", "<ID>", "№", "<DOT>", "<M>", "<K>", "<G>") else 0
                i += len(m.group(0))
                continue
            for key in CHARMAP:
                if s.startswith(key, i):
                    w, i = w + 1, i + len(key)
                    break
            else:
                w, i = w + 1, i + 1
    return w


STR = r'"((?:[^"\\]|\\.)*)"'


class Checker:
    def __init__(self, verbose=False):
        self.issues, self.unknown, self.verbose = [], set(), verbose

    def check_file(self, path):
        self.path = path
        self.label = ""
        self.reset()
        for n, raw in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
            self.n = n
            line = raw.split(";")[0].rstrip() if '"' not in raw.split(";")[0] else raw.rstrip()
            code = line.strip()
            lm = re.match(r"^([.\w]+):{1,2}", code)
            if lm:      # a label starts a new text
                self.label = lm.group(1)
                self.reset()
                code = re.sub(r"^[.\w]+:{1,2}\s*", "", code)
                if not code:
                    continue
            self.command(code)

    def reset(self):
        self.row, self.w, self.start, self.trail, self.first = None, 0, 0, 0, ""
        self.last = None

    def flush(self, wait):
        if self.row is None:
            return
        limit = BOTTOM_WAIT_W if (wait and self.row == "bottom") else TEXT_W
        w = self.w - self.trail                     # a space under the ▼ is fine
        if w > limit:
            where = "bottom line before a ▼ wait" if limit == BOTTOM_WAIT_W else "line"
            self.issues.append((f"{self.path.relative_to(ROOT)}", self.start, self.first,
                                f"{where} is {w} tiles (max {limit})", self.label))

    def add(self, s):
        self.w += width(s)
        self.trail = len(s.split("@")[0]) - len(s.split("@")[0].rstrip(" "))

    def new_line(self, row, s):
        self.row, self.w, self.start, self.trail, self.first = row, 0, self.n, 0, s
        self.add(s)

    def command(self, code):
        m = re.match(r"(\w+)\s*(.*)", code)
        if not m:
            return
        cmd, arg = m.groups()
        sm = re.match(STR, arg)
        s = sm.group(1) if sm else ""
        # text_end alone does not end a string: the processor reads the next byte as a command (the text after it
        # was printed over this one in B6.6). A string that ends the text needs its own "@".
        if cmd == "text_end" and self.last and self.last[0] in ("text", "line", "cont", "para", "next") and "@" not in self.last[1]:
            self.issues.append((f"{self.path.relative_to(ROOT)}", self.n, self.last[1], "text_end after a string without \"@\"", self.label))
        self.last = (cmd, s)
        if cmd in ("text", "text_start"):
            if s.startswith("<SCROLL>") and self.row is not None:      # scrolls the box: the rest is on the bottom row
                self.flush(False)
                self.new_line("bottom", s)
            elif self.row is None:
                self.new_line("top", s)
            else:
                self.add(s)
        elif cmd in ("line", "next") and self.row is not None:
            self.flush(False)
            self.new_line("bottom", s)
        elif cmd == "cont" and self.row is not None:
            self.flush(True)
            self.new_line("bottom", s)
        elif cmd == "para" and self.row is not None:
            self.flush(True)
            self.new_line("top", s)
        elif cmd in ("prompt", "text_promptbutton", "text_waitbutton"):
            self.flush(True)
            if cmd == "prompt":
                self.reset()
        elif cmd in ("done", "text_end", "text_asm", "text_far"):
            self.flush(False)
            self.reset()
        elif cmd == "text_ram":
            if self.row is None:      # a text that starts with a buffer: the buffer is on the top row
                self.new_line("top", "")
            buf = arg.split(",")[0].strip()
            if buf not in RAM_WIDTHS:
                self.unknown.add(buf)
            self.w += RAM_WIDTHS.get(buf, 0)
            self.trail = 0
        elif cmd == "text_decimal" and self.row is not None:
            self.w += int(arg.split(",")[2].strip())
            self.trail = 0
        elif cmd == "text_bcd" and self.row is not None:
            flags = arg.split(",")[1]
            digits = re.search(r"(\d+)\s*$", flags.split("|")[0].strip())
            self.w += 2 * int(digits.group(1)) if digits else 0
            self.trail = 0


def main(argv):
    verbose = "--verbose" in argv
    targets = [Path(a) for a in argv if not a.startswith("--")] or [ROOT]
    files = []
    for t in targets:
        t = t.resolve()
        if t.is_dir():
            files += [p for p in sorted(t.rglob("*.asm")) if not SKIP_DIRS & set(p.relative_to(ROOT).parts[:1])]
        else:
            files.append(t)
    c = Checker(verbose)
    for f in files:
        c.check_file(f)
    baseline = {}
    for line in open(Path(__file__).with_name("check_text_baseline.txt"), encoding="utf-8"):
        if line.strip() and not line.startswith("#"):
            path, label, first, reason = (x.strip() for x in line.split("|", 3))
            baseline[(path, label, first.strip('"'))] = reason
    new = [i for i in c.issues if (i[0], i[4], i[2]) not in baseline]
    for path, n, first, msg, label in new:
        print(f"{path}:{n}: {msg}: \"{first}\" ({label})")
    if verbose:
        for path, n, first, msg, label in c.issues:
            if (path, label, first) in baseline:
                print(f"(known) {path}:{n}: {msg}: {baseline[(path, label, first)]}")
        if c.unknown:
            print("text_ram buffers counted as 0:", ", ".join(sorted(c.unknown)))
    print(f"check_text: {len(files)} files, {len(new)} too wide, {len(c.issues) - len(new)} known")
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
