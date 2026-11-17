# Difficulty and level cap

After the rival's name, Prof. Oak (CHEN) asks two questions (NORMAL / DIFFICILE, then the level cap, OUI / NON) (roadmap step G2). The answers
are stored in `wGameSettings` (`ram/wram.asm`), a byte of the saved player data that
the original game set to `$ff` and never read.

| Bit | Constant | Setting |
|-----|----------|---------|
| 0 | `BIT_HARD_MODE` | DIFFICILE (HARD) difficulty |
| 1 | `BIT_LEVEL_CAP` | level cap by badges |

Both questions show a two-option box on the right of the screen (columns 8-19 and
14-19, rows 7-11), where Red's centered picture stands (columns 6-12, rows 4-10). Like
the naming menus, the picture makes room: `OakSpeechSettingsPicLeft` slides it to
columns 0-6 after the warning text, and `OakSpeechSettingsPicBack` clears what the menus
left and slides it back before Oak's last words (both in `oak_speech2.asm`, reached with
`callfar` / `jpfar` from `ChooseGameSettings`).

`$ff` (saves made before the setting existed) reads as NORMAL without level cap:
`IsHardMode` (home bank) and `GetLevelCapFar` both test it first. New games start
at 0, and the debug New Game (which skips the speech) stays NORMAL.

## HARD (DIFFICILE)

| Rule | Where |
|------|-------|
| Trainer Pokémon levels +10% (at least +1, at most 100) | `HardModeTrainerLevel`, called by `ReadTrainer` after it reads a level |
| Every trainer uses all the AI layers (1-4) and sends out its best matchup | `AIEnemyTrainerChooseMoves`, `SmartAIChooseSendOut` (see [trainer-ai.md](trainer-ai.md)) |
| Gym leaders switch out of bad matchups from the first battle (not only in rematches) | `SmartAIConsiderSwitch` |
| DEFINI (SET) battle style: no "Appeler un autre POKéMON?" after a KO | `core.asm`, before the `BIT_BATTLE_SHIFT` test |
| No items in trainer battles ("Les objets sont inutilisables.") | battle menu, OBJET entry; wild battles are unchanged |

The prize money follows the higher levels (it is computed from the last mon's level).

## Level cap

A party Pokémon cannot go above the level of the next gym leader's strongest
Pokémon. The cap is lifted once the player has entered the Hall of Fame.

| Badges | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|--------|---|---|---|---|---|---|---|---|---|
| Cap | 14 | 21 | 24 | 29 | 43 | 43 | 47 | 50 | 65 |
| Cap (DIFFICILE, +10%) | 15 | 23 | 26 | 31 | 47 | 47 | 51 | 55 | 71 |

The badge *count* is used, whatever their order. Values are the aces of the Gen 1
leaders (Brock's Onix 14 ... Giovanni's Rhydon 50) and the Champion (65).

| Effect | Where |
|--------|-------|
| Experience stops at the cap level's total | `GainExperience` (`engine/battle/experience.asm`): the max-exp clamp uses `GetLevelCapFar` instead of `MAX_LEVEL` |
| Rare Candy has no effect at the cap | `ItemUseVitamin` (`.useRareCandy`) |

`GetLevelCapFar` returns `max(cap, level)` for the mon given in `e`, so a mon already
above the cap (traded, caught, or levelled before the cap applied) keeps its level
and experience instead of being clamped down. It takes and returns its values in
`de` because `callfar` overwrites `bc` and `hl`.

The Day Care is capped too: a mon withdrawn above the cap comes back at the cap,
with that level's exact experience ([daycare.md](daycare.md)). Evolution levels are
not capped (a mon can still evolve at the cap if its evolution level is lower).

## Tests

| Script | Checks |
|--------|--------|
| `tools/gx/tests/difficulty/g2_new_game.py` | release ROM, video `g2_new_game.mp4`: New Game, DIFFICILE + level cap chosen, `wGameSettings = $03` |
| `tools/gx/tests/difficulty/g2_difficulty.py` | caps per badge count, DIFFICILE +10%, Hall of Fame, mons above the cap, trainer level bonus, Rare Candy refused at 14 and accepted with a badge, HARD Brock at 13 / 15, bag blocked, capped experience after a win |
