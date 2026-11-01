# Ideas after batch 4

Proposals made at the end of batch 4 (2026-10-16), not validated yet. Batch 4 itself
is done: see [next-batch-plan.md](next-batch-plan.md).

| # | Idea | Why | Size |
|---|------|-----|------|
| 1 | **Push the branch and open a pull request** | The CI (`.github/workflows/main.yml`, [tooling.md](tooling.md)) has only been checked locally; the first GitHub run will show whether the runners agree. The user pushes. | S |
| 2 | **4-direction walking sprites for the follower** | The follower uses the party icon (same picture in every direction, see [follower.md](follower.md) > Limits). pokeemerald-expansion has overworld sprites per species (`overworld.png`, `overworld_normal.pal`): convert them for a few key species first (starters, Pikachu, legendaries), keep the icon for the others. Needs VRAM bank 1 room (12 tiles per direction set) and a facing per step. | M-L |
| 3 | **Livelier enemy megas** | A line before Lance's / the Champion's mega evolution; Prof. Oak's mirror match mega evolves the player's mega-capable lead when the player owns the KEY STONE ([mega-evolution.md](mega-evolution.md)). | S |
| 4 | **Audio checks in the tests** | The alpha cry regression (unrecognizable species) was only caught by ear. A harness helper that records the emulated audio of a cry and compares variants (plain, shiny, alpha, mega) with the plain one: identical for shiny / mega, close for alpha (duration ratio, pitch shift bound). | S-M |

## Open limits worth revisiting

- Enemy mega withdrawn and sent back comes back in its usual form.
- Mega pics only exist in GSC style (RED / YELLOW sprite styles show them too).
- The follower never jumps ledges (it reappears behind after the next step).
- Bank $0F (Battle Core) has 35 free bytes, ROM0 82: new battle hooks must keep
  using `callfar` into their own sections.
