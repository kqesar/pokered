"""Yellow's data and ids (docs/yellow.md): what a save stores keeps its 10.0 value, and every table has its row.

  ids        against the gx-10.0 build: every constant of 10.0 (toggles, events, sprites, trainer classes, palettes, maps,
             music, items, moves, species...) has the same value; each new TOGGLE_ / EVENT_ / SPRITE_ / trainer class /
             palette is past the last of 10.0; the object lists of every 10.0 map start with the same sprites (the new
             objects are appended); the toggle table starts with 10.0's bytes, and the sprite and palette tables too
  new ids    4 toggles ($F0-$F3, FIRST_YELLOW_TOGGLE) with their own init event, 7 events after the last 10.0 flag, SPRITE_YELLOW
             $52, the class YELLOW $31, PAL_STRAW_HAT, SPRITESET_VERMILION_CITY ($0C); the old sprite sets are unchanged but
             the Indigo one (a slot nobody used)
  tables     every per-class table has its row (name JAUNE, AI, move choices, picture and prize, palette, party)
  party      6 Pokémon, levels 55-60, the manga team (Butterfree, Raticate, Omastar, Golem, Dodrio, Pikachu last), an item
             and a nature each, four moves each, every move legal for the species (its learnset, its pre-evolutions' or its
             TM / HM list)
  graphics   the committed PNGs are what tools/gx/gen_yellow_gfx.py draws, 56x56 and 16x96, four shades; the palette is
             yellow (hue of both colours between 30 and 60 degrees)
  texts      check_text: no line too wide; the credits name the manga's authors in the README and in the release credits"""
import colorsys
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import link_tools as L
import trainer_tools as T
from PIL import Image

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def read(path, root=REPO):
    return (root / path).read_text()


def num(v):
    return int(v[1:], 16) if v.startswith("$") else int(v)


# ------------------------------------------------------------------------------------------------ ids against 10.0
OLD = L.ref100_dir()
TMP = pathlib.Path(tempfile.mkdtemp(prefix="byel_data_", dir=os.environ.get("GX_WORKDIR")))
if OLD is None:
    print("SKIP the ids against 10.0: the gx-10.0 tag cannot be built here")
else:
    CONST = re.compile(r"^\s*(?:const|trainer_const|map_const)\s+([A-Za-z_]\w*)", re.M)

    def names_of(src):
        out = []
        for f in sorted((src / "constants").glob("*.asm")):
            out += CONST.findall(f.read_text())
        return list(dict.fromkeys(out))

    def values(src, names):
        asm = TMP / f"{src.name}_const.asm"
        asm.write_text('INCLUDE "includes.asm"\n' + "".join(f'IF DEF({n})\n\tPRINTLN "{n}=", {n}\nENDC\n' for n in names))
        out = subprocess.run(["rgbasm", "-I", str(src), "-o", str(TMP / f"{src.name}_const.o"), str(asm)],
                             capture_output=True, text=True, check=True).stdout
        return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)

    old_names, now_names = names_of(OLD), names_of(REPO)
    v_old = values(OLD, old_names)
    v_now = values(REPO, list(dict.fromkeys(old_names + now_names + ["NUM_TOGGLEABLE_OBJECTS", "FIRST_YELLOW_TOGGLE"])))
    check("ids: 10.0 defines a few thousand constants", len(v_old) > 3000, len(v_old))
    moved = {n: (v_old[n], v_now.get(n)) for n in v_old if v_now.get(n) != v_old[n]}
    check("ids: every constant of 10.0 keeps its value", not moved, dict(list(moved.items())[:12]))
    # constants of the Johto lane (12.3: the object palettes, the Johto events) are not Yellow's: they follow Yellow's in the files
    JOHTO = ("PAL_NPC_", "EVENT_JOHTO_")
    for prefix in ("TOGGLE_", "EVENT_", "SPRITE_", "PAL_", "MUSIC_"):
        used = {num(v_old[k]) for k in v_old if k.startswith(prefix)}
        new = {k: num(v_now[k]) for k in v_now if k.startswith(prefix) and k not in v_old and not k.startswith(JOHTO)}
        clash = {k: v for k, v in new.items() if v in used}
        check(f"ids: the {len(new)} new {prefix}* constants take a value no 10.0 name had", not clash, clash)
    for prefix in ("TOGGLE_", "SPRITE_"):
        top = max(num(v) for k, v in v_old.items() if k.startswith(prefix) and not k.startswith("TOGGLE_NUM"))
        new = [num(v) for k, v in v_now.items() if k.startswith(prefix) and k not in v_old]
        check(f"ids: every new {prefix}* is after the last of 10.0 ({top:#x})", all(v > top for v in new), sorted(new))
    top_ev = max(num(v) for k, v in v_old.items() if k.startswith("EVENT_"))
    new_ev = {k: num(v) for k, v in v_now.items() if k.startswith("EVENT_") and k not in v_old and not k.startswith(JOHTO)}
    check("ids: the 7 new events follow the last of 10.0", len(new_ev) == 7 and all(v > top_ev for v in new_ev.values()), (top_ev, new_ev))
    check("ids: the new class YELLOW is $31, after JESSIE_JAMES ($30)", num(v_now["YELLOW"]) == 0x31 and num(v_old["JESSIE_JAMES"]) == 0x30)
    check("ids: SPRITE_YELLOW is $52, after SPRITE_MEOWTH", num(v_now["SPRITE_YELLOW"]) == 0x52 and num(v_old["SPRITE_MEOWTH"]) == 0x51)
    check("ids: the 4 toggles are $F0-$F3 (and NUM_TOGGLEABLE_OBJECTS $F9 since Johto's five, 14a-16a, follow them)",
          num(v_now["FIRST_YELLOW_TOGGLE"]) == 0xF0 and num(v_now["NUM_TOGGLEABLE_OBJECTS"]) == 0xF9, (v_now["FIRST_YELLOW_TOGGLE"], v_now["NUM_TOGGLEABLE_OBJECTS"]))

    def syms(src):
        d = {}
        for line in open(src / "pokered.sym"):
            m = re.match(r"([0-9a-f]+):([0-9a-f]+) (\S+)", line)
            if m:
                d[m[3]] = (int(m[1], 16), int(m[2], 16))
        return d

    def rom_at(src, table, label, n):
        bank, addr = table[label]
        off = bank * 0x4000 + (addr - 0x4000 if bank else addr)
        return (src / "pokered.gbc").read_bytes()[off:off + n]

    s_old, s_now = syms(OLD), syms(REPO)
    n_old = 0xF0  # 10.0: NUM_TOGGLEABLE_OBJECTS (a DEF, not a const)
    t_old = rom_at(OLD, s_old, "ToggleableObjectStates", 3 * n_old)
    t_now = rom_at(REPO, s_now, "ToggleableObjectStates", 3 * 0xF4)
    check("toggles: the 10.0 entries (map, object, default) are the same bytes", t_now[:3 * n_old] == t_old,
          [i for i in range(n_old) if t_now[3 * i:3 * i + 3] != t_old[3 * i:3 * i + 3]][:8])
    extra = [tuple(t_now[3 * i:3 * i + 3]) for i in range(n_old, 0xF4)]
    check("toggles: the 4 new entries: Yellow and the quay uncle OFF, the house uncle ON, Yellow at the Plateau OFF",
          [e[2] for e in extra] == [0x11, 0x11, 0x15, 0x11], extra)
    toggles_src = read("constants/toggle_constants.asm")
    check("toggles: FIRST_YELLOW_TOGGLE follows TOGGLE_SILPH_CO_11F_MEOWTH", toggles_src.index("FIRST_YELLOW_TOGGLE") > toggles_src.index("TOGGLE_SILPH_CO_11F_MEOWTH"))

    # sprites: the rows of 10.0 first, then Yellow's
    def rows(src):
        r = [m.groups() for m in re.finditer(r"overworld_sprite (\w+), (\d+)\s+; (\w+)", read("data/sprites/sprites.asm", src))]
        pal = read("color/sprites.asm", src)
        pal = pal[pal.index("SpritePaletteAssignments:"):]
        return r, re.findall(r"^\s*db (SPR_PAL_\w+)", pal.split("assert_table_length")[0], re.M)

    (r_old, p_old), (r_now, p_now) = rows(OLD), rows(REPO)
    check("sprites: the rows of SpriteSheetPointerTable and SpritePaletteAssignments of 10.0 come first, in order",
          r_now[:len(r_old)] == r_old and p_now[:len(p_old)] == p_old)
    check("sprites: one more row in each: YELLOW, 12 tiles, green",
          len(r_now) == len(p_now) == len(r_old) + 1 and r_now[-1][1:] == ("12", "SPRITE_YELLOW") and p_now[-1] == "SPR_PAL_GREEN", (r_now[-1], p_now[-1]))
    OBJ = re.compile(r"^\s*object_event(?:_mon)?\s+\d+,\s*\d+,\s*(SPRITE_\w+)", re.M)
    bad = {}
    for f in sorted((OLD / "data/maps/objects").glob("*.asm")):
        a, b = OBJ.findall(f.read_text()), OBJ.findall(read(f"data/maps/objects/{f.name}"))
        if b[:len(a)] != a:
            bad[f.stem] = (a, b)
    check("objects: the object list of every 10.0 map starts with the same sprites (the new objects are appended)", not bad, list(bad)[:6])
    changed = [f.stem for f in sorted((OLD / "data/maps/objects").glob("*.asm"))
               if OBJ.findall(f.read_text()) != OBJ.findall(read(f"data/maps/objects/{f.name}"))]
    check("objects: only Viridian Forest, Vermilion City and the Indigo Plateau got objects (the Viridian gym too since Lot 16a: the pair's lair, debug ROM)", changed in (["IndigoPlateau", "VermilionCity", "ViridianForest"], ["IndigoPlateau", "VermilionCity", "ViridianForest", "ViridianGym"]), changed)

    # sprite sets: the old ones are byte for byte, but the Indigo slot
    def sets(src):
        text = read("data/maps/sprite_sets.asm", src).split("\nSpriteSets:")[1]
        return {m[0]: re.findall(r"db (SPRITE_\w+)", m[1]) for m in re.findall(r"; (SPRITESET_\w+)[^\n]*\n((?:\tdb [^\n]*\n)+)", text)}

    s_o, s_n = sets(OLD), sets(REPO)
    diff = {k: (s_o[k], s_n[k]) for k in s_o if s_o[k] != s_n[k]}
    check("sprite sets: 10.0's are unchanged but Indigo's (YOUNGSTER, which nothing there used, became YELLOW)",
          list(diff) == ["SPRITESET_INDIGO"] and diff["SPRITESET_INDIGO"][0][0] == "SPRITE_YOUNGSTER" and diff["SPRITESET_INDIGO"][1][0] == "SPRITE_YELLOW", diff)
    new_sets = [k for k in s_n if k not in s_o]
    check("sprite sets: SPRITESET_VERMILION_CITY is new, with Yellow and her uncle", len(new_sets) == 1 and "SPRITE_YELLOW" in s_n[new_sets[0]]
          and "SPRITE_FISHING_GURU" in s_n[new_sets[0]], new_sets)

# every sprite of the objects of the maps whose set changed is in their set
sets_now = {}
txt = read("data/maps/sprite_sets.asm")
for m in re.findall(r"; (SPRITESET_\w+)[^\n]*\n((?:\tdb [^\n]*\n)+)", txt.split("\nSpriteSets:")[1]):
    sets_now[m[0]] = re.findall(r"db (SPRITE_\w+)", m[1])
maps = {m[1]: m[0] for m in re.findall(r"db (SPRITESET_\w+)\s*; (\w+)", txt.split("SplitMapSpriteSets:")[0])}
for mp, st in (("INDIGO_PLATEAU", "SPRITESET_INDIGO"), ("ROUTE_23", "SPRITESET_INDIGO"), ("VERMILION_CITY", "SPRITESET_VERMILION_CITY")):
    cam = "".join(w.capitalize() for w in mp.split("_"))
    used = set(re.findall(r"object_event\s+\d+,\s*\d+,\s*(SPRITE_\w+)", read(f"data/maps/objects/{cam}.asm")))
    check(f"sprite sets: {mp} uses {st} and every sprite of its objects is in it", maps.get(mp) == st and used <= set(sets_now[st]),
          (maps.get(mp), used - set(sets_now[st])))

# ------------------------------------------------------------------------------------------------ the class tables
gx = GX("byel_data", video=False, feature="yellow")
gx.boot_debug()
C = gx.const
names = re.findall(r'li "([^"]*)"', read("data/trainers/names.asm"))
check("tables: the Kanto tables end with YELLOW ($31, 49 names, the last JAUNE); the Johto classes follow from $32 (14t)", C("YELLOW") == 0x31 and C("FIRST_JOHTO_CLASS") == 0x32 and len(names) == 49 and names[-1] == "JAUNE", (C("YELLOW"), names[-3:]))
pal = re.findall(r"db (PAL_\w+)", read("data/pokemon/palettes.asm").split("TrainerPalettes:")[1].split("assert_table_length")[0])
check("tables: TrainerPalettes has one row per class, YELLOW's is PAL_STRAW_HAT", len(pal) == 50 and pal[-1] == "PAL_STRAW_HAT", pal[-2:])
ai = re.findall(r"dbw \d+, (\w+) ; (\w+)", read("data/trainers/ai_pointers.asm"))
check("tables: the AI table ends with YELLOW", len(ai) == 49 and ai[-1][1] == "YELLOW", ai[-1])
mc = re.findall(r"move_choices ([\d, ]+?)\s*; (\w+)", read("data/trainers/move_choices.asm"))
check("tables: the move-choice table ends with YELLOW, with the smart layer", len(mc) == 49 and mc[-1] == ("1, 3, 4", "YELLOW"), mc[-1])
pics = re.findall(r"pic_money (\w+),\s*(\d+)", read("data/trainers/pic_pointers_money.asm"))
check("tables: the picture table ends with YellowPic, 7000", len(pics) == 49 and pics[-1] == ("YellowPic", "7000"), pics[-1])
parties = T.parse_parties(read("data/trainers/parties.asm"))
mine = [p for p in parties if p["cls"] == "YELLOW"]
check("tables: party 1 of the class YELLOW is the Kanto one (the debug ROM adds her last fight, party 2: Lot 16b)", len(mine) in (1, 2) and mine[0]["no"] == 1, [(p["cls"], p["no"]) for p in mine])
check("tables: a name pointer for every class", read("data/trainers/name_pointers.asm").count("\tdw wTrainerName\n") + read("data/trainers/name_pointers.asm").count("\tdw .") == 49)

# ------------------------------------------------------------------------------------------------ the party
P = mine[0]
mons = P["mons"]
check("party: 6 Pokémon at 55-60, Chuchu (Pikachu) last at 60", len(mons) == 6 and all(55 <= m["level"] <= 60 for m in mons)
      and mons[-1]["species"] == "PIKACHU" and mons[-1]["level"] == 60, [(m["species"], m["level"]) for m in mons])
check("party: the team of the manga", sorted(m["species"] for m in mons) == sorted(["BUTTERFREE", "RATICATE", "OMASTAR", "GOLEM", "DODRIO", "PIKACHU"]))
check("party: flags PARTY_MOVES | PARTY_ITEM | PARTY_NATURE, an item, a nature and four moves each",
      {"PARTY_MOVES", "PARTY_ITEM", "PARTY_NATURE"} <= P["flags"] and all(m["item"] and m["nature"] and len(m["moves"]) == 4 and all(m["moves"]) for m in mons))
check("party: the items and natures are constants of the game", all(C(m["item"]) > 0 and C(m["nature"]) >= 0 for m in mons))

evo = read("data/pokemon/evos_moves.asm")
blocks = {m[0]: m[1] for m in re.findall(r"^(\w+)EvosMoves:\n(.*?)(?=^\w+EvosMoves:|\Z)", evo, re.M | re.S)}


def label(sp):
    return sp.title().replace("_", "")


def learnset(sp):
    return set(re.findall(r"^\tdb \d+, ([A-Z_0-9]+)$", blocks[label(sp)], re.M))


def pre(sp):
    return [s for s in blocks if f"evo_species {sp}" in blocks[s]]  # labels in CamelCase


def chain(sp):
    out, todo = set(), [label(sp)]
    while todo:
        lab = todo.pop()
        if lab in out:
            continue
        out.add(lab)
        todo += [s for s in blocks if re.search(rf"evo_species {lab.upper()}\b", blocks[s])]
    return out


def legal(sp, mv):
    labs = chain(sp)
    moves = set()
    for lab in labs:
        moves |= set(re.findall(r"^\tdb \d+, ([A-Z_0-9]+)$", blocks[lab], re.M))
    tm = read(f"data/pokemon/base_stats/{sp.lower()}.asm")
    tm = set(re.findall(r"[A-Z_0-9]+", tm.split("tmhm")[1].split("; end")[0].split("\n\n")[0])) if "tmhm" in tm else set()
    return mv in moves or mv in tm


illegal = [(m["species"], mv) for m in mons for mv in m["moves"] if not legal(m["species"], mv)]
check("party: every move is legal for its species (learnset of the line, TM or HM)", not illegal, illegal)

# ------------------------------------------------------------------------------------------------ graphics
sys.path.insert(0, str(REPO / "tools/gx"))
import gen_yellow_gfx as G
G.main(TMP / "gen")
for rel, size in (("gfx/trainers/yellow.png", (56, 56)), ("gfx/sprites/yellow.png", (16, 96))):
    now, committed = Image.open(TMP / "gen" / rel).convert("L"), Image.open(REPO / rel).convert("L")
    check(f"graphics: {rel} is {size[0]}x{size[1]}, four shades, and is what gen_yellow_gfx.py draws",
          committed.size == size and set(committed.getdata()) <= {0, 85, 170, 255} and list(now.getdata()) == list(committed.getdata()), committed.size)
pic = Image.open(REPO / "gfx/trainers/yellow.png").convert("L")
bug = Image.open(REPO / "gfx/gstrainers/bugcatcher.png").convert("L")
check("graphics: the picture is her own (not the bug catcher's)", list(pic.getdata()) != list(bug.getdata()) and len(set(pic.getdata())) == 4)


row = [l for l in read("data/sgb/sgb_palettes.asm").splitlines() if "PAL_STRAW_HAT" in l][0]
vals = [int(x) for x in re.findall(r"RGB ([\d, ]+);", row)[0].replace(" ", "").split(",")]
c1, c2 = vals[3:6], vals[6:9]
hue = [colorsys.rgb_to_hsv(*(x / 31 for x in c))[0] * 360 for c in (c1, c2)]
check("graphics: PAL_STRAW_HAT is yellow: both colours have a hue of 30-60 degrees", all(30 <= h <= 60 for h in hue), hue)

# ------------------------------------------------------------------------------------------------ texts and credits
ct = subprocess.run([sys.executable, str(REPO / "tools/gx/check_text.py")], capture_output=True, text=True)
check("texts: check_text finds no line too wide", ct.returncode == 0 and "0 too wide" in ct.stdout and "yellow.asm" not in ct.stdout, ct.stdout[-200:])
readme, release = read("README.md"), read("tools/gx/release/make_release.py")
check("credits: README and the release credits name the manga's authors", all("Kusaka" in t and "Mato" in t for t in (readme, release)))
check("credits: README names the sprite and picture sources", "pret/pokered" in readme and "Yellow" in readme)
check("docs: docs/yellow.md exists", (REPO / "docs/yellow.md").exists())
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
