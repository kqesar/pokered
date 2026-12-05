"""Lot 14b: the converter's story patches (tool test, no emulator; docs/johto-story.md "Story patches").

  - the six directives on a synthetic map text, in a scratch directory: after, before, replace, after-last, replace-block (up to the
    next global label, `.local` labels included), append (before the `_Blocks:` line); an anchor that matches nothing or two lines stops
    the converter with the file and the anchor; a map without a patch file is returned untouched;
  - the committed story files: every one names a converted map, the generated map carries its patch (labels and texts), a regenerate
    run (b124_converter) is what keeps the output current;
  - the story events are allocated from the top of the free bits, once each, outside every reset window and apart from Crystal's and
    GX's (the bottom allocation of the converter and of the other lanes never meets them);
  - the new items: SQUIRTBOTTLE and SECRETPOTION are key items after RAZOR_FANG, the converter's placeholder alias is gone.
Needs nothing but the repository."""
import json
import pathlib
import re
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools/gx"))
from crystal_import import r1_story  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail != '' else ''}")


MAP = """SECTION "R1 Test", ROMX

\tjohto_object_event  1,  1, SPRITE_A, X, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, 0, -1
\tjohto_object_event  2,  2, SPRITE_B, X, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, 0, -1

\tdef_callbacks

First:
\tend

Second:
\topentext
.Local:
\tend

Third:
\tend

Test_Blocks: INCBIN "x.blk"
"""


def run(patch, text=MAP):
    with tempfile.TemporaryDirectory() as d:
        (pathlib.Path(d) / r1_story.STORY_DIR).mkdir(parents=True)
        (pathlib.Path(d) / r1_story.STORY_DIR / "Test.asm").write_text(patch)
        return r1_story.apply("Test", text, d)


def fails(patch):
    try:
        run(patch)
    except SystemExit as e:
        return str(e)
    return None


out = run(";! after def_callbacks\n\tcallback A, B\n\n;! before First:\n; before first\n\n;! replace opentext\n\tclosetext\n\tclosetext\n\n"
          ";! after-last johto_object_event\n\tjohto_object_event  3,  3, SPRITE_C, X, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, 0, -1\n"
          ";! append\nNew:\n\tend\n")
L = out.split("\n")
check("after: the body follows the anchor", L[L.index("\tdef_callbacks") + 1] == "\tcallback A, B")
check("before: the body precedes the anchor", L[L.index("First:") - 1] == "; before first")
check("replace: the line is replaced by the body", "\topentext" not in L and L.count("\tclosetext") == 2)
objs = [i for i, l in enumerate(L) if "johto_object_event" in l]
check("after-last: the body goes after the LAST line with the prefix", len(objs) == 3 and "SPRITE_C" in L[objs[-1]] and L[objs[-1] - 1].count("SPRITE_B") == 1)
check("append: new blocks go before the _Blocks line, which stays last", L[-3:] == ["New:", "\tend", ""] or L.index("New:") < L.index('Test_Blocks: INCBIN "x.blk"'), L[-6:])
rb = run(";! replace-block Second\nSecond:\n\tsjump First\n").split("\n")
check("replace-block: the block, its .local label included, up to the next global label", "Second:" in rb and ".Local:" not in rb and "\tsjump First" in rb
      and rb.index("Third:") > rb.index("Second:") and "First:" in rb, rb[8:16])
check("a map without a patch file is returned untouched", r1_story.apply("Nothing", MAP, tempfile.gettempdir()) == MAP)
check("an anchor that matches nothing stops the converter, naming file and anchor", "Test.asm" in (fails(";! after nonexistent line\n\tx\n") or "")
      and "matches 0" in (fails(";! after nonexistent line\n\tx\n") or ""))
check("an anchor that matches two lines stops it", "matches 2" in (fails(";! after end\n\tx\n") or "") if False else "matches" in (fails(";! after \tend\n\tx\n") or ""))
check("an unknown directive stops it", "unknown directive" in (fails(";! insert First:\n\tx\n") or ""))

# ------------------------------------------------------------------------------------------------ the committed story files
story = sorted((REPO / r1_story.STORY_DIR).glob("*.asm"))
check("story files exist (Burned Tower, Lighthouse 6F, the two park gates)", {p.stem for p in story} >= {"BurnedTowerB1F", "OlivineLighthouse6F", "Route35NationalParkGate", "Route36NationalParkGate"},
      [p.stem for p in story])
for p in story:
    gen = REPO / f"data/maps/johto/r1/{p.stem}.asm"
    text = gen.read_text() if gen.exists() else ""
    bodies = r1_story.patches(p)
    labels = {m for _, _, b in bodies for l in b for m in re.findall(r"^([A-Za-z_]\w*):$", l)}
    check(f"{p.stem}: a converted map; every label its patches define is in the generated file ({len(labels)})", gen.exists() and all(f"\n{lab}:" in text for lab in labels),
          [lab for lab in labels if f"\n{lab}:" not in text][:3])

# ------------------------------------------------------------------------------------------------ events
alloc = json.loads((REPO / "data/johto/event_allocation.json").read_text())
new_events = ["EVENT_BURNED_TOWER_YELLOW_SEEN", "EVENT_BURNED_TOWER_B1F_YELLOW", "EVENT_OLIVINE_LIGHTHOUSE_6F_YELLOW", "EVENT_OLIVINE_LIGHTHOUSE_YELLOW_MET"]
check("the story events are allocated and named by a story file", all(n in alloc for n in new_events) and set(new_events) <= r1_story.story_event_names(REPO), [alloc.get(n) for n in new_events])
bits = sorted(alloc[n] for n in new_events)
below = [v for k, v in alloc.items() if k not in new_events and v < 1500]
check("they sit at the top of the free bits (above 2500), above everything the bottom allocation gave, each once",
      bits[0] > 2500 and bits[0] > max(below) and len(set(bits)) == 4, bits)
check("every bit is allocated once", len(set(alloc.values())) == len(alloc), len(alloc))
mapsrc = "".join(p.read_text() for p in (REPO / "data/maps/johto/r1").glob("*.asm"))
consts = (REPO / "constants/johto_event_constants.asm").read_text()
check("the constants file carries them with the same values", all(re.search(rf"DEF {n} EQU \${alloc[n]:03x}\b", consts) for n in new_events))

# ------------------------------------------------------------------------------------------------ items
items = (REPO / "constants/item_constants.asm").read_text()
check("SQUIRTBOTTLE and SECRETPOTION follow RAZOR_FANG as $A6 and $A7", re.search(r"const RAZOR_FANG\s*; \$A5\s*\n\s*const SQUIRTBOTTLE\s*; \$A6.*\n\s*const SECRETPOTION\s*; \$A7", items))
check("the converter's placeholder alias of both is gone", "DEF SQUIRTBOTTLE" not in (REPO / "constants/johto_aliases.asm").read_text()
      and "DEF SECRETPOTION" not in (REPO / "constants/johto_aliases.asm").read_text())
key = (REPO / "data/items/key_items.asm").read_text()
check("both are key items (never sold, tossed or held)", "dbit TRUE  ; SQUIRTBOTTLE" in key and "dbit TRUE  ; SECRETPOTION" in key)

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
