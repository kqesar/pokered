# Trainer AI

Gen 1 trainers pick a move through up to three "layers" that add penalties to each
of their four moves; the lowest scores are kept and one is drawn at random. Pokémon
GX fixes the type logic the layers rely on, adds a fourth layer, and lets the
strongest trainers choose their replacements and switch out of bad matchups
(roadmap step G3, inspired by Shin Pokémon Red/Blue).

## Move choice

| Layer | Gen 1 behaviour | GX |
|-------|-----------------|----|
| 1 | discourages sleep / poison / paralysis moves on a statused target | unchanged |
| 2 | slight preference for stat-changing moves (turn 1) | unchanged |
| 3 | encourages super effective moves, discourages not very effective ones | now sees the real multiplier: `AIGetTypeEffectiveness` stopped at the **first** matching type pair (Earthquake on Charizard = "super effective" or "no effect" depending on table order) and started from `$10` instead of `EFFECTIVE` |
| 4 | did nothing | **smart layer** (`AIMoveChoiceModification4`, `AISmartMoveAdjustment`) |

`CalcTypeEffectiveness` (core.asm) applies every matching pair: 40 = ×4, 20, 10
neutral, 5, 2 = ×¼, 0 = no effect.

Layer 4 adds +10 ("useless") or −2 ("very good"):

| Situation | Adjustment |
|-----------|------------|
| damaging move the target is immune to (Earthquake vs Flying...) | +10 |
| ×4 move | −2 (on top of layer 3's −1) |
| Dream Eater on an awake target | +10 |
| OHKO move against a faster target (always fails in Gen 1) | +10 |
| poison / paralysis move the target's type is immune to (Thunder Wave vs Ground) | +10 |
| Confuse Ray / Supersonic on a confused target | +10 |
| Mist, Focus Energy, Substitute, Reflect, Light Screen already active | +10 |
| Leech Seed on a seeded or Grass target | +10 |
| Recover / Softboiled / Rest at full HP | +10 |
| stat raise at +6, stat drop on a target at −6 (Amnesia / Special drops check Sp. Def with the modern rules) | +10 |

Fixed-damage moves (Seismic Toss, Night Shade, Dragon Rage, Sonic Boom, Psywave) and
Super Fang skip the type checks under the GEN 1 rules. Under the MODERN rules (M1,
[battle-rules.md](battle-rules.md#modern-type-immunities-of-status-and-fixed-damage-moves-m1)) they are
useless (+10) against a type that is immune to them, but get no x4 bonus; TOXIC and the other
poison moves are useless against a Steel target, and Stun Spore / Thunder Wave / Glare against an Electric one.

Classes using layers 3 and 4: every class that already had layer 3 (Sailor, Burglar,
Fisher, Swimmer, Beauty, Rocker, Pokémaniac, Prof. Oak, Cooltrainers...), all gym
leaders, Giovanni, the Elite Four and the rival from his second battle
(`data/trainers/move_choices.asm`).

## Replacements and switching

```mermaid
flowchart TD
    faint[enemy mon fainted or withdrawn] --> eso[EnemySendOutFirstMon]
    eso --> cso{SmartAIChooseSendOut:<br/>smart class and not the lead?}
    cso -- no --> gen1[first healthy mon in party order]
    cso -- yes --> rate[SmartAIRateParty] --> best[mon with the best score]
    turn[TrainerAI, each turn] --> sw{SmartAIConsiderSwitch}
    sw -- "switch class, active score < 59,<br/>best >= active + 15, HP >= 1/2, 50 %" --> swe[SwitchEnemyMon] --> eso
    sw -- otherwise --> cls[the class's own routine: items, X items...]
```

**Score** of a party mon against the player's active mon (`SmartAIRateMon`):
best effectiveness of its damaging moves on the player's types − best effectiveness
of the player's types on it, + 64. Example against a Charizard (Fire/Flying):
Gyarados with Hydro Pump 64 + 20 − 10 = 74, Venusaur with Razor Leaf 64 + 2 − 20 = 46.
The player's *types* stand for its moves: the AI does not read the player's moveset.

| Who | Best replacement | Switches out |
|-----|------------------|--------------|
| Gym leaders | yes | rematches only (after the Hall of Fame) |
| Giovanni, Elite Four, Champion | yes | yes |
| Rival 2nd battles, Cooltrainers | yes | no |
| Other trainers | Gen 1 order | no |

The lead is never changed (team order is part of each trainer's design). A switched-in
mon has a good score, so the AI does not switch back and forth unless the player
switches too.

### Engine notes

- `SmartAIChooseSendOut` (bank of `trainer_ai.asm`, called with `callfar`) returns in
  `d` the index *before* the chosen mon: `EnemySendOutFirstMon` keeps its Gen 1 search
  loop (skip the active and fainted mons), starting from there.
- `callfar` overwrites `bc` and `hl`, so `CalcTypeEffectivenessFar` reads the
  defending types from `wBuffer + 1..2`; the ratings use `wBuffer + 1..7` as scratch.
- Link battles never reach this code (`TrainerAI` returns first, link send-outs use
  the other player's choice).

## Tests

| Script | Checks |
|--------|--------|
| `tools/gx/tests/trainer-ai/g3_trainer_ai.py` | 12 move-choice situations (immunity, ×4, Dream Eater, screens, Leech Seed, Amnesia with both rule sets, Thunder Wave vs Ground, OHKO vs faster, Recover at full HP), party ratings, replacement choice, switch rate (109/200), no switch from a good matchup, below half HP, or by a gym leader before the Hall of Fame |
| `tools/gx/tests/trainer-ai/g3_smart_switch_battle.py` | video `g3_smart_switch.mp4`: Bruno's rematch withdraws Hitmontop for Steelix against Mewtwo |
