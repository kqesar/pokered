"""B7.3: static audit of everything that reads or writes the EVs, the nature byte or the reserved bytes of a
Pokémon struct (no emulator), like b64_reader_audit.py for the species lists. The v4 layout puts EVs at bytes
17-22, the nature (with its marker) at 23 and 3 reserved zeros at 24-26 where Gen 1 had stat exp: a writer that
forgets the nature byte or its marker, or a reader that still assumes stat exp, breaks the save format.

Every source file that names MON_EVS ... MON_GX_RESERVED, the *EV / *Nature / *Reserved labels (wPartyMon1HPEV,
wEnemyMonNature, wLoadedMonHPEV...), NATURE_MASK, BIT_NATURE_V4, or the EV caps is in REVIEWED below with its number
of mentions and what it does there; a new one, or a changed count, fails the test until it is reviewed and added.
The old names (MON_HP_EXP ... MON_SPC_EXP, *HPExp ... *SpecialExp) are gone from the sources and the symbols:
nothing can still read stat exp by name.

Then the writers: each routine that makes a struct is checked for the three things a v4 struct needs (its source
text, by label): _AddPartyMon (6 zero EVs, WriteNewMonNature: nature, marker, 3 reserved zeros), SendNewMonToBox
(the same through WriteEnemyMonNature), ConvertBoxMon (the migration: the nature byte written last), CreateEgg and
HatchMakeMon (CalcStats with b = TRUE after AddPartyMon wrote the nature: the egg does not take a stale
wEnemyMonNature)."""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


PATTERN = re.compile(r"\b(MON_(EVS|HP_EV|ATK_EV|DEF_EV|SPE_EV|SPA_EV|SPDEF_EV|NATURE|GX_RESERVED)|"
                     r"\w+(HPEV|AttackEV|DefenseEV|SpeedEV|SpAtkEV|SpDefEV|Nature|Reserved)|NATURE_MASK|BIT_NATURE_V4|"
                     r"MAX_EV|MAX_TOTAL_EVS|NUM_EVS|VITAMIN_EVS)\b")

REVIEWED = {
    "constants/nature_constants.asm": (7, "the constants themselves"),
    "constants/pokemon_data_constants.asm": (12, "the struct layout: MON_EVS = 17 ... MON_GX_RESERVED = 24"),
    "macros/ram.asm": (8, "the same layout for the WRAM structs (box_struct)"),
    "ram/wram.asm": (5, "wEnemyMonNature in the padding of wMiscBattleData; comments"),
    "ram/sram.asm": (1, "sGXExtReserved: the extension block's own reserved bytes, unrelated to MON_GX_RESERVED"),
    "engine/pokemon/natures.asm": (47, "the nature generators (B8.5: FindBossNature, label and call), EV gain, vitamins, mints (B8.4), the v3 -> v4 conversion and RecalcPartyStats (b73_*, b74_* and b85_* tests)"),
    "data/trainers/boss_natures.asm": (1, "B8.5: a comment naming WriteNewMonNature; the table holds nature constants, not struct fields"),
    "engine/pokemon/stats.asm": (17, "CalcStat: the EV of stat c at [hl + c], hl = struct + MON_EVS - 1, DVs at + MON_DVS - (MON_EVS - 1), the nature at + MON_NATURE - (MON_EVS - 1) (B7.4: b74_nature_unit)"),
    "engine/link/link_gx.asm": (16, "B7.6: the party in Gen 1 format for the Cable Club (EncodeLinkMon squares the EVs, the side channel keeps the Sp. Def EV and the nature byte) and back (DecodeLinkMon: valid EVs, a nature byte with its marker, 3 reserved zeros; b76_* tests)"),
    "engine/pokemon/add_mon.asm": (5, "_AddPartyMon: 6 zero EVs, WriteNewMonNature for the nature and the reserved zeros; the HP and fresh-stats CalcStat bases"),
    "engine/items/item_effects.asm": (2, "SendNewMonToBox: 6 zero EVs and WriteEnemyMonNature; the vitamin goes through AddVitaminEVs (NUM_EVS)"),
    "engine/battle/experience.asm": (2, "GainExperience: GainEVs replaces the stat exp loop; the level-up CalcStats base"),
    "engine/battle/core.asm": (2, "GetEnemyMonStat: the DVs of wEnemyMon are CalcStat's base (b = 0); LoadEnemyMonData: PickEnemyMonDVsAndNature"),
    "engine/battle/special_split.asm": (5, "CalcSpDef with c = STAT_SP_DEF reads the Sp. Def EV; the struct bases of the three callers"),
    "engine/battle/mega_evolution.asm": (3, "the form's stats with the mon's EVs (the Sp. Def with its own EV), the party and enemy struct bases"),
    "engine/battle/generated_trainers.asm": (2, "the mirror match copies the player's nature byte after the trainer hash gave one"),
    "engine/pokemon/breeding.asm": (11, "CreateEgg: CalcStats on the egg with b = TRUE (AddPartyMon wrote its nature and zero EVs; from B7.4 b = 0 would apply a stale wEnemyMonNature to the egg); B7.7 InheritEggNature (label, call, 3 x MON_NATURE, 2 x BIT_NATURE_V4, NATURE_MASK, comments): the holder's nature byte read from its Day Care slot, written into the egg's struct"),
    "engine/pokemon/hatch.asm": (1, "HatchMakeMon: the hatchling keeps the egg's nature; its stats from the DVs, b = TRUE"),
    "engine/pokemon/evos_moves.asm": (1, "evolution: CalcStats from wLoadedMon, b = 1"),
    "engine/pokemon/status_screen.asm": (2, "a box / Day Care mon's stats from wLoadedMon, b = 1; the nature row (StatusScreenPrintNature, B7.5)"),
    "engine/pokemon/status_screen_gx.asm": (11, "B7.5: the nature row and its colours (GetLoadedMonNature range-checks the byte, with NATURE_MASK as NatureEffectOnStat since the final review N2), the DV / EV panel (wLoadedMonHPEV)"),
    "engine/menus/save.asm": (4, "IsV3ExtBlock (final review B1): sGXExtReserved, the extension block's own reserved bytes, unrelated to MON_GX_RESERVED"),
}

counts = {}
for path in REPO.rglob("*.asm"):
    rel = str(path.relative_to(REPO))
    if rel.startswith((".claude", "tools/", "docs/")) or "worktrees" in rel:
        continue
    n = len(PATTERN.findall(path.read_text()))
    if n:
        counts[rel] = n
check("every source that names the new fields is reviewed, with the same count",
      counts == {k: v[0] for k, v in REVIEWED.items()},
      {k: (counts.get(k), REVIEWED.get(k, (None,))[0]) for k in set(counts) | set(REVIEWED) if counts.get(k) != REVIEWED.get(k, (None,))[0]})

old = re.compile(r"\b(MON_(HP|ATK|DEF|SPD|SPC)_EXP|\w+(HPExp|AttackExp|DefenseExp|SpeedExp|SpecialExp))\b")
left = {}
for path in REPO.rglob("*.asm"):
    rel = str(path.relative_to(REPO))
    if rel.startswith((".claude", "docs/")) or "worktrees" in rel:
        continue
    found = sorted(set(m.group(0) for m in old.finditer(path.read_text())))
    if found:
        left[rel] = found
check("the old stat exp names are gone from every source", not left, left)
for rom in ("pokered", "pokered_debug"):
    syms = [l.split()[1] for l in open(REPO / f"{rom}.sym") if re.match(r"[0-9a-f]+:[0-9a-f]+ \S+$", l)]
    gone = [n for n in syms if old.fullmatch(n)]
    check(f"{rom}.sym has no stat exp symbol", not gone, gone[:3])


def body(text, label):
    """The source of a routine: from its label to the next top-level label."""
    m = re.search(rf"^{label}::?\n(.*?)(?=^\w[\w.]*::?\s*(?:;.*)?$)", text, re.M | re.S)
    return m.group(1) if m else ""


add_mon = (REPO / "engine/pokemon/add_mon.asm").read_text()
item = (REPO / "engine/items/item_effects.asm").read_text()
nat = (REPO / "engine/pokemon/natures.asm").read_text()
brd = (REPO / "engine/pokemon/breeding.asm").read_text()
hatch = (REPO / "engine/pokemon/hatch.asm").read_text()
a = body(add_mon, "_AddPartyMon")
check("_AddPartyMon: 6 zero EVs (NUM_EVS loop), then WriteNewMonNature, then 5 incs to the DVs",
      "ld b, NUM_EVS" in a and "callfar WriteNewMonNature" in a and a.count("inc de") >= 5)
s = body(item, "SendNewMonToBox")
check("SendNewMonToBox: 6 zero EVs (NUM_EVS loop), then WriteEnemyMonNature, 4 incs to the DVs",
      "ld b, NUM_EVS" in s and "callfar WriteEnemyMonNature" in s)
w = body(nat, "WriteNatureByte")
check("WriteNatureByte: masks, validates (NUM_NATURES), ORs BIT_NATURE_V4, writes 3 zero reserved bytes",
      "and NATURE_MASK" in w and "cp NUM_NATURES" in w and "or 1 << BIT_NATURE_V4" in w and w.count("inc de") == 3)
c = body(nat, "ConvertBoxMon")
check("ConvertBoxMon: the EVs, then the 3 reserved zeros, then the nature byte (marker included) last: the commit (review N1 of B7.3)",
      c.index("ld [hld], a ; HP EV") < c.index("ld [hld], a ; the 3 reserved bytes") < c.index("ld [hl], a ; the nature byte") and c.count("ld [hld], a") == 9)
check("CreateEgg: CalcStats with b = TRUE and MON_EVS - 1, after AddPartyMon (the nature written there)",
      "ld bc, MON_EVS - 1" in brd and re.search(r"ld b, TRUE.*\n\tcall CalcStats", brd) and brd.index("call AddPartyMon") < brd.index("call CalcStats"))
check("HatchMakeMon: CalcStats with b = TRUE and MON_EVS - 1; it writes neither the nature nor the EVs",
      "ld bc, MON_EVS - 1" in hatch and "ld b, TRUE" in hatch and "MON_NATURE" not in hatch)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
