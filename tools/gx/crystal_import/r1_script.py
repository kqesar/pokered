"""Lot 12.4: the rules that turn the blocks of a pokecrystal map (scripts, texts, movements, data) into GX source.

The VM's macros keep Crystal's names and argument order (macros/scripts/gx_script.asm), so a script is copied line by line;
this module is the list of lines that change. Everything that cannot be converted is reported (`Report`), never dropped:
a command the VM lacks stays in the source as its own name, and macros/scripts/johto_stubs.asm (generated) gives it a no-op
byte, so a map still runs and `docs/johto-converter.md` lists what each unsupported command was.
"""
import re
from collections import Counter, defaultdict

from .scripts import COMMENT

EVENT_RENAMES = {"EVENT_BEAT_ELITE_FOUR": "EVENT_JOHTO_BEAT_ELITE_FOUR", "EVENT_GOT_BICYCLE": "EVENT_JOHTO_GOT_BICYCLE",
                 "EVENT_GOT_ITEMFINDER": "EVENT_JOHTO_GOT_ITEMFINDER", "EVENT_MET_BILL": "EVENT_JOHTO_MET_BILL"}

# movement commands the VM's five macros do not have, written with the ones it has (jumps are one plain step, docs/script-vm.md)
MOVEMENT_REWRITE = {
    "jump_step": "step", "slow_jump_step": "slow_step", "fast_jump_step": "big_step", "run_step": "big_step",
    "turn_step": "turn_head", "slow_slide_step": "slow_step", "fast_slide_step": "big_step", "slide_step": "step",
    "step_bump": "turn_head", "jump_step_far": "step", "fast_jump_step": "big_step",
}
MOVEMENT_DROP = {"fix_facing", "remove_fixed_facing", "step_sleep", "step_wait", "set_sliding", "remove_sliding", "show_object",
                 "hide_object", "tree_shake", "teleport_from", "teleport_to", "skyfall", "return_dig", "step_dig",
                 "rock_smash", "fish_got_bite", "fish_cast_rod", "step_resume", "turn_waterfall", "step_loop",
                 "step_end_ram", "movement_loop", "slow_step_wait", "turn_head_wait", "run_step_wait", "jump_step_wait",
                 "teleport_to_far", "step_wait_far", "turn_away", "turn_in", "skyfall_top"}


# `special` routines of features GX has not got (docs/script-vm.md "Lot 14v", "Parked"): SPECIAL_PARKED does nothing and the var says 0.
# Phone, radio, mobile and Pokegear belong here by decision; the rest waits for its feature (Lots 15-16) or is out.
PARKED_SPECIALS = {
    # Bug-Catching Contest
    "ContestDropOffMons", "GiveParkBalls", "SelectRandomBugContestContestants",
    # Game Corner, Battle Tower, Magnet Train, name rater, photos, seer, radio quiz
    "SlotMachine", "CardFlip", "GameCornerPrizeMonCheckDex", "BattleTowerAction", "MagnetTrain", "NameRater", "PhotoStudio", "PokeSeer",
    "CheckLuckyNumberShowFlag", "ResetLuckyNumberShowFlag", "PrintTodaysLuckyNumber", "CheckForLuckyNumberWinners",
    "AskRememberPassword", "BuenasPassword", "BuenaPrize",
    # Unown (the open part of the Dex), the Ruins
    "DisplayUnownWords", "UnownPuzzle", "HoOhChamber", "OmanyteChamber", "UnownPrinter",
    # mobile, Game Boy, Mystery Gift
    "CheckMobileAdapterStatusSpecial", "GameboyCheck", "UnlockMysteryGift",
    # events and features of later lots
    "CelebiShrineEvent", "CheckCaughtCelebi", "InitRoamMons", "SampleKenjiBreakCountdown", "MagikarpHouseSign", "CheckMagikarpLength",
    "FindPartyMonThatSpecies", "OlderHaircutBrother", "YoungerHaircutBrother", "MoveTutor", "MoveDeletion", "SelectApricornForKurt",
    "GiveDratini", "GiveShuckle", "ReturnShuckie", "NameRival", "BankOfMom", "MonCheck", "BeastsCheck", "DayCareManOutside",
    "DayCareMon1", "DayCareMon2", "NameRival",
}

PASS = {"next", "end", "db", "dw", "ds", "dn", "dba", "dbw", "if", "else", "elif", "endc", "for", "endr", "rept", "endm", "macro",
        "def", "redef", "assert", "fail", "shift"}


class Report:
    def __init__(self):
        self.unsupported = defaultdict(Counter)   # command -> {map: count}
        self.notes = []
        self.missing_text = []
        self.arrivals = defaultdict(set)
        self.specials = defaultdict(Counter)
        self.parked = defaultdict(Counter)
        self.pairs = set()
        self.reflowed = []

    def add(self, cmd, name):
        self.unsupported[cmd][name] += 1


class ScriptRules:
    def __init__(self, r1, vm_cmds, report):
        self.r1 = r1
        self.vm = vm_cmds                # macro names of macros/scripts/gx_script.asm and johto_maps.asm
        self.report = report
        self.specials = set()
        self.class_ids = {}

    def species_names(self):
        if not hasattr(self, "_species"):
            self._species = set(self.r1.c._ordered_consts("constants/pokemon_constants.asm", ""))
        return self._species

    # ---------------------------------------------------------------------------------------------- blocks
    def block(self, mapname, block, fr, ctx):
        out = [f"{block.label}:"]
        if block.kind == "text":
            french = fr.get(block.label)
            if french is None:
                self.report.missing_text.append((mapname, block.label))
                french = block.lines
            out += self.reflow([self.text_line(l) for l in french], block.label)
            return out
        for line in fr.with_menus(block.label, block.lines):
            out += self.line(mapname, block, line, ctx)
        return out

    def reflow(self, lines, label):
        from .r1_text import reflow
        return reflow(lines, label, self.report.reflowed)

    # a name of the official French text that GX's tables spell differently (b54_names_consistency)
    TABLE_SPELLINGS = (("DRACOSOUFFLE", "DRACO-SOUFFLE"), ("CHERCH' OBJET", "CHERCH'OBJET"))

    @staticmethod
    def text_line(line):
        """Crystal's `<PLAY_G>` is the player's name (GX's <PLAYER>); `&` is not in the charmap; the French lane writes "..." in dialogues,
        never the "…" glyph (b5p_proofread). Crystal FR's `<……>` token (six dots) is not a GX charmap entry once "…" is rewritten:
        it becomes "..." like every other ellipsis (the raw "<......>" printed map tiles, 12.0 final review I1)."""
        line = line.rstrip().replace("<PLAY_G>", "<PLAYER>").replace("<……>", "...").replace("…", "...")
        line = line.replace("<RIVAL>", "SILVER")  # Lot 14a: NameRival is parked, the rival has one name (docs/johto-story-a.md)
        for official, gx in ScriptRules.TABLE_SPELLINGS:
            line = line.replace(official, gx)
        if "&" in line:
            line = line.replace(" & ", " et ").replace("&", " et ")
        return line

    def line(self, mapname, block, raw, ctx):
        code = raw if '"' in raw else COMMENT.sub("", raw)
        if not code.strip():
            return [raw.rstrip()] if raw.strip().startswith(";") else [""]
        s = code.strip()
        if re.match(r"\.?\w+::?$", s) or re.fullmatch(r"\.[\w{}:]+", s) or (s.endswith(":") and " " not in s):
            return [raw.rstrip()]
        parts = s.split(None, 1)
        tok, args = parts[0], (parts[1] if len(parts) > 1 else "")
        a = [x.strip() for x in args.split(",")] if args else []
        if block.kind == "movement" or tok in MOVEMENT_REWRITE or tok in MOVEMENT_DROP:
            return self.movement(tok, args, raw)
        if tok == "special":
            return [self.special(mapname, a[0])]
        if tok == "setval" and len(a) == 1 and a[0] in self.species_names():
            return [f"\tsetspecies {a[0]}"]  # a Johto species does not fit the byte of setval
        if tok in ("setmapscene", "checkmapscene") and a:
            dn = self.r1.name_of_ref(a[0])
            if dn is None or dn not in ctx["slots"]:
                self.report.add(f"{tok} (a map outside region 1 or without scenes)", mapname)
                return [f"\t; unsupported: {s}"]
            tail = f", {a[1]}" if tok == "setmapscene" else ""
            return [f"\t{tok} SCENE_SLOT_{self.r1.const[dn]}{tail}"]
        if tok == "elevfloor" and len(a) == 3:  # the destination warp is GX's number (0-based), as `warp` writes it
            dn = self.r1.name_of_ref(a[2])
            nidx = ctx["newidx"][dn].get(int(a[1], 0)) if dn else None
            if nidx is None:
                self.report.add("elevfloor (a destination warp that is dropped)", mapname)
                return [f"\t; unsupported: {s}"]
            return [f"\televfloor {a[0]}, {nidx - 1}, {self.r1.const[dn]}"]
        if tok == "warp" and len(a) == 3:
            return [self.warp(mapname, a, ctx)]
        if tok == "warpfacing" and len(a) == 4:
            return [self.warp(mapname, a[1:], ctx, facing=a[0])]
        if tok == "trainer" and len(a) == 7:
            self.report.pairs.add((a[0], a[1]))
            return [f"\tjohto_trainer {self.ev(a[2])}, R1CLASS_{a[0]}, R1PARTY_{a[0]}_{a[1]}, {a[3]}, {a[4]}, {a[5]}, {a[6]}"]
        if tok == "loadtrainer" and len(a) == 2:
            self.report.pairs.add((a[0], a[1]))
            return [f"\tloadtrainer R1CLASS_{a[0]}, R1PARTY_{a[0]}_{a[1]}"]
        if tok == "gettrainername" and len(a) == 3:
            self.report.pairs.add((a[1], a[2]))
            return [f"\tgettrainername {a[0]}, R1CLASS_{a[1]}, R1PARTY_{a[1]}_{a[2]}"]
        if tok.lower() == "include":
            self.report.add("INCLUDE (an unused text file)", mapname)
            return [f"\t; {s}"]
        if tok.lower() in PASS or tok in self.vm or tok in ctx.get("local_macros", ()):
            return [self.ev_line(raw)]
        self.report.add(tok, mapname)
        return [self.ev_line(raw)]

    def ev(self, name):
        return EVENT_RENAMES.get(name, name)

    def ev_line(self, raw):
        return re.sub(r"\bEVENT_\w+", lambda m: EVENT_RENAMES.get(m.group(0), m.group(0)), raw.rstrip())

    # ---------------------------------------------------------------------------------------------- pieces
    def special(self, mapname, name):
        const = "SPECIAL_" + re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).upper()
        self.report.specials[name][mapname] += 1
        if const in self.specials:
            return f"\tspecial {const}"
        if name in PARKED_SPECIALS and "SPECIAL_PARKED" in self.specials:
            self.report.parked[name][mapname] += 1
            return f"\tspecial SPECIAL_PARKED ; parked: special {name}"
        self.report.add(f"special {name}", mapname)
        return f"\tspecial SPECIAL_NOP ; unsupported: special {name}"

    def warp(self, mapname, a, ctx, facing=None):
        dest, x, y = a
        dn = self.r1.name_of_ref(dest)
        if dn is None:
            self.report.add("warp (outside region 1)", mapname)
            return f"\tspecial SPECIAL_NOP ; unsupported: warp {', '.join(a)}"
        idx = ctx["warp_at"](dn, int(x, 0), int(y, 0))
        return f"\twarp {self.r1.const[dn]}, -1, {idx - 1} ; Crystal: warp {dest}, {x}, {y}"

    def movement(self, tok, args, raw):
        if tok in MOVEMENT_DROP:
            return [f"\t; {raw.strip()}"]
        if tok in MOVEMENT_REWRITE:
            return [f"\t{MOVEMENT_REWRITE[tok]} {args}"]
        return [raw.rstrip()]

    def finish(self, lines):
        return lines
