"""Lot 12.4: the official French texts of pokecrystal-mobile-fra in GX's text box.

Crystal draws its blinking arrow on the border row of the text box; GX (pokered's engine) draws it in the last column of the bottom
text row, so a bottom line that waits for a button must fit 17 tiles (tools/gx/check_text.py). Crystal's French text often fills
18. A paragraph with such a line is re-wrapped (this module); every other paragraph keeps the official line breaks. A hyphen that
ends a line is taken as a soft hyphen (the word is joined again and wrapped anew) unless the fragment is the head of a French
compound (`peut-` `être`). Every re-wrapped paragraph is listed in the report.
"""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools/gx"))
from check_text import width  # noqa: E402

COMPOUND_HEADS = {"peut", "est", "c'est", "qu'est", "va", "porte", "sous", "grand", "contre", "demi", "arc", "rez", "vis", "mi",
                  "après", "avant", "gratte", "brise", "ouvre", "casse", "tire", "coupe", "chauffe", "tourne", "presse", "t",
                  "dis", "dites", "allez", "viens", "venez", "prends", "tiens", "regarde", "dépêche", "donne", "laisse", "ce",
                  "celui", "celle", "ceux", "là", "ci", "trente", "quarante", "cinquante", "soixante", "vingt", "quatre",
                  "mange", "gagne", "porte", "chasse", "pare", "garde", "lave", "ouvre", "abat", "aide", "plus", "moi", "toi",
                  "lui", "nous", "vous", "eux", "elles", "elle", "il", "ils", "on", "je", "tu", "fais", "dis", "vois", "pense"}
LINE = re.compile(r'^\s*(text|line|cont|para)\s+"((?:[^"\\]|\\.)*)"\s*(?:;.*)?$')
END = re.compile(r"^\s*(done|prompt)\s*(?:;.*)?$")


def split_paragraphs(lines):
    """[(paragraphs, ok)]: a block as paragraphs of (macro, string), each with its end ("para", "done", "prompt" or None).
    ok is False when the block holds anything else than these macros, labels and blank lines."""
    paras, cur, label_lines = [], None, []
    for raw in lines:
        s = raw.strip()
        if not s or s.startswith(";"):
            continue
        m = LINE.match(raw)
        if m:
            kind, text = m.group(1), m.group(2)
            if kind in ("text", "para"):
                if cur is not None and cur["end"] is None:
                    cur["end"] = "para"
                cur = {"lines": [(kind, text)], "end": None}
                paras.append(cur)
            else:
                if cur is None:
                    return paras, False
                cur["lines"].append((kind, text))
            continue
        m = END.match(raw)
        if m and cur is not None:
            cur["end"] = m.group(1)
            continue
        return paras, False
    return paras, True


def limits_ok(p):
    lines, n = p["lines"], len(p["lines"])
    for i, (kind, text) in enumerate(lines):
        nxt_wait = (i + 1 < n and lines[i + 1][0] == "cont") or (i == n - 1 and p["end"] in ("para", "prompt"))
        limit = 17 if nxt_wait else 18
        if width(text) > limit:
            return False
    return True


def words_of(lines):
    """The words of a paragraph. A hyphen that ends a line is a soft hyphen: the two fragments become one word (a compound's
    head keeps its hyphen: `peut-` `être` gives `peut-être`)."""
    words, join = [], None
    for kind, text in lines:
        parts = [x for x in text.split(" ") if x]
        for k, part in enumerate(parts):
            if k == 0 and join and words:
                words[-1] += part
                join = None
            else:
                words.append(part)
        join = None
        if parts and parts[-1].endswith("-") and len(parts[-1]) > 1:
            head = parts[-1][:-1].lower()
            if head in COMPOUND_HEADS or head.endswith("'") or not head[-1:].isalpha():
                join = "hard"
            else:
                words[-1] = words[-1][:-1]
                join = "soft"
    return words


def wrap(words, first_macro):
    lines, cur = [], ""
    for w in words:
        limit = 18 if not lines else 17
        while width(w) > limit and "-" in w[:-1]:  # a word of its own too long: break it after an inner hyphen
            cut = max((i for i, ch in enumerate(w[:-1]) if ch == "-" and width(w[:i + 1]) <= limit), default=None)
            if cut is None:
                break
            if cur:
                lines.append(cur)
                limit = 17
                cur = ""
            lines.append(w[:cut + 1])
            w = w[cut + 1:]
            limit = 17
        limit = 18 if not lines else 17
        trial = cur + " " + w if cur else w
        if cur and width(trial) > limit:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return [(first_macro if i == 0 else ("line" if i == 1 else "cont"), t) for i, t in enumerate(lines)]


def reflow(lines, label, report):
    """Re-wrap the paragraphs of a French text block whose lines do not fit; returns the block's lines."""
    paras, ok = split_paragraphs(lines)
    if not ok or not paras:
        if any(width(m.group(2)) > 18 for m in map(LINE.match, lines) if m):
            report.append((label, "not re-wrapped: not a plain text block"))
        return lines
    changed = False
    out = []
    for p in paras:
        if limits_ok(p):
            new = p["lines"]
        else:
            new = wrap(words_of(p["lines"]), p["lines"][0][0])
            changed = True
            report.append((label, " / ".join(t for _, t in p["lines"])))
        if out and p["lines"][0][0] == "para":
            out.append("")
        for macro, text in new:
            out.append(f'\t{macro} "{text}"')
        if p["end"] in ("done", "prompt"):
            out.append(f"\t{p['end']}")
    return out if changed else lines
