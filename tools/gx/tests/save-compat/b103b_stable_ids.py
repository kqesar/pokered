"""B10.3b: the ids that a SAVE stores keep their 9.0 value (docs/save-v5.md "Ids a save stores").

A save keeps toggles, event flags, picture ids of the map objects, map and music ids... BY INDEX. A build that moves one
of them (an entry inserted in the middle of a list) corrupts every save already written: the 10.3 review found 12 toggles
inserted in the middle of ToggleableObjectStates, which flipped 160 toggles of a 9.0 save (Zapdos and Moltres gone, Bill
broken, boulders and items flipped). This test compares the sources and the ROM with the build of the gx-9.0 tag
(link_tools.ref90_dir, or $GX_REF90_DIR):
  constants   every name that `constants/*.asm` of 9.0 defines with `const`, `trainer_const` or `map_const` has the same
              value now (toggles, events, sprites, items, moves, species, trainer classes, music, maps, ...), and an id
              that is new is a value no 9.0 name had (a free event bit, the next toggle, the next sprite...)
  toggles     the first NUM_TOGGLEABLE_OBJECTS(9.0) entries of ToggleableObjectStates are byte for byte 9.0's (map,
              object, default) and the entries after them name their map and sit at the index of their constant
  sprites     SpriteSheetPointerTable and SpritePaletteAssignments start with 9.0's rows (sheet length, palette), in order
  objects     the object_events of every map keep their sprite at their index (the CONTINUE of 10.2 compares picture ids
              and resets the NPCs to their ROM cells on a mismatch); the exceptions are listed here, with the reason
  tool        a 4-tile sprite is still decided by id (map_sprites.asm), the ids after the still ones walk"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO
import link_tools as L

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


OLD = L.ref90_dir()
if OLD is None:
    print("SKIP: the gx-9.0 tag cannot be built here")
    sys.exit(0)
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b103b_", dir=os.environ.get("GX_WORKDIR")))

# ------------------------------------------------------------------------------------------------ constants
CONST = re.compile(r"^\s*(?:const|trainer_const|map_const)\s+([A-Za-z_]\w*)", re.M)


def names_of(src):
    out = []
    for f in sorted((src / "constants").glob("*.asm")):
        out += CONST.findall(f.read_text())
    return list(dict.fromkeys(out))


def values(src, names):
    """Value of each of `names` that `src` defines (rgbasm resolves them, as GX.const does)."""
    asm = TMP / f"{src.name}_const.asm"
    asm.write_text('INCLUDE "includes.asm"\n' + "".join(
        f'IF DEF({n})\n\tPRINTLN "{n}=", {n}\nENDC\n' for n in names))
    out = subprocess.run(["rgbasm", "-I", str(src), "-o", str(TMP / f"{src.name}_const.o"), str(asm)],
                         capture_output=True, text=True, check=True).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


old_names = names_of(OLD)
# Lot 11.2 retired the OPP_* aliases (class + 200): the class ids themselves (trainer_const, in names_of) keep their values
now_names = names_of(REPO)
v_old = values(OLD, old_names)
v_now = values(REPO, list(dict.fromkeys(old_names + now_names + ["NUM_TOGGLEABLE_OBJECTS"])))
check("constants: 9.0 defines a few thousand ids", len(v_old) > 3000, len(v_old))
moved = {n: (v_old[n], v_now.get(n)) for n in v_old if v_now.get(n) != v_old[n]}
check("constants: every 9.0 id keeps its value", not moved, dict(list(moved.items())[:12]))
for prefix in ("TOGGLE_", "EVENT_", "SPRITE_", "MUSIC_"):
    n = [k for k in v_old if k.startswith(prefix)]
    check(f"constants: {len(n)} {prefix}* ids of 9.0 are the same", all(v_now.get(k) == v_old[k] for k in n))
# the 12.4 converter's placeholders (constants/johto_aliases.asm) are aliases of ids that exist (MUSIC_NEW_BARK_TOWN = MUSIC_CITIES1 in the
# release): they are not new ids
ALIASES = set(re.findall(r"^\s*DEF (\w+)", (REPO / "constants/johto_aliases.asm").read_text(), re.M))
for prefix in ("TOGGLE_", "EVENT_", "SPRITE_", "MUSIC_"):
    used = {v_old[k] for k in v_old if k.startswith(prefix)}
    new = {k: v_now[k] for k in v_now if k.startswith(prefix) and k not in v_old and k not in ALIASES}
    # a new event takes a bit no 9.0 name had; a new toggle or sprite is past the last 9.0 one
    clash = {k: v for k, v in new.items() if v in used}
    check(f"constants: the {len(new)} new {prefix}* ids take a value no 9.0 name had", not clash, clash)
for prefix in ("TOGGLE_", "SPRITE_"):
    top = max(int(v.lstrip("$"), 16) if v.startswith("$") else int(v) for k, v in v_old.items() if k.startswith(prefix))
    new = [int(v.lstrip("$"), 16) if v.startswith("$") else int(v) for k, v in v_now.items()
           if k.startswith(prefix) and k not in v_old]
    check(f"constants: every new {prefix}* id is after the last of 9.0 ({top:#x})", all(v > top for v in new), sorted(new))

# -------------------------------------------------------------------------------------------------- toggles
def sym(src):
    d = {}
    for line in open(src / "pokered.sym"):
        m = re.match(r"([0-9a-f]+):([0-9a-f]+) (\S+)", line)
        if m:
            d[m[3]] = (int(m[1], 16), int(m[2], 16))
    return d


def rom_at(src, syms, label, n):
    bank, addr = syms[label]
    off = bank * 0x4000 + (addr - 0x4000 if bank else addr)
    return (src / "pokered.gbc").read_bytes()[off:off + n]


s_old, s_now = sym(OLD), sym(REPO)
n_old = int(v_old["TOGGLE_ARTICUNO"].lstrip("$"), 16) + 1
check("toggles: 9.0 ends at TOGGLE_ARTICUNO", n_old == 0xE4, hex(n_old))
t_old = rom_at(OLD, s_old, "ToggleableObjectStates", 3 * n_old)
n_now = int(v_now["NUM_TOGGLEABLE_OBJECTS"].lstrip("$"), 16)
t_now = rom_at(REPO, s_now, "ToggleableObjectStates", 3 * n_now)
check("toggles: the first 9.0 entries (map, object, default) are the same bytes", t_now[:3 * n_old] == t_old,
      [i for i in range(n_old) if t_now[3 * i:3 * i + 3] != t_old[3 * i:3 * i + 3]][:8])
extra = [tuple(t_now[3 * i:3 * i + 3]) for i in range(n_old, len(t_now) // 3)]
# (the Yellow step appends 4 more: OFF but the old-rod house's uncle, who is ON: shown unless the clock says he is on the quay)
# Lot 16 (Johto in the release): the entries appended by 14a and 16a/16b are ON by design, "shown by default so a save of before needs no init": the Route 22
# hub's two guards (map 193, objects 2 and 3) and Jessie, James and Meowth in the Viridian gym (map 45, objects 12-14: hidden by the gym's own script until
# the pair settles in)
ON = {(0xA3, 1), (193, 2), (193, 3), (45, 12), (45, 13), (45, 14)}
check("toggles: the appended entries are all OFF (hidden at the start), but the uncle of the old-rod house (Yellow), the hub's two guards and the Viridian pair (ON by design)",
      extra and all(e[2] == 0x11 for e in extra if (e[0], e[1]) not in ON) and sorted(e[:2] for e in extra if e[2] == 0x15) == sorted(ON), extra)
src = (REPO / "constants/toggle_constants.asm").read_text()
check("toggles: the appended ids come after TOGGLE_ARTICUNO in the constants",
      src.index("FIRST_APPENDED_TOGGLE") > src.index("TOGGLE_ARTICUNO"))
flags = s_now["wToggleableObjectFlagsEnd"][1] - s_now["wToggleableObjectFlags"][1]
check("toggles: wToggleableObjectFlags holds every toggle", flags * 8 >= n_now, f"{flags} bytes for {n_now} toggles")

# ------------------------------------------------------------------------------------------------- sprites
def sprite_rows(src):
    rows = [m.groups() for m in re.finditer(r"overworld_sprite (\w+), (\d+)\s+; (\w+)", (src / "data/sprites/sprites.asm").read_text())]
    pal = (src / "color/sprites.asm").read_text()
    pal = pal[pal.index("SpritePaletteAssignments:"):]
    pal = re.findall(r"^\s*db (SPR_PAL_\w+)", pal.split("assert_table_length")[0], re.M)
    return rows, pal


r_old, p_old = sprite_rows(OLD)
r_now, p_now = sprite_rows(REPO)
check("sprites: the first rows of SpriteSheetPointerTable are 9.0's, in order", r_now[:len(r_old)] == r_old,
      [i for i in range(len(r_old)) if r_now[i] != r_old[i]][:5])
check("sprites: the first rows of SpritePaletteAssignments are 9.0's, in order", p_now[:len(p_old)] == p_old,
      [i for i in range(len(p_old)) if p_now[i] != p_old[i]][:5])
check("sprites: one row per sprite in both tables", len(r_now) == len(p_now) == len(r_old) + 4,  # Jessie, James, Meowth (10.3) and Yellow
      
      (len(r_old), len(r_now), len(p_now)))

# ------------------------------------------------------------------------------------------------- objects
OBJ = re.compile(r"^\s*object_event(?:_mon)?\s+\d+,\s*\d+,\s*(SPRITE_\w+)", re.M)
# map -> {object index (1 based): (9.0 sprite, now)}: the objects that CHANGE sprite, on purpose
CHANGED = {
    # 10.3: the two door grunts' slots take Jessie and James (hidden: they are toggles), the Lift Key grunt stays object 4
    "RocketHideoutB4F": {2: ("SPRITE_ROCKET", "SPRITE_JESSIE"), 3: ("SPRITE_ROCKET", "SPRITE_JAMES")},
}
bad = {}
for f in sorted((OLD / "data/maps/objects").glob("*.asm")):
    a = OBJ.findall(f.read_text())
    b = OBJ.findall((REPO / "data/maps/objects" / f.name).read_text()) if (REPO / "data/maps/objects" / f.name).exists() else None
    if b is None:
        bad[f.stem] = "gone"
        continue
    allowed = CHANGED.get(f.stem, {})
    for i, s in enumerate(a, 1):
        now = b[i - 1] if i <= len(b) else None
        if now != s and allowed.get(i) != (s, now):
            bad.setdefault(f.stem, []).append((i, s, now))
check("objects: every 9.0 object keeps its sprite at its index (but the listed ones)", not bad,
      dict(list(bad.items())[:6]))

# ---------------------------------------------------------------------------------------------------- code
code = (REPO / "engine/overworld/map_sprites.asm").read_text()
check("tool: the 4-tile test is by FIRST_STILL_SPRITE and NUM_STILL_SPRITES", "NUM_STILL_SPRITES" in code
      and "sub FIRST_STILL_SPRITE" in code)

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
