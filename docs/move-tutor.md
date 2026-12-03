# Move Tutor, Move Reminder, Move Deleter

Four NPCs in **Mr. Psychic's house** (MR. PSY in the French game; Saffron City = SAFRANIA, south-east house) bring the
modern move services to Gen 1:

| NPC | Sprite / position | Service | Cost |
|-----|-------------------|---------|------|
| Move Tutor (the MAITRE des ATTAQUES) | Gentleman (2, 1) | Teaches the 27 tutor moves (`CRUNCH` … `ZEN_HEADBUTT`, then `RETURN`, `FRUSTRATION` and `HIDDEN_POWER`) to compatible species | 1500 / 3000 / 5000 ¥ |
| Move Tutor 2 (B9.12) | Beauty (6, 1) | Teaches the 5 weather and attraction moves (`RAIN_DANCE`, `SUNNY_DAY`, `SANDSTORM`, `SNOWSCAPE`, `ATTRACT`: DANSE PLUIE, ZENITH, TEMPETESABLE, CHUTE NEIGE, ATTRACTION) | 1500 ¥ each |
| Move Reminder (the RAPPELEUR) | Super Nerd (0, 4) | Re-teaches a level-up move the mon could know at its level | free |
| Move Deleter (the EFFACEUR) | Gramps (7, 5) | Forgets any move, **HMs included**, as long as one move remains | free |

Saffron is reachable once the Silph Co. guards leave, i.e. mid-game, when most of the
GX moves start to matter (Steel / Dark / Fairy / Dragon / Ghost STAB).

Code: [engine/events/move_tutor.asm](../engine/events/move_tutor.asm) (section
`Move Tutor`), data: [data/moves/tutor_moves.asm](../data/moves/tutor_moves.asm)
(generated), map: `scripts/MrPsychicsHouse.asm`, `data/maps/objects/MrPsychicsHouse.asm`.

## Flows

```mermaid
flowchart TD
    T[Talk to a tutor<br/>list 1: 27 moves, list 2: 5 moves] --> L[List of its moves with prices<br/>MOVESLISTMENU]
    L -- B --> Bye
    L -- move --> P{Pay the price?}
    P -- no --> L
    P -- not enough money --> L
    P -- yes --> M[Party menu TUTOR_PARTY_MENU<br/>APTE / PAS APTE]
    M -- cancel --> L
    M -- PAS APTE / already known --> M
    M -- APTE --> LM[predef LearnMove<br/>may ask which move to forget]
    LM -- gave up --> L
    LM -- learned --> Pay[Subtract money] --> L

    R[Talk to the reminder] --> RM[Party menu] --> RL{Moves to remember?}
    RL -- none --> Bye
    RL -- list --> RLM[predef LearnMove] --> Bye

    D[Talk to the deleter] --> DM[Party menu] --> D1{Only one move?}
    D1 -- yes --> Bye
    D1 -- no --> DC[Choose a move] --> DY{Confirm} -- yes --> Del[Shift moves and PP up] --> Bye
```

## How it reuses the engine

| Need | Reused piece | Change |
|------|--------------|--------|
| Scrolling move list with prices | `DisplayListMenuID` with `MOVESLISTMENU` (existed, unused: "XXX where is this used?") | prices come from `GetItemPrice`, which reads entry `id - 1` of the table at `wItemPrices`; the tutor points `wItemPrices` at `TutorMovePrices - (FIRST_TUTOR_MOVE - 1) * 3`, so the table only covers the tutor moves. `GetItemPrice`'s hard-coded bank `$f` for this list type became `BANK(TutorMovePrices)`. On selection, the list now fetches a move name (it used to call `GetName` on the item names). |
| APTE / PAS APTE in the party menu | `TMHM_PARTY_MENU` path of the party menu | new type `TUTOR_PARTY_MENU` (same display, message "Enseigner à quel POKéMON?") |
| Compatibility test | `predef CanLearnTM` | moves `>= FIRST_TUTOR_MOVE` branch to `CanLearnTutorMove`, which tests a bit in `TutorCompatibility`. `tms.asm` moved out of the full *Battle Engine 1* bank into the tutor section so the branch is a plain `jp` (a far call would clobber the result in `c`). |
| Learning, "forget a move?" | `predef LearnMove`, `CheckIfMoveIsKnown` | none |
| Paying | `StringCmp` on `wPlayerMoney` / `hMoney`, `SubtractAmountPaidFromMoney` | none (same as the marts) |
| Reading the learnsets (reminder) | `EvosMovesPointerTable` (another ROM bank) | new home routine `GetFarByte` (`a` = bank, `hl` = address) |
| Choosing a move to forget (deleter) | box of `TryingToLearn` | copied as `ChooseMoveFromMoveList`; `FormatMovesString` reused |

### Move lists in WRAM

WRAM0 is full, so the lists live in the 30-byte `wBuffer` union, from `wBuffer + 1`:
`FarCopyData` stores its bank byte in `wBuffer + 0` and is called by the list engine's
callees. A list holds at most 27 moves (count + moves + `$ff`); the tutor's has 27 since Hidden Power ([hidden-power.md](hidden-power.md)): it is full.

### Two lists, one code (B9.12)

Hidden Power filled `wBuffer`, so the five moves of B9.12 could not join list 1. A second NPC, Beauty at (6, 1) next to the
bookshelf, has its own list. Both NPCs run the same routine, `MoveTutorList`: `MoveTutor` and `MoveTutor2` set `b` = the first
move of the list, `c` = its length and `hl` = the greeting, and the routine keeps `bc` on the stack (under the saved scroll offset)
until `MoveTutorBye`, which every path out goes through. A list is a run of consecutive move ids (`CRUNCH`..`HIDDEN_POWER`, then
`RAIN_DANCE`..`ATTRACT`), so it is filled with a counter, not a table.

The two lists **share** `TutorMovePrices` and `TutorCompatibility`: one row per move from `CRUNCH` (`NUM_TUTOR_ROWS` = 32 = 27 + 5),
so `CanLearnTutorMove` and `GetItemPrice` are unchanged apart from one thing: `GetItemPrice` took every id from `HM01` ($C4) as a TM, and
`CHUTE NEIGE` ($C4) and `ATTRACTION` ($C5) now reach it from the tutor list, so it skips that test when `wListMenuID` is `MOVESLISTMENU`
(2 bytes of ROM0: one `jr z` on the flags of the bank test above it). Tutor 2's greeting: "Pluie, soleil, sable ou neige... Je t'apprends à changer le temps, et à séduire! Tu en veux une?"
Option set aside: one list of 32 moves in a larger buffer (`wBuffer` is the only one proved safe across the list menu, the party menu
and `LearnMove`).

### Reminder list

For the party mon: its level-1 moves (base data, `wMonHMoves`) plus every learnset
move whose level is at or below the mon's level, minus the moves it knows,
without duplicates. The learnset is sorted by level, so the scan stops at the first
higher level. Pre-evolution moves are not included (same as the games).

### Deleter

`DeleteMoveSlot` shifts the following moves **and their PP bytes** (PP Ups bits
included, they belong to the move) up one slot and clears the last one. The Gen 1
rule "HMs cannot be forgotten" only lives in `TryingToLearn`; the deleter bypasses it
on purpose, which is its whole point.

## Data generation

`tools/gx/gen_tutor.py <pokeapi csv dir>` writes `data/moves/tutor_moves.asm`:

- **Prices** by power tier (Return and Frustration are overridden, below): 1500 ¥ (power ≤ 60, status moves), 3000 ¥ (≤ 85),
  5000 ¥ (> 85, and Outrage).
- **Compatibility**: one `TUTOR_FLAGS_LENGTH`-byte (25) bit array per move, bit
  `index - 1` = internal species index, so the game tests `wCurPartySpecies` directly
  (no Pokédex lookup). Rule, the same as the TM flags: PokeAPI lists the move for the
  species' default form **by any method in any game** (`pokemon_moves.csv`).
  `FOSSIL_KABUTOPS`, `FOSSIL_AERODACTYL` and `MON_GHOST` are display-only indexes and
  are skipped.

Re-run it whenever species or tutor moves are added (needs `pokemon.csv`,
`moves.csv`, `pokemon_moves.csv` from
`https://github.com/PokeAPI/pokeapi/tree/master/data/v2/csv`).

Return and Frustration (B5.10) are two of the entries (IDs `$BE`, `$BF`, the TM item IDs
being full). They are in `NEW_MOVES` of `add_moves.py` like the others (added by hand, not by
`main()`), with one price override in `gen_tutor.py`: **5000 ¥ for Return** (up to 102 power,
a top-tier move) and **1500 ¥ for Frustration** (strong only on an unhappy mon, so
entry level). Their power is variable, see [happiness.md](happiness.md#return-and-frustration-b510);
the info box shows `PUI/---` for them (table power 1), like the other fixed or variable
moves. Compatibility follows the same rule as every tutor move (PokeAPI, any method, any game):
186 species; the 7 that cannot are Ditto, Weedle, Kakuna, Caterpie, Metapod, Magikarp and
Annihilape.

Species per move (2026-10-14): Iron Tail 90, Shadow Ball 60, Zen Headbutt 54, Charm 52,
Outrage 40, Crunch 35, Shadow Claw 33, Iron Head 32, Dazzling Gleam 30, Dragon Pulse
29, Dark Pulse 26, Dragonbreath 21, Play Rough 19, Draining Kiss 19, Metal Claw 16,
Feint Attack 15, Flash Cannon 15, Sweet Kiss 14, X-Scissor 14, Night Slash 12, Dragon
Claw 11, Moonblast 9, Fairy Wind 7, Meteor Mash 2, Return 186, Frustration 186 (2026-11-16), Hidden Power 186 (2026-12-01, 3000 ¥).
List 2 (B9.12, 1500 ¥ each, status moves): Rain Dance 144, Sunny Day 148, Sandstorm 52, Snowscape 48 (Snowscape for 17, SV only, or Hail
for the 31 more of Gen 3-8: Snowscape replaced Hail in the Gen 9 TMs, `ALSO` in `gen_tutor.py`), Attract 174.

## Pitfalls found while building it

- **`DisplayListMenuID` writes the chosen list index into `wWhichPokemon`.** The
  reminder picks the mon first, so it saves and restores `wWhichPokemon` around the
  list (otherwise the move went to party slot = list index).
- **Map sprites over menu boxes.** A box drawn with `TextBoxBorder` from an NPC text
  needs `UpdateSprites` afterwards to hide the sprites behind it. This also fixes the
  vanilla "Which move should be forgotten?" box when `LearnMove` runs from an NPC.
- **Text sound commands** (`sound_get_item_1`) must follow a terminated segment
  (`text "!@"`), then `text_promptbutton` / `text_end`; inside an open `text` segment
  the command byte prints as a glyph.

## Test

B9.12: `moves/b912_tutor_list2.py` (list 1 still 27 moves; list 2 = `$C1`-`$C5` with the info box of each in both rule sets and a contact
sheet; compatibility 144 / 148 / 52 / 48 / 174, species chosen by the table; a Pokémon that cannot learn DANSE PLUIE is refused and
nothing is paid, one that can pays 1500 and gets it with 5 PP) and `moves/b912_new_moves.py` (`GetItemPrice` in and out of the tutor list).

`tools/gx/tests/move-tutor/c_move_tutor.py` (see `tools/gx/tests/README.md`)
(video `~/Images/pokemon-gx-tests/move-tutor/c_move_tutor.mp4`): Kadabra learns Shadow Ball (BALL'OMBRE)
(forgets Psybeam (RAFALE PSY), money 20000 → 17000 ¥), Moonblast (POUV.LUNAIRE) is PAS APTE for the whole debug
party, Kadabra remembers Teleport (TELEPORT), Exeggutor (NOADKOKO) forgets SURF (STRENGTH and its PP move
up, slot 4 cleared).
