# Script VM (Lot 10.5c spike; Lot 12.3 full VM at the end of this page)

A small interpreter for Crystal-style scripts inside pokered's map engine. It is a **spike**: debug ROM only, no map
file touched, built to measure what Lot 12's Johto scripts will cost (go/no-go criterion "Script VM" in
`docs/johto-engine-plan.md`). The release ROM is byte-identical to the one without it.

Why a VM and not asm: pokered runs a map's logic as assembly (`MapScript` jump tables, `text_asm` blocks). Crystal's
~2,000 map scripts are data (`opentext`, `writetext`, `applymovement`, ...). Converting them to pokered asm costs 40-70
KiB of ROM and a hand port of every script; interpreting them as bytecode keeps them as data and lets a converter emit
them (see "What converts" below). The parallel in the PHP world: a template engine instead of `echo` statements.

## Files

| File | Role |
|---|---|
| `engine/gx/script_vm.asm` | the interpreter and all command handlers (ROMX, bank `$14` as linked) |
| `engine/gx/script_vm_bridge.asm` | the debug bridge, in the VM's section: how a talk and a coord event reach a script |
| `engine/gx/script_vm_test.asm` | the debug content: ported Crystal scripts and their French text (bank `$79`), far side (bank `$7a`) |
| `macros/scripts/gx_script.asm` | the script macros, with Crystal's names and arguments |
| `constants/gx_script_constants.asm` | opcodes, state bits, test event ids |
| `ram/wram.asm` | `wGXScriptState` fields |
| `tools/gx/gxvm_tools.py`, `tools/gx/gxvm_measure.py` | test assembler for micro-scripts, cycle measurement |
| `tools/gx/crystal_import/scripts.py` | corpus survey (report only) |
| `tools/gx/tests/johto/b105c_script_vm.py` | the test |

## Bytecode

One opcode byte, then its arguments, little-endian words. The macros emit Crystal's layout for the commands both have
(same sizes and argument order; far pointers differ, see below), so a converter can copy Crystal's argument order:

| Group | Commands (opcode order from `$00`) |
|---|---|
| Flow | `end`, `sjump` (`jump` is an alias), `scall`, `farsjump`, `farscall`, `iffalse`, `iftrue`, `ifequal`, `ifnotequal`, `ifgreater`, `ifless` |
| Data | `setval`, `addval`, `readvar` (`VAR_PARTYCOUNT/FACING/XCOORD/YCOORD/MAP`), `checkevent`, `setevent`, `clearevent`, `checkscene`, `setscene`, `special`, `callasm` |
| Text | `opentext`, `closetext`, `writetext`, `farwritetext`, `waitbutton`, `promptbutton`, `yesorno`, `jumptext`, `jumptextfaceplayer` |
| Objects | `faceplayer`, `turnobject`, `applymovement`, `showemote`, `appear`, `disappear` |
| Sound, time | `playmusic`, `playsound`, `waitsfx`, `pause` |
| Game | `giveitem`, `verbosegiveitem`, `checkitem`, `givepoke`, `givepoke16` (species word, level: a species of 256+, 11.4 f), `warp`, `loadtrainer`, `startbattle`, `reloadmapafterbattle` (no-op) |

48 opcodes (`NUM_GXS_COMMANDS`). Movement data uses Crystal's macros `step`, `slow_step`, `big_step`, `turn_head`,
`step_end` (byte = `$0c|dir`, `$08|dir`, `$10|dir`, `$00|dir`, `$47`). Directions are pokered's `DOWN/UP/LEFT/RIGHT`
(`$D0-$D3`), which are in Crystal's order, so a macro subtracts `DOWN`.

A pointer is `dw` in the script's own bank (Crystal does the same). A far pointer is `dw` + `db BANK(x)` (Crystal's
`dba` is bank first; the VM's is address first so the reader can use `GetFarByte` without reordering).

## State: 22 bytes

`wGXScriptState` (the 39 transient bytes 10.1b compacted) holds, from its first byte:

| Field | Bytes | Meaning |
|---|---|---|
| `wGXScriptBank` | 1 | bank of the next command |
| `wGXScriptPos` | 2 | its address |
| `wGXScriptVar` | 1 | Crystal's `wScriptVar`: result of the last check |
| `wGXScriptFlags` | 1 | bit 0 running, bit 1 text box open, bit 2 box closed by the script but still on screen (a talk), bits 3-5 what it waits for, bit 6 running inside a talk |
| `wGXScriptWait` | 1 | the turn an object makes when its movement ends |
| `wGXScriptTalked` | 1 | the sprite the player talked to (`faceplayer`) |
| `wGXScriptDepth` | 1 | `scall` frames in use, 0-4 |
| `wGXScriptStack` | 12 | 4 frames of bank + address |
| `wGXScriptTrainer` | 1 | `loadtrainer`'s class + 1 (0 = none); `startbattle` is what sets `wCurOpponent`, because the overworld starts a battle on its own as soon as that byte is set |
| `wGXScriptMap` | 1 | the map the script started on: a script that waits does not go on in another map (a warp it did not make), the tick ends it |

That is **22 B** (criterion: at most 24). The next 17 bytes of the block are not VM state: `wGXScriptTextFar` (5, the
buffer `writetext` prints through), `wGXScriptScene` (1, the spike's scene byte; Johto keeps one per map in its save
block), the last coord-event cell looked up (3) and 8 spare. The block is in the transient `WRAM` section, so it is **never saved**: no script runs across a
save (see "Save and lock").

## How it runs

```mermaid
flowchart TD
    A["RunMapScript<br/>every overworld iteration"] -->|gxhook TICK| T[GXScriptTick]
    B["DisplayTextID<br/>after the text address is read"] -->|gxhook TALK| K[GXScriptTalkHook]
    T -->|script waiting| W{wait over?}
    W -->|no| L[lock the pad, return]
    W -->|yes| R[GXScriptRun]
    T -->|no script| C[coord event under the player?]
    C -->|match| R
    K -->|object has a script| R
    R --> D["fetch opcode,<br/>dispatch through GXScriptCommands"]
    D --> H[handler]
    H -->|carry clear| D
    H -->|"carry set (end)"| E[stop: close box, free the pad]
    H -->|yield| Y["set wait kind,<br/>lock the pad, return to the game"]
```

**Slices, not threads.** A command either finishes at once (carry clear: the loop fetches the next) or *yields*: it
records what it waits for in `wGXScriptFlags` bits 3-5 and returns to the game, which draws frames; the tick
(`GXScriptTick`) resumes the script when the wait is over. The waits are: an NPC movement (`BIT_SCRIPTED_NPC_MOVEMENT`),
the player's simulated joypad list, a battle. (`pause` does not yield: like Crystal's it is `DelayFrames` of 2 frames per unit, so the world stands still.) This is cooperative multitasking: the same idea as a
coroutine, with the whole "stack" being 22 bytes. The cost is that a handler may not keep state in registers across a
yield; the position is always in WRAM.

**Text.** The text box is the game's. `opentext` calls `DisplayTextIDInit` (the same box setup a talk does),
`writetext` fills a 5-byte `TX_FAR` stub in WRAM (`wGXScriptTextFar`) and calls `PrintText`, so a text may be in any
bank. `waitbutton`, `promptbutton` and `yesorno` use the game's own routines. While a box is open and the VM is in a
slice, `wJoyIgnore` is clear (the box reads the pad); between slices it is `PAD_BUTTONS|PAD_CTRL_PAD`.

**Talk.** `HOOK_GX_SCRIPT_TALK` sits in `DisplayTextID` after `hl` = the text address. The bridge looks up
`(wCurMap, wSpriteIndex)` in a table; a hit runs the script inside the talk (so the game's own box, `DisplayTextID`
close and `UpdateSprites` happen as for any text), and returns `hl` = an empty text with
`wDoNotWaitForButtonPressAfterDisplayingText` set. A miss leaves `hl` alone and the game's text shows. `DisplayTextID`
has drawn the box already, so the script starts with the box open (`opentext` is a no-op) and a `closetext` only marks
it closed (flag bit 2): `DisplayTextID` closes it once, at the end. A command that moves the world on (a walk, an
emote, a toggle, `pause`) closes it first. The bridge does nothing in region 1 (`wCurRegion != 0`): its tables hold
Kanto map ids, and region 1's `NEW_BARK_TOWN` is `$00` like `PALLET_TOWN`.

**Coord events and scenes.** With no script running, the pad free, no step in progress and not in region 1, the tick
compares `(wCurMap, scene, y, x)` with a table (Crystal's `coord_event`), **once per cell**: the last cell looked up is
kept (3 bytes), so a script that does not move the player or change the scene does not fire again while he stands
there (Crystal fires a coord event once per step). A scene is one byte (`wGXScriptScene`), changed by `setscene`.

**Calls.** `scall` and `farscall` push a frame (bank, address; 4 deep). A fifth call stops the script (the player is
freed) instead of returning to a bad address. `jumptext` and `jumptextfaceplayer` end like Crystal's `JumpTextScript`
with `end`: inside an `scall` they return to the caller. `pause n` is `DelayFrames` of `2n` frames, synchronous, as in
Crystal (it does not yield).

**Battles.** `loadtrainer` only notes the class and set; `startbattle` writes `wTrainerClass` and then `wCurOpponent` (= `OPPONENT_TRAINER` since 11.2, [trainers.md](trainers.md)), because pokered starts a
battle at the next overworld iteration as soon as that byte is set (any yield in between would start it early). After
the battle `wScriptVar` holds `wBattleResult` (Crystal's). A lost battle always ends the script: Crystal's "can lose"
battles (the rival) need a flag, to add with the converter.

**Map changes.** The script remembers the map it started on; a waiting script whose map is no longer the current one
(a warp that the script did not make, such as an `applymovement` over a warp tile) is ended by the tick. The state is
zero on every CONTINUE (`SoftReset`, `Init`), so it cannot resume after a load.

**Movement.** `applymovement` converts Crystal's movement bytes to what pokered runs: an NPC gets a
`wNPCMovementDirections` list (`direction << 6`, `-1` end) and `MoveSprite`; the player gets a simulated joypad list
(`StartSimulatingJoypadStates`, read from the last entry down, so the VM reverses it). The two lists share a union in
WRAM, so the VM converts at the call and the script position is saved on the stack during the conversion. A trailing
`turn_head` becomes a turn applied when the movement ends. The follower walks behind the player as for any movement.

**Calls.** `scall` pushes bank and address (3 B) on a 4-frame stack; `end` pops a frame or, with none, ends the script
(closing a box left open, freeing the pad). A fifth nested call stops the script instead of overwriting memory. A far
call keeps the caller's bank in the frame.

## Save and lock

- While a script lives or waits, `wJoyIgnore` masks A, B and the D-pad: the player cannot move, talk or open START, so
  **no save can be made in the middle of a script** by the game's own menus. The one exception is a text box open in a
  slice: it reads A and B only for its own prompts.
- The VM state is outside every block `SaveSAV` writes (the test asserts it against `wMainData`, `wSpriteData`,
  `wBoxData` and `wPartyData`), so a game saved by other means has no script to resume; the events a script set before
  the save stay. Scripts must therefore set their progress events at the beginning of a branch, as Crystal's mostly do.
- A lost battle (`wIsInBattle = LOST_BATTLE`) ends the script. A won one resumes it after the map reload.
- A script in WRAM does not survive a map reload (the map's blocks overwrite `wOverworldMap`): only the tests put
  scripts there, and only for commands that do not reload the map.

## HOME and bank cost

| What | Bytes |
|---|---|
| ROM0 / HOME, release | **0** (the release ROM is byte-identical: SHA-1 unchanged) |
| ROM0 / HOME, debug | 4 (two `gxhook` sites of 2 B: `RunMapScript` and `DisplayTextID`) |
| VM core, bank `$14` | **1,492 B** for 48 commands (of which the command table 96, the specials table 12, the variable table 10) |
| Debug bridge and tables in the same section | 224 B |
| Test content, bank `$79` | 1,739 B (scripts, French text, movement) |
| Far side, bank `$7a` | 47 B |
| WRAM0 | 0 (the block was already there) |
| State | 22 B |

The criterion is a core of at most 2 KiB: **met with 0.55 KiB to spare**. Crystal's own VM is estimated at 3.6 KiB for
170 commands (`docs/johto-engine-plan.md` §3.6): at the same 29 B per command the full set would be about 4.9 KiB, so
the 2 KiB budget covers roughly 70 commands; 10.6 should decide the set from the ladder below.

## Measured

Machine cycles (4,194,304 / 4 per second; one frame is 17,556). Method: `tools/gx/gxvm_measure.py` runs 20 copies of
one command from WRAM with the interrupts off and reads `DIV` (one tick per 64 cycles) around the call; calibrated
against `CopyData` (12,992 measured, 13,000 computed). Each figure includes the opcode fetch, the dispatch and the
operand fetches (each byte is a `GetFarByte` of about 70 cycles, which dominates).

| Command | M-cycles |
|---|---|
| `setval`, `setscene` | 218 |
| `addval` | 224 |
| `readvar` | 240 |
| `special` (nop) | 288 |
| `sjump` | 323 |
| `setevent`, `clearevent`, `checkevent` | 352-358 |
| `turnobject` | 397 |
| `iftrue` not taken (after its `setval`) | 320 |
| `ifequal` not taken | 410 |
| `faceplayer` with nothing talked to | 141 |
| `GXScriptTick`, no script, pad free (a cell not looked up yet: table scan of 2 entries) | 70 |
| `GXScriptTick`, no script, pad locked | 19 |
| `GXScriptTick`, a walk waiting | 56 |
| the `gxhook` dispatch itself (`rst $30`) | 182 |

So a script runs at about 50-80 commands per frame while it is not yielding, and a waiting script costs 56 + 182
cycles per overworld iteration (1.4 % of a frame). With no script, the debug tick costs 70 + 182 = 252 cycles per
iteration (1.4 %) (the table is scanned once per cell, not every iteration): 10.6 should skip the scan when the map has
no coord events, or fold the check into the existing map-script jump.

**Bytecode density.** The VM's bytes equal Crystal's for the 48 commands both have (the macros copy the layout); over
the commands of the whole corpus that both have, the VM is 0.98 x Crystal's size (28,995 vs 29,696 B; `special`,
`playmusic` and `playsound` are 1 B shorter, `giveitem`, `verbosegiveitem` and `warp` 1 B longer). Criterion: at most
1.3 x. Against pokered's asm for the same logic (hand-written with the idioms of the existing map scripts):

| Script | Bytecode | pokered asm |
|---|---|---|
| New Bark teacher (4 event branches, 1 text each) | 44 B | 40 B (the engine already faces the NPC and opens the box) |
| a fisher saying one text (`jumptextfaceplayer`) | 3 B | 5 B |
| a sign (`jumptext`) | 3 B | 5 B |
| Route 29 tutorial (turn, emote, walk, yes/no, two branches, events; asm without box handling) | 57 B | 99 B |

Event chains are a wash; anything with movement, emotes or yes/no is about 40 % smaller as bytecode, and the data stays
data (a converter can emit it).

## What converts

`python3 -m crystal_import.scripts` (run from `tools/gx/`, report only) reads every `maps/*.asm` of pokecrystal:
388 maps, 2,003 scripts, 15,267 commands. A script is **fully convertible** when every command it uses exists in the VM
(the macro names of `gx_script.asm`), with `special` limited to the VM's four and `warp` counted as missing (Crystal
gives coordinates; the VM warps by pokered warp id, so 10.6 needs a per-map table).

- **58.2 % of the scripts (1,166) convert as the VM stands.** They are the short ones: 4,465 of the 15,267 commands.
- Movement data: 347 of 391 blocks (88.7 %) use only the five movement macros. Missing: `fix_facing`, `step_sleep`,
  `remove_fixed_facing` (about 25 each), `jump_step` (9).
- Missing commands, by scripts blocked: `jumpstd` 243 (the standard scripts: Pokémon Center, marts, ...), `endcallback`
  103, `checkflag` 84, `setflag` 72, `cry` 60, `winlosstext` 50, `changeblock` 46, `setmapscene` 45, `sdefer` 44,
  `pokemart` 32, `moveobject` 30, `fruittree` 30, `refreshmap` 29, `special FadeOutMusic` 26, `reanchormap` 25,
  `earthquake` 24, `follow`/`stopfollow` 21, `setlasttalked` 19, `loadwildmon` 17.
- Ladder (add the command that unlocks the most scripts, recompute): `jumpstd` 69.0 %; + `sdefer` 71.0 %; + `cry` 72.9 %;
  + `pokemart` 74.4 %; + `fruittree` 75.9 %; + `endcallback` 77.0 %; + `checkflag`, `setflag` 80.0 %; + `changeblock`,
  `moveobject` 82.0 %; + `winlosstext`, `gettrainername`, `setmapscene` 84.3 %; 10 further commands reach 88 %. About
  25 commands lift the share from 58 % to 88 %, a few of them (`jumpstd`, `pokemart`, `fruittree`, `trade`) being
  one-line calls into GX routines that exist already.
- Texts: the same pass counts 3,252 text blocks; they use `text`, `line`, `para`, `cont`, `done` almost exclusively
  (`text_ram` 33, `prompt` 10, `text_decimal` 2), so the text side is easy; width (the `check_text` rule) is the issue,
  as the ported French showed (8 of the ported lines were 18 tiles wide and had to be re-cut).

The survey is a sketch of the converter's front end (classify a block by its first command, tokenise, check against the
VM). It does not yet handle macros with optional arguments, `trainer` headers, or the event and scene numbering, which
are the converter's real work in 10.6 / 12.4.

## Ported scripts (test content)

From `pokecrystal-mobile-fra` (French), on the sprites of Pallet Town (no map file touched), through a real A press or
the coord event:

- **New Bark Town:** the teacher (four branches over three events, `faceplayer`), the fisher (`jumptextfaceplayer`),
  two signs (`jumptext`).
- **Route 29:** `Route29Tutorial1` (turn, emote, walk, yes/no, both branches, scene). Dropped: `follow`, `stopfollow`,
  `loadwildmon`, `catchtutorial` (no VM equivalent yet); the dude's walk is Crystal's shape on free cells of Pallet.
- **Elm's Lab:** `ElmsLabWalkUpToElmScript`, whole: the player's walk, `showemote`, the yes/no that loops until YES,
  `playsound`, `pause`, `applymovement` of Elm, `setscene`. Oak's sprite stands in for Elm.
- A far script (not from Crystal) crossing banks every way: `farwritetext`, `farscall`, return, `farsjump`.

## Deviations from Crystal

- Objects are pokered sprite indices (1-based). Crystal numbers its objects from 2 (`LAST_TALKED` is -2), so the converter has to remap them.
- The script macros (`step`, `pause`, `warp`, `end`, `special`, ...) are global, release build included: `step` clashed with a `FOR step` loop of `color/time_of_day.asm` (renamed `fade_step`). Do not name a loop variable or a `DEF` after a VM macro.
- `warp` takes a pokered warp id (`x = $ff`, `y` = id) or warp 0; Crystal's coordinates have no meaning in pokered's maps.
- `showemote` ignores the frame count (`EmotionBubble` keeps the bubble 60 frames).
- `writetext` takes a near pointer in the script's bank; the far form is `farwritetext`.
- `special` takes a number from a four-entry table; `callasm` calls a routine by address and bank.
- `giveitem`/`givepoke` call the GX routines (`GiveItem`, `GivePokemon`) and set the result var.
- Events are indices into `wEventFlags` (as Crystal's), but the spike's test events are the last 16 bits; the converter's
  allocator will name the real ones. Scenes are one global byte here; Crystal has one per map.

## Tests

`tools/gx/tests/johto/b105c_script_vm.py` (debug ROM): the layout (no VM code in the release symbols, 22-byte state, three
banks); every command by a micro-script in WRAM (flow, conditions with a var above and below the value, variables, events,
scene, text, objects, NPC and player movement with the follower, emotes, toggles, sound, items, party, battle and its
resume after the map reload); the lock (START, D-pad and A during a pause); scall and farscall depth 4 and 5, `jumptext` inside an `scall`, a coord event once per step, the box closed once per talk, a script ended by a map change; the blackout; the three ported groups through
a real A press and the coord events (both answers of each yes/no, the looping one); the converter survey against the
hand port; and a contact sheet of the ported scripts in `~/Images/pokemon-gx-tests/johto/`.

Two bugs the tests found in the VM while it was written: `ifequal` stopped the script when the variable was below the
value (the `cp` left carry set, which means "stop"), and the joypad lock of a battle wait kept the player's battle menu
from reading A.


## Lot 12.3: the full VM and the events of a Johto map (as built)

Step 12.3 grows the spike into the VM that Johto's scripts run on, and builds what the header v2 spec
([johto-map-header-v2.md](johto-map-header-v2.md)) leaves to the engine: the events block, object visibility by event flag, coord and
bg events, scenes, callbacks, trainers, item balls. Like 10.5c it is **debug ROM only**: every hook site is under `IF DEF(_DEBUG)`
and the release ROM is byte-identical (SHA-1 `fa0cbe63d6d6f35266cd7b1b7fd47c15d444003e` before and after). 12.4's converter emits the
data these routines read; until then two debug maps (`GxjTestA`, `GxjTestB`) hold one of each construct.

### Numbers

| What | Measured |
|---|---|
| Opcodes | **112** (`$00-$6f`; the 49 of 10.5c and 11.4 f keep their numbers, the 63 new ones are appended, a test pins it) |
| VM section `"GX Script VM"` | 6.2 KB: the core, the commands, the events engine, the bridge, the tables (std scripts, engine flags, marts, fruit trees) |
| Std scripts bank `"Johto Std Scripts"` | 1.3 KB (the scripts and their French texts) |
| ROM0 (debug) | 5 new `gxhook` sites of 2 B, one `jp c` (3 B), 6 B for the region-1 early outs: about 20 B. The release: 0 B |
| WRAM | 0 new bytes: the 8 spare bytes of `wGXScriptState` are named (below) |
| State | still 22 B of VM state, 39 B in all |

### Files

| File | Role |
|---|---|
| `engine/gx/script_vm.asm` | the core of 10.5c, the command table, the includes below |
| `engine/gx/script_vm_cmds.asm` | std scripts, `sdefer`, scenes, memory, variables, engine flags, time, items, money, coins, text buffers, specials |
| `engine/gx/script_vm_battle.asm` | the trainer header commands, `loadwildmon`, `faceobject`, the walk of a trainer who saw the player |
| `engine/gx/script_vm_world.asm` | marts, sound, `moveobject`, `changeblock`, `earthquake`, `variablesprite`, fruit trees, the parked phone |
| `engine/gx/johto_events.asm` | the events block: map-loaded hook, callbacks, object pass, visibility, bg events |
| `engine/gx/johto_events_tick.asm` | coord events, scene script, trainer sight, item balls and hidden items |
| `engine/gx/script_vm_bridge.asm` | the talk hook (region 1 branch) and the debug tables of 10.5c |
| `engine/gx/std_scripts.asm`, `data/text/johto_std_text.asm` | Crystal's std scripts and their official French texts |
| `data/johto/engine_flags.asm`, `constants/johto_engine_flag_constants.asm` | the engine flag table, generated by `tools/gx/crystal_import/engine_flags.py` from pokecrystal |
| `data/johto/marts.asm`, `data/johto/fruit_trees.asm`, `data/johto/initial_events.asm` | the debug content of the three tables the converter will fill |
| `macros/scripts/johto_maps.asm`, `constants/johto_object_constants.asm` | the macros of the events block (`johto_map_header`, `johto_object_event`, `coord_event` ...) |
| `tools/gx/gxvm_session.py` | the tests' shared session |

### The commands, by family

Crystal's names and argument orders; the macros are in `macros/scripts/gx_script.asm`.

| Family | Commands |
|---|---|
| Flow | `jumpstd`, `callstd`, `endcallback`, `sdefer`, `warpcheck` (the last two end the script) |
| Scenes | `setmapscene`, `checkmapscene` (a scene **slot**, not a map: the converter turns `setmapscene MAP, n` into `setmapscene SLOT, n`), `setscene` writes the Johto block |
| Data | `random`, `readmem`, `writemem`, `loadmem`, `writevar` (`loadvar` = `setval` + `writevar`), `readvar` with the weekday, badges, dex counts, box space, the hour, the period |
| Flags | `checkflag`, `setflag`, `clearflag` through the engine flag table |
| Time | `checktime` |
| Items, money | `takeitem`, `givemoney`, `takemoney`, `checkmoney`, `givecoins`, `takecoins`, `checkcoins` (amounts are BCD, as pokered's), `itemnotify`, `pocketisfull` |
| Text variables | `getnum`, `getmonname`, `getitemname`, `gettrainername`, `getstring` into Crystal's string buffers |
| Trainers | `loadtemptrainer`, `trainertext`, `trainerflagaction`, `scripttalkafter`, `endifjustbattled`, `checkjustbattled`, `winlosstext`, `trainerwalk` |
| Battles | `loadwildmon` (a species word), `startbattle` now also waits for a wild battle |
| Objects | `setlasttalked`, `faceobject`, `moveobject`, `variablesprite`; `LAST_TALKED` is accepted wherever an object is; `appear` / `disappear` in region 1 write the object's event flag and hidden bit |
| Map | `changeblock`, `refreshmap` (= `reloadmap`), `earthquake`, `warpfacing` |
| Sound | `cry` (a species word), `musicfadeout`, `playmapmusic`, `dontrestartmapmusic` (the next `RestartMapMusic` does nothing, once), `wait` |
| Mart, trees | `pokemart` (GX's clerk menu over a list), `fruittree` (Crystal's `FruitTreeScript`) |
| Nothing | `reanchormap`, `blackoutmod`, `warpsound`, `specialsound`, `encountermusic`, `writeobjectxy`, `loademote`, `deactivatefacing`, `newloadmap`: GX does their job by itself, or has no use for it |
| Parked phone | `hangup`, `phonecall`, `specialphonecall`, `addcellnum`, `delcellnum`, `checkcellnum`, `checkphonecall`, `askforphonenumber` (the var says "refused"), `givepokemail`, `checkpokemail`, `describedecoration`, `battletowertext`, `checkver`: they read their operands and set the var (0), so a converted script still runs |

**Movement.** `applymovement` converts Crystal's whole movement set (`macros/scripts/movement.asm` there): turns, `turn_step`, slow,
normal and big steps, slides, jumps (one step each: no arc), `turn_away` / `turn_in` (a turn). `fix_facing`, `remove_fixed_facing`,
`set_sliding`, `remove_sliding`, `show_object`, `hide_object` and every `step_sleep` are ignored: an NPC list has no pause. The final
turn is applied when the movement ends. (pokered's own random turning of a `STAY` sprite moves the sprite's current facing on a few
frames later: the test reads the original facing, which `GXTurnObject` sets and a text close restores.)

**Not in the VM, on purpose** (the converter reports them; counts are scripts of the corpus):
`follow` / `stopfollow` (21: the NPC walks behind the player: needs the walk-behind engine), `catchtutorial` (3), `loadmenu`,
`verticalmenu`, `_2dmenu`, `closewindow` (15: Crystal's menu headers), `pokepic`, `closepokepic` (3), `trade` (7), `giveegg` (1),
`elevator` (2), `halloffame`, `credits`, `checkpoke`, `writecmdqueue` / `delcmdqueue` (2 maps: the stone tables), and the specials of
features GX has not got (Bug-Catching Contest, Battle Tower, Slot Machine ...). `special` is a table of the 15 that GX can do; any other
name is an assembly error in the converter's output, not a script that silently does nothing.

### Std scripts (`jumpstd` / `callstd`)

Crystal's 52 ids, in Crystal's order (`constants/johto_std_constants.asm`: `PokecenterNurseScriptStdScript` ...). Built: the Pokémon Center
**nurse** (the greeting of the period, the question, `SPECIAL_HEAL_PARTY`, the machine, the goodbye; no Pokécom variants, no Pokérus: GX
has none), the three **bookshelves**, `TeamRocketOath`, `IncenseBurner`, `MerchandiseShelf`, `Window`, `TV`, `TrashCan`, the two **signs**, the
**PC**, the elevator button, `DayToText`, `ReceiveItem`, and the item ball, hidden item, trainer talk, trainer sight and fruit tree scripts.
The phone, radio, Gym statue, Bug-Catching Contest, Rocket take-over and Togepi egg scripts answer through `GXStdParked` (they end): they need
Johto events that 12.4 allocates, or features that are out.

- **Heal point.** The nurse's `SPECIAL_SET_BLACKOUT_POINT` is a no-op in region 1: a Johto map id in `wLastBlackoutMap` would be read as a
  Kanto map. 12.1 gives the blackout a region byte; until then a blackout in Johto sends the player to Kanto's last heal point (10.5b).
- **Machine.** `AnimateHealingMachine` plays at the screen position of pokered's Pokémon Centers (OAM, not map based): Crystal's centers have the
  machine one tile elsewhere; 12.6 or the converter may move the sprites.

### The events engine

The header's text-pointer field (+5) points to the events block of [johto-map-header-v2.md §6](johto-map-header-v2.md). Reading it costs no WRAM: a
count byte per section and `GXEvLocate` to find a section (it reads the counts and skips), the bank is `Region1MapBanks[wCurMap]`.

```mermaid
flowchart TD
    L["LoadMapHeader .finishUp<br/>HOOK_GX_MAP_LOADED"] --> I["JohtoInitEvents (once per save)"]
    I --> S["scene cache: wGXScriptSlot, wGXScriptScene from the Johto block"]
    S --> N{"CONTINUE or after a battle?"}
    N -->|no| NM["clear the 8 'until map reload' events<br/>NEWMAP callback"]
    N -->|CONTINUE| O
    NM --> O["OBJECTS callback"]
    O --> P["object pass: extensions into the sprite state"]
    P --> T["LoadTileBlockMap end: HOOK_GX_TILES -> TILES callback"]
    T --> U["every frame: HOOK_GX_SCRIPT_TICK"]
    U --> A1["waiting script resumes"]
    U --> A2["trainer sight"]
    U --> A3["step ended on a coord event cell"]
    U --> A4["scene script (if its pointer is not null)"]
```

| Hook | Site | Does |
|---|---|---|
| `HOOK_GX_MAP_LOADED` | `LoadMapHeader`, before `HOOK_SAVED_MAP_PLACE` | the diagram above (callbacks run **synchronously**: the VM state is saved on the stack and restored, because a script that waits for a battle comes back to a map being reloaded) |
| `HOOK_GX_TILES` | end of `LoadTileBlockMap` (warp, connection, CONTINUE, after a battle) | the TILES callback |
| `HOOK_GX_CONNECTION` | after a connection loaded its map | forgets the cell: coord events fire on the first cell |
| `HOOK_GX_HIDDEN` | `IsObjectHidden` | the object's own hidden bit (spec 7.3: read at load, never live) |
| `HOOK_GX_BGEVENT` | the A press, after `IsSpriteOrSignInFrontOfPlayer` | an object found does not turn to the player; none found: the bg events of the map |
| `HOOK_GX_SCRIPT_TALK` | `DisplayTextID` (10.5c) | region 1: the object's script, the item ball, the trainer |
| `HOOK_GX_SCRIPT_TICK` | `RunMapScript` (10.5c) | the per-frame part |

**The object pass.** For each object: the 8-byte extension (script, event flag, palette and type, radius, time mask or sight, movement kind) is
copied to `wNameBuffer`, then written into the **spare bytes of the saved sprite state**: `SPRITESTATEDATA2_RADIUS` (+1), `_FLAGS` (+$a: bit 7
hidden, bits 4-5 type, bits 0-3 palette nibble), `_KIND` (+$b). Hidden = the event flag is set, or the period is not in the time mask. A trainer's
class and party number go to `wMapSpriteExtraData`, where 11.2's engine reads them. `appear` / `disappear` change the flag and the bit together; the
test shows setting the flag of a shown object does not hide it until the next load, as Crystal.

**Coord events fire when a step ends on the cell**, the map's scene equals the entry's (an entry with scene `$ff` fits every scene), no script runs,
and the cell is not the one recorded: arrival by a warp, CONTINUE and after a battle record the cell instead (`GXS2_ARRIVED`); a connection does not.
A found fact: `wCurMap` is set at the start of a warp, **before** the new header is loaded, and the overworld tick runs in that window: the tick of a
region-1 map therefore waits until `wGXScriptCoordMap` (set by the load hook) equals `wCurMap`.

**Scenes.** `wGXScriptScene` caches the current map's scene byte; `wGXScriptSlot` is its slot + 1 (0 = none). The bytes live in the Johto block of
the save, **11.6's**: its play copy is at `GXJOHTO_PLAY` (`$b6fe`, SRAM bank 1) and offsets 1-56 are the scenes. 11.6 has not landed at this base, so the
accessors (`GXJohtoRead` / `GXJohtoWrite`) work on the planned address and the tests initialise the block the way 11.6's New Game does (format
byte 1, zeros). Engine flags use the same accessor for the addresses in `$a000-$bfff` (Fly points at offset 57, daily flags at 85).

**Spare bytes of `wGXScriptState`** (8 B): `wGXScriptSlot`, `wGXScriptDefer` (3: the `sdefer` script), `wGXScriptTrainerHdr` (2: the data pointer of a
trainer header, an item ball or a hidden item, in the map's bank), `wGXScriptFlags2` (see `GXS2_*`), `wGXScriptFruit`.

**Trainers** (Crystal's model). The object's script pointer names a `johto_trainer` header. *Talk*: `faceplayer`, the beaten flag, `loadtemptrainer` (class
and party into `wTrainerClass` / `wTrainerNo`, the win and loss texts and their bank for the battle's own `PrintEndBattleText`), the seen text, the
battle, the flag, the after script (`endifjustbattled` skips it right after a fight). *Sight*: each frame with the pad free, each visible trainer whose
flag is clear and that faces the player on its row or column within its range (no line-of-sight test, as Crystal) runs the same script after an emote
and a walk to the cell next to the player. The sight check costs about 600 cycles a frame on a map with trainers (a production build may restrict it to
maps that have one).

### Deviations from the plan and the spec

1. **Event bits.** 12.3 names 13 bits itself: the 8 `EVENT_TEMPORARY_UNTIL_MAP_RELOAD_*` in the last whole free byte (319), and `EVENT_JOHTO_EVENTS_INIT`
   plus the four `EVENT_JOHTO_*` renames, appended after `EVENT_GIOVANNI_LEFT_GYM`. The spec's dry run now says 1,990 free bits and 176 whole free
   bytes (it said 2,003 and 178); `header_v2.py`, its test and the listings of the spec follow.
2. **The tick waits for the header** (above): not in the spec.
3. **`setmapscene` takes a slot**, not a map (the converter's job to translate); `jumpstd` a byte, not a word; `getmonname` / `cry` / `loadwildmon` a species
   **word** (16 bits); the string buffers 1, 3, 5 are `wStringBuffer` and 2, 4 are `wBuffer + 1` (byte 0 is FarCopyData's bank: 12.0 review I2) (GX has two free buffers; the texts say `wStringBuffer3`).
4. **Sprite lists and the bank-1 VRAM slots of spec §10 are not built** (they belong with the renderer, lane B, and need 12.4's lists). Variable sprites
   (`variablesprite`) rewrite the pictures of the map's objects; the defaults table of §7.9 is the converter's.
5. **Fruit trees**: the 32 tree flags are bits 20-51 of the Johto block's daily area; clearing them with GX's daily flags is not wired (11.6 / 14.0).
6. **Warps by coordinates** (`warp MAP, x, y`) are still by warp id (10.5c): the converter maps a destination to a warp of `def_warps_to`, adding an
   arrival-only entry where Crystal lands on a cell no warp names.
7. **Can-lose battles** (the rival) still end the script on a loss: `VAR_BATTLETYPE` sets `GXS2_CANLOSE`, but the lost-battle path does not read it yet.

### Risky spots for the review

- The talk hook runs inside `DisplayTextID` and hands `GXTalkRun` a bank, a script and the object in `bc`: **`GXMapBank` clobbers `bc`** (it did, once; the
  test found it). Check any new caller of a routine that returns through `GetFarByte`.
- `GXScriptRunSync` keeps 22 bytes on the stack at a map load (shallow at that point; the WRAM bank-1 stack rule holds).
- A text that follows a `text_ram` must start with `text_start` (a bare `cont` there is read as a command byte and hangs the box).
- The Kanto bookshelf / hidden-event check is skipped in region 1 (`home/hidden_events.asm`): without it a Johto tile that matches Kanto's bookshelf pairs
  made the A press do nothing.

### Tests

`tools/gx/tests/johto/b123_*.py` (debug ROM), one session each: `b123_data` (the data family: 89 checks), `b123_events` (object pass, visibility, talk,
item balls, trainers, coord, bg, callbacks, scenes, init: 78), `b123_sight` (a trainer sees the player: its own session, `win_battle` cannot win two
battles in one), `b123_std` (nurse, mart, PC, shelf, with a contact sheet), `b123_world` (sound, objects, map, movement, fruit trees, warps, parked
phone, wild battle), `b123_continue` (a real save made in the debug map and its CONTINUE: the saved NPC state, callbacks, scene cache). `b105c_script_vm` (Kanto content) and `b105b_region` pass unchanged.


## Lot 14v: the commands that were stubs (as built)

12.4's converter gave a no-op byte to every command the VM did not have (91 kinds, 242 uses). Lot 14v writes the ones the Lot 14 maps
(New Bark to Olivine, their routes, buildings and dungeons) reach, and parks the rest on purpose. All of it is debug ROM only, like 12.3: the
release ROM is byte-identical (SHA-1 `52afe13d...`, the base's), the new code is in the VM's section (`engine/gx/script_vm_14v.asm`, +1.6 KB:
the section is 8.4 KB now) or under `IF DEF(_DEBUG)` in the files of the engines it reuses.

### The commands (opcodes `$70` on, appended: a test pins the numbers)

| Command | What it does | Reuses |
|---|---|---|
| `follow LEADER, FOLLOWER` / `stopfollow` | the next `applymovement` of the leader makes the other one walk behind him: he steps onto the cell the leader leaves, then repeats the leader's steps but the last (Crystal's `follow`). One of the two is the player; two NPCs (Lance's Room) do nothing: pokered has one NPC movement list | the NPC list (`MoveSprite`) and the player's simulated joypad, run together: wait kind `GXS_WAIT_BOTH` |
| `loadmenu HEADER` / `verticalmenu` / `closewindow` / `_2dmenu` | Crystal's menu headers: `menu_coords`, flags, the data pointer, the items as strings; the var is the chosen item (1-based), 0 for B (`STATICMENU_DISABLE_B` is honoured). The grid menu moves a cursor over rows x columns | `TextBoxBorder`, `PlaceString`, `HandleMenuInput` of the vending machine |
| `pokepic SPECIES` / `closepokepic` | the Pokemon's picture in the pop-up box at (6, 4) until the next command | the museum's and the binoculars' pop-up (`MON_SPRITE_POPUP`, `AnimateSendingOutMon`) |
| `checkpoke SPECIES` | the var is 1 when the party holds that species word (an egg never matches) | `GetPartyMonSpecies16` |
| `giveegg SPECIES, LEVEL` | an egg (EGG in the species list, 0 HP, the hatch counter, neither seen nor owned); the var is 0 with no room, 2 given | `GiveEggMon` = the tail of `CreateEgg` (`MakePartyMonEgg`) |
| `trade N` | the NPC trade N (0-6, Crystal's order) with GX's dialogue, party menu and animation | `DoInGameTradeDialogue`: rows of Crystal's seven trades (`JohtoTradeMons`, the VM's bank) are copied to `wStringBuffer`, which the dialogue reads when `wWhichTrade` is `TRADE_JOHTO` or more |
| `elevator TABLE` / `elevfloor FLOOR, WARP, MAP` | Goldenrod's elevator: the floor menu of Kanto's elevators over Crystal's table; the two exit warps of the elevator map then lead to the chosen floor | `DisplayElevatorFloorMenu` |
| `catchtutorial` | `loadwildmon`'s Pokemon is fought as Viridian's old man's tutorial (`BATTLE_TYPE_OLD_MAN`) | the old man's battle |
| `verbosegiveitemvar ITEM, VAR` | `verbosegiveitem` with the count from a variable (one when the variable is unknown: Kurt's Apricorn balls are parked) | |
| `setspecies SPECIES` | `setval` of a species (a Johto species does not fit a byte): the var is the low byte, `wCurPartySpeciesHi` the high one, for the specials that read a species from the var | |

`givepoke` is the word form now (`givepoke CYNDAQUIL, 5, BERRY` was Charmander: `db` truncated $0104; a held item or nickname of Crystal's is not kept).

### The specials

`SPECIAL_*` (Crystal's names in snake case): `FIND_PARTY_MON_THAT_SPECIES_YOUR_TRAINER_ID` (Elm's Togepi check; the OT is not looked at), `PLAY_SLOW_CRY`
(the normal cry), `CHECK_FIRST_MON_IS_EGG`, `GET_FIRST_POKEMON_HAPPINESS` (+ the name in string buffer 3), `DAY_CARE_MAN` and `DAY_CARE_LADY` (GX's two
Day Care keepers of `scripts/Daycare.asm`: the Gentleman and the Granny, run as their `text_asm` through the VM's text stub), `GIVE_ODD_EGG`
(one of the seven baby species at random, an egg), `DISPLAY_COIN_CASE_BALANCE` (the prize counter's coins box). `ReloadSpritesNoPalettes`,
`LoadUsedSpritesGFX`, `RefreshSprites`, `UpdateSprites` are `RELOAD_SPRITES`; `PlayersHousePC` the Pokemon Center PC; the clock, DST and
decoration specials, and the trainer rankings, are `SPECIAL_NOP` (the console has the clock, a room has no decorations).

**Parked** (`SPECIAL_PARKED`: nothing happens, the var is 0, the report lists each use): the Bug-Catching Contest, the Game Corner games, the Battle
Tower, the Magnet Train, the name rater, the photo studio, the seer, the radio quiz, the Unown (the Ruins' puzzles and words), mobile and Game Boy
checks, Mystery Gift, Celebi's shrine, roaming Pokemon, the Magikarp length, Kurt's Apricorns, the haircut brothers, Shuckle, the Move Tutor
(Flamethrower, Thunderbolt, Ice Beam), the Move Deleter, Dratini, the rival's name (the Johto naming shares `wRivalName`: GX asks it at New Game),
Mom's savings, the Day Care's man outside. Phone, radio, mobile and Pokegear stay parked as decided in 12.3. 74 uses of 48 kinds.

### State and room

- `wGXFollow` (1 B, bit 7 on, bit 6 the NPC leads, bits 0-5 the NPC), `wGXJohtoTrades` (1 B, bit n = NPC trade n done): both from the 35-byte persistent
  reserve of the v6 block (`wGXV6PersistentReserve`: 12 -> 10 bytes; the sizes are unchanged, `b110_v6_freeze` holds). A script never lives across a
  save, so `wGXFollow` is 0 in every file (the end of a script clears it); `wGXJohtoTrades` is saved with the main data.
- Scratch in the unused tail of the NPC list's union (`wNPCMovementDirections + 110` and up: the movement scratch, the menu): used inside a
  command only, never across a yield.
- ROM0: 0 B. Release: 0 B. VM section 6,880 -> 8,460 B. Debug-only additions outside it: `GiveEggMon` (breeding), the trade row switch and
  flag routine (`in_game_trades.asm`, bank `$1c`, pinned: the 7 trade rows live in the VM's bank because that bank has no room for them), 7 trade names.

### Deviations from Crystal

1. **Trades**: the dialogue sets are GX's three (COLLECTOR and NEWBIE say the casual thing, HAPPY and GIRL the happy one); Crystal's gender request
   (Dragonair for a female), held item and OT name/id are not kept; the nicknames and species are Crystal's. The Kanto rows (0-9) and their flags are untouched.
2. **Eggs**: the Odd Egg and Togepi's are plain eggs of the species with GX's random nature, DVs and ability (no shiny roll, no egg moves).
3. **Day Care**: the man and the lady are the two GX keepers; Crystal's rule "the man outside holds the egg" is parked (GX's egg comes from the Route 5
   old man, `docs/breeding.md`).
4. **Menus**: strings are the official French ones (the converter swaps the whole header and data, so the coordinates come with them); the 2D menu
   draws item `i` at row `i / columns`, `x1 + 1 + column * spacing`; no wrap-around.
5. **`pokepic`** uses GX's pop-up (the picture sits where the museum's does, monochrome like it): the front sprite as GX draws it, none of Crystal's flip.
6. **`follow`** ignores a leader's `turn_head` for the follower, and a leader who only turns does not move him.

### Tests (`tools/gx/tests/johto/`, debug ROM, real converted maps, `tools/gx/b14v_session.py`)

`b14v_follow` (New Bark: the teacher leads and the player follows 4 cells east; Route 32: the player leads and the cooltrainer follows onto the
cell he left), `b14v_menus` (the Dept. Store vending machine: prices, a purchase, B; Earl's Academy: the grid, the cursor, a choice that loops, B),
`b14v_party` (Elm's starter: the pop-up, the yes/no, a Cyndaquil at 256+; Violet: the egg; Kyle's trade, once, the Kanto flags untouched),
`b14v_world` (the Goldenrod elevator: menu, floor, warps, the walk out; Route 29: the dude's tutorial = follow + catchtutorial + a battle),
`b14v_daycare` (the lady, the man, the Odd Egg once), `b14v_micro` (opcode numbers, `checkpoke`, `setspecies` and its specials, `GiveOddEgg`),
`b14v_stubs` (the stub count report below). Bugs the tests found: the `givepoke` truncation, the converter's placeholder `HAVE_LESS = 0`
(Crystal's `checkmoney` answers 0 more, 1 exact, 2 less: every purchase failed), a far read in the 2D menu that
reused the byte it had just read as a bank, and the Elm's-lab flow that asks a nickname after `givepoke` (a test presses B there).


## Lot 14a: `VAR_BADGES` and the nurse

- `readvar VAR_BADGES` counts the **Johto** badges (`wJohtoBadges`) only. Crystal's seven gym scripts act on the 6th and the 7th
  (`ifequal 6` / `ifequal 7`), and a champion of Kanto carries eight more in `wObtainedBadges`; the 12.3 version added both bytes.
- `special SET_BLACKOUT_POINT` (the nurse) calls `SetLastBlackoutMap` in region 1 too: the point is stored with its region since 12.1
  ([johto-story-a.md](johto-story-a.md) "Respawn").

## Item names in the text buffers (12.0 review M7), as built

A hidden item named SUPER POTION, HYPER POTION or MAX REPOUSSE (12 letters) showed "SUPER POTIO." for about 70 frames, then the whole
name in the next box (an item ball said "reçoit HYPER POTIO." the same way). Cause: the name was copied into text buffer 4 (`wBuffer + 1`) with
`NAME_LENGTH` (11) bytes, so the 12th letter never arrived and the "." landed on the stale terminator. The next box ("... met SUPER POTION dans
le SAC.") reads `wStringBuffer`, which `GiveItem` fills with `CopyString`, so it was always whole. The border was never at fault: the tile map
holds the same border tiles on every frame (the review's blank tile at (19, 16) does not reproduce; the test checks all of them on every frame).

Fix: an item's name is `ITEM_NAME_LENGTH` (14) bytes in `GXGiveItemData` (item balls, hidden items), `GXFruitTreeItem` and
`GXScriptNameToBuffer` (`getitemname`, `getmonname`; both buffers are 20 and 29 bytes long). No ROM0 cost (a constant). The found text follows
Crystal FR (`_PlayerFoundItemText` in pokecrystal-mobile-fra: "<PLAYER> trouve" / "NAME." with a full stop, not "!"; the Johto box is as wide
as Crystal's, so the layout is the same). Kanto's hidden items print through `wStringBuffer` (20 bytes) with pokered's own text
("<PLAYER> trouve:" / "NAME!") and were never cut. Test: `johto/b12p2_hidden_long_names.py` (every frame, Johto and Kanto).

The 12.1 release review found two more of the same family. A name of exactly 11 letters (EAU FRAICHE, CROC DRAGON, BAIE MENTHE) lost its
`@` under the old 11-byte copy, so whatever followed in the buffer printed after it; the 14-byte copy covers it. `getstring` stopped
after `NAME_LENGTH - 1` (10) characters, which cut Cherrygrove's gift "CARTE JOHTO" (GX's name for Crystal FR's "CPN CARTE": there is no
Pokégear) to "CARTE JOHT"; it now copies up to `ITEM_NAME_LENGTH - 1` (13) and its `@`. `gettrainername` reads `wTrainerName` (13 bytes)
one byte past its end with the 14-byte copy, which is harmless. `johto/b123_data.py` checks the three cases (`getstring` of 11 letters,
`getitemname` of 12 letters, and of 11 letters into a buffer with no `@` left over).
