# Johto trainer classes (Lot 14t)

12.4 gave the converted Johto maps trainers by mapping each Crystal class to the nearest GX class and appending its parties
after the Kanto ones ([johto-converter.md](johto-converter.md)). That was a stopgap: a Johto Youngster looked and paid like Kanto's,
Falkner was a Bird Keeper, the rival Silver a Kanto rival, and every party number (`R1PARTY_*`) was computed from the number of
Kanto parties of the class, so adding one Kanto party would have silently moved every Johto party after it.

Now each of the 53 Crystal classes that region 1 uses is **a class of its own**, `J_<CRYSTAL NAME>`, with Crystal's picture, palette,
French name, prize money and AI row, and a party list that only holds Johto parties. The Kanto classes and parties are untouched
(a test compares them with the commit this lot started from, byte for byte).

```mermaid
flowchart LR
    CR["pokecrystal<br/>gfx/trainers/*.png, attributes.asm,<br/>parties.asm"] --> CL["r1_classes.py<br/>SPEC + derived rows"]
    FR["pokecrystal-mobile-fra<br/>class and leader names"] --> CL
    GX["GX tables as committed<br/>(Kanto twins' rows, pictures, palettes)"] --> CL
    CL --> T["data/trainers/johto_*.inc<br/>names, pictures and money, AI, move choices,<br/>palettes, party pointers, class lists"]
    CL --> P["gfx/johto_trainers/*.png<br/>gfx/johto_trainer_pics.asm"]
    CL --> K["constants/johto_trainer_classes.asm<br/>johto_trainer_palettes.asm"]
    CR --> TR["r1_trainers.py"] --> L["data/trainers/johto_parties.asm<br/>one list a class, r1_party asserts each number"]
    TR --> RC["constants/johto_trainer_constants.asm<br/>R1CLASS_x, R1PARTY_x_y"]
```

`tools/gx/crystal_import/r1_classes.py` holds the one table (`SPEC`) and the rules; `r1_trainers.py` writes the party lists. Both run
from `python3 -m crystal_import.r1`, their output is committed, the build never runs them.

## Ids and tables

| | |
|---|---|
| Ids | the 49 classes of 11.x keep `$01-$31` (Yellow is `$31`); the Johto ones are **appended** from `$32` to `$66` in the order of the table below. Nothing is inserted in the middle, and a test compares every old id with the base. `NUM_TRAINERS` is 102 |
| How the tables grow | each table of [trainers.md](trainers.md) takes one `INCLUDE` of a generated file before its `assert_*_length`: the rows are never edited by hand |
| `TrainerNamePointers` | no Johto rows (that bank has no room for 106 bytes): `SaveTrainerName` answers `wTrainerName` for a class from `FIRST_JOHTO_CLASS` up, which is what every Kanto row that is not a string already did |
| Constants | `R1CLASS_<crystal name>` (what the converted scripts write) is `J_<crystal name>`; the Silver class is `J_SILVER` (Crystal's `RIVAL1`) |

| Ids | Classes |
|---|---|
| `$32-$39` | the eight leaders: Falkner (ALBERT), Whitney (BLANCHE), Bugsy (HECTOR), Morty (MORTIMER), Pryce (FREDO), Jasmine, Chuck, Clair (SANDRA) |
| `$3A-$3E` | the Elite Four and the Champion: Will (CLEMENT), Koga, Bruno (ALDO), Karen (MARION), the Champion (PETER): **one run of ids**, so the music code tests a range |
| `$3F-$40` | Silver (SILVER) and Red |
| `$41-$44` | the Rockets: grunts (male and female, ROCKET), executives (male and female, CAID) |
| `$45-$66` | the other 35: Beauty, Bird Keeper, Blackbelt, Boarder, Bug Catcher, Burglar, Camper, Cooltrainer (F, M), Firebreather, Fisher, Gentleman, Hiker, Juggler, Kimono Girl, Lass, Medium, Eusine, Officer, Picnicker, Pokéfan (F, M), Pokémaniac, Psychic, Sage, Sailor, Schoolboy, Scientist, Skier, Super Nerd, Swimmer (F, M), Twins, Youngster |

A Johto class that is the twin of a Kanto one (Youngster, Lass, Koga, Bruno ...) is a row of its own, so its parties are its own list, but it
copies the Kanto row's palette, money, AI and move choices: a Johto Youngster plays like a Kanto one. `CAMPER` and `PICNICKER` are the twins
of `JR_TRAINER_M` / `JR_TRAINER_F` (GX's pictures of those classes *are* Crystal's Camper and Picnicker), `CHAMPION` of `LANCE`, `GRUNTM` and
`GRUNTF` of `ROCKET`.

## Pictures

GX's Gen 2 trainer pictures (`gfx/gstrainers/`) already are Crystal's art with the shades of a 4-colour gray png. For each class the
converter reads Crystal's own png (`gfx/trainers/<name>.png`, 56x56, four shades) and **reuses the GX picture when the pixels are the same**
(22 of the 53 classes: Youngster, Koga, the Rocket grunt ...); the other 31 are written to `gfx/johto_trainers/` as the same kind of png and
built by the Makefile's `.png -> .2bpp -> .pic` rules, like every other picture.

"Trainer Pics" (bank `$13`) has 50 bytes left, so the 31 new pictures (about 10 KiB) live in two floating sections, **"Johto Trainer Pics 1"
and "2"**. The pointer of `TrainerPicAndMoneyPointers` says which section:

| Pointer | Section |
|---|---|
| `$4000-$7FFF` (a plain label) | "Trainer Pics" (every Kanto class, and the Johto classes that reuse a GX picture) |
| label `\| $8000` (bit 7 set) | "Johto Trainer Pics 1" |
| label `- $4000` (bit 6 clear) | "Johto Trainer Pics 2" |

`_LoadTrainerPic` (`engine/battle/core.asm`, +18 bytes in "Battle Core") reads the two bits back, puts the pointer right and loads the bank.
No WRAM was added, and a link battle still loads Red's picture. Two sections because the 31 pictures together are about 10 KiB (5.2 and 4.7) and one more bank-selection path
costs more code than it saves; both fit a bank with room to spare.

## Palettes

Crystal draws a trainer picture with the middle two colours of its png (`gbcpal`, black and white are fixed). The converter reads them (RGB
>> 3) and **reuses an existing `PAL_*` when the two colours are the same** (Sage is `PAL_CHANNELER`, Red `PAL_HERO`); a Johto twin keeps the
Kanto palette; the others get a new `PAL_J_<name>` appended to `constants/palette_constants.asm` and `data/sgb/sgb_palettes.asm` (24 new
palettes; ids are one byte, the table is far from full). `TrainerPalettes` has a row per class as before.

## Names

The official French ones (pokecrystal-mobile-fra). GX names a unique trainer by himself ("PIERRE" is Brock's class name), so a leader's
class name is his own name from the French parties (`ALBERT`, `BLANCHE`, `HECTOR`, `MORTIMER`, `FREDO` ...); a generic class takes the
French class name (`GAMIN`, `ECOLIER`, `CRACHE-FEU`, `PIQUE-NIQUE`, `POKéFAN` ...). The Rockets are `ROCKET` (grunts) and `CAID`
(executives, the name of their trainers upstream), Eusine is `EUSINE`, the rival `SILVER`. The battle intro prints the class name:
"ALBERT veut se battre!".

## Prize money and AI

**Money** is GX's rule (base x level of the last Pokémon): the Kanto twin's value, else Crystal's base reward x 3.6 (a Youngster's 4 is 14,
GX's own is 15; Beauty 22 is 79, GX's 70), capped at 99; the leaders, the Elite Four, the Champion and Red pay 99 as Kanto's do; Silver 54.

**AI** follows `docs/trainer-ai.md`:

| Class | Move layers | Item routine | Smart send-out | Switches |
|---|---|---|---|---|
| gym leaders | 1, 3, 4 | by Crystal's items: Hyper Potion = `SabrinaAI` (Pryce, Jasmine, Clair), Full Heal = `BrockAI` (Chuck), none = `GenericAI` | yes | at rematches only (after the League) |
| Elite Four, Champion | 1, 3, 4 | Koga, Bruno, the Champion: the Kanto twin's (`KogaAI`, `BrunoAI`, `LanceAI`); Will Max Potion = `LoreleiAI`, Karen = `LoreleiAI` | yes | yes |
| Silver | 1, 3, 4 | `Rival2AI` (Potion) | yes | no |
| Red | 1, 3, 4 | `Rival3AI` (Full Restore) | yes | yes |
| Rocket executives | 1, 3, 4 | `GenericAI` | yes | no |
| Rocket grunts | 1 | `GenericAI` (the Kanto Rocket's row) | no | no |
| Kimono Girls, Twins | none (Crystal's NO_AI) | `JugglerAI` (Crystal's SWITCH_OFTEN: GX's switching routine) for the Twins | no | |
| everyone else | the Kanto twin's row, else from Crystal's flags: BASIC = 1, SETUP without SMART = 2, TYPES / SMART / AGGRESSIVE / OFFENSIVE = 3, SMART with CAUTIOUS or RISKY = 4 | `GenericAI`, `JugglerAI` for Crystal's SWITCH_OFTEN | the Cooltrainers only | no |

The engine's lists by class got one macro line each (generated, `data/trainers/johto_class_lists.inc`): `SmartSendOutTrainers`,
`SmartSwitchTrainers`, `SmartSwitchRematchTrainers` (`smart_ai.asm`), `FemaleTrainerList` and `EvilTrainerList` (the engage music,
+21 bytes of ROM0), `HappinessGymLeaders`. **Music:** the 13 leader classes play the gym leader theme (`PlayBattleMusic` tests the id
range `FIRST_JOHTO_LEADER..LAST_JOHTO_LEADER`), Red the last-battle theme, the others the trainer theme.

## Parties

`data/trainers/johto_parties.asm` has one list a class (`FalknerJData:` ...), and the party numbers are positions in it:

```
FalknerJData:
	DEF __r1_party_no = 0
; FALKNER FALKNER1
	r1_party R1PARTY_FALKNER_FALKNER1
	trainer_party PARTY_ITEM | PARTY_MOVES | PARTY_MOVES_HI
	party_mon 7, PIDGEY, BERRY, GUST, ...
```

`r1_party` (`macros/scripts/johto_maps.asm`) asserts that `R1PARTY_x` equals the position, so the number is named, and a hand edit
that moves a party fails the build instead of changing which party a trainer fights. It no longer depends on Kanto's lists at all.

**PARTY_MOVES_HI** (`BIT_PARTY_MOVES_HI`, bit 5 of a party's flags): Johto's parties use moves of 256 and above (Mud-Slap, Spite ...), which a
byte cannot hold. With the flag a record has **one more byte**, bit j = the high bit of move j; `GiveRecordMoves` ORs it into the high-bit
nibble of `MON_BALL` (the 11.5 layout) after clearing the slots it replaces; `PartyRecordSize` counts the byte. The converter sets the flag
on a party that has such a move (it asks the assembler for the move values, so the aliases of Crystal's spellings count too). The macro asserts
that a move above 255 never goes into a party without the flag. 72 of the 332 parties of 14t carry it (335 since Lot 15c). A Kanto party is never read differently.

**Hand-written parties (Lot 16a).** A class can have parties that Crystal does not: `crystal_import/r1_extra_parties.py` holds them (the second Johto League: `R1PARTY_<WILL, KOGA,
BRUNO, KAREN, CHAMPION>_REMATCH`, six Pokemon of levels 61-72 with an item and a nature each), and `r1_trainers.emit` writes them AFTER the Crystal parties of their class, so the
numbers of Crystal's never move ([johto-league.md](johto-league.md)). The count is 341 (Lot 16b: Gold's team, `R1PARTY_RED_GOLD`). The class `J_RED` is Gold's since 16b: French name `GOLD`, Crystal's player picture, a gold palette ([johto-postgame.md](johto-postgame.md)).

## Tests

`tools/gx/tests/johto/`:

| Test | Checks |
|---|---|
| `b14t_classes` | the 49 Kanto ids unchanged, the 53 appended, every table row of both ROMs (names, pointer flags, money bytes, AI routine, move choices, palettes, party pointers, the smart AI lists), `ReadTrainer` on all 335 parties (Lot 15c: +3) (species words, levels, items, moves with the 9th bit), the music of every class, `SaveTrainerName` |
| `b14t_pics` | for each of the 53 classes a real battle intro: the 56x56 picture on screen is exactly Crystal's png in the class's palette, the name on the box; the three picture paths; the contact sheet (below) |
| `b14t_battles` | real battles started the way the converted scripts do (`loadtrainer` + `startbattle`, the maps' own `R1CLASS_` / `R1PARTY_` constants): Youngster Mikey on Route 30 (also a turn and the win), Falkner in the Violet gym, Silver in Cherrygrove with the three starter teams |
| `b14t_parity` | the Kanto trainers against `b5fd717a` built from git: 966 `ReadTrainer` dumps (normal, HARD, every gym lone move), the 49 rows of every table in both ROMs, the music, the defeat names, the engine lists |

The contact sheet of every picture as the game draws it (x3, nearest) is `~/Images/pokemon-gx-tests/johto-trainers/contact_sheet_x3.png`.

## Room

ROM0 569 -> 548 bytes free (the two encounter lists). "Battle Core" +18 B (`_LoadTrainerPic`). The Johto data (names, rows, 335 parties, 31 pictures
of about 10 KiB, the palettes) is in floating ROMX: the release ROM has all of it (the classes are real, the maps still are debug-only), about
19 KiB. WRAM: none. Save: nothing saved is indexed by trainer class; the Kanto ids are unchanged.

## Findings

- GX's `gstrainers` pictures are pixel for pixel Crystal's (index 0-3 = shades 255, 170, 85, 0), which is why 22 classes cost no ROM.
- `TrainerNamePointers` sits in "Battle Engine 3" with `0` bytes to spare in the release layout: the 53 rows overflowed it by 49 bytes, so the
  Johto classes take the "no row" path of `SaveTrainerName`.
- Held item `PINK_BOW` (one party) is still the placeholder `POTION` of `johto_aliases.asm` until Lot 14's item list lands; every species and move
  of the parties is real.
- `b73_struct_audit` fails on this base for `engine/pokemon/breeding.asm` and `constants/breeding_constants.asm` (the 13c merge); it is not
  from this lot (the lot's own count for `read_trainer_party.asm` is updated there).
