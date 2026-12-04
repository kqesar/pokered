# HOME budget: what moved from ROM0 to ROMX (step P1)

Status: **done**, 1,460 bytes of ROM0 freed, 4 taken back by the Old Man's list (release ROM, 400 to 1,856 B free; the floor of
`natures/b72_calcstat_golden.py` is 300 B). The step is invisible: no feature, no save change, same behaviour. Why it
exists: ROM0 is the only memory that every bank can call without a bank switch, and it was full. The 16-bit species
helpers (about 156 B in the 10.5d spike), the region hooks, the script VM and the T1 renderer hooks all need a few bytes of
it ([johto-engine-plan.md](johto-engine-plan.md), "5.2 Lot 11"). Test: `tools/gx/tests/tooling/p1_home_budget.py`.

## What moved

| Routine (old name stays as a stub) | ROM0 bytes freed | Callers | Why it is safe |
|---|---:|---|---|
| `UnpackSprite` .. `UnpackSpriteMode2` (`home/uncompress.asm`: unpack modes 0, 1 and 2, differential decode, xor of the two chunks, nybble tables), now `_UnpackSprite` | 472 - 3 | one `jp`, from `MoveToNextBufferPosition` when the last column is done | Runs after the bit stream is fully read, so it needs no bank but its own; it touches only WRAM, the SRAM sprite buffers and its own tables (same section, so same bank). `StoreSpriteOutputPointer` stays in ROM0 (the stream loop uses it too). The decoder is CPU work between frames, not tied to a VBlank |
| `DisplayChooseQuantityMenu` with its two texts (`home/list_menu.asm`), now `_DisplayChooseQuantityMenu` | 210 - 3 | `pokemart.asm` x2, `start_sub_menus.asm`, `players_pc.asm` x3 | A menu loop on `JoypadLowSensitivity`: WRAM, the tile map and its own texts. It already calls ROMX code through `callfar` (`HalveItemPrice`) and `predef`. Returns `a` and the flags of the old routine (the hook keeps them) |
| `PrintListMenuEntries` with `ListMenuCancelText` (`home/list_menu.asm`), now `_PrintListMenuEntries` | 280 - 3 | `DisplayListMenuIDLoop`, once per redraw | Reads the list through `wListPointer`, so the list must be readable from any bank: WRAM (bag, party, the shop copy `wItemList`), SRAM (the PC items since save v6, Lot 11.1: the PC menu opens cartridge RAM with the save bank selected before every use, `b111_pc_paths.py` checks it is open while the list shows; `list_pointer_audit.py` accepts an SRAM label for that reason) or ROM0 (the Old Man's `OldManItemList`, moved there by the P1 fix). It prints through routines that switch banks by themselves (`GetItemName`, `GetItemPrice`, `GetMoveName`) |
| `MapHeaderPointers` (496 B, `data/maps/map_header_pointers.asm`) and its two readers | 496 - 11 | `LoadMapHeader` (once per map load), `SavedMapGuard` (once per CONTINUE) | A table read twice per map load. `GetMapHeaderPointer` (ROMX, reads `wCurMap`) replaces the 19 inline bytes with an 8-byte `farcall`. `MapHeaderBanks` was already in ROMX (bank `$03`): the plan and `regions.md` said 678 B of ROM0 for both, it was 496 |

The three stubs are `rst $30`, a hook id and `ret` (3 bytes), so `call`, `jp` and the tests' `gx.watch` on the old label
work unchanged. The ids are `$48-$4a` (block P1, `$48-$4f`, in `constants/gx_hook_constants.asm`). The routines share
one floating section, `"Moved from Home"`, because the unpack tables and the list texts are read with plain loads.

## How a moved routine keeps its contract

```mermaid
flowchart LR
    C["caller (any bank)<br/>call DisplayChooseQuantityMenu"] --> S["ROM0 stub<br/>rst $30 / db id / ret"]
    S --> D["GXHookDispatch<br/>maps the routine's bank"]
    D --> R["_DisplayChooseQuantityMenu<br/>(ROMX, hLoadedROMBank = its bank)"]
    R --> D2["the dispatcher maps the caller's bank back"]
    D2 --> C
```

- **Registers.** The hook keeps `a`, `f`, `bc`, `de` and `hl` in both directions ([hooks.md](hooks.md)), so a stub is a
  drop-in for a `call`. A `farcall` clobbers `a`, `b`, `c` and `hl` and is used only for `GetMapHeaderPointer`, whose two
  call sites need none of them afterwards (they only read `hl` back).
- **ROM bank.** The caller's bank is restored from `hLoadedROMBank`, as for every hook. `UncompressSpriteData` maps the
  picture's bank and stores it in `hLoadedROMBank` before the stream runs, so the hook inside it restores that bank.
- **Interrupts.** The dispatcher is interrupt-safe (the b91 test fires a timer interrupt on each of its instructions).
- **Stack.** A hook adds about 8 bytes while the routine runs. Measured on the debug ROM before and after: a Mega
  Evolution turn (the one place the decoder runs inside a turn) 111 bytes of the 256 both times; opening the bag in a
  battle 89 both times. The battle margin of 65 B is untouched.

## What stays in ROM0, and why (the call-graph audit)

| Class | Examples | Rule |
|---|---|---|
| Interrupt handlers and what they call | `VBlank`, `VBlankCopy*`, `AutoBgMapTransfer`, `UpdateMovingBgTiles`, `Serial` and the byte exchange loops, `UpdateSound`, `Random` (also runs in VBlank), `ReadJoypad`, `DelayFrameHook`, `InterruptWrapper` | Never: the bank is whatever the interrupted code mapped |
| Bank-switching primitives | `SetRomBank`, `Bankswitch`, `BankswitchHome`/`Back`, `GetFarByte`, `FarCopyData*`, `CopyVideoData*`, `GXHookDispatch` | Never: they must run while any bank is mapped |
| Code that reads data in the *caller's* bank through `hl`, `de` or the return address | the text engine (`PrintText`, `TextCommandProcessor`, `PlaceString`, every `TextCommand_*`), `DisplayTextID`, the trainer header readers, `Predef`, `CopyData`, `GetName` | Cannot move: after the hook the caller's bank is no longer mapped |
| The sprite decoder's stream loop (`UncompressSpriteDataLoop`, `ReadNextInputBit`, `MoveToNextBufferPosition`) | | Reads the picture's bank, and `MoveToNextBufferPosition` ends the loop by dropping its own return address |
| Per-frame overworld code | `AdvancePlayerSprite`, `JoypadOverworld`, collision checks, row and column redraws, `OverworldLoop` | Timing: the hook costs about 150 cycles, paid every frame |
| `LoadMapHeader`, `LoadMapData` | | They map the map's own bank and copy from it |
| `DisplayListMenuID`, `DisplayListMenuIDLoop`, `ExitListMenu` | | Use the `BankswitchHome` / `BankswitchBack` pair ("only use this in the home bank"). For a battle tutorial (`wBattleType` != 0) they map the Battle Core's bank, a leftover of the Old Man's list being there: it now sits in ROM0 and the mapping is harmless |
| `OldManItemList` (4 B) | | Data read by a moved routine: ROM0 (a ROMX bank would print other bank data, the bug of the first P1 build) |

Candidates left for a later need, in the order a next pass should try them (none is needed for Lot 11):

| Routine | Bytes | Why not now |
|---|---:|---|
| `LoadUncompressedSpriteData`, `AlignSpriteDataCentered`, `ZeroSpriteBuffer`, `InterlaceMergeSpriteBuffers` (`home/pics.asm`) | 189 | Called from the Battle Core (substitute, transform, back pics): measure the battle stack first |
| `HandleMenuInput_` | 186 | Used in battle menus; one `jp` through a stub, but it needs the stack measurement too |
| `PrintNumber`, `PrintBCDNumber` | 312, 55 | `de` may point into the caller's ROM bank; needs a check of the 100+ callers |
| `CheckMapConnections`, `LoadTileBlockMap`, `LoadCurrentMapView` | 270, 226, 125 | Read the connected maps' blocks in their banks |

## Rules for the next step that touches HOME

1. Move whole routines, with their local data, to the `"Moved from Home"` section, and leave a `gxhook` + `ret` stub that
   keeps the old name. One hook id per entry point (`$4b-$4f` are left in the P1 block).
2. Check that the routine reads nothing through a pointer into the caller's bank (including list data reached through
   `wListPointer`, or any pointer a caller stores in WRAM for the routine to follow), never uses `BankswitchHome`, and is
   not reached from an interrupt. Data that such a routine reads from the caller's side goes to WRAM or ROM0.
3. Re-measure: `make check` (ROM0, and `tools/gx/list_pointer_audit.py`, which fails if a `wListPointer` setter points at
   a list outside WRAM and ROM0), the stack (`tools/gx/tests/abilities/b914_stack.py`) and the tests
   `p1_home_budget.py` and `p1b_old_man_list.py` (the Old Man's bag screen on both ROMs).
