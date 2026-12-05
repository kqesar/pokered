# Johto story, part D: Route 44 to the legendary beasts (Lot 15d)

Part D plays Crystal's south-east corner for a champion who has freed the Radio Tower: Route 44 and the Ice Path, Blackthorn and Clair, the Dragon's Den
and the Rising Badge, Routes 45 and 46, the Tin Tower with Suicune, the Wise Trio's Rainbow Wing and Ho-Oh, and the two beasts that roam Johto after the
Burned Tower. **Debug ROM only** (the release is byte-identical to the base commit, `b15d_release_parity`). Parts A, B and C are
[johto-story-a.md](johto-story-a.md), [johto-story.md](johto-story.md) and [johto-story-c.md](johto-story-c.md). Tests: `tools/gx/tests/johto/b15d_*`;
helpers `tools/gx/b15d_session.py` (the state after the Radio Tower, boulder search) and `tools/gx/b15d_route.py` (a route planner over Crystal's own
collision classes: ice, surf, ledges, warps).

```mermaid
flowchart TD
    BT["Burned Tower B1F scene<br/>special InitRoamMons"] --> ROAM["Raikou and Entei roam<br/>(Johto block, 24 B)"]
    R44["Route 44<br/>road, lake (SURF), ledges"] --> ICE["Ice Path: 4 floors of ice,<br/>Strength boulders fill the holes"]
    ICE --> BLK["Blackthorn: Clair's gym<br/>(the badge is held back)"]
    BLK --> DEN["Dragon's Den -> Dragon Shrine:<br/>five questions, Rising Badge = bit 7,<br/>Dratini (EXTREMESPEED if no mistake)"]
    DEN --> CLAIRTM["Clair meets him at the foot of the Den: TM24"]
    ROAM -.->|"encounters on routes, HP kept, it runs"| CATCH["caught: Pokedex owns it"]
    EC["Ecruteak Tin Tower guard<br/>Clear Bell (real item)"] --> TT["Tin Tower 1F scene<br/>Raikou / Entei stand there unless owned (MonCheck)"]
    TT --> SUI["Suicune, level 40<br/>Eusine, the sages; the chase's scenes closed"]
    CATCH --> BEASTS["BeastsCheck: all three owned + Champion"]
    BEASTS --> WING["Wise Trio gives the Rainbow Wing<br/>(event: EVENT_GOT_RAINBOW_WING)"]
    WING --> HOOH["Tin Tower roof: Ho-Oh, level 60"]
```

Crystal's own scripts for all of this already ran on the VM since 12.4 / 14v; what this lot added is what the area needed and the engine did not have.

## What was missing, and what was built

| Gap found by playing the area | Built | Where |
|---|---|---|
| `special InitRoamMons`, `MonCheck`, `BeastsCheck`, `GiveDratini`, `MoveDeletion` were parked | five real specials (the converter picks `SPECIAL_*` by name: parked until the table has the entry) | `engine/overworld/johto_roam.asm`, `engine/gx/script_vm_14v.asm`, `engine/gx/script_vm.asm` |
| Roaming Pokémon | Crystal's roamers, see below | `johto_roam.asm`, 5 hook sites, hook `$f2` |
| `StrengthBoulderScript` (std) was parked: no boulder could be activated | Crystal's `AskStrengthScript` with the official French texts | `johto_roam.asm` |
| `stonetable` / `cmdqueue` / `writecmdqueue` were no-op stubs: a boulder on a hole never fell | the stone table: a VM opcode `writecmdqueue`, the data macros, a per-frame check | below |
| Cave exits that are `WARP_CARPET_*` in the middle of a map never fired (Ice Path 1F's way to Blackthorn) | the carpet he walks along is a way out as well | below |
| Hidden by `checkitem` on a stand-in (`RAINBOW_WING` is a Potion) | Ho-Oh checks the event the Elder sets | `data/johto/story/TinTowerRoof.asm` |
| Clair's scene at the foot of the Den could not fire | the coord event moved one step south | `data/johto/story/DragonsDenB1F.asm` |
| `Route 44`, `Ice Path`, `Blackthorn`, Dragon's Den, Routes 45 and 46 | played, no change needed beyond the above | tests |

### Roaming beasts (Crystal's `engine/overworld/wildmons.asm`, `BattleEnd_HandleRoamMons`, `TryEnemyFlee`)

The Johto block of the save has 24 reserved bytes at offset 61 for "3 roamers, 8 B each" ([save-v6-plan.md](save-v6-plan.md)): a roamer is saved
with the game, no new WRAM and no save change. Slot layout: species word, level, map id (`$ff` none), HP word (big-endian, 0 = new stats), two spare
bytes. Two more bytes at offset 250-251 remember the map the player came from and the one he stands on (Crystal's `wRoamMons_LastMap` / `CurMap`).

| Crystal | GX |
|---|---|
| `InitRoamMons` at the Burned Tower: Raikou on Route 42, Entei on Route 37, level 40 | `JohtoInitRoamMons` (`special InitRoamMons`, run by the scene of the Burned Tower B1F) |
| `UpdateRoamMons` in every map setup, `RoamMaps` (16 maps), 1 time in 32 any map but the player's, never back to the last map | `JohtoUpdateRoamMons` from `GXMapLoadedHook` (a new map, not CONTINUE, not after a battle); the table is Crystal's data, tested map by map |
| `CheckEncounterRoamMon`: not on water, 25/64 draw, a third each, same map | `JohtoRoamEncounter`, called by `TryDoWildEncounter`'s region-1 branch once the encounter is decided; it stages species, level and the opponent words |
| the HP of a roamer is kept between battles | hook `HOOK_J_ROAM` (a = 0) at the end of `LoadEnemyMonData`'s wild branch; a kept HP above the maximum is cut |
| `TryEnemyFlee` (AlwaysFleeMons: Raikou, Entei): runs unless asleep, frozen, held | `HOOK_J_ROAM` a = 3 at the top of `ExecuteEnemyMove`: "ran away" text and slide-off, `wEscapedFromBattle`; it stays when asleep, frozen, held by REGARD NOIR / TOILE, or when the player's Pokémon traps it |
| `BattleEnd_HandleRoamMons`: fainted or caught = gone, else HP kept and the roamers move | `HOOK_J_ROAM` a = 2 in `EndOfBattle`, a = 1 where a ball closes (`.returnAfterCapturingMon`) |

The roamer is found by its species and its map (no battle flag: Raikou and Entei are in no wild table). **Not ported**: the DVs (the enemy's are rolled
each time, so the maximum HP can differ a little between two encounters; the kept HP is cut to the maximum), Crystal's Suicune battle music for roamers,
`JumpRoamMons` at Fly. The flee path peaks at 127 B of the 256 B stack (an ordinary attack turn 97 B), inside the 65 B margin of the battle core.

### Strength boulders and holes

`TryPushingBoulder` and the Strength flag are pokered's and worked on Johto maps; what was missing is the boulder's script and the hole. The std script
`StrengthBoulderScript` is now `JohtoStrengthScript`: no Pokémon (knowing FORCE, or able to learn it with the HM in the bag) or no Plain Badge (bit 2):
"Un POKéMON peut déplacer ceci."; else the question, then "lance FORCE!" with the cry and "peut déplacer les rochers.", and the flag stays until the next
map entry (as in Kanto); asked again: "Les rochers peuvent être maintenant déplacés!".

The stone table is Crystal's `CMDQUEUE_STONETABLE`: the map's `MAPCALLBACK_CMDQUEUE` callback does `writecmdqueue .Queue`; the new opcode `gxs_writecmdqueue`
($7f, appended) reads the queue (`cmdqueue TYPE, TABLE`, data macros in `macros/scripts/gx_script.asm`) and keeps the table's bank and address in three spare
bytes of the Johto block (offset 252). `GXMapLoadedHook` clears them at every load, then runs the callback. `GXStoneCheck`, in `GXR1Events`, looks at each row
(warp number, object, script) once per frame while the player stands still: an object that is not hidden and stands on the warp's cell runs the row's script
(a boulder falls: `disappear`, the twin's event cleared, "Le rocher a traversé."). Two maps use it (Ice Path B1F, Blackthorn's gym 2F). The reference search of
the test finds a push sequence from Crystal's collision classes alone (a push is two tries in pokered: the harness holds the direction).

### Warp carpets

`ExtraWarpCheck` in region 1 meant "facing the edge of the map" (a house's mat). Crystal's `WARP_CARPET_*` classes (down `$70`, left `$76`, up `$78`,
right `$7e`) also stand in the middle of a map: Ice Path 1F's south door leads to Blackthorn through rock. The Ice Path could not be left. `HOOK_J_CARPET`
(`$f7`, the end of `IsPlayerFacingEdgeOfMap`, 2 B in bank 3) adds the carpet the player walks along. It affects every Johto cave and house door of this kind.

### Smaller changes

- `special MoveDeletion` = GX's Move Deleter (Mr. Psychic's), run as a text_asm through the VM's text stub, like the Day Care keepers.
- `special GiveDratini`: the last Dratini of the party gets Wrap / Thunder Wave / Twister / **Extremespeed** after a perfect quiz (PP of each move from the move
  rows, both halves of a 9-bit move), the normal level-15 moves after a wrong answer.
- Dragon's Den scene: Crystal puts the coord event on (19, 30), where the step out of the Shrine's door ends. GX records the arrival cell of a door step as
  "no event here" (`GXS2_ARRIVED`), so the scene never played. It is on (19, 31) now: the same scene one step later. (A first fix in the engine made door
  steps count for coord events; it re-triggered scenes of other maps and the pit test of Burned Tower 1F, and was dropped.)
- `after_tower()` of the tests sets what the 7th badge's takeover sets (the Rage Candy merchant of Mahogany's east exit is gone and his scene is over): without it
  Mahogany's east exit pushes the player back (Crystal's `RadioTowerRocketsScript`).

## Ids and room

No new event, item, toggle, scene, class or WRAM. New: hook ids `$f2` (`HOOK_J_ROAM`) and `$f7` (`HOOK_J_CARPET`), specials `SPECIAL_INIT_ROAM_MONS`,
`SPECIAL_MON_CHECK`, `SPECIAL_BEASTS_CHECK`, `SPECIAL_GIVE_DRATINI`, `SPECIAL_MOVE_DELETION` (appended after `SPECIAL_PARKED`), opcode `$7f`, Johto block bytes
250-254 (roam map bytes, stone table). Section "Johto Wild" 0x998 B (was about half). ROM0 and WRAM unchanged; bank 3 +2 B; the release ROM is byte-identical to
`069618c0`'s (SHA-1 `690183375e1f...`). Because no event name is new, the allocator (`data/johto/event_allocation.json`) is untouched by this lot and a merged
converter re-run allocates as before.

## Deviations and open points

1. **(Closed in Lot 16, [johto-release.md](johto-release.md))** The ledge model was the cause, not the data: Crystal's hop cells are LAND, the player stands on them and the jump starts from them, and the door at (56, 7) is reached along the plateau's rim, a row of hop cells (51..57, 8). `b16_route44` walks it. Original note: **Route 44: the cave mouth of the Ice Path (56, 7) is not reached from Mahogany in the played tests.** Crystal's collision classes, read with the rules of
   `GetSideWallDirectionMask`, ledges and one-way walls, give the lake, the south road and the plateau (48-53, 4-12), but no walk to the pocket north of the ledge
   row (x 55-59, y 1-6) that holds the door; that pocket, the top and bottom strips of the map and the SE corner connect to Blackthorn's side. The tests verify the
   Ice Path from its 1F west door onward, the road, the lake and the connection with Mahogany, and the door as data (both ends). Needs a look at how the door is
   meant to be reached (a mechanism the planner does not model, or a class the converter gets wrong).
2. **(Closed: the items are real since the machine lot, Lot 16 removed the Rainbow Wing's `checkevent` patch; [johto-release.md](johto-release.md).)** Original note: **Items are stand-ins.** The Waterfall HM of Ice Path 1F, TMs (Clair's TM24, the Dragon Fang, Spell Tag, Never-Melt Ice, Black Glasses) and the Rainbow Wing are
   `POTION` until the items lot: "reçoit POTION!". Only the checks that would be true from the start were turned into events (Ho-Oh's `checkitem`).
3. **Strength has no field-move menu test beyond the std script**, and no shake of the screen when the boulder falls other than Crystal's `earthquake`.
4. **`GymStatue1Script` / `GymStatue2Script` stay parked** (talking to Blackthorn's gym statues says nothing): they need the landmark names.
5. **The Dark Cave and Route 45/46 are checked as maps, warps and trainers** (a trainer fight, the dark palette mode loads), not walked end to end; Route 45's
   Kenji and Route 44's phone numbers are the parked phone.
6. Raikou and Entei are level 40 like Crystal's (the Johto level raise is not applied anywhere yet).

## Tests (`tools/gx/tests/johto/`, debug ROM, `GX_WORKDIR=/var/tmp/gx/15d`)

| Test | Checks |
|---|---|
| `b15d_roam` | the roam table against Crystal's file; `InitRoamMons`; 405 steps of the move against a model of Crystal's routine (three player maps, the last / current map bytes); the encounter draw on both maps; the real battles: it runs, its HP is kept, a kept HP above the maximum is cut, asleep / held it stays, fainted or caught it is gone; `MonCheck`, `BeastsCheck`; the stack of the flee path; the Burned Tower's scene starts them; CONTINUE keeps them |
| `b15d_field` | Strength's texts in every state (no Pokémon, no badge, B, yes, again); a push, cell by cell; a boulder pushed onto a hole by a sequence the reference search finds; the stone table hides it, clears its twin, the twin is on the floor below; CONTINUE; the table is the map's own |
| `b15d_ice` | the whole Ice Path from Route 44's door to Blackthorn: 221 key presses over four floors and the holes, every slide ended where Crystal's rule says; with no boulder fallen there is no route |
| `b15d_route44` | the connection with Mahogany; the south road; a trainer; the lake: the island needs SURF and is reached with it; the door as data |
| `b15d_shrine` | Clair's fight and held-back badge; the five questions, perfect and with a mistake; Rising Badge = bit 7, Kanto byte untouched; Dratini with the right moves and PP, once; Clair's TM scene; CONTINUE |
| `b15d_beasts` | the guard and the Clear Bell; the Tin Tower scene with Suicune's battle; MonCheck hides the beasts the player owns; BeastsCheck + Champion bring the Wise Trio and the wing (event); Ho-Oh only with the event, level 60 |
| `b15d_blackthorn` | the houses of Blackthorn; the Move Deleter end to end and its refusal; the warps of Route 29's gate, Routes 45, 46, the Dark Cave and Blackthorn there and back; the maps load |
| `b15d_release_parity` | the release ROM is the base commit's, byte for byte, and has none of the lot's symbols |

Also run for this lot: the whole `tools/gx/tests/johto/` folder, with `GX_W_BASE_DIR` on the base commit's build for the Kanto parity tests.

## Credits

Crystal's code and data (pret/pokecrystal): `UpdateRoamMons`, `JumpRoamMon`, `CheckEncounterRoamMon`, `BattleEnd_HandleRoamMons`, `TryEnemyFlee`, `RoamMaps`,
`GiveDratini`, `MonCheck`, `BeastsCheck`, `AskStrengthScript`; the official French of the Strength texts (gb-mobile/pokecrystal-mobile-fra). Listed with the
other Johto credits in the README and `make_release.py`.
