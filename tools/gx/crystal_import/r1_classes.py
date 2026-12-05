"""Lot 14t: Crystal's trainer classes as real GX classes (docs/johto-trainers.md).

12.4 mapped each Crystal class to the nearest GX class and appended its parties after the Kanto ones, which made the party numbers
depend on how many parties the Kanto class had. Now every Crystal class region 1 uses is a class of its own, appended after YELLOW
(`J_<CRYSTAL NAME>`, ids $32 and up, never inserted in the middle: saves store nothing by class, but the map objects and the ROM
tables index by it), with its own party list, so a party number is its position in a list this converter writes whole.

One table (SPEC) says what each class is; everything else is derived:
  - the picture is Crystal's own png (gfx/trainers/*.png, the Gen 2 art GX already uses): reused when a GX picture has the very same
    pixels (CAMPER is GX's JR_TRAINER_M picture), else written to gfx/johto_trainers/ and built like any other (.png -> .2bpp -> .pic)
    into the section "Johto Trainer Pics" (the pointer's bit 7 tells it from "Trainer Pics", which has no room left);
  - the palette is the two middle colours of Crystal's png palette (what its gbcpal tool does): an existing GX palette when the colours
    are the same, else a new PAL_J_* appended to the table; a class that is the Johto twin of a Kanto class keeps the Kanto palette;
  - the name is the official French one (pokecrystal-mobile-fra): a unique trainer (a leader, the Elite Four ...) by his own name,
    as GX names Brock "PIERRE"; the others by their class name;
  - the prize money, the AI routine, the move-choice layers: the Kanto twin's row when there is one, else derived from Crystal's
    attributes (data/trainers/attributes.asm) by the rules below;
  - the lists the engine keeps by class (smart send-out and switching, the gym-leader music range, female and evil encounter music,
    happiness) from the `kind`.
"""
import re
from pathlib import Path

from PIL import Image

GRAY = [255, 170, 85, 0]  # the four shades of a GX picture png, light to dark
PIC_FLAGS = (" | TRAINER_PIC_JOHTO_1", " - TRAINER_PIC_JOHTO_2")  # in the pointer table: "Johto Trainer Pics 1" has bit 7 set, "... 2" bit 6 clear

# kind: leader (a gym leader), e4 (Elite Four and Champion), boss (Red), rival (Silver), exec (the Rocket executives), grunt,
#       plain (nothing special). twin: the GX class this one is the Johto twin of (same role, same name, same AI and money).
#       png: Crystal's picture file; fr: the French name shown ("X veut se battre"); fem / evil: encounter music
# order = class id order (after YELLOW)
SPEC = [
    # key,           French name,      png stem,       twin,           kind,    flags
    ("FALKNER",      "ALBERT",         "falkner",      None,           "leader", ""),
    ("WHITNEY",      "BLANCHE",        "whitney",      None,           "leader", "f"),
    ("BUGSY",        "HECTOR",         "bugsy",        None,           "leader", ""),
    ("MORTY",        "MORTIMER",       "morty",        None,           "leader", ""),
    ("PRYCE",        "FREDO",          "pryce",        None,           "leader", ""),
    ("JASMINE",      "JASMINE",        "jasmine",      None,           "leader", "f"),
    ("CHUCK",        "CHUCK",          "chuck",        None,           "leader", ""),
    ("CLAIR",        "SANDRA",         "clair",        None,           "leader", "f"),
    ("WILL",         "CLEMENT",        "will",         None,           "e4",     ""),
    ("KOGA",         "KOGA",           "koga",         "KOGA",         "e4",     ""),
    ("BRUNO",        "ALDO",           "bruno",        "BRUNO",        "e4",     ""),
    ("KAREN",        "MARION",         "karen",        None,           "e4",     "f"),
    ("CHAMPION",     "PETER",          "champion",     "LANCE",        "e4",     ""),
    ("RIVAL1",       "SILVER",         "rival1",       None,           "rival",  ""),
    ("RED",          "GOLD",           "red",          None,           "boss",   ""),  # Lot 16b: GOLD, see GOLD_PIC
    ("GRUNTM",       "ROCKET",         "grunt_m",      "ROCKET",       "grunt",  "e"),
    ("GRUNTF",       "ROCKET",         "grunt_f",      "ROCKET",       "grunt",  "ef"),
    ("EXECUTIVEM",   "CAID",           "executive_m",  None,           "exec",   "e"),
    ("EXECUTIVEF",   "CAID",           "executive_f",  None,           "exec",   "ef"),
    ("BEAUTY",       "CANON",          "beauty",       "BEAUTY",       "plain",  "f"),
    ("BIRD_KEEPER",  "ORNITHOLOGUE",   "bird_keeper",  "BIRD_KEEPER",  "plain",  ""),
    ("BLACKBELT_T",  "KARATEKA",       "blackbelt_t",  "BLACKBELT",    "plain",  ""),
    ("BOARDER",      "SURFER",         "boarder",      None,           "plain",  ""),
    ("BUG_CATCHER",  "SCOUT",          "bug_catcher",  "BUG_CATCHER",  "plain",  ""),
    ("BURGLAR",      "PILLARD",        "burglar",      "BURGLAR",      "plain",  ""),
    ("CAMPER",       "CAMPEUR",        "camper",       "JR_TRAINER_M", "plain",  ""),
    ("COOLTRAINERF", "TOPDRESSEUR♀",   "cooltrainer_f", "COOLTRAINER_F", "plain", "fs"),
    ("COOLTRAINERM", "TOPDRESSEUR♂",   "cooltrainer_m", "COOLTRAINER_M", "plain", "s"),
    ("FIREBREATHER", "CRACHE-FEU",     "firebreather", None,           "plain",  ""),
    ("FISHER",       "PECHEUR",        "fisher",       "FISHER",       "plain",  ""),
    ("GENTLEMAN",    "GENTLEMAN",      "gentleman",    "GENTLEMAN",    "plain",  ""),
    ("HIKER",        "MONTAGNARD",     "hiker",        "HIKER",        "plain",  ""),
    ("JUGGLER",      "JONGLEUR",       "juggler",      "JUGGLER",      "plain",  ""),
    ("KIMONO_GIRL",  "KIMONO",         "kimono_girl",  None,           "plain",  "f"),
    ("LASS",         "FILLETTE",       "lass",         "LASS",         "plain",  "f"),
    ("MEDIUM",       "MEDIUM",         "medium",       None,           "plain",  "f"),
    ("MYSTICALMAN",  "EUSINE",         "mysticalman",  None,           "plain",  ""),
    ("OFFICER",      "OFFICIER",       "officer",      None,           "plain",  ""),
    ("PICNICKER",    "PIQUE-NIQUE",    "picnicker",    "JR_TRAINER_F", "plain",  "f"),
    ("POKEFANF",     "POKéFAN",        "pokefan_f",    None,           "plain",  "f"),
    ("POKEFANM",     "POKéFAN",        "pokefan_m",    None,           "plain",  ""),
    ("POKEMANIAC",   "POKéMANIAC",     "pokemaniac",   "POKEMANIAC",   "plain",  ""),
    ("PSYCHIC_T",    "KINESISTE",      "psychic_t",    "PSYCHIC_TR",   "plain",  ""),
    ("SAGE",         "SAGE",           "sage",         None,           "plain",  ""),
    ("SAILOR",       "MARIN",          "sailor",       "SAILOR",       "plain",  ""),
    ("SCHOOLBOY",    "ECOLIER",        "schoolboy",    None,           "plain",  ""),
    ("SCIENTIST",    "SCIENTIFIQUE",   "scientist",    "SCIENTIST",    "plain",  "e"),
    ("SKIER",        "SKIEUSE",        "skier",        None,           "plain",  "f"),
    ("SUPER_NERD",   "INTELLO",        "super_nerd",   "SUPER_NERD",   "plain",  ""),
    ("SWIMMERF",     "NAGEUSE",        "swimmer_f",    "SWIMMER",      "plain",  "f"),
    ("SWIMMERM",     "NAGEUR",         "swimmer_m",    "SWIMMER",      "plain",  ""),
    ("TWINS",        "JUMELLES",       "twins",        None,           "plain",  "f"),
    ("YOUNGSTER",    "GAMIN",          "youngster",    "YOUNGSTER",    "plain",  ""),
]
# Lot 16b (docs/johto-postgame.md): the roadmap puts GOLD, not Red, at the top of Mt. Silver. The class keeps Crystal's key (the scripts say
# R1CLASS_RED, its Red party stays addressable) but its picture is Crystal's player picture (gfx/player/chris.png: the Johto hero) and its
# palette a gold one (colours 1 and 2 as RGB555 triples, the way a Crystal png's palette is read below).
GOLD_PIC = {"key": "RED", "png": "player/chris", "mid": ((31, 24, 8), (22, 11, 3))}
CONST_OF = {"RIVAL1": "J_SILVER"}  # every other class is J_ + Crystal's name
# the kinds that get smart send-out / switching / rematch switching / the leader theme / the happiness penalty
SMART_SEND = ("leader", "e4", "boss", "rival", "exec")
SWITCH = ("e4", "boss")
SWITCH_REMATCH = ("leader",)
LEADER_THEME = ("leader", "e4")  # a contiguous run of ids: the music code tests a range
# Crystal's items -> the GX AI routine that uses the same kind of item (GX has Potion, Super, Hyper, Full Restore, Full Heal, X items)
ITEM_AI = [({"FULL_RESTORE"}, (1, "Rival3AI")), ({"MAX_POTION"}, (2, "LoreleiAI")), ({"HYPER_POTION"}, (1, "SabrinaAI")),
           ({"FULL_HEAL"}, (2, "BrockAI"))]  # the healing item first: a full heal alone is Brock's routine
MONEY_SCALE = 3.6  # Crystal's base reward x 3.6 ~ GX's table (Youngster 4 -> 14 (15), Beauty 22 -> 79 (70), a leader 25 -> 90 (99))


def cname(key):
    return CONST_OF.get(key, "J_" + key)


def camel(key):
    return "".join(p.capitalize() for p in re.split(r"_", key.lower()))


def parse_attributes(root):
    """Crystal class -> {items, base, flags, switch} from data/trainers/attributes.asm (entries follow the class constants)."""
    consts = re.findall(r"^\s*trainerclass (\w+)", (root / "constants/trainer_constants.asm").read_text(), re.M)
    t = (root / "data/trainers/attributes.asm").read_text()
    ents = re.findall(r"; ([^\n]*)\n\tdb ([^\n]*?) ; items\n\tdb (\d+) ; base reward\n\tdw ([^\n]*)\n\tdw ([^\n]*)", t)
    out = {}
    for cls, e in zip(consts[1:], ents):
        assert e[0].upper().replace(" ", "_") == cls.replace("POKEMON_PROF", "POKEMON_PROF"), (cls, e[0])
        out[cls] = {"items": {x.strip() for x in e[1].split(",")} - {"NO_ITEM"}, "base": int(e[2]),
                    "flags": {x.strip().replace("AI_", "") for x in e[3].split("|")}, "switch": e[4]}
    return out


def parse_gx_classes(root):
    """The rows of the Kanto side's tables by class constant (read from the files as committed, before the Johto includes)."""
    t = lambda p: (root / p).read_text()
    consts = re.findall(r"^\s*trainer_const (\w+)", t("constants/trainer_constants.asm"), re.M)
    consts = [c for c in consts if not c.startswith("J_")][1:]  # NOBODY is $00
    n = len(consts)
    ai = re.findall(r"^\tdbw (\d+), (\w+) ; (\w+)$", t("data/trainers/ai_pointers.asm"), re.M)
    mc = re.findall(r"^\tmove_choices\s*([\d, ]*?)\s*; (\w+)$", t("data/trainers/move_choices.asm"), re.M)
    money = re.findall(r"^\tpic_money (\w+),\s*(\d+)$", t("data/trainers/pic_pointers_money.asm"), re.M)
    pals = re.findall(r"^\tdb (PAL_\w+)", t("data/pokemon/palettes.asm").split("TrainerPalettes:")[1].split("assert_table_length")[0], re.M)[1:]
    rows = {}
    for i, c in enumerate(consts[:n]):
        if i >= len(ai):
            break
        rows[c] = {"ai": (int(ai[i][0]), ai[i][1]),
                   "choices": [int(x) for x in re.findall(r"\d", [m for m in mc if m[1] == c][0][0])],
                   "pic": money[i][0], "money": int(money[i][1]), "pal": pals[i]}
    return rows


def gx_pictures(root):
    """Pixels of every GX Gen 2 trainer picture -> its label (gfx/pics.asm, the GEN_2_GRAPHICS block)."""
    text = (root / "gfx/pics.asm").read_text().split("TrainerPics::", 1)[1].split("ENDC", 1)[0]
    out = {}
    for label, stem in re.findall(r'^(\w+)::\s+INCBIN "gfx/gstrainers/([^"]+)\.pic"', text, re.M):
        out[tuple(Image.open(root / f"gfx/gstrainers/{stem}.png").getdata())] = label
    return out


def gx_palettes(root):
    """(colour 1, colour 2) -> PAL_* of every palette of the SGB table that is not a pokered-gbc map palette."""
    out = {}
    text = (root / "data/sgb/sgb_palettes.asm").read_text()
    for m in re.finditer(r"RGB ([\d, ]+);\s*(PAL_\w+)", text):
        v = [int(x) for x in m.group(1).replace(" ", "").split(",")]
        if v[:3] == [31, 31, 31]:
            out.setdefault((tuple(v[3:6]), tuple(v[6:9])), m.group(2))
    return out


def derive_choices(c, kind):
    """Crystal's AI flags -> the GX move-choice layers (1 status, 2 setup, 3 types, 4 smart; docs/trainer-ai.md)."""
    f = c["flags"]
    if f == {"NO_AI"} or not f:
        return []
    if kind in ("leader", "e4", "boss", "rival", "exec"):
        return [1, 3, 4]
    out = [1] if "BASIC" in f else []
    if "SETUP" in f and "SMART" not in f:
        out.append(2)
    if f & {"TYPES", "SMART", "AGGRESSIVE", "OFFENSIVE"}:
        out.append(3)
    if "SMART" in f and f & {"CAUTIOUS", "RISKY"}:
        out.append(4)
    return out


def derive_ai(c, kind):
    if kind == "rival":
        return (1, "Rival2AI")
    if kind == "boss":
        return (1, "Rival3AI")
    for items, row in ITEM_AI:
        if items & c["items"]:
            return row
    if "OFTEN" in c["switch"]:
        return (3, "JugglerAI")  # the GX routine that switches the active mon: Crystal's SWITCH_OFTEN
    return (3, "GenericAI")


class Classes:
    """Every class, with every row of the tables, ready to be written."""

    def __init__(self, crystal_root, out):
        self.out = Path(out)
        self.cr = Path(crystal_root).expanduser()
        self.attr = parse_attributes(self.cr)
        self.gx = parse_gx_classes(self.out)
        self.pics = gx_pictures(self.out)
        self.pals = gx_palettes(self.out)
        self.new_pals = {}  # (c1, c2) -> PAL_J_*
        self.rows = []
        for key, fr, stem, twin, kind, flags in SPEC:
            self.rows.append(self.build(key, fr, stem, twin, kind, flags))

    def png(self, stem):
        return Image.open(self.cr / f"gfx/trainers/{stem}.png")

    def build(self, key, fr, stem, twin, kind, flags):
        c = self.attr[key]
        im = self.png(stem)
        if key == GOLD_PIC["key"]:  # an L-mode png whose grey levels are the shades themselves (light = 255)
            px = tuple(Image.open(self.cr / f"gfx/{GOLD_PIC['png']}.png").convert("L").getdata())
            mid = GOLD_PIC["mid"]
        else:
            px = tuple(GRAY[v] for v in im.getdata())
            pal = im.convert("RGB").palette if False else im.palette.palette
            mid = (tuple(pal[i] >> 3 for i in (3, 4, 5)), tuple(pal[i] >> 3 for i in (6, 7, 8)))
        label = self.pics.get(px)
        pic = (label, None) if label else ("J" + camel(key) + "Pic", (stem, px))
        tw = self.gx.get(twin) if twin else None
        if tw:
            palette = tw["pal"]
            money = tw["money"]
            ai = tw["ai"]
            choices = tw["choices"]
        else:
            palette = self.pals.get(mid) or self.new_pals.setdefault(mid, "PAL_J_" + key)
            money = 99 * 100 if kind in ("leader", "e4", "boss") else min(99, round(c["base"] * MONEY_SCALE)) * 100
            ai = derive_ai(c, kind)
            choices = derive_choices(c, kind)
        if kind in ("leader", "e4", "boss") and tw is None:
            money = 9900
        return {"key": key, "const": cname(key), "name": fr, "stem": stem, "twin": twin, "kind": kind, "flags": flags, "pic": pic,
                "pal": palette, "mid": mid, "money": money, "ai": ai, "choices": choices}

    # ---------------------------------------------------------------------------------------------------- emitters
    def write(self):
        o = self.out
        hdr = "; Generated by tools/gx/crystal_import/r1_trainers.py (Lot 14t, docs/johto-trainers.md). Do not edit."
        rows = self.rows
        w = lambda p, lines: (o / p).write_text("\n".join([hdr] + lines) + "\n")
        w("constants/johto_trainer_classes.asm",
          [f"\ttrainer_const {r['const']:<18} ; ${0x32 + i:02X} Crystal {r['key']}" for i, r in enumerate(rows)]
          + [f"DEF FIRST_JOHTO_CLASS EQU {rows[0]['const']}",
             "DEF FIRST_JOHTO_LEADER EQU " + next(r for r in rows if r["kind"] in LEADER_THEME)["const"],
             "DEF LAST_JOHTO_LEADER EQU " + [r for r in rows if r["kind"] in LEADER_THEME][-1]["const"]])
        w("data/trainers/johto_names.inc", [f'\tli "{r["name"]}"' for r in rows])
        new = [r["pic"][0] for r in rows if r["pic"][1]]
        part = {lab: (0 if k < (len(new) + 1) // 2 else 1) for k, lab in enumerate(new)}  # the two sections hold half the pictures each
        w("data/trainers/johto_pic_money.inc",
          [f"\tpic_money {r['pic'][0]}{PIC_FLAGS[part[r['pic'][0]]] if r['pic'][1] else ''}, {r['money']}" + f" ; {r['const']}" for r in rows])
        w("data/trainers/johto_ai_pointers.inc", [f"\tdbw {r['ai'][0]}, {r['ai'][1]} ; {r['const']}" for r in rows])
        w("data/trainers/johto_move_choices.inc",
          [f"\tmove_choices {', '.join(map(str, r['choices']))} ; {r['const']}".replace("choices  ;", "choices ;") for r in rows])
        w("data/trainers/johto_palettes.inc", [f"\tdb {r['pal']} ; {r['const']}" for r in rows])
        w("data/trainers/johto_party_pointers.inc", [f"\tdw {camel(r['key'])}JData" for r in rows])
        w("constants/johto_trainer_palettes.asm", [f"\tconst {n} ; Crystal's palette of {n[6:]}" for n in self.new_pals.values()])
        w("data/sgb/johto_trainer_palettes.asm",
          [f"\tRGB 31,31,31, {m[0][0]:02d},{m[0][1]:02d},{m[0][2]:02d}, {m[1][0]:02d},{m[1][1]:02d},{m[1][2]:02d}, 00,00,00 ; {n}"
           for m, n in self.new_pals.items()])
        # the pictures
        pics = [(r["pic"][0], r["pic"][1]) for r in rows if r["pic"][1]]
        (o / "gfx/johto_trainers").mkdir(exist_ok=True)
        for old in (o / "gfx/johto_trainers").glob("*.png"):
            old.unlink()  # (the .pic and .2bpp files the build makes are ignored by git and rebuilt)
        lines = []
        for k in (0, 1):
            lines += ["", f'SECTION "Johto Trainer Pics {k + 1}", ROMX', ""]
            lines += [f'{lab}:: INCBIN "gfx/johto_trainers/{st}.pic"' for lab, (st, _) in pics if part[lab] == k]
        w("gfx/johto_trainer_pics.asm", lines)
        for lab, (st, px) in pics:
            im = Image.new("L", (56, 56))
            im.putdata(list(px))
            im.save(o / f"gfx/johto_trainers/{st}.png")
        # engine lists
        def lst(pred):
            return [r["const"] for r in rows if pred(r)]
        w("data/trainers/johto_class_lists.inc",
          ["MACRO johto_smart_send_trainers"] + [f"\tdb {c}" for c in lst(lambda r: r["kind"] in SMART_SEND or "s" in r["flags"])] + ["ENDM",
           "MACRO johto_smart_switch_trainers"] + [f"\tdb {c}" for c in lst(lambda r: r["kind"] in SWITCH)] + ["ENDM",
           "MACRO johto_smart_switch_rematch_trainers"] + [f"\tdb {c}" for c in lst(lambda r: r["kind"] in SWITCH_REMATCH)] + ["ENDM",
           "MACRO johto_female_trainers"] + [f"\tdb {c}" for c in lst(lambda r: "f" in r["flags"])] + ["ENDM",
           "MACRO johto_evil_trainers"] + [f"\tdb {c}" for c in lst(lambda r: "e" in r["flags"])] + ["ENDM",
           "MACRO johto_happiness_leaders"] + [f"\tdb {c}" for c in lst(lambda r: r["kind"] in ("leader", "e4", "boss"))] + ["ENDM"])

    def by_key(self):
        return {r["key"]: r for r in self.rows}
