---
name: gx-integrate
description: Merge several gx-worker branches into an integration worktree, resolve conflicts (regenerate generated files), rebuild, refresh parity bases and run the guarded full suite. Arguments - integration worktree path, branches to merge.
context: fork
agent: general-purpose
model: sonnet
effort: high
disable-model-invocation: true
arguments: [worktree, branches]
---

# Integrating GX branches

Integration worktree: `$worktree`. Branches to merge, in order: `$branches`. You work only inside `$worktree`
(an `*-int` branch). You do not push or rebase.

## Steps
1. `git status` must be clean and the branch must be the integration branch. Note HEAD.
2. Merge each branch with `git merge --no-ff <branch>`, one at a time, building after each when the merge touched
   code (`make`).
3. Conflicts:
   - Generated files (`data/maps/johto/r1/`, `gen_*` outputs, `*_baseline.*`, `johto_budget.json`): take either
     side, regenerate with the owning script, commit the result. Never hand-merge them.
   - Doc status tables (`docs/*plan*.md`): keep the union of both sides' rows and as-built notes.
   - Assembly and data: resolve by lane owner (the branch whose brief owned the file wins structure; keep both
     sides' additions). If unsure, stop and report the options instead of guessing.
4. Re-run the Crystal converter (`cd tools/gx && python3 -m crystal_import.r1`) and commit the output.
5. Build both ROMs, run `make check` (0 too-wide lines; floors intact).
6. Refresh the parity bases per "Kanto parity tests: rules for a base build" in `tools/gx/tests/README.md`; say in
   the commit what changed on purpose.
7. Run the guarded full suite (skill `gx-test`: foreground, timeout 600000, `GX_HI_GUARD=1`). Rerun timeouts alone.
8. Cleanup: remove a merged worktree and its branch only when the branch tip is an ancestor of the integration branch
   (`git merge-base --is-ancestor <tip> HEAD`); otherwise leave it and say so.

## Report (one line per item)
Integration HEAD, merges done, conflicts and how each was resolved, regenerated files, `make check` result, suite
count (pass / FAIL names), ROM0 free, worktrees removed or kept, anything that needs a decision.
