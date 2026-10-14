# GX tooling

Checks that run without an emulator, and the headless test harness. Everything is
Python 3 with no dependency except the harness (PyBoy, Pillow, NumPy).

```sh
make check        # builds the ROMs, then check_text.py and bank_space.py
```

## Text width linter — `tools/gx/check_text.py`

A text box has 18 columns. When a line on the bottom row is followed by a button
wait (`cont`, `para`, `prompt`, `text_promptbutton`), the blinking ▼ is drawn on its
18th column, so that line has 17. Gen 1 does not wrap: a longer line overwrites the
box border. The PyBoy tests see only the texts they play through; the linter reads
every text of the repository in a second.

| Rule | Detail |
|------|--------|
| widths | charmap tiles (`'s` is one tile), `#` = "POKé" (4), `<PLAYER>` / `<RIVAL>` = 7, `<USER>` / `<TARGET>` = 10 |
| state machine | a label starts a text on the top row; `text` continues the current line (after `text_ram`...), `line` goes to the bottom row, `cont` / `para` / `prompt` / `text_promptbutton` are waits |
| variables | `text_ram` uses `RAM_WIDTHS` (nicknames 10, item / move names 12, player 7), `text_decimal` its digit count, `text_bcd` 2 digits per byte |
| trailing spaces | ignored (a space under the ▼ is invisible) |

`tools/gx/check_text_baseline.txt` lists the accepted findings with the reason:
lines of the original game that already touch the ▼, and buffers that hold
something shorter than the table says (a coin count in `wStringBuffer`). A finding
is matched by file and first string of the line, so it survives line moves.
`--verbose` shows them and the `text_ram` buffers counted as 0.

The first run found four GX texts wider than the box, which the scripted tests had
missed (they checked the ▼ column, not the border): the level cap question, the
alpha page of the GX guide, the Move Deleter confirmation with a 12-letter move, and
Prof. Oak's lobby challenge. The guide and Shiny Charm tests now also check that the
border tiles are intact.

## ROM space report — `tools/gx/bank_space.py`

Reads `pokered.map` and `layout.link`.

```mermaid
flowchart LR
    L[layout.link] -->|pinned sections per bank| R[room = 16 KiB - pinned sections]
    M[pokered.map] -->|sections, EMPTY, TOTAL EMPTY| R
    M --> F[free ROMX total, empty banks]
    M --> Z[ROM0 gaps before each org]
    R & F & Z --> W[warnings under the threshold]
```

- **Pinned sections** (named in `layout.link`) can only grow inside their bank. Their
  room is the bank size minus the pinned sections of that bank: the bank's free
  bytes are misleading, because floating sections fill them and move elsewhere on
  the next link when a pinned section grows.
- **Floating sections** go wherever there is room: only the total free ROMX space
  matters (63 KiB and 3 empty banks on 2026-10-14).
- **ROM0**: each gap before the next `org`. `Home` can grow by 27 bytes; the code
  after `vcopy.asm` (`SECTION "JpPoint"`) has the 80 bytes at the end of ROM0.

`--threshold N` (default 64) sets the warning level, `--all` lists every bank. The
report never fails the build: it says where the next addition will break first
(today: the tilesets banks and `bank31`, the GBC color data, are full).

## Test harness — `tools/gx/harness.py`

See [tools/gx/tests/README.md](../tools/gx/tests/README.md). Tests live in
`tools/gx/tests/<feature>/` (the folder is named after the `docs/` page of the
feature) and write their screenshots and videos (with sound) to
`~/Images/pokemon-gx-tests/<feature>/`.

### Pitfall: switchable WRAM

On the GBC, `$d000-$dfff` is switchable WRAM: the game data lives in bank 1 and the
color code maps bank 2 (palettes) for a while, sometimes across a frame boundary. The
harness used to read RAM through the mapped bank: once a frame ended inside
`ColorNonOverworldSprites`, `wIsInBattle` read 0 (it shares its address with the
sprite palettes of bank 2) and a battle test thought the battle was over. `r8`,
`w8`, `r16`, `w16` and `mem()` now always access bank 1 for that range; use
`gx.mem(addr)` instead of `gx.pb.memory[addr]` in tests.
