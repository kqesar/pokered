# Johto's wild Pokémon, fishing, headbutt trees and Rock Smash rocks (Lot 14w)

The converter of [johto-converter.md](johto-converter.md) wrote Crystal's wild data as data only. This page is the engine side, as built:
grass by period, surf, the fishing groups, Headbutt and Rock Smash, all of them only in **region 1** (`wCurRegion = 1`) and only in the
debug ROM until Lot 14 ships the region. **Kanto is untouched**: every site is a region test in front of the old code, the release ROM is
byte-identical to the base commit (SHA-1 `52afe13d...`), and a parity test compares the Kanto behaviour of the two debug builds.

```mermaid
flowchart LR
    subgraph data["Wild Data bank (floating, the bank of NothingWildMons)"]
        P["Region1WildDataPointers<br>wild rows, 3 periods + water"]
        F["Region1FishGroups<br>Region1TimeFishGroups"]
        T["Region1TreeMons<br>Region1TreeMonMap"]
    end
    LW["LoadWildData / ReloadGrassWildData<br>(ReadWildByte reads the bank of NothingWildMons)"] -->|"GetMapWildData: JohtoMapWildData"| P
    TE["TryDoWildEncounter"] -->|"JohtoWildRate / JohtoOnWater<br>class of the tile at (8, 9)"| LW
    ROD["ItemUse*Rod"] -->|"JohtoFish (rod in d)"| F
    A["A press: FieldMoveOnA"] -->|"tree tile + HEADBUTT"| S["VM scripts (Johto Wild bank)"]
    M["START > POKéMON > C-BOULE / E-ROC"] -->|"arms the script, the tick runs it"| S
    R["rock object: jumpstd SmashRockScript"] --> S
    S -->|"callasm JohtoTreeMonEncounter / JohtoRockMonEncounter"| T
```

## Why the data is in the "Wild Data" section

`ReadWildByte` reads every wild row from `BANK(NothingWildMons)`. Making the bank a per-region choice would have cost bytes in bank 3 (85 B
left) and a test of the region in a loop that runs at every map load. Region 1's tables are therefore **in the same section**
(`main.asm`, `IF DEF(_DEBUG)`, one `INCLUDE`), and `GetMapWildData` only changes *which pointer table* it reads: Kanto's
`WildDataPointers` (bank 3) or `Region1WildDataPointers` (read with `GetFarByte` by `JohtoMapWildData`). The two debug maps (ids 224, 225)
have no row and answer `R1NothingWildMons`. The period logic (`LoadGrassWildData`, `ReloadGrassWildData`, `wGrassMonsHi` / `wWaterMonsHi`
of [species16.md](species16.md) 11.4 f) is not touched: the rows are the Kanto format.

## Crystal's rules, one by one

**Is there an encounter here?** Crystal's `CanEncounterWildMon`: in a cave or a dungeon anywhere, elsewhere only on a tile whose collision
class is in `CheckGrassCollision` (tall and long grass `$18`, `$14`, `$08`, `$28`, water `$29`, `$48-$4c`), and never on ice (`$23`, `$2b`).
Johto's tiles are renumbered ([t1-renderer.md](t1-renderer.md)): the number says nothing, the class does. `JohtoWildRate` asks the band
table of the tileset (`JWTileClass`, the same lookup as `JohtoT1TileClass`, which answers through `a` and so cannot be far-called) for the
tile at `(8, 9)`, the bottom-left tile of the player's cell, which is what the collision probes use and what Crystal's `wPlayerTileCollision`
is. The old 12.1 test of the environment ("a town or a route has no encounter off the grass") became the cave / dungeon test.
`TryDoWildEncounter` branches to three small blocks at the end of the routine (a long `jr` would not reach):
rate, table (grass or water: Crystal's `CheckOnWater`, the permission table of `collision_permissions.asm` as an 8-byte bitmap) and the
water level bonus.

**Which Pokémon?** The 10 GX slots with `WildMonEncounterSlotChances`. Crystal's grass slots (30, 30, 20, 10, 5, 4, 1 %) and water slots
(**60, 30, 10 %**) are spread over them by the converter. The first converter version had water at 70 / 20 / 10: Crystal's
`probabilities.asm` says 60 / 30 / 10, so the water slots changed to `(0 1 2 6) (3 4 5) (7 8 9)` (154, 75 and 27 of 256). Surf encounters
get Crystal's **+0 to +4 levels** (35, 30, 20, 10, 5 %), grass none (`JohtoWaterLevelBuff`).

**Fishing.** Crystal's `FishGroups`: a map names a group (`Region1MapAttributes` +2, low nybble, 13 groups); a group has a bite chance
and three rod tables of `chance, level, species` rows (the first row whose chance is not below the roll wins), some rows pointing at
`TimeFishGroups` (22 rows: a day and a night species and level; GX's morning counts as day). `JohtoFish` is `Fish`; its rows are 3 bytes
like a `wild_mon` row with a leading chance (`fish_mon`: the level byte carries the species' high byte, `fish_time`: level byte `$ff`).
The three rods call it from their entry (`ld a, rod / jp z, JohtoRod` after `FishingInit`: 7 bytes each in bank 3), and `RodResponse` is
shared, so the bite animation and the opponent word are the Kanto code. `IsNextTileShoreOrWater` asks the class of the tile in front
(`JohtoNextTileWater`: Crystal's `WATER_TILE` permission). The swarm groups (Qwilfish, Remoraid) are in the table, no GX flag picks them.

**Headbutt.** Crystal's `TreeMonEncounter` as it is: a map has a tree set (`Region1TreeMonMap`, low nybble: none, canyon, town, route,
Kanto, lake, forest, rock) with a common and a rare table; the *score* of the tree decides the chance (bad 10 %, good 50 %, rare 80 % and
the rare table) and is `((x * y + x + y) / 5) mod 10` of the tree's coordinates (**+4**, Crystal's own offset) minus the trainer ID
mod 10. `SelectTreeMon` draws `RandomRange(100)` against the percent column. Tree tiles are the classes `$15` and `$1d`.
**Rock Smash**: the rock set of the map (high nybble: Route 40, Cianwood, Dark Cave entrance, Slowpoke Well B1F), 40 % of an encounter,
KRABBY 90 / SHUCKLE 10.

**The scripts** are the VM's ([script-vm.md](script-vm.md)), in the section "Johto Wild": `JWHeadbuttAskScript` (A press: the question,
yes / no, the move's text, the shake, the encounter or "Non. Rien..."), `JWSmashRockScript` (the std script table entry of
`SmashRockScript`, which every rock object of the converted maps already jumps to: "Un POKéMON peut le briser." without the move,
the question with it, the rock disappears, the encounter). They call `callasm JohtoTreeMonEncounter` / `JohtoRockMonEncounter`, which
leave the opponent word and level where `loadwildmon` would and the result in `wGXScriptVar`; `startbattle` does the rest.

### Where the player triggers them

| Way | Headbutt | Rock Smash |
|---|---|---|
| A press | `FieldMoveOnA` (region 1) -> `JohtoFieldMoveOnA` (movement fork) then `JohtoWildFieldMoveOnA`: the facing tile is a headbutt tree and a party Pokémon knows HEADBUTT | the rock is an object: its script is `SmashRockScript` |
| Party menu | `C-BOULE` (field move name 10), needs the tree in front | `E-ROC` (name 11), needs a rock object in front (movement kind `SMASHABLE_ROCK`) |

ROCK SMASH is a move of 256 and above, which `GetMonFieldMoves` never listed: the 9-bit branch finds it in `RockSmashFieldMoveRow`
(region 1 only), and **names 10 and 11 are skipped in Kanto**, so a Kanto Pokémon that knows HEADBUTT shows what it showed before.
The party menu cannot run a VM script itself (`CloseTextDisplay` pops `DisplayTextID`'s frame, it cannot be `call`ed; the script's boxes would
nest in the menu): it **arms** the script (`GXBeginJohtoScript`: `GXScriptBegin`, nothing runs), whites the screen out like Cut does and
leaves through `.goBackToMap`; the script tick of the next overworld frame runs it.

### Hook for Lot 12.5 (badges and HM gating)

`JWFieldMoveAllowed` (engine/overworld/johto_wild.asm) is called before every Headbutt / Rock Smash check and returns carry = refused. It
lets everything through, because Crystal needs no badge for these two; 12.5's helper replaces its body. Cut, Surf, Strength, Whirlpool and
Waterfall in region 1 are not here: `JohtoFieldMoveOnA` (johto_field.asm) holds them, called before `JohtoWildFieldMoveOnA` (Crystal's order:
cut, whirlpool, waterfall, headbutt, surf).

## What is not built, and why

- **Tree shake animation**: Crystal's is a sprite-animation system GX has not got; the tree "shakes" as the screen does (`earthquake`) with the
  sandstorm sound. The Rock Smash step animation (`rock_smash` movement) is the same screen shake and the rock disappears.
- **Sleeping tree Pokémon** (`BATTLETYPE_TREE`, `treemons_asleep.asm`): no battle type for it in GX.
- **Roamers** are Lot 15d's ([johto-story-d.md](johto-story-d.md)). **Swarms, the Bug-Catching Contest, the Unown unlock list, Cleanse Tag and the encounter-rate music effects**: no GX feature behind them.
- **Surf itself on Johto water**: starting to surf (`ItemUseSurfboard` asks `IsNextTileShoreOrWater`, now region-aware) works, but walking
  on water still uses Kanto's water tile `$14` in `CollisionCheckOnWater` (home/overworld.asm, lane A): a surfing player on a Johto
  map is refused by the first water cell. The surf **encounters** are done and tested with the player's tile set; the movement belongs to
  the field-move work of Lot 14/15.
- **Pokédex AREA** (`FindWildLocationsOfMon`) lists Kanto's tables only.

## Room

ROM0: 0 bytes. Bank 3 (`wild_mons`, `item_effects`): 61 B (85 left), bank 4 (`TryDoWildEncounter`, the party menu's handlers): 139 B (1,072 left),
bank 1 (`GetMonFieldMoves`): 41 B. New section "Johto Wild": 1,284 B code, scripts and texts; the data adds the Johto tables to "Wild
Data" (fishing 1 KB, trees 0.3 KB). WRAM, HRAM: 0. Hook ids: none. One stub each in the VM bank (`GXRunJohtoScript`, `GXBeginJohtoScript`,
`engine/gx/johto_events.asm`).

## Tests (`tools/gx/tests/johto/`, helpers in `tools/gx/johto_wild_tools.py`)

The expectations are parsed from **pokecrystal's own files** (`johto_grass.asm`, `fish.asm`, `treemons.asm`), and the rules are small Python
models of Crystal's routines, with the random numbers scripted (`script_random` hooks `Random` for the wild routines only).

| Test | What |
|---|---|
| `b14w_wild` | `LoadWildData` of the 224 maps x 3 periods against the source and the source against Crystal (rates, levels, species words, chances); encounters on Routes 29-32, Union Cave, Ilex Forest, Ice Path, Cherrygrove (grass at three periods x 10 slots, bare ground, ice, cave, the rate, repel, water table and levels); `JohtoFish` for 13 groups x 3 rods x 2 periods (2,288 draws) and the three rods end to end |
| `b14w_trees` | tree score over 960 cases, the map tables (224), `JohtoTreeMonEncounter` (2,940 cases) and `JohtoRockMonEncounter` (560), the party menu's field move list in both regions |
| `b14w_field` | the A press in front of a Route 29 tree: no move, B, "Non. Rien...", the battle with the table's row |
| `b14w_rock` | Route 40: without and with ROCK SMASH, the rock gone, no encounter, the battle |
| `b14w_menu` | START > POKéMON > C-BOULE / E-ROC with and without a target |
| `b14w_kanto_parity` | two debug builds (base `b5fd717a`, `GX_W_BASE_DIR`) give the same log: wild data, encounters, rods, water tiles, field moves |
