#!/usr/bin/env python3
"""Species width checker (skeleton from 11.0, grown in 11.1): every access to a species id that is still 8 bits.

Species ids become 16 bits in 11.4 (model H, docs/save-v6-plan.md): the low byte stays where it is, the high byte is
struct byte 26 or a `*Hi` byte of the transient block. The names below carry a species or a Pokédex number: every
`w...Species...` symbol (struct fields included), `MON_SPECIES`, `wPokedexNum`, `wNamedObjectIndex`, `wCurOpponent`,
`wMonHIndex`, the starters, the fossil and the wild slots (their high bytes live in the persistent part of W1's range); since 11.1
also the routines that take a species (`GetMonHeader`, `GetMonName`, `PlayCry`...) and every species constant or `NUM_POKEMON` used
as an operand of an instruction (`cp PIKACHU`, `ld a, MEW`, `cp NUM_POKEMON_INDEXES`), not in `db` / `dw` data.
Name heuristics: 0 sites does not mean done (they still miss reads relative to `hl`).
`width_sites.py` has the rules, the baseline and the marker `; species-lo ok` (an access that means
only the low byte). `make check` runs it; it fails only when a file gains a site over the baseline.

Usage: species_width.py [--list | --files | --write]
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import width_sites  # noqa: E402

MARKER = "; species-lo ok"
BASELINE = Path(__file__).resolve().parent / "species_width_baseline.json"

EXPLICIT = {"MON_SPECIES", "wPokedexNum", "wNamedObjectIndex", "wCurOpponent", "wMonHIndex",
            "wRivalStarter", "wPlayerStarter", "wFossilMon", "wGrassMons", "wWaterMons",
            # (11.1) the routines that take a species and read its high byte from the same place from 11.4 on: a caller that
            # reaches them without naming one of the symbols above is still a site
            "GetMonHeader", "GetMonName", "PlayCry", "GetCryData", "IndexToPokedex", "PokedexToIndex"}
PATTERN = re.compile(r"w\w*Species\w*")
# (11.4) the high bytes themselves are not accesses to an 8-bit id: wCurSpeciesHi, wEvoOldSpeciesHi, wPokedexNumHi...
HI_SUFFIX = "Hi"
# the high byte(s) that an access to a low byte pairs with: its own `<name>Hi` by default, else the argument byte of the routine
# or the struct byte (docs/species16.md). A high byte of another variable does not count.
STRUCT_HI = {"MON_SPECIES_HI", "GetStructSpecies16", "GetPartyMonSpeciesHi", "GetEnemyMonSpeciesHi"}
# (11.4 b) the helpers of home/species16.asm that carry both bytes of a species between the persistent pair
# (wCurPartySpecies / wCurPartySpeciesHi) and the argument bytes: a line next to one of them is converted
CUR_PARTY_HELPERS = {"SetCurPartySpecies", "GetCurPartySpecies", "CurPartyToCurSpecies", "CurPartyToNamedObject", "CurPartyToPokedexNum",
                     "PlayCurPartyCry", "GetPartyMonSpecies16", "GetEnemyMonSpecies16", "GetBoxMonSpecies16", "SetListMenuMonSpecies"}
# (11.4 c) the routines of home/species16.asm that set wCurSpeciesHi from one of the battle's species pairs
BATTLE_TO_CUR = {"BattleMonToCurSpecies", "EnemyMonToCurSpecies", "BattleMon2ToCurSpecies", "EnemyMon2ToCurSpecies"}
# (11.4 e) the routines that read or print the pair wPokedexNum / wPokedexNumHi as a 16-bit Pokédex number
DEX_PAIR_HELPERS = {"DexFlagActionNum", "PrintDexNum", "IsPokemonBitSet"}
PAIRS = {
    "wCurSpecies": {"wCurSpeciesHi", "CurPartyToCurSpecies", "GetStructSpecies16"},
    "wPokedexNum": {"wPokedexNumHi", "CurPartyToPokedexNum", "GetCurPartySpecies"} | DEX_PAIR_HELPERS,
    "wCurPartySpecies": {"wCurPartySpeciesHi"} | CUR_PARTY_HELPERS,
    "wNamedObjectIndex": {"wNamedObjectIndexHi", "wPokedexNumHi", "CurPartyToNamedObject"},
    "MON_SPECIES": STRUCT_HI, "wPartySpecies": STRUCT_HI, "wEnemyPartySpecies": STRUCT_HI, "wBoxSpecies": STRUCT_HI,
    "wMonHIndex": {"wMonHIndexHi"}, "wCurOpponent": {"wCurOpponentHi"},
    "GetMonHeader": {"wCurSpeciesHi", "CurPartyToCurSpecies"} | BATTLE_TO_CUR, "PlayCry": {"wCurSpeciesHi"} | BATTLE_TO_CUR,
    "GetMonName": {"wNamedObjectIndexHi", "wPokedexNumHi", "CurPartyToNamedObject"}, "IndexToPokedex": {"wPokedexNumHi"} | DEX_PAIR_HELPERS,
    "PokedexToIndex": {"wPokedexNumHi"} | DEX_PAIR_HELPERS,
    # (11.4 c) the battle's four species bytes and the routines that hand a pair to a lookup (home/species16.asm)
    "wBattleMonSpecies": {"wBattleMonSpeciesHi", "BattleMonToCurSpecies", "PlayBattleMonCry", "GetStructSpecies16"},
    "wEnemyMonSpecies": {"wEnemyMonSpeciesHi", "EnemyMonToCurSpecies", "PlayEnemyMonCry", "GetStructSpecies16"},
    "wBattleMonSpecies2": {"wBattleMonSpecies2Hi", "BattleMon2ToCurSpecies"},
    "wEnemyMonSpecies2": {"wEnemyMonSpecies2Hi", "EnemyMon2ToCurSpecies", "PlayEnemyMon2Cry"},
    # (11.4 f) an in-game trade's two species: their high bytes are the traded mons' (engine/events/in_game_trades.asm)
    "wInGameTradeGiveMonSpecies": {"wTradedPlayerMonSpeciesHi"}, "wInGameTradeReceiveMonSpecies": {"wTradedEnemyMonSpeciesHi"},
}
# a struct's own first field (wPartyMon1Species, wLoadedMonSpecies): its high byte is struct byte MON_SPECIES_HI
STRUCT_NAME = re.compile(r"w(Party|Enemy|Box|Loaded)Mon\d*Species")
WINDOW = 4
LABEL = re.compile(r"^[A-Za-z_]\w*::?")


def _constants():
    """The species constants of constants/pokemon_constants.asm (and the counts that loop over them), for the constant rule."""
    names = {"NUM_POKEMON", "NUM_POKEMON_INDEXES"}
    src = Path(__file__).resolve().parents[2] / "constants/pokemon_constants.asm"
    if src.exists():
        for line in src.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*const (\w+)", line)
            if m and m.group(1) != "NO_MON":
                names.add(m.group(1))
    return names


CONSTANTS = _constants()


def is_symbol(name):
    if name in HI_NAMES:
        return False
    return name in EXPLICIT or bool(PATTERN.fullmatch(name))


def _hi_names():
    """The `*Hi` bytes of ram/wram.asm: every label declared between wGXV6Transient and wGXV6PersistentEnd that ends in Hi."""
    names = set()
    src = Path(__file__).resolve().parents[2] / "ram/wram.asm"
    if src.exists():
        for line in src.read_text(encoding="utf-8").splitlines():
            m = re.match(r"(w\w+Hi)::", line)
            if m:
                names.add(m.group(1))
    return names


HI_NAMES = _hi_names()


def converted(lines, i, name):
    """True when the line `i` (0-based) names the low byte of a 16-bit access: its own high byte (PAIRS, or `<name>Hi`) is named
    within WINDOW lines of the same routine (no global label in between)."""
    want = PAIRS.get(name) or ({name + HI_SUFFIX} | STRUCT_HI if STRUCT_NAME.fullmatch(name) else {name + HI_SUFFIX})
    for step in (-1, 1):
        j = i
        for _ in range(WINDOW):
            j += step
            if not 0 <= j < len(lines) or LABEL.match(lines[j]):
                break
            if any(n in want for n in IDENT_RE.findall(width_sites.strip_comment(lines[j]))):
                return True
    return False


IDENT_RE = re.compile(r"[A-Za-z_]\w*")


def is_const(name):
    """A species constant as an operand: `cp PIKACHU` also matches a Johto species whose low byte is $19 once ids are 16 bits."""
    return name in CONSTANTS


if __name__ == "__main__":
    sys.exit(width_sites.main("species", "species-id", is_symbol, MARKER, sys.argv[1:], BASELINE, is_const, converted))
