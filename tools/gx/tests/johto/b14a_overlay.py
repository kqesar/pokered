"""Lot 14a, story A's directives of the unified story patches (tools/gx/crystal_import/r1_story.py, docs/johto-story.md), no ROM.

  semantics   `;! sub`, `;! drop`, `;! coord-events`, `;! replace-block` and `;! append` on a small map text: a block replaces the one of its
              label, a new one lands before `<Map>_Blocks`, a sub that matches nothing and a drop of a missing block stop the run
  overlays    every patch file of data/johto/story/ names a map of region 1 and is the source of what is committed (regenerating
              changes nothing: b124_converter); story A's seven files are there
  events      the events an overlay names are allocated in the committed allocation (no unnamed bit), none moved
  rival       `<RIVAL>` is the fixed name SILVER in every converted text (NameRival is parked), and it is stored nowhere"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools/gx"))
from crystal_import import r1_story  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


MAP = """\tdef_object_events
\tjohto_object_event  1,  1, SPRITE_X, A, EVENT_A

\tdef_coord_events
\tcoord_event  1,  1, 0, OldScene

OldScript:
\ttext "one"

.local:
\tend


OtherScript:
\tend


Toy_Blocks: INCBIN "x.blk"
"""
with tempfile.TemporaryDirectory() as d:
    story_dir = pathlib.Path(d) / r1_story.STORY_DIR
    story_dir.mkdir(parents=True)
    (story_dir / "Toy.asm").write_text(""";! sub \\tjohto_object_event  1,  1, SPRITE_X ==> \\tjohto_object_event  2,  2, SPRITE_Y
;! drop OtherScript
;! coord-events
\tcoord_event  3,  3, -1, NewScene
;! replace-block OldScript
OldScript:
\ttext "two"
\tend

;! append
NewScript:
\tend
""")
    out = r1_story.apply("Toy", MAP, d)
    check("sub: the object line is rewritten", "johto_object_event  2,  2, SPRITE_Y" in out)
    check("drop: the block is gone", "OtherScript" not in out)
    check("coord_events: appended after Crystal's", out.index("coord_event  1,  1") < out.index("coord_event  3,  3") < out.index("OldScript:"), out)
    check("block: the label's block is replaced, its local label with it", 'text "two"' in out and 'text "one"' not in out and ".local" not in out, out)
    check("block: a new label lands before the map's blocks", out.index("NewScript:") < out.index("Toy_Blocks:") and "Toy_Blocks: INCBIN" in out)
    (story_dir / "Bad.asm").write_text(";! sub nothing_like_this ==> x\n")
    for name, text, what in (("Bad", MAP, "a sub that matches nothing"),):
        try:
            r1_story.apply(name, text, d)
            check(f"{what} stops the run", False)
        except SystemExit:
            check(f"{what} stops the run", True)
    (story_dir / "Bad2.asm").write_text(";! drop Missing\n")
    try:
        r1_story.apply("Bad2", MAP, d)
        check("a drop of a missing block stops the run", False)
    except SystemExit:
        check("a drop of a missing block stops the run", True)
    check("a map without an overlay is returned as it is", r1_story.apply("NoSuchMap", MAP, d) == MAP)

# ------------------------------------------------------------------ the committed overlays
maps = {p.stem for p in (REPO / "data/maps/johto/r1").glob("*.asm")}
files = sorted((REPO / r1_story.STORY_DIR).glob("*.asm"))
check("story A's patch files exist", {p.stem for p in files} >= {"NewBarkTown", "ElmsLab", "MrPokemonsHouse", "CherrygroveCity", "SproutTower3F", "AzaleaTown", "SlowpokeWellB1F"},
      [p.stem for p in files])
check("every overlay names a map of region 1", all(p.stem in maps for p in files), [p.stem for p in files if p.stem not in maps])
alloc = json.loads((REPO / "data/johto/event_allocation.json").read_text())
named = set()
for p in files:
    named |= set(re.findall(r"\bEVENT_\w+", p.read_text()))
check("every event an overlay names is allocated (or is one GX defines)", all(e in alloc or re.search(rf"\b{e}\b", (REPO / "constants/event_constants.asm").read_text()) for e in named),
      [e for e in named if e not in alloc])
base = json.loads(subprocess.run(["git", "show", "c88e2dd6:data/johto/event_allocation.json"], cwd=REPO, capture_output=True, text=True, check=True).stdout)
check("the allocation is append only: every event of the base (c88e2dd6) keeps its bit", all(alloc.get(k) == v for k, v in base.items()),
      [k for k, v in base.items() if alloc.get(k) != v][:5])
check("the new events are past the base's bits' names: EVENT_NEW_BARK_ARRIVAL_GREETED is a new one", "EVENT_NEW_BARK_ARRIVAL_GREETED" in alloc and "EVENT_NEW_BARK_ARRIVAL_GREETED" not in base)

# ------------------------------------------------------------------ the rival's name
left = []
for f in (REPO / "data/maps/johto/r1").glob("*.asm"):
    for i, line in enumerate(f.read_text().splitlines(), 1):
        if "<RIVAL>" in line and not line.lstrip().startswith(";"):
            left.append(f"{f.name}:{i}")
check("no <RIVAL> is left in a converted map: the rival is SILVER (wRivalName is Kanto's)", not left, left[:5])
print("PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
