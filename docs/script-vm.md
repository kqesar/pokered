# Script VM (Lot 10.5c spike)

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
| Game | `giveitem`, `verbosegiveitem`, `checkitem`, `givepoke`, `warp`, `loadtrainer`, `startbattle`, `reloadmapafterbattle` (no-op) |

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

**Battles.** `loadtrainer` only notes the class and set; `startbattle` writes `wCurOpponent`, because pokered starts a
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
