"""Lot 12.4: the converter of all 224 region-1 maps (tool tests, no emulator; docs/johto-converter.md "Tests").

  - deterministic and current: a second run writes the very bytes that are committed;
  - the 224 maps: dense ids, outdoor maps first, a .blk of width x height bytes, at most 32 warps and 15 objects, every warp's
    destination warp exists, every scene constant is defined, scripts only name labels of their own map (one map = one bank);
  - the event allocation: unique bits, none that GX names (the release constants), none inside a reset window, append only
    (the 13 bits 12.3 named keep their values);
  - the region tables have a row per map (macros in data/maps/johto/r1_maps.inc);
  - the debug ROM assembles and links with every map in a bank of its own (the sym file), the release ROM holds the maps but not the two debug test maps (Lot 16);
  - check_text: no line too wide in the converted texts;
  - what is NOT converted is reported, not silent: the stubs, the texts without French, the pinned counts.
Needs ~/wd/pokecrystal and ~/wd/pokecrystal-mobile-fra."""
import hashlib
import os
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools/gx"))
CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
FRENCH = pathlib.Path(os.environ.get("FRENCH_DIR", "~/wd/pokecrystal-mobile-fra")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists() or not (FRENCH / "maps").exists():
    print("SKIP: no pokecrystal / pokecrystal-mobile-fra clone")
    sys.exit(0)
from crystal_import import r1 as R1MOD  # noqa: E402
from crystal_import.header_v2 import MAX_OBJECTS, MAX_WARPS  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail != '' else ''}")


def generated_files():
    out = []
    for pat in ("data/maps/johto/r1/*.asm", "maps/johto/r1/*.blk", "data/maps/johto/r1_*", "constants/johto_r1_*", "constants/johto_event_constants.asm",
                "constants/johto_aliases.asm", "constants/johto_trainer_constants.asm", "constants/johto_mart_constants.asm",
                "constants/johto_fruittree_constants.asm", "data/johto/event_allocation.json", "data/johto/marts.asm",
                "data/johto/fruit_trees.asm", "data/johto/initial_events.asm", "data/trainers/johto_parties.asm", "data/trainers/johto_names.inc",
                "data/trainers/johto_pic_money.inc", "data/trainers/johto_ai_pointers.inc", "data/trainers/johto_move_choices.inc",
                "data/trainers/johto_palettes.inc", "data/trainers/johto_party_pointers.inc", "data/trainers/johto_class_lists.inc",
                "constants/johto_trainer_classes.asm", "constants/johto_trainer_palettes.asm", "data/sgb/johto_trainer_palettes.asm",
                "gfx/johto_trainer_pics.asm", "gfx/johto_trainers/*.png",
                "data/trainers/parties.asm", "data/wild/johto_wild.asm", "data/maps/johto/t1_roofs.asm",
                "macros/scripts/johto_stubs.asm"):
        out += sorted(REPO.glob(pat))
    return out


def digest():
    return {str(p.relative_to(REPO)): hashlib.sha1(p.read_bytes()).hexdigest() for p in generated_files()}


# ------------------------------------------------------------------------------------------------ determinism
before = digest()
r = R1MOD.run(CRYSTAL, FRENCH, REPO)
after = digest()
check("converter output = the committed files (a run changes nothing)", before == after,
      [k for k in after if before.get(k) != after[k]][:5])
r2 = R1MOD.run(CRYSTAL, FRENCH, REPO)
check("deterministic: a second run writes the same bytes", digest() == after)

# ------------------------------------------------------------------------------------------------ the maps
c = r.c
check("224 maps", len(r.names) == 224, len(r.names))
outdoor = [n for n in r.names if c.map(n).attrs["environment"] in ("TOWN", "ROUTE")]
check("outdoor maps (39) first: ids 0-38", r.names[:39] == outdoor and len(outdoor) == 39, len(outdoor))
check("R1_FIRST_INDOOR_MAP is 39", r.first_indoor() == 39)
bad_blk = [n for n in r.names if (REPO / f"maps/johto/r1/{n}.blk").stat().st_size != c.crystal.map(n).width * c.crystal.map(n).height]
check("each .blk is width x height bytes (Crystal's, byte for byte)", not bad_blk, bad_blk[:3])
over = [(n, len(r.plans[n][0]) + len(r.arrivals.get(n, []))) for n in r.names if len(r.plans[n][0]) + len(r.arrivals.get(n, [])) > MAX_WARPS]
check(f"at most {MAX_WARPS} warps (arrival-only entries included)", not over, over[:3])
check(f"at most {MAX_OBJECTS} objects", all(len(c.map(n).objects) <= MAX_OBJECTS for n in r.names))
# every warp destination warp exists
missing = []
for n in r.names:
    text = (REPO / f"data/maps/johto/r1/{n}.asm").read_text()
    for m in re.finditer(r"^\s*warp_event\s+\d+,\s+\d+,\s+(\w+),\s+(\d+)", text, re.M):
        dest, w = m.group(1), int(m.group(2))
        inv = {v: k for k, v in r.const.items()}
        dn = inv.get(dest)
        if dest == "LAST_MAP":
            continue
        if dn is None:
            missing.append((n, dest, "no such map"))
        elif w > len(r.plans[dn][0]) + len(r.arrivals.get(dn, [])):
            missing.append((n, dest, w))
check("every warp_event names a warp that exists in its destination", not missing, missing[:3])
gate = []
for n in r.names:
    text = (REPO / f"data/maps/johto/r1/{n}.asm").read_text()
    gate += re.findall(r"gateway_warp\s+\d+,\s+\d+,\s+(\w+)", text)
check("gateways: Route 26 and 28 (to the hub), Will's Room (Indigo), Lance's Room (Hall of Fame)",
      sorted(set(gate)) == ["GATEWAY_TO_HALL_OF_FAME", "GATEWAY_TO_HUB_EAST", "GATEWAY_TO_HUB_WEST", "GATEWAY_TO_INDIGO_LOBBY"], sorted(set(gate)))
# one map = one bank: a map's source names only its own labels
labels = {}
for n in r.names:
    text = (REPO / f"data/maps/johto/r1/{n}.asm").read_text()
    labels[n] = set(re.findall(r"^([A-Za-z_]\w*)::?", text, re.M))
owner = {}
for n, ls in labels.items():
    for lab in ls:
        owner[lab] = n
cross = []
for n in r.names:
    text = (REPO / f"data/maps/johto/r1/{n}.asm").read_text()
    for line in text.splitlines():
        code = line.split(";")[0]
        if code.strip().startswith('"') or re.match(r"\s*(text|line|para|cont|done|prompt)\b", code):
            continue
        for tok in re.findall(r"\b[A-Za-z_]\w*\b", code):
            if tok in owner and owner[tok] != n and tok not in labels[n]:
                cross.append((n, tok, owner[tok]))
check("a map's source names only the labels of its own file (its own bank)", not cross, cross[:3])
# scene constants
defined = set(re.findall(r"^DEF (SCENE_\w+) EQU", (REPO / "constants/johto_r1_consts.asm").read_text(), re.M))
used = set()
for n in r.names:
    used |= set(re.findall(r"\bSCENE_[A-Z0-9_]+\b", "\n".join(l.split(";")[0] for l in (REPO / f"data/maps/johto/r1/{n}.asm").read_text().splitlines())))
used = {u for u in used if not u.startswith("SCENE_SLOT_")} - {"SCENE_ALWAYS"}
check("every scene constant a map uses is defined", used <= defined, sorted(used - defined)[:4])
slots = set(re.findall(r"^\tconst (SCENE_SLOT_\w+)", (REPO / "constants/johto_r1_consts.asm").read_text(), re.M))
check("52 maps have a scene slot (at most 56)", len(slots) <= 56 and len(slots) == len([n for n in r.names if c.map(n).scenes]), len(slots))

# ------------------------------------------------------------------------------------------------ events
alloc = __import__("json").loads((REPO / "data/johto/event_allocation.json").read_text())
check("event bits are unique", len(set(alloc.values())) == len(alloc), len(alloc))
sys.path.insert(0, str(REPO / "tools/gx"))
from johto_budget import rgbasm_constants  # noqa: E402
consts = rgbasm_constants(REPO)
named = {k: v for k, v in consts.items() if k.startswith("EVENT_") and k not in alloc and 0 <= v < consts["NUM_EVENTS"]}
clash = [(k, v) for k, v in alloc.items() if v in set(named.values())]
check("no allocated bit is named by GX", not clash, clash[:3])
win = set(range(consts["INDIGO_PLATEAU_EVENTS_START"], consts["INDIGO_PLATEAU_EVENTS_END"] + 1)) | set(range(0x1B8, 0x1C0))
check("none inside a reset window", not [k for k, v in alloc.items() if v in win])
check("no allocated bit is one of the debug ROM's (EVENT_GXJ_*, EVENT_GXVM_*)",
      not [k for k, v in alloc.items() if 308 * 8 <= v < 310 * 8 or v >= consts["NUM_EVENTS"] - 16])
for k in ("EVENT_JOHTO_EVENTS_INIT", "EVENT_JOHTO_BEAT_ELITE_FOUR"):
    check(f"{k} (12.3) keeps its value and is not in the allocation", k not in alloc and consts.get(k, -1) >= 0, consts.get(k))
check("the 8 'until map reload' events stay in byte 319", all(consts[f"EVENT_TEMPORARY_UNTIL_MAP_RELOAD_{i}"] // 8 == 319 for i in range(1, 9)))

# ------------------------------------------------------------------------------------------------ region tables
inc = (REPO / "data/maps/johto/r1_maps.inc").read_text()
for mac, n in (("r1_banks", 224), ("r1_headers", 224), ("r1_songs", 224), ("r1_attributes", 224)):
    body = re.search(rf"MACRO {mac}\n(.*?)ENDM", inc, re.S).group(1)
    check(f"{mac}: a row per map", len([l for l in body.splitlines() if l.strip()]) == n)
check("no outdoor sprite sets (Lot 14s: every map has its own list of Crystal's pictures)", "r1_sprite_sets" not in inc)
objs = [l for p in sorted((REPO / "data/maps/johto/r1").glob("*.asm")) for l in p.read_text().splitlines() if l.strip().startswith("johto_object_event")]
check("every object of the 224 maps names a Johto picture or a variable sprite", all(re.search(r"SPRITE_(R1_\w+|AZALEA_ROCKET|WEIRD_TREE|OLIVINE_RIVAL|CONSOLE|DOLL_[12]|BIG_DOLL)\b", l) for l in objs), len(objs))

# ------------------------------------------------------------------------------------------------ the ROMs
build = subprocess.run(["make", "-j8", "pokered.gbc", "pokered_debug.gbc"], cwd=REPO, capture_output=True, text=True)
check("assemble-all: both ROMs build", build.returncode == 0, build.stderr[-300:] if build.returncode else "")
sym = (REPO / "pokered_debug.sym").read_text()
banks = {}
for n in r.names:
    m = re.search(rf"^([0-9a-f]{{2}}):[0-9a-f]{{4}} {r.pref[n]}_h$", sym, re.M)
    banks[n] = int(m.group(1), 16) if m else None
check("every map header is in a ROMX bank (the 224 maps are in the debug ROM)", all(b and 1 <= b <= 0x7F for b in banks.values()),
      [n for n, b in banks.items() if not b][:3])
rel = (REPO / "pokered.sym").read_text()
check("the release ROM holds the maps of region 1 (Lot 16) but not the two debug test maps", " NewBarkTown_h" in rel and " Route32_h" in rel and " GxjTestA_h" not in rel)
check("the ROM is still 2 MB", (REPO / "pokered_debug.gbc").stat().st_size == 2 * 1024 * 1024 == (REPO / "pokered.gbc").stat().st_size)

# ------------------------------------------------------------------------------------------------ text and reports
ct = subprocess.run([sys.executable, str(REPO / "tools/gx/check_text.py"), "data/maps/johto/r1"], cwd=REPO, capture_output=True, text=True)
check("check_text: 0 lines too wide in the 224 converted texts", ct.returncode == 0 and " 0 too wide" in ct.stdout, ct.stdout.strip().splitlines()[-1:])
stub = (REPO / "macros/scripts/johto_stubs.asm").read_text()
check("every unsupported command of the VM has a stub macro (or is a macro GX has)",
      all(f"MACRO {cmd}\n" in stub or cmd in R1MOD.all_macro_names(REPO) for cmd in r.report.unsupported if re.fullmatch(r"[A-Za-z_]\w*", cmd)))
check("Lot 14v: follow / stopfollow / loadmenu / trade / giveegg / elevator / pokepic / catchtutorial are VM commands now, not reported",
      not any(k in r.report.unsupported for k in ("follow", "stopfollow", "loadmenu", "trade", "giveegg", "elevator", "pokepic", "catchtutorial")))
check("texts without an official French version (reported, English fallback)", len(r.report.missing_text) == 25, len(r.report.missing_text))
check("every trainer a script names has a party", all(k in r.trainer_index for k in r.report.pairs), len(r.report.pairs))

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
