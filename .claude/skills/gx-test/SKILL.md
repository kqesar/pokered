---
name: gx-test
description: How to run, write and read the Pokémon GX headless test suite (PyBoy harness, run_tests.sh, env variables, which tests to run when). Preloaded by gx-worker and gx-reviewer.
user-invocable: false
---

# Running the GX tests

Tests are PyBoy scripts under `tools/gx/tests/<feature>/`, built on `tools/gx/harness.py`. The README in that folder
lists every test with what it checks. Gotchas of the harness: see `harness-traps.md` next to this file.

## Environment
```
GX_PYTHON=<venv>/bin/python     # venv with pyboy, pillow, numpy (tools/gx/requirements.txt)
GX_WORKDIR=<scratch>/<step>     # ROM copies; never inside a git checkout or under /tmp (run_tests.sh refuses both)
GX_VIDEO=0                      # no video encoding (a test then takes seconds)
GX_JOBS=<n>                     # parallel tests (default 4); lower it when several agents share the machine
GX_HI_GUARD=1                   # fail when a 16-bit species high byte leaks into a normal flow
```
The scratch root and the venv path are in `CLAUDE.local.md`. `tools/gx/run_tests.sh` refuses a workdir inside a
checkout or under `/tmp` (a RAM tmpfs) with a clear message. Build first (`make`), because tests copy the ROMs out of
the checkout.

## Which tests, when
1. While iterating: only the step test(s) you are writing, one script directly:
   `GX_PYTHON=... GX_WORKDIR=... GX_VIDEO=0 $GX_PYTHON tools/gx/tests/<folder>/<test>.py`.
2. At the end of a lot: your new tests, every folder whose code you touched, and the Kanto parity tests that apply:
   `tools/gx/run_tests.sh tools/gx/tests/<folder>/*.py` (arguments are test file PATHS).
3. The full suite (`tools/gx/run_tests.sh` with no argument) only at integration or release, by the coordinator.

## Running
- Agents run tests in the foreground with a Bash timeout of 600000 ms: an agent's run ends with its turn, background
  jobs included. If it times out, rerun the remainder; `b76` / `b99` (link trades) separately when cut. The
  coordinator may run the full suite in the background: the finished job wakes its session.
- A timeout under load: rerun that test alone before calling it a failure. Flaky means fix the setup, never loosen the
  assertion.
- Read only the summary lines: `grep -E "exit [^0]|[1-9] FAIL"` on the run_tests output, and `tail` of one log.
- Old release ROMs for real-save and link tests: build from their record `<X>/release.json` (releases folder named
  in `CLAUDE.local.md`) out of tree (`git archive <tag>` then `make`), keep them in the scratch root, and set
  `GX_BASE_DIR` / `GX_REF*_DIR` as the test documents.
- Leave `GX_BASE_DIR` unset for a full-suite run: it overrides the base of every parity and data-diff test at once,
  and each has its own default base (README); set to the 12.0 build, `b13a_data` and `b14i_data` failed for nothing.
- Kill a runaway emulator by PID. Wait on a PID (`kill -0`), or on a sentinel file inside `timeout <s>`; never
  `pgrep -f`. The bash guard denies unbounded wait loops: one whose file never comes lives forever.

## Visual checks
Tests write PNG snapshots (and mp4 with `GX_VIDEO` on) under `GX_OUT` (the screenshots folder in `CLAUDE.local.md`).
For any UI, make one x3 nearest-neighbour contact sheet (`tools/gx/video_sheet.py`) and look at it. Redo what is
misaligned, clipped or ugly.

## Report
One line each: tests run and the pass/FAIL count, folders touched, anything skipped and why.
