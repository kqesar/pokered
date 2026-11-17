# Ideas after batch 4

Proposals made at the end of batch 4 (2026-10-16), not validated yet. Batch 4 itself
is done: see [next-batch-plan.md](next-batch-plan.md).

| # | Idea | Why | Size |
|---|------|-----|------|
| 1 | **Push the branch and open a pull request** | The CI (`.github/workflows/main.yml`, [tooling.md](tooling.md)) has only been checked locally; the first GitHub run will show whether the runners agree. The user pushes. | S |
| 2 | **4-direction walking sprites for the follower** | The follower uses the party icon (same picture in every direction, see [follower.md](follower.md) > Limits). pokeemerald-expansion has overworld sprites per species (`overworld.png`, `overworld_normal.pal`): convert them for a few key species first (starters, Pikachu, legendaries), keep the icon for the others. Needs VRAM bank 1 room (12 tiles per direction set) and a facing per step. | M-L |
| 3 | **Livelier enemy megas** | A line before Lance's / the Champion's mega evolution; Prof. Oak's mirror match mega evolves the player's mega-capable lead when the player owns the GEMME SESAME (KEY STONE) ([mega-evolution.md](mega-evolution.md)). | S |
| 4 | **Audio checks in the tests** | The alpha cry regression (unrecognizable species) was only caught by ear. A harness helper that records the emulated audio of a cry and compares variants (plain, shiny, alpha, mega) with the plain one: identical for shiny / mega, close for alpha (duration ratio, pitch shift bound). | S-M |
| 5 | **Longer move and item names (12 → 13 characters)** — decided by the user (2026-11-16), to do after Batch 5 | Restores the official French names cut in B5.3: POING METEORE, ECLAT MAGIQUE, VENT FEERIQUE, DRACO-SOUFFLE, PIERRE SOLEIL, ECAILLE DRACO, CHARME CHROMA (POUVOIR LUNAIRE is 15: still shortened). These names live in ROM only, so saves are not affected. Layouts to shift: FIGHT menu, move info box, tutor list, status screen moves page, bag (the "×99" quantity), marts, TM case. Species names stay at 10 (nicknames are saved with 10 characters: changing `NAME_LENGTH` breaks old saves; only COURROUSIN is cut). | M |

## Open limits worth revisiting

- Enemy mega withdrawn and sent back comes back in its usual form.
- Mega pics only exist in GSC style (RED / YELLOW sprite styles show them too).
- The follower never jumps ledges (it reappears behind after the next step).
- Bank $0F (Battle Core) has 35 free bytes, ROM0 82: new battle hooks must keep
  using `callfar` into their own sections.
