---
paths:
  - "tools/gx/tests/**"
  - "tools/gx/harness.py"
  - "tools/gx/*_tools.py"
  - ".claude/worktrees/*/tools/gx/tests/**"
  - ".claude/worktrees/*/tools/gx/harness.py"
  - ".claude/worktrees/*/tools/gx/*_tools.py"
---

# Writing and running tests

- Fix the setup, never loosen an assertion. A timeout under load is rerun alone before it is called a failure.
- Prefer assertions on tiles, pixels and RAM over screen text. A UI change also gets a x3 nearest contact sheet that
  you look at.
- One folder per feature, named after its docs page. Every new test gets a row in `tools/gx/tests/README.md`. Name
  step tests `b<lot>_*`.
- Kanto parity tests compare a base build with the current one: follow "Kanto parity tests: rules for a base build"
  in the README. The session must not depend on boot or frame timing: pin `wPlayerID` and use
  `GX.timing_random_caller` (a seeded `Random`). The base is the integration commit just before the change under test,
  built out of tree.
- Never run PyBoy on a ROM inside a checkout: copy it out (the harness copies into `GX_WORKDIR`). `GX_WORKDIR` lives
  in the scratch root, never in a git checkout and never under `/tmp` (`run_tests.sh` refuses both).
- Kill a stray emulator by PID, never `pkill -f` / `killall`. Wait loops watch a PID, or a sentinel file under
  `timeout`; never `pgrep -f` on a string that also appears in the waiting command itself.
- Never edit `run_tests.sh` while it runs (bash reads scripts incrementally).
- Harness traps (big-endian `gx.r16`, hooks only on code labels, bank-1 reads, PP carry-over...): skill `gx-test`,
  file `harness-traps.md`.
