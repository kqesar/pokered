"""Lots 14a + 14b: the story patches of the converter, ONE mechanism (docs/johto-story.md, "Unified story patches").

Crystal's scripts are converted line by line (r1_script.py) and the output is regenerated at will. A GX story addition (Yellow's scenes,
the parked Bug-Catching Contest, ...) must survive that, so it is never edited into `data/maps/johto/r1/<Map>.asm`: it lives in
`data/johto/story/<Map>.asm`, a hand-written file of patches that `apply()` runs on the generated text of that one map, right before
it is written. Regenerating gives the same result as the committed output, and a patch whose anchor no longer exists (Crystal's source
changed) stops the converter with the file and the anchor, instead of silently doing nothing.

A patch file is plain assembly cut into patches by directive lines (`;! ...`); a patch's body runs to the next directive:

    ;! after <line>          the body goes after the one generated line that is <line> (compared stripped)
    ;! before <line>         ... before it
    ;! replace <line>        ... instead of it
    ;! after-last <prefix>   the body goes after the LAST generated line that starts with <prefix> (stripped): the end of a list
    ;! replace-block <Label> the generated block `Label:` (up to the next global label) is replaced by the body, which starts with `Label:`
    ;! append                new blocks (scripts, texts, movements), before the map's `_Blocks:` line
    ;! sub <regex> ==> <text>  re.sub (multi-line) on the whole map text; `\n` and `\t` in the text are a newline and a tab. It must match
                             at least once (a Crystal change that loses the target stops the run instead of dropping the edit)
    ;! drop <Label> ...      removes these blocks (scripts and texts a patch makes useless); a missing block stops the run
    ;! coord-events          the body's lines are appended to the map's coord events (`SCENE_ALWAYS` = -1: a trigger of no scene)

An anchor given as `<line>` must match exactly one generated line (`after-last` may match many). The body's own blank lines are kept,
its trailing ones dropped. Lines starting with `;` that are not directives are comments of the patch file.
Patches run in file order. Story events (names the patch files introduce) are allocated from the TOP of the free event bits
(`story_event_names`), so they never meet the converter's own order, which fills from the bottom. `STORY_INITIAL_EVENTS` are events
that start set in region 1 on top of Crystal's `InitializeEventsScript` (objects that start hidden).
"""
import re
from pathlib import Path

STORY_DIR = "data/johto/story"
DIRECTIVES = ("after", "before", "replace", "after-last", "replace-block", "append", "sub", "drop", "coord-events")

# events that start set in region 1 (once per save, with Crystal's own list): the player's house in New Bark Town is an empty
# house for a champion who comes from Kanto (no mother, no neighbour)
STORY_INITIAL_EVENTS = ["EVENT_PLAYERS_HOUSE_MOM_1", "EVENT_PLAYERS_HOUSE_MOM_2", "EVENT_PLAYERS_HOUSE_1F_NEIGHBOR"]
GLOBAL_LABEL = re.compile(r"^[A-Za-z_]\w*::?")


class StoryError(SystemExit):
    pass


def patches(path):
    """The patches of one file: [(directive, argument, [body lines])]."""
    out, cur = [], None
    for raw in Path(path).read_text().splitlines():
        m = re.match(r";!\s+(\S+)\s*(.*)$", raw)
        if m:
            if m.group(1) not in DIRECTIVES:
                raise StoryError(f"{path}: unknown directive `;! {m.group(1)}`")
            cur = (m.group(1), m.group(2).strip(), [])
            out.append(cur)
        elif cur is not None:
            cur[2].append(raw.rstrip())
        # lines before the first directive are the file's own comments
    for _, _, body in out:
        while body and not body[-1].strip():
            body.pop()
    return out


def _find(lines, text, who):
    hits = [i for i, l in enumerate(lines) if l.strip() == text]
    if len(hits) != 1:
        raise StoryError(f"{who}: the anchor `{text}` matches {len(hits)} generated lines (it must match one)")
    return hits[0]


def apply(name, text, root):
    """The generated text of map `name` with its story patches applied (the text itself when the map has none)."""
    path = Path(root) / STORY_DIR / f"{name}.asm"
    if not path.exists():
        return text
    lines = text.split("\n")
    for kind, arg, body in patches(path):
        who = f"{path.name} `;! {kind} {arg}`"
        if kind == "after":
            i = _find(lines, arg, who)
            lines[i + 1:i + 1] = body
        elif kind == "before":
            i = _find(lines, arg, who)
            lines[i:i] = body
        elif kind == "replace":
            i = _find(lines, arg, who)
            lines[i:i + 1] = body
        elif kind == "after-last":
            hits = [i for i, l in enumerate(lines) if l.strip().startswith(arg)]
            if not hits:
                raise StoryError(f"{who}: no generated line starts with `{arg}`")
            lines[hits[-1] + 1:hits[-1] + 1] = body
        elif kind == "replace-block":
            start = _find(lines, f"{arg}:", who)
            end = next((j for j in range(start + 1, len(lines)) if GLOBAL_LABEL.match(lines[j])), len(lines))
            lines[start:end] = body + [""] * 2 if body else []
        elif kind == "sub":
            pat, _, rep = (arg + " ").partition(" ==> ")  # (`==>` at the end of the line: an empty replacement)
            rep = rep.rstrip(" ").replace("\\n", "\n").replace("\\t", "\t")
            text, n = re.subn(pat, lambda _m: rep, "\n".join(lines), flags=re.M)
            if not n:
                raise StoryError(f"{who}: the pattern matches nothing (Crystal changed?)")
            lines = text.split("\n")
        elif kind == "drop":
            for label in arg.split():
                start = _find(lines, f"{label}:", who)
                end = next((j for j in range(start + 1, len(lines)) if GLOBAL_LABEL.match(lines[j])), len(lines))
                del lines[start:end]
        elif kind == "coord-events":
            if "\tdef_coord_events" not in lines:
                raise StoryError(f"{who}: the map has no coord events block")
            i = lines.index("\tdef_coord_events") + 1
            while i < len(lines) and lines[i].startswith("\tcoord_event"):
                i += 1
            lines[i:i] = [l for l in body if l.strip()]
        else:  # append
            hits = [i for i, l in enumerate(lines) if re.match(r"\w+_Blocks:", l)]
            if len(hits) != 1:
                raise StoryError(f"{who}: the map has no single _Blocks line")
            lines[hits[0]:hits[0]] = body + [""]
    return "\n".join(lines)


def defined_labels(name, root):
    """The global labels the patch file of map `name` defines (its replace-block and append bodies): a text block Crystal has no French for,
    that a patch replaces with a French one, is no longer an English leftover."""
    path = Path(root) / STORY_DIR / f"{name}.asm"
    if not path.exists():
        return set()
    return {m for _, _, body in patches(path) for line in body for m in re.findall(r"^([A-Za-z_]\w*):$", line)}


def story_event_names(root):
    """EVENT_* names the story patch files use (every `EVENT_` token of them): the allocator gives the ones Crystal does not have
    bits from the top of the free list."""
    names = set()
    for p in sorted((Path(root) / STORY_DIR).glob("*.asm")) if (Path(root) / STORY_DIR).exists() else []:
        names |= set(re.findall(r"\bEVENT_\w+", p.read_text()))
    return names


def story_trainer_pairs(root):
    """(Crystal class, party id) of the `R1CLASS_x, R1PARTY_x_y` the story patches name: their parties are written like the ones a Crystal
    script uses (r1_trainers.emit)."""
    pairs = set()
    for p in sorted((Path(root) / STORY_DIR).glob("*.asm")) if (Path(root) / STORY_DIR).exists() else []:
        for cls, ident in re.findall(r"R1CLASS_(\w+), R1PARTY_\1_(\w+)", p.read_text()):
            pairs.add((cls, ident))
    return pairs
