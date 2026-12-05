"""B7.3: static audit of everything that reads or writes the EVs, the nature byte or the reserved bytes of a
Pokémon struct (no emulator), like b64_reader_audit.py for the species lists. The v4 layout puts EVs at bytes
17-22, the nature (with its marker) at 23 and 3 reserved zeros at 24-26 where Gen 1 had stat exp: a writer that
forgets the nature byte or its marker, or a reader that still assumes stat exp, breaks the save format.

Every source file that names MON_EVS ... MON_SPECIES_HI, the *EV / *Nature / *Reserved labels (wPartyMon1HPEV,
wEnemyMonNature, wLoadedMonHPEV...), NATURE_MASK, BIT_NATURE_V4, or the EV caps is in REVIEWED below with its number
of mentions and what it does there; a new one, or a changed count, fails the test until it is reviewed and added.
The old names (MON_HP_EXP ... MON_SPC_EXP, *HPExp ... *SpecialExp) are gone from the sources and the symbols:
nothing can still read stat exp by name.

Then the writers: each routine that makes a struct is checked for the three things a v4 struct needs (its source
text, by label): _AddPartyMon (6 zero EVs, WriteNewMonNature: nature, marker, 3 reserved zeros; since B9.3 through
InitMonGXBytes: slot, item, ball, spare byte), SendNewMonToBox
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


PATTERN = re.compile(r"\b(MON_(EVS|HP_EV|ATK_EV|DEF_EV|SPE_EV|SPA_EV|SPDEF_EV|NATURE|SPECIES_HI|ITEM|BALL)|"
                     r"\w+(HPEV|AttackEV|DefenseEV|SpeedEV|SpAtkEV|SpDefEV|Nature|Reserved)|NATURE_MASK|BIT_NATURE_V4|ABILITY_SLOT_MASK|"
                     r"MAX_EV|MAX_TOTAL_EVS|NUM_EVS|VITAMIN_EVS)\b")

REVIEWED = {
    "constants/nature_constants.asm": (7, "the constants themselves"),
    "constants/pokemon_data_constants.asm": (17, "the struct layout: MON_EVS = 17 ... MON_NATURE = 23; B9.3: MON_ITEM 24, MON_BALL 25, MON_SPECIES_HI 26 (b93_layout); 11.5: the comment of MON_BALL naming MOVE_HI_MASK (bits 4-7: the high move bits)"),
    "macros/ram.asm": (8, "the same layout for the WRAM structs (box_struct)"),
    "ram/wram.asm": (8, "wEnemyMonNature in the padding of wMiscBattleData; comments; Lot 11.2: wTrainerMonNature and wTrainerMonItem (the party record being added); 11.5: a comment naming MON_BALL (the packed layout of wMovesHi)"),
    "ram/sram.asm": (1, "sGXExtReserved: the extension block's own reserved bytes, unrelated to MON_SPECIES_HI"),
    "engine/pokemon/natures.asm": (52, "the nature generators (B8.5 boss natures: since B9.1 a comment naming FindBossNature at its hook site), EV gain, vitamins, mints (B8.4), the v3 -> v4 conversion and RecalcPartyStats (b73_*, b74_* and b85_* tests); B9.3: the wild slot ORed into wEnemyMonNature, IsV5BoxMon (8.0's test, byte 24 0 or EVERSTONE, after the B9.3 review) and ConvertBoxMon's length up to MON_SPECIES_HI (b93_* tests)"),
    "engine/battle/read_trainer_party.asm": (12, "Lot 11.2: ReadTrainer stages the nature and item fields of a party record in wTrainerMonNature / wTrainerMonItem (names, not struct fields) and writes the record's moves into the enemy struct; 11.5: MON_BALL - MON_MOVES (the party record's moves get their high bits); 14t: PARTY_MOVES_HI, the record's byte of high bits (a move of 256 and above) is ORed into the same MON_BALL bits (MOVE_HI_MASK, a second MON_BALL - MON_MOVES)"),
    "engine/pokemon/boss_data.asm": (4, "B9.1: FindBossNature, a comment naming WriteNewMonNature, its caller; Lot 11.2: it returns the staged wTrainerMonNature of the party record (names, not struct fields)"),
    "constants/trainer_constants.asm": (1, "Lot 11.2: the comment of BIT_NATURE_STAGED, the staged byte wTrainerMonNature"),
    "engine/gx/hooks.asm": (2, "B9.1: the hook table entry of FindBossNature; B9.10: the entry of AbilityWildNature (a name, not a field access)"),
    "constants/gx_hook_constants.asm": (3, "B9.1: a comment naming FindBossNature, the routine of HOOK_FIND_BOSS_NATURE; B9.10: the comments of HOOK_ABILITY_WILD_NATURE and HOOK_EGG_ABILITY (the nature byte named, not read here)"),
    "engine/pokemon/stats.asm": (17, "CalcStat: the EV of stat c at [hl + c], hl = struct + MON_EVS - 1, DVs at + MON_DVS - (MON_EVS - 1), the nature at + MON_NATURE - (MON_EVS - 1) (B7.4: b74_nature_unit)"),
    "engine/link/link_gx.asm": (31, "B9.9: item, ball and slot cross the cable (EncodeLinkMon sends MON_ITEM / MON_BALL in the channel, PackLinkSlot reads the slot, DecodeLinkMon / FinishLinkMon write them back; b99_*). B9.3: EncodeLinkMon / DecodeLinkMon mask ABILITY_SLOT_MASK before the nature test (b93_nature_bits). B7.6: the party in Gen 1 format for the Cable Club (EncodeLinkMon squares the EVs, the side channel keeps the Sp. Def EV and the nature byte) and back (DecodeLinkMon: valid EVs, a nature byte with its marker, 3 reserved zeros; b76_* tests); 11.5: the link carries 8-bit moves (MON_BALL - MON_MOVES: a move of 256 and above is never exchanged until 11.6); 11.6: LinkBoundBigIds (FinishLinkMon guard, review fixes) reads MON_BALL / MON_SPECIES_HI of a partner struct to clear a species high byte or a move high bit above what both builds know (its header comment and 3 code mentions; b116_link_unit). Read and clear only, never a new meaning)"),
    "engine/pokemon/add_mon.asm": (6, "_AddPartyMon: 6 zero EVs, WriteNewMonNature for the nature and the reserved zeros; the HP and fresh-stats CalcStat bases; B9.3: _AddEnemyMonToPlayerParty runs InitMonGXBytes on the received MON_NATURE"),
    "engine/items/item_effects.asm": (3, "SendNewMonToBox: 6 zero EVs and WriteEnemyMonNature; the vitamin goes through AddVitaminEVs (NUM_EVS); 11.5: MON_BALL - MON_MOVES (LoadMovePPs takes the high bits from wMovesHi)"),
    "engine/battle/experience.asm": (2, "GainExperience: GainEVs replaces the stat exp loop; the level-up CalcStats base"),
    "engine/battle/core.asm": (3, "GetEnemyMonStat: the DVs of wEnemyMon are CalcStat's base (b = 0); LoadEnemyMonData: PickEnemyMonDVsAndNature; 11.5: MON_BALL - MON_MOVES for the battle mon's high move bits"),
    "engine/battle/special_split.asm": (8, "CalcSpDef with c = STAT_SP_DEF reads the Sp. Def EV; the struct bases of the three callers; 11.4 c: MON_SPECIES_HI of the battle mon's struct (LoadBattleMonSpDef)"),
    "engine/battle/mega_evolution.asm": (3, "the form's stats with the mon's EVs (the Sp. Def with its own EV), the party and enemy struct bases"),
    "engine/battle/generated_trainers.asm": (5, "the mirror match copies the player's nature byte after the trainer hash gave one, and the held item behind it (B9.5); 11.5: MON_BALL - MON_MOVES for the high move bits of a mirror-match or generated party"),
    "engine/pokemon/ability_field.asm": (7, "B9.10: RAMASSAGE reads MON_ITEM of the party Pokémon (a held item stops it, the found one is written there); AbilityWildNature stores the SYNCHRO nature in the nature byte, below NATURE_MASK; GetEggAbilitySlot reads and rewrites the slot bits with ABILITY_SLOT_MASK (b910_field)"),
    "engine/pokemon/breeding.asm": (32, "B9.10: InheritEggAbility replaces the slot bits (ABILITY_SLOT_MASK) of the new egg by the one GetEggAbilitySlot chose from the parent's nature byte (b910_field, 300 eggs per case). B9.6: InheritEggNature reads MON_ITEM of both Day Care slots (EVERSTONE) instead of the flag bits, InheritEggBall copies the mother's MON_BALL (b96_pc_daycare). B9.3: InheritEggNature keeps the egg's own ABILITY_SLOT_MASK bits. CreateEgg: CalcStats on the egg with b = TRUE (AddPartyMon wrote its nature and zero EVs; from B7.4 b = 0 would apply a stale wEnemyMonNature to the egg); B7.7 InheritEggNature (label, call, 3 x MON_NATURE, 2 x BIT_NATURE_V4, NATURE_MASK, comments): the holder's nature byte read from its Day Care slot, written into the egg's struct; 11.5: MON_BALL - MON_MOVES (the egg moves get their high bits); 13c (egg moves of 256+): the parents' byte 25 high move bits (MOVE_HI_MASK) are read into the BM_MOVES_HI scratch byte (MON_BALL - MON_MOVES, read only), LoadEggMove shifts the egg's high move bits up one slot keeping the ball bits (BALL_MASK) of byte MON_BALL, and a comment names the layout"),
    "constants/breeding_constants.asm": (1, "13c: the comment on BM_MOVES_HI says the byte uses the layout of byte MON_BALL (bits 4-7, MOVE_HI_MASK); no code"),
    "engine/pokemon/happiness.asm": (2, "B9.6: ChangeHappiness reads MON_ITEM - MON_HAPPINESS for the GRELOT ZEN (b96_evolution)"),
    "engine/menus/held_item_menu.asm": (1, "B9.6: a comment naming MON_ITEM; the routines go through PartyMonHeldPtr (b96_party_menu)"),
    "engine/pokemon/hatch.asm": (1, "HatchMakeMon: the hatchling keeps the egg's nature; its stats from the DVs, b = TRUE"),
    "engine/pokemon/evos_moves.asm": (2, "evolution: CalcStats from wLoadedMon, b = 1; 11.4 d: the new species' high byte written to wLoadedMon + MON_SPECIES_HI (byte 26) before the struct is copied back"),
    "engine/pokemon/status_screen.asm": (3, "a box / Day Care mon's stats from wLoadedMon, b = 1; the nature row (StatusScreenPrintNature, B7.5)"),
    "engine/pokemon/status_page3.asm": (3, "B9.7: page 3 reads the slot bits (ABILITY_SLOT_MASK) of wLoadedMonNature to label a hidden ability; the ball and item from wLoadedMon, never written"),
    "engine/pokemon/status_screen_gx.asm": (11, "B7.5: the nature row and its colours (GetLoadedMonNature range-checks the byte, with NATURE_MASK as NatureEffectOnStat since the final review N2), the DV / EV panel (wLoadedMonHPEV)"),
    "engine/pokemon/abilities.asm": (8, "B9.4: GetNewMonAbilitySlot reads the boss byte's ABILITY_SLOT_MASK bits. B9.4: GetMonAbility reads bits 5-6 of the nature byte (the ability slot) and never writes it; the header comment (b94_slots). B9.8: CacheBattleAbility reads the slot bits of wEnemyMonNature (header comment, `ld a, [wEnemyMonNature]`, `and ABILITY_SLOT_MASK`) and never writes it"),
    "constants/ability_constants.asm": (3, "B9.4: ABILITY_SLOT_MASK and the comment that says the ability slot is bits 5-6 of MON_NATURE (it does not overlap NATURE_MASK or the marker: b94_data)"),
    "engine/battle/exp_bar.asm": (2, "11.4 b: the status screen's experience bar reads the species word of wLoadedMon (byte 26) for the header"),
    "engine/pokemon/experience.asm": (1, "11.4 b: CalcLevelFromExperience reads the species word of wLoadedMon (byte 26) for the growth rate"),
    "engine/pokemon/load_mon_data.asm": (3, "11.4 b: LoadMonData reads byte 26 of the copy for wCurPartySpeciesHi and the header; the egg's real species too"),
    "home/species16.asm": (4, "11.4: GetStructSpecies16 and GetListSpecies16 read MON_SPECIES_HI (the species high byte, byte 26) next to byte 0; no helper writes it"),
    "engine/pokemon/new_mon_gx.asm": (17, "B9.3: InitMonGXBytes, the one writer of a new struct's GX bytes: nature validated (NATURE_MASK, NUM_NATURES), the slot (ABILITY_SLOT_MASK), the marker, then MON_SPECIES_HI, MON_BALL, MON_ITEM and the nature byte last (b93_nature_bits)"),
    "engine/overworld/johto_roam.asm": (1, "Lot 15d (reviewed at Lot 16): the Dragon's Den test looks for DRATINI from the last party slot backwards: the species-lo matches, then byte 26 (MON_SPECIES_HI) must be 0; read only"),
    "engine/overworld/follower.asm": (1, "11.4 g: FollowerHidden compares the lead's species high byte (byte 26) with wFollowerTilesSpeciesHi; read only"),
    "engine/gfx/palettes.asm": (1, "11.4 g: StoreFollowerPaletteID reads the lead's byte 26 as DeterminePaletteID's high byte; read only"),
    "engine/pokemon/save_v5.asm": (5, "B9.3: MigrateToV5 writes EVERSTONE to MON_ITEM of a Day Care slot, slot 2 in both copies of the block (b93_v5_migration, b93_power_cut)"),
    "engine/events/yellow.asm": (8, "11.x Yellow: the straw-hat healer's party rule reads the lead's nature byte the way GetLoadedMonNature does (marker, NATURE_MASK, range check); read only"),
    "engine/battle/move_menu.asm": (3, "11.5: MON_BALL - MON_MOVES is the offset of the packed high bits of the four moves (bits 4-7 of byte 25) from the moves; read, and the move swap writes them back"),
    "engine/pokemon/bills_pc.asm": (1, "11.5: MON_BALL - MON_MOVES, the packed high bits of the moves of the box mon shown"),
    "engine/overworld/daycare_exp.asm": (4, "11.5: the Day Care mon's byte 25 high move bits (bits 4-7) go with its moves when it learns moves on the way (the ball bits 0-3 are kept)"),
    "engine/menus/text_box.asm": (1, "11.5: MON_BALL - MON_MOVES, the packed high move bits of the party mon whose moves a menu lists"),
    "home/moves16.asm": (10, "11.5: the 9-bit move helpers read and write the high move bits in bits 4-7 of byte MON_BALL, keeping the ball bits 0-3 (b115a_*)"),
    "engine/battle/smart_ai.asm": (1, "11.5: MON_BALL as the base of the high move bits of the enemy struct the AI reads; read only"),
    "engine/pokemon/learn_move.asm": (2, "11.5: MON_BALL - MON_MOVES, the high move bits go to wMovesHi for the move lists and PP"),
    "engine/events/move_tutor.asm": (3, "11.5: MON_BALL - MON_MOVES, the high move bits of the party mon the tutor teaches"),
    "engine/events/heal_party.asm": (1, "11.5: MON_BALL - MON_HP, the high move bits wait in wMovesHi while the PP are restored; read only"),
    "constants/move_constants.asm": (1, "11.5: a comment, the 9-bit move ids and the high bits kept in MON_BALL"),
    "engine/menus/save.asm": (4, "IsV3ExtBlock (final review B1): sGXExtReserved, the extension block's own reserved bytes, unrelated to MON_SPECIES_HI"),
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
g = (REPO / "engine/pokemon/new_mon_gx.asm").read_text().split("InitMonGXBytes::")[1]  # (the last routine of its file)
check("WriteNatureByte -> InitMonGXBytes (B9.3): masks, validates (NUM_NATURES), ORs the slot and BIT_NATURE_V4, writes byte 26, "
      "the ball, the item, then the nature byte last",
      "gxhook HOOK_INIT_MON_GX_BYTES" in w and "and NATURE_MASK" in g and "cp NUM_NATURES" in g and "or 1 << BIT_NATURE_V4" in g
      and g.index("ld [hld], a ; byte 26") < g.index("call GetNewMonBall") < g.index("call GetNewMonItem") < g.index("ld [hl], a ; last"))
c = body(nat, "ConvertBoxMon")
check("ConvertBoxMon: the EVs, then the 3 reserved zeros, then the nature byte (marker included) last: the commit (review N1 of B7.3)",
      c.index("ld [hld], a ; HP EV") < c.index("ld [hld], a ; the 3 reserved bytes") < c.index("ld [hl], a ; the nature byte") and c.count("ld [hld], a") == 9)
check("CreateEgg: CalcStats with b = TRUE and MON_EVS - 1, after AddPartyMon (the nature written there)",
      "ld bc, MON_EVS - 1" in brd and re.search(r"ld b, TRUE.*\n\tcall CalcStats", brd) and brd.index("call AddPartyMon") < brd.index("call CalcStats"))
check("HatchMakeMon: CalcStats with b = TRUE and MON_EVS - 1; it writes neither the nature nor the EVs",
      "ld bc, MON_EVS - 1" in hatch and "ld b, TRUE" in hatch and "MON_NATURE" not in hatch)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
