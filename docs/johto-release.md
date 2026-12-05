# Lot 16: Johto in the release ROM

Until Lot 15, everything of Johto sat behind `IF DEF(_DEBUG)` (about 160 gates in 60 files): the release ROM was byte-identical to the 10.0 one, so each
lane could be built and reviewed without touching what players run. Lot 16 removes those gates. `make` builds the same Johto in both ROMs; what stays
debug-only is test content, not Johto.

```mermaid
flowchart LR
    SRC["sources"] -->|"-D _RED"| REL["pokered.gbc (release)<br/>Kanto + Johto + the two leagues"]
    SRC -->|"-D _RED -D _DEBUG"| DBG["pokered_debug.gbc<br/>+ the test content below"]
```

## What is in the release now

The region switch and its tables, the T1 renderer and the 31 Johto tilesets, the 224 converted maps (scripts, texts, trainers, sprites, wild data,
items, machines), the script VM, the Johto field moves (ice, pits, Waterfall and Whirlpool, Headbutt, Rock Smash), the Johto League (16a), Mt. Silver,
Gold and Yellow's last fight (16b), the roaming beasts, Strength boulders and the carpet warps (15d), the Johto town map and trainer card, the hub's two
doors (east: Route 26 with Prof. Oak's letter, [johto-chen-letter.md](johto-chen-letter.md); west: Route 28 with the sixteen badges and the League),
the Kanto leaders' rematches behind the Johto League, and the Kanto-side rumours.

## What stays debug-only

| Content | Why it stays |
|---|---|
| `TEST_MON_1..3` (the species of 256 and above, `ESSAI1-3`), their rows in every species table, `evos_moves_test.asm`, the two trades that name them, the three extra super-rod and random-trainer entries | tests of the 16-bit species engine; a release must not draw them |
| `GXJ_TEST_A` / `_B` (the two debug maps, `EVENT_GXJ_*`, `EVENT_GXVM_*`, `script_vm_test.asm`, the spike's talks and coord events on Pallet Town) | the 12.3 VM spike; their ids stay in the tables (map ids are save-stable) and point at a stub in the release, no warp reaches them |
| `DebugMenu`, `debug_party.asm`, `DebugPressedOrHeldB`, the Oak speech skip, `hook_tests.asm`, `GXHookTestSite0`, `_ContTextNoPause`, SELECT in a text | tooling |

The release stays the 2 MB MBC3+TIMER+RAM+BATTERY image (`b15d_release_parity` pins the header and the symbol sets).

## Room (release ROM, measured at the end of Lot 16)

- Floating ROMX 309 KiB free (the 510 KiB of Johto the budget still projected at 11.0 are built: `johto_budget.json` has every item `built`).
- ROM0 713 B free (it was 483 B with a Kanto-only release; Johto's region hooks, badge reads and the T1 collision window took about 247 B, which left 236 B until the P2 step moved the Pokédex flags, the machine names and the move lookups to ROMX: `home-budget.md`). The floor of 300 B that `natures/b72_calcstat_golden.py` and `johto_budget.py` assert holds with 413 B to spare; the open point of the earlier draft is closed.
- WRAM, HRAM, SRAM: no change; the hook table's last id (`$ff`, `HOOK_J_HOP`) is used, no Johto hook is left.

## Rules that changed with the release

- **The Kanto leaders' rematches re-lock.** Since 16a the eight rematches wait for the Johto League. A player who unlocked them after the Kanto League
  finds them locked again until he wins the Johto one. **This goes in the release notes.**
- **Waterfall and Whirlpool need the HM as well as the badge** (Crystal's rule): HM07 / HM06 in the TM case, the Rising / Glacier badge. The gate
  (`JohtoFieldMoveGate`) answers 1 for the badge and 2 for the machine; the party menu says which one is missing.
- **The Diploma counts Kanto only** (`CeladonMansion3F`: the 193 numbers of the first Pokédex range, Mew discounted). Oak's aides and posters keep the
  national total, as Crystal's. A Johto count has no reward: a Johto completion gift is a new feature and is only proposed.
- **Ledges follow Crystal** (`HOOK_J_HOP`, `JohtoT1LedgeInput`): a hop cell is walked on from any side, and the jump starts from it. Before, the hop cell
  ahead was jumped at once and was a wall otherwise, so the rim of Route 44's plateau, which is a row of hop cells and the only way to the Ice Path door,
  could not be walked ([johto-story-d.md](johto-story-d.md), open point 1: closed; `b16_route44` walks Mahogany to the door). The Ice Path slide goes on
  onto a hop cell the way Crystal's does.
- **Items are real**: the Rainbow Wing, Silver Wing, Basement Key, Red Scale, Blue Card, HM06 / HM07 and the treasures have ids ($C4-$D0) since the machine
  lot, so the two story patches that existed only because an item was a stand-in (Tin Tower roof, Rocket base B2F) are gone and Crystal's `checkitem` /
  `verbosegiveitem` run unchanged.

## Bugs found by the first build of everything together

Merging the lanes for the first time exposed three faults that no lane could see alone; each has a test or a link-time assert now.

1. **`JohtoCarpetWarp` called `JWFeetClass` with a plain `call`** from a different bank: `main.asm` included `johto_roam.asm` after `johto_league.asm`, which
   opens its own section, so the carpet hook (run at every step of every region-1 map) landed in another bank and executed padding. `johto_roam.asm` is
   included right after `johto_wild.asm` and asserts `BANK(JWFeetClass) == BANK(JohtoCarpetWarp)`.
2. **`push_boulder.asm` called bank 3's `DiscardButtonPresses` with a plain `call`** after 16a moved the file to its own bank. Inlined (three stores).
3. **Tests read a ROMX table through whichever bank was mapped** (`b15d_roam`): they now read it from its own bank.

A scan of the other moved files found no further plain cross-bank call; a `farcall`/`homecall` is the rule when a routine leaves its bank.

## Tests

`b15d_release_parity` (what the release holds and does not, 2 MB header), `b16_route44` (the walk), `b16c_chen` (the letter), the `release has no ...` pins
of `b105c`, `b121_audit`, `b123_data`, `b123_events`, `b124_converter`, `b16a_kanto_parity` and `b13b_assets_data` now assert the opposite, and the
byte-identical pin of `b122b_kanto_parity` is replaced by the symbol checks (the Kanto session against the base build stays).
