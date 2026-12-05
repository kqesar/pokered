"""B6.4: static audit of the readers of the species lists (no emulator). An egg is EGG in
wPartySpecies / wBoxSpecies and the real species in its struct, so every piece of code that
reads a list entry sees EGG. Every source file that mentions a list is in the table below
with the number of mentions and why EGG is safe there (or where it is handled); a new
reader, or a changed count, fails the test until it is reviewed and added.

Also checked: the tables indexed by species have the EGG entry, nothing else reads past
them (the other tables have NUM_POKEMON_INDEXES entries and are never indexed by EGG:
PlayCry returns first, the Pokédex tables are indexed by the dex number, 0 for EGG, and
LoadMonData loads the base stats of the struct's species for an EGG entry).

Blind spot: it only counts the literal names wPartySpecies / wBoxSpecies, not readers that
reach a list through wPartyCount / wBoxCount, nor lead reads (wPartyMon1Level...)
- those are covered by b64_egg_fixes.py and b64_egg_pc.py case by case."""
import re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# file -> (mentions, why EGG is safe or where it is handled)
REVIEWED = {
    "home/egg.asm": (3, "IsPartyMonEgg itself"),
    "engine/pokemon/egg.asm": (8, "the egg routines"),
    "engine/pokemon/hatch.asm": (3, "B6.7: EggStep reads the list to find the eggs, HatchMakeMon replaces the EGG entry of the egg that hatches with its species, a comment"),
    "engine/pokemon/ability_field.asm": (1, "B9.10: AbilityAfterBattle (RAMASSAGE) skips an egg of the party; nothing else reads the list"),
    "engine/pokemon/breeding.asm": (1, "CreateEgg writes the EGG entry of the egg it has just added (the last list entry); nothing reads the list"),
    "engine/pokemon/rename_english_nicks.asm": (2, "save migration: an egg nickname (OEUF) is no English species name"),
    "engine/pokemon/remove_mon.asm": (2, "comments"),
    "home/species16.asm": (3, "GetListSpecies16 behind GetPartyMonSpecies16 / GetEnemyMonSpecies16 / GetBoxMonSpecies16: the list entry EGG comes back as the word EGG (high byte 0)"),
    "engine/overworld/follower.asm": (2, "FollowerHidden: EGG; icon and palette of EGG exist (FollowerLoadIcon reads the lead through GetPartyMonSpecies16 since 11.4 g: an egg gives EGG)"),
    "engine/movie/hall_of_fame.asm": (1, "the loop skips EGG, records are numbered without eggs"),
    "engine/menus/party_menu.asm": (1, "draws the egg entry: name and icon only"),
    "engine/menus/start_sub_menus.asm": (1, "ORDRE swaps the list entries with the structs: an egg moves like any mon"),
    "engine/link/cable_club.asm": (3, "unreachable with an egg: the Cable Club NPC refuses the party (PartyHasEgg)"),
    "engine/gfx/palettes.asm": (1, "StoreFollowerPaletteID -> DeterminePaletteID(EGG) = PAL_EGG"),
    "engine/gfx/shiny.asm": (1, "IsLeadShiny: EGG is never shiny (the DVs of the struct, no shiny palette for EGG)"),
    "engine/events/heal_party.asm": (1, "HealParty skips eggs (0 HP, and in the PP Up pass)"),
    "engine/events/poison.asm": (1, "an egg has no status: never poisoned"),
    "engine/events/yellow.asm": (1, "the Yellow lookup of the party refuses an egg (.egg: its own text, YellowEggText)"),
    "engine/battle/misc.asm": (2, "GetMonSpecies: LoadMonData gets EGG; StatusScreen / the party menu handle it"),
    "engine/battle/generated_trainers.asm": (1, "mirror match skips eggs"),
    "engine/gx/script_vm_14v.asm": (1, "14v: GXSpecialCheckFirstMonIsEgg (Crystal's CheckFirstMonIsEgg, debug ROM) reads the first list entry to compare it with EGG: that is its whole job (the answer is a script variable); nothing else there reads a list"),
}

counts = {}
for path in REPO.rglob("*.asm"):
    rel = str(path.relative_to(REPO))
    if rel.startswith((".claude", "ram/", "tools/", "docs/")) or "worktrees" in rel:
        continue
    n = len(re.findall(r"\b(wPartySpecies|wBoxSpecies)\b", path.read_text()))
    if n:
        counts[rel] = n
for rel, n in sorted(counts.items()):
    want = REVIEWED.get(rel)
    check(f"reader {rel}", want is not None and want[0] == n,
          f"{n} mention(s)" + ("" if want else ": NOT REVIEWED, add it to REVIEWED with its handling of EGG"))
for rel in REVIEWED:
    check(f"reviewed {rel} still exists", rel in counts, "no mention left: update REVIEWED" if rel not in counts else "")

# the tables indexed by species
src = lambda f: (REPO / f).read_text()
consts = src("constants/pokemon_constants.asm")
check("EGG constant", "DEF EGG EQU NUM_POKEMON_INDEXES + 1" in consts)
check("EGG < OPPONENT_TRAINER", "ASSERT EGG < OPPONENT_TRAINER" in src("constants/trainer_constants.asm"))
for f in ("data/pokemon/names.asm", "data/pokemon/dex_order.asm", "data/pokemon/evos_moves.asm"):
    # 11.4: the length counts the EGG row and the new species after it (NUM_SPECIES_SLOTS = EGG + NUM_NEW_SPECIES)
    check(f"{f} has the EGG entry", "assert_table_length NUM_POKEMON_INDEXES + 1" in src(f) or "assert_table_length NUM_SPECIES_SLOTS" in src(f))
check("names: OEUF", re.search(r'dname "OEUF" ; EGG\n(INCLUDE "[^"]*"\n)?(IF DEF\(_DEBUG\)[^\n]*\n(\tdname [^\n]*\n)*ENDC\n)?\tassert_table_length', src("data/pokemon/names.asm")) is not None)
check("PlayCry returns for EGG first", re.search(r"PlayCry::\n[^\n]*\n\tcp EGG[^\n]*\n\tjr nz, \.notEgg\n\txor a\n\tld \[wCurSpeciesHi\], a[^\n]*\n\tret\n\.notEgg", src("home/audio.asm")) is not None)
check("DeterminePaletteID: PAL_EGG", "cp EGG" in src("engine/gfx/palettes.asm") and "ld a, PAL_EGG" in src("engine/gfx/palettes.asm"))
check("GetMonIconPointer: EggIcon", "ld hl, EggIcon" in src("engine/gfx/mon_icons_gx.asm"))
print("all OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
