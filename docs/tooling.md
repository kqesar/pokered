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
| widths | charmap tiles (`'s`, French elisions such as `l'` and `<M>` are one tile), `#` = "POKé" (4), `<PLAYER>` / `<RIVAL>` = 7, `<USER>` / `<TARGET>` = 10 |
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

### Pitfall: the MBC3 clock in PyBoy

The cartridge has a real-time clock (`docs/day-night.md`). `gx.set_rtc` / `gx.get_rtc` /
`gx.wait_seconds` / `gx.reboot` drive it; PyBoy counts it in CPU cycles, so with the
game in CGB double speed a clock second is about 30 frames. PyBoy 2.8.1 also
mis-executed code at the very end of ROM0 (`$3ff6-$3fff`) and crashed the game after a
code shift; the requirement is 2.9.0. Cartridge RAM is `<rom>.ram` (the harness's `sav=`
copies there), the clock `<rom>.rtc` (`rtc=`).

### Pitfall: switchable WRAM

On the GBC, `$d000-$dfff` is switchable WRAM: the game data lives in bank 1 and the
color code maps bank 2 (palettes) for a while, sometimes across a frame boundary. The
harness used to read RAM through the mapped bank: once a frame ended inside
`ColorNonOverworldSprites`, `wIsInBattle` read 0 (it shares its address with the
sprite palettes of bank 2) and a battle test thought the battle was over. `r8`,
`w8`, `r16`, `w16` and `mem()` now always access bank 1 for that range; use
`gx.mem(addr)` instead of `gx.pb.memory[addr]` in tests.

## Continuous integration — `.github/workflows/main.yml`

The workflow comes from pret (build on Linux and macOS, `checkdiff.sh`); batch 4
added the GX checks and the scripted tests to it. It runs on every push to `master`,
on every pull request, and by hand (Actions tab → CI → *Run workflow*). Pushing a
feature branch alone does not run it: open a pull request.

```mermaid
flowchart LR
    T["push master / pull request /<br>workflow_dispatch"] --> B & M
    subgraph B[build · ubuntu-26.04]
        B1[rgbds from source] --> B2[make + checkdiff.sh] --> B3[make check] --> B4[upload artifact<br>roms]
    end
    subgraph M[build-macos · macos-latest]
        M1[rgbds from source] --> M2[make + checkdiff.sh]
    end
    B4 -->|needs: build| S
    subgraph S[tests · ubuntu-26.04]
        S1[rgbds release binaries<br>SHA-256 checked] --> S2[download roms] --> S3[Python 3.14 +<br>requirements.txt] --> S4[run_tests.sh] --> S5[upload logs<br>screenshots on failure]
    end
```

### What each piece is for

| Piece | Why |
|-------|-----|
| `make check` in `build` | The text width linter fails the job on a text wider than its box; the ROM space report only warns. Both need the `.map` / `.sym` files the build just wrote. |
| artifact `roms` | The tests run on the ROMs the build job produced, not on a second build: *build once, test what was built*. Jobs run on separate machines, so files pass between them as artifacts (kept 7 days). |
| `needs: build` | The tests job waits for the build and is skipped when it fails. |
| rgbds release binaries in `tests` | The harness resolves constants with `rgbasm` (`GX.const`). Building rgbds again would cost a minute; the official Linux binaries of the same version are downloaded instead, and their SHA-256 is compared with the one pinned in the workflow (`rgbds_linux_sha256`), so a replaced file on the release page fails the job instead of running. |
| `tools/gx/requirements.txt` | Exact versions of PyBoy, Pillow and NumPy: the CI and a local venv install the same thing. `setup-python` caches the pip downloads, keyed on this file. |
| Python 3.14 | The latest Python with wheels for every dependency: 3.15.0 came out on 2026-10-09 and PyBoy 2.9.0 has no 3.15 wheel yet (checked on PyPI on 2026-11-16). Move to 3.15 when PyBoy publishes one. |
| `GX_VIDEO=0`, `GX_OUT` | No videos in CI (faster, no ffmpeg); screenshots go to the workspace and are uploaded only when a test failed. The logs (one per test, with every OK / FAIL line) are always uploaded. |
| `GX_JOBS=4` | Four tests at a time: GitHub's standard Linux runners have 4 vCPUs for public repositories (2 for private ones: lower it there). |
| `timeout-minutes: 60` | A test stuck in a loop stops the job instead of using minutes up to the 6-hour default. |

Measured locally (2026-10-16, `GX_VIDEO=0`, 4 at a time): 29 tests take 0-5 s each,
`t12_battle_rules` (4000 rolls per rule, statistical checks) about 10 minutes, so
the job lasts as long as that test. Recording videos is what makes the local runs
slow: every other frame goes through Pillow and ffmpeg.

### Security choices

- **`permissions: contents: read`** at the top: the automatic `GITHUB_TOKEN` of every
  job can only read the repository. Nothing in this fork needs more. (pret's steps
  that push symbols run only in `pret/pokered` and would need `contents: write`.)
- **Actions pinned by commit SHA** (`actions/checkout@3d3c42e… # v7.0.1`): a tag such
  as `v7` can be moved to other code by whoever controls the action's repository; a
  commit SHA cannot. The comment keeps the version readable. pret's
  `EndBug/add-and-commit@v10` is left as is: it never runs here.
- **No secrets** are used. Pull requests from forks get a read-only token and no
  secrets anyway; the workflow does not use `pull_request_target`, which would run
  fork code with the base repository's rights.
- **`concurrency`** cancels the previous run of the same branch or pull request when
  a new commit arrives: only the last commit is worth testing.

### Reading a run

The summary of the tests step is the table of `run_tests.sh`: one line per test with
its exit status, its FAIL count and its time. On a failure, download the
`test-logs` artifact (the test's log shows which check failed and the values it
read) and `test-screenshots` (the PNGs the test took, `fail.png` when it stopped on
an assertion). The same run locally:

```sh
GX_VIDEO=0 GX_PYTHON=<venv>/bin/python GX_WORKDIR=<scratch> tools/gx/run_tests.sh
```

### Updating versions

Versions were checked when the workflow was written (2026-10-16): rgbds v1.0.4
(latest release), actions/checkout v7.0.1, actions/setup-python v7.0.0,
actions/upload-artifact v7.0.2, actions/download-artifact v8.0.2, Ubuntu 26.04
runners (latest LTS; actionlint 1.7.12 does not know this label yet), PyBoy 2.8.1,
Pillow 12.3.0, NumPy 2.5.4. To update an action, take the commit of its new release
tag (`gh api repos/<owner>/<action>/commits/<tag> --jq .sha`) and change the SHA and
the comment together. Dependabot can open these pull requests by itself (it
understands SHA pins with a version comment) with a `.github/dependabot.yml`.
