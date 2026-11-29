# 60 fps overworld

**Options → page 4 → FPS EXPLORATION: 30 / 60** (`wOptions3` bit 0, 30 by default).
At 60, the map scrolls one pixel every frame instead of two pixels every other
frame. Walking, running and biking keep their speed; NPCs, map scripts and
cutscenes keep their timing.

## Why the original runs at 30 fps

`OverworldLoop` waits two frames per iteration (`DelayFrame` twice). A step is 8
iterations (`wWalkCounter` = 8) of 2 pixels (`AdvancePlayerSprite` doubles the step
vector before adding it to `hSCX` / `hSCY`): 16 pixels in 16 frames, drawn every
other frame. The Game Boy screen refreshes at ~59.7 Hz, so the map, the player and
the NPCs move at 30 fps.

## Design

Doubling the loop rate everywhere (what Shin Pokémon's 60FPS option does) also
doubles everything that counts iterations: NPC walking and animation counters,
scripted NPC movement, the ledge arc, spinner tiles, and the map scripts, which run
once per iteration while the player stands. Shin patches each of these, and the
scripts that wait a number of iterations (the Pewter City escort's pauses).

GX doubles the rate **only while the player walks**, and keeps the original rate
for everything that is not the player's own movement:

| Iteration | 30 fps (original) | 60 fps |
|-----------|-------------------|--------|
| standing (joypad, map scripts, simulated joypad pauses) | 2 frames | 2 frames, except right after a step: 1 |
| walking | 2 frames, 2 px | 1 frame, 1 px |
| `wWalkCounter` per step | 8 | 16 |
| sprites (`UpdateSprites`: NPCs, player animation) and spinner tiles while walking | every iteration | every other iteration |
| ledge arc (`_HandleMidJump`) | every iteration | every other iteration (even walk counter) |

A step that follows another one starts in the standing iteration right after it.
That iteration takes one frame instead of two, so continuous walking is exactly 16
frames per step, as in the original. The first step after standing takes 17 frames
(the standing iteration that reads the joypad still lasts two frames), invisible in
play: the Pewter City escort, which stops and starts several times, lasts 992
frames instead of 984.

```mermaid
flowchart TD
    L[OverworldLoop] --> D{"OverworldLoopDelay<br>(60 fps?)"}
    D -->|30 fps| F2[DelayFrame] --> F1
    D -->|60 fps, walking| W[set BIT_FPS_WALKED] --> F1
    D -->|60 fps, standing| S{BIT_FPS_WALKED?}
    S -->|yes: right after a step| C[clear it] --> F1
    S -->|no| F2
    F1["DelayFrame<br>(OverworldLoopLessDelay)"] --> J{wWalkCounter}
    J -->|0: standing| JP["JoypadOverworld (map script),<br>a direction: SetWalkCounter 8 / 16"]
    J -->|walking| MA["OverworldWalkSprites<br>(every other iteration at 60)"]
    JP --> A[AdvancePlayerSprite<br>GetWalkScrollDeltas: 2 px / 1 px]
    MA --> A
```

## Code

| Routine | Where | Change |
|---------|-------|--------|
| `OverworldLoopDelay` | engine/overworld/overworld_fps.asm (`farcall` from `OverworldLoop`) | the first `DelayFrame` of an iteration, skipped at 60 fps while walking and right after a step |
| `OverworldWalkSprites` | same file (`farcall` from `OverworldLoop.moveAhead`) | spinner tiles + `UpdateSprites`, every other walking iteration at 60 fps (toggle `BIT_FPS_SPRITE_TICK`) |
| `SetWalkCounter` | home/overworld_fps.asm (ROM0) | `wWalkCounter` = 8 or 16; resets the sprite toggle (the first iteration of a step updates the sprites in `OverworldLoop`) |
| `IsFirstWalkAdvancement` | same file | "first advancement of the step" (map column / row redraw) at 7 of 8 or 15 of 16; keeps `b`, `c` |
| `GetWalkScrollDeltas` | same file | step vectors doubled at 30 fps only |
| `ExtraWalkAdvancement` | same file | the extra advancements of `DoBikeSpeedup`, skipped when `wWalkCounter` is below 2 (see below) |
| `_HandleMidJump` | engine/overworld/player_animations.asm | the ledge arc advances on even walk counters at 60 fps |

The ROM0 routines run in the middle of `AdvancePlayerSprite`, where `b` and
`c` hold the step vectors: a `farcall` would clobber them (`Bankswitch` takes the
bank in `b`). They sit in their own floating `ROM0` section ("Overworld FPS"):
`Home` is full. Moving the spinner and sprite code out of `Home` left it 10 more
free bytes than before (37).

The bike and running with B (`DoBikeSpeedup`) call `AdvancePlayerSprite` again in
the same iteration: 2 or 4 px per frame at 60 fps, the same speed as 4 or 8 px every
other frame at 30. With 16 counts per step and 1, 2 or 4 calls per iteration, a
step always ends on an iteration boundary. That holds only while the speed is the
same for the whole step. Nothing in the game changes it mid-step (the joypad, the
bike flag and the FPS option are only read or written while the player stands), but
a state poked into WRAM at an odd `wWalkCounter` (a test, a cheat) made the extra
advancement take the counter from 1 to 0 and the normal one from 0 to 255: the step
never ended, the player walked off the map and `CheckMapConnections` loaded map
`$FF`, whose header overwrote WRAM (the audio structs first). `ExtraWalkAdvancement`
(9 bytes of ROM0) makes the extra advancements stop at 1, so the counter always
reaches 0 in `OverworldLoop`'s own `AdvancePlayerSprite`; the step then ends on the
next tile with the scroll aligned. Switching the FPS option mid-step still leaves the
scroll a few pixels off the tile grid until the next map load.

### State

| Byte | Saved | Content |
|------|-------|---------|
| `wOptions3` | yes (was unused, after `wLastRepelUsed`; 0 in older saves = 30 fps) | `BIT_OVERWORLD_60FPS` |
| `wOverworldFpsFlags` | yes, but meaningless in a save (next byte, was unused) | `BIT_FPS_WALKED`, `BIT_FPS_SPRITE_TICK` |

`InitOptions` clears `wOptions3`; `PrepareOakSpeech` keeps it across a New Game, as
it does for `wOptions` and `wOptions2`.

## CPU

Twice as many walking iterations per second means twice the work of
`AdvancePlayerSprite` and of the loop; the NPC updates, the heaviest part, stay at
30 per second. pokered-gbc already runs the CPU in double speed (`InitGbcMode`,
color/init.asm), which Shin Pokémon has to switch on for its 60 fps mode. No
slowdown was measured: every step takes its 16 frames in the tests, including on
the bike with B (4 px per frame).

## Limits

- NPCs walk at 30 fps (2 px every other frame) next to a 60 fps map, as in Shin
  Pokémon. Making them 60 fps would mean halving their per-call movement and
  doubling all their counters (`UpdateNPCSprite`, `UpdateSpriteInWalkingAnimation`,
  `DoScriptedNPCMovement`), for every NPC on every frame.
- The player's walking animation (the sprite frames) stays at its original rate.
- The first step after standing lasts one frame longer (17 instead of 16).

## Tests

`tools/gx/tests/overworld-movement/b44_overworld_60fps.py`: options page 4 (row,
cleared rows, toggle, cursor moves, RETOUR), then the same runs in both modes:
frames per step and scroll per frame for walking (16), running (8), bike (8) and
bike + B (4); sprite updates per run; map scripts per second while standing; a
Route 1 ledge (same arc frame by frame, each height held 2 frames; same landing);
the Pewter City escort (same 43-cell path, 984 / 992 frames); a Viridian Gym
spinner (same stop, 447 / 448 frames); a door.

`b44b_60fps_side_by_side.py` records `b44b_60fps_side_by_side.mp4` at 60 fps: two
emulators fed the same inputs, 30 fps on the left, 60 on the right, walking,
running, bike and bike + B; both players stop on the same cell after each run.

`b44c_speed_change_mid_step.py` writes the bike flag at an odd walk counter (30 fps at
7, 60 fps at 15 and 9): the step must end (counter 0, never above 16) one tile further
on the same map. It fails on a ROM without `ExtraWalkAdvancement`.
