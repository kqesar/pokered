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
- Bank $0F (Battle Core) has 14 free bytes, ROM0 76 (end of Batch 5): new battle hooks
  must keep using `callfar` into their own sections.

## Known limits after Batch 5

Found by the Batch 5 polish pass and left as they are (each would need a decision or a
layout change):

- **Giovanni has no rematch.** His gym script has the rematch branch like the other
  leaders, but he leaves the gym after his first defeat (his object is hidden), so it is
  never reached ([new-pokemon.md](new-pokemon.md)). A rematch needs him back in the gym
  after the League (toggle his object, decide where he stands).
- **The α / ◆ HUD mark touches the status.** On the enemy HUD the mark sits at column 10,
  right after the level (`PlaceAlphaMark`); when a status replaces the level (`PAR`...),
  the mark is glued to it. Fixing it means a new place for the mark (or the status) in the
  enemy HUD layout.
- **LEARNMOVE happiness can be farmed.** GX TMs are reusable, so teaching and forgetting
  a TM move gives +1 each time up to 200 (Crystal: +1 below 200, nothing from 200).
  Crystal's TMs are single use, so there it costs a TM each time. Options: no
  `LEARNMOVE` event for TMs (Move Tutor only, which costs money), or once per TM and mon.
- **Faints in link battles lower happiness.** Crystal applies the faint event in a link
  battle too, but then reloads the party saved before the link (`LoadPokemonData` after
  the Colosseum battle), so the drop is lost there; Gen 1 only heals the party
  (`HealParty`), so here it stays. Fix: skip `ChangeHappiness` when `wLinkState` is
  `LINK_STATE_BATTLING` (a few bytes, in the happiness section).
- **A cable trade resets happiness to 70**, also between two GX games (the received
  struct cannot tell a GX partner from vanilla Gen 1, whose byte is a catch rate); Crystal
  keeps it between two Gen 2 games ([happiness.md](happiness.md#storage)).
- **"PDS202.0kg"**: the Pokédex weight has no space from 100 kg up, as in the official
  French Red / Blue (the field is 10 tiles).
- **Crystal deviations kept by default** (marked "(default)" in
  [next-batch-plan.md](next-batch-plan.md)): the haircut brothers stay visible on their
  closed days (they say so), Daisy's grooming never fails (Crystal's single-row table
  skips it once in 256, a known bug), Return has a minimum power of 1 (Crystal 0), and a
  Day Care withdrawal evolves the mon (Gen 1 behavior).
