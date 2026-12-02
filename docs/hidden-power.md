# Hidden Power (PUISS. CACHEE), B8.3

One new move, `HIDDEN_POWER` (`$C0`, French PUISS. CACHEE), taught by the Move Tutor
([move-tutor.md](move-tutor.md)). It is the first move of the game whose **type depends on the
Pokémon that uses it**: the type is read from the user's DVs, as in Gold / Silver / Crystal, and
it is what gives a team coverage without a new species.

| Field | Value | Why |
|-------|-------|-----|
| Power | 60 | the Gen 6+ value (Gen 2-5 had 1-70 from the DVs) |
| Accuracy / PP | 100 % / 15 | PokeAPI |
| Category | Special | Gen 4+ split ([special-split.md](special-split.md)): bit 191 of `SpecialMoveFlags`. With the GEN 1 rules the category follows the type, as for every move |
| Type | `((Atk DV & 3) << 2) \| (Def DV & 3)`, an index into 16 types | Crystal's formula |
| Animation | `ConversionAnim` (orbs and screen flashes), type-coloured like the others | Crystal's animation is a charge-up of orbs around the user followed by a flash; Conversion's is the closest one of this engine and costs nothing |

The 16 types, in index order: FIGHTING, FLYING, POISON, GROUND, ROCK, BUG, GHOST, STEEL, FIRE,
WATER, GRASS, ELECTRIC, PSYCHIC, ICE, DRAGON, DARK (`HiddenPowerTypes`). Normal and Fairy cannot
come out, as in the games; Bird (the unused `???` type) has no entry. Only the low 2 bits of
Attack and Defense count, so DVs 0-3, 4-7, 8-11 and 12-15 are equivalent. A trainer's mon has the
fixed DVs `$98 / $88` (Attack 9, Defense 8): Hidden Power is **Rock** for every trainer.

## Where the type is applied

The move table holds Normal and power 60. The real type is written into the move buffer (WRAM)
right after the table row is copied, so everything that reads `wPlayerMoveType` /
`wEnemyMoveType` (damage, STAB, effectiveness, the `TypeColorTable` palette of the animation,
Counter, the physical / special test of the GEN 1 rules) needs no change.

```mermaid
flowchart LR
    G[GetCurrentMove<br/>each turn and FIGHT menu cursor] --> L[LoadMoveStats<br/>copy the 6 data bytes]
    R[ReloadMoveData<br/>Mirror Move, Metronome] --> L
    L -->|jpfar| S[SetHappinessMovePower<br/>Return / Frustration / Hidden Power?]
    S -->|"hWhoseTurn = 0: wBattleMonDVs<br/>else wEnemyMonDVs"| T[HiddenPowerTypeFromDVs]
    T --> W[wPlayerMoveType / wEnemyMoveType]
```

`SetHappinessMovePower` (`engine/pokemon/happiness.asm`) already sat at the end of the loader for
Return and Frustration ([happiness.md](happiness.md#return-and-frustration-b510)); Hidden Power is a
third case of it, so the player's and the enemy's moves, Mirror Move (the copier's own DVs, not the
original user's) and Metronome all work. Transform copies the DVs, so a Transformed mon uses the
target's type, as in Crystal.

Three readers do not go through the move buffer; they read the move table directly and got a
`callfar` to a small helper of the same file:

| Reader | Why it reads the table | Helper |
|--------|------------------------|--------|
| FIGHT menu effectiveness marks (`PrintMoveEffectivenessMarks`, core.asm) | it rates the 4 moves at once, not only the one under the cursor | `HiddenPowerMarkType` (d = type, e = slot): **8 bytes** of Battle Core |
| Trainer AI move choice (`ReadMove`, trainer_ai.asm) | copies the table row to `wEnemyMoveNum` to score it | `HiddenPowerEnemyMove` |
| Smart AI party rating (`SmartAIRateMon`) | rates the moves of a party mon that is not out, from its struct | `HiddenPowerSmartAIType`; the move and the mon's DVs are kept in `wBuffer + 8..10` |

Battle Core bank `$0F` went from 35 to 27 bytes of room: the `callfar` above is all it holds.

### The info box under lists

The tutor's move box ([move-info-box.md](move-info-box.md)) has no Pokémon to ask, so the type
reads **VARIABLE**. With the GEN 1 rules, where the type decides the category, the category reads
VARIABLE too; with MODERN rules it is SPECIAL. In the FIGHT menu the move is the real one, so it
shows the actual type (`FEU`), `S 60 100%` and the effectiveness mark.

## Move Tutor

Hidden Power is the 27th and last tutor move (`NUM_TUTOR_MOVES` = 27, **the maximum**: the list lives
in the 30-byte `wBuffer` as count + 27 moves + `$ff`; a 28th tutor move needs another buffer).
Compatibility is the same rule as every tutor move (PokeAPI `pokemon_moves.csv`, any method in any
game): **186 species**; the 7 that cannot are Ditto, Weedle, Kakuna, Caterpie, Metapod, Magikarp and
Annihilape, the same as Return and Frustration.

Price: **3000 ¥**. The generator's power tier would say 1500 (power 60), but a move that gives any
type is worth more than Iron Head or Shadow Claw; `PRICE_OVERRIDE` in `tools/gx/gen_tutor.py`.

## Name

PUISSANCE CACHEE (16 letters) does not fit, so the game uses the shortened PUISS. CACHEE
(13 letters, the user's choice). Names of 13 letters need B8.2 (`list_start`, list widths, the FIGHT
menu column, the "lance" text); this step alone builds only with its `list_start MOVE_NAME_LENGTH - 1`.

## IDs

Moves and attack animations share one ID range. The move took `$C0`, so the animation IDs
(`SHOWPIC_ANIM`...) moved up by one (everything uses the symbols); the range now ends at `$E5`
(`$E6` is the trailing `dw ZigZagScreenAnim` of the animation table, harmless: it only moves up). `$E6`-`$FE` are free IDs, but the
next move is a tutor move (every move after STRUGGLE is) and does not fit yet: the tutor list (count, 27 moves, `$ff`) fills `wBuffer`
exactly (`ASSERT NUM_TUTOR_MOVES <= MAX_REMINDER_MOVES`), so it needs a new list buffer first. From move `$C4` on, `GetItemPrice` (`cp HM01`)
runs with `wCurItem` = the move ID in the tutor's `MOVESLISTMENU` and would return a TM price: the `HM01` test must be skipped for
that menu.

## Link cable

The cable carries party structs as they are, and in a link battle each Game Boy computes every move from its own
tables. A move only works over the cable if **both** builds have it, which Hidden Power (`$C0`) breaks: 7.0 and
older GX builds end at `$BF`, Red / Blue / Yellow at `$A5`. 7.0 reads row `$C0` past its `Moves` table (garbage
name, the other moves hidden in the FIGHT menu, a white screen when used), so two GX games only agree when both
are 8.0 or later. The Batch 8 final review (I1) measured three failures between 7.0 and 8.0: a traded Hidden Power
Pokémon breaks the 7.0 game, a link battle with Hidden Power desyncs, and Metronome desyncs about once in 253 uses
(the shared link RNG draws `$C0`: 8.0 accepted it, 7.0 drew again, and every later random number differed).

Since 8.0 the exchange tells the builds apart: 8.0 appends an extension block after the v4 side channel, which 7.0
never reads, and `wLinkSharedLastMove` holds the last move **both** builds know (`$C0` with an 8.0 partner, `$BF`
otherwise). Mechanism and wire format: [natures.md, Extension block (8.0)](natures.md#extension-block-80). With a
partner that does not send the block (7.0, an older GX build, Red / Blue / Yellow):

| Where | What 8.0 does | Why it is enough |
|-------|---------------|------------------|
| Trade Center | choosing a Pokémon that knows a move above `wLinkSharedLastMove` shows "Le jeu de ton ami ne connaît pas PUISS. CACHEE: échange refusé." and goes back to the party menu; nothing is sent, the partner keeps waiting for a choice | the Pokémon never lands in the other game |
| Colosseum | if a party Pokémon knows such a move, the battle does not start ("... combat annulé."), back to the room | the partner's game would read a move it does not have. **The 7.0 side cannot know**: it starts its battle and waits at the first turn; its player has to switch off (the Cable Club saved before the link) |
| Metronome, link battle | a draw above `wLinkSharedLastMove` is drawn again, as 7.0 does for `$C0` | both sides reroll the same draws, so the shared RNG stays in step (`type-chart/b83c_metronome_link.py` compares with the 7.0 build on 60 lists) |

Against an 8.0 partner nothing changes: Hidden Power is traded and used, Metronome can pick it. Mimic, Mirror Move
and Transform copy only moves already in a battle, which the Colosseum check keeps at `$BF` or below.

- **Red / Blue / Yellow.** They also get the `$BF` bound, not `$A5`: the 26 GX moves between `$A6` and `$BF`, and the
  GX species, were already accepted with a vanilla partner and stay so (no filter existed before 8.0, and none is
  added for them). Only Hidden Power, the first move a GX partner may lack, is refused. A GX vs vanilla link battle
  was never in step (vanilla Metronome stops at `$A5`, GX species and moves are unknown there).
- **What 7.0 still shows.** Our whole party crosses the cable for the trade menu, so 7.0's STATS page of a Pokémon
  that knows Hidden Power has no name for that move (not run; display only, as the FIGHT menu of the review shows a
  garbage name). The Pokémon itself cannot be chosen for the trade.
- **Future moves.** The rule is "above the partner's last move", so the next new move needs no new code: it is
  refused with an 8.0 partner, and the refusal text, which names Hidden Power, must then become generic.

## Tests

`tools/gx/tests/type-chart/b83_hidden_power.py`: the table row and name, the 256 (Atk, Def) pairs
for both sides through `SetHappinessMovePower`, the two loaders (`GetCurrentMove`,
`ReloadMoveData`), the three helpers, the damage of 8 matchups for both sides and both rule sets
against an independent copy of the formula and of the Gen 6+ chart, real battles (player, wild foe,
Bruno's fixed DVs, Mirror Move), the FIGHT menu (type, category, power, marks), the trainer AI and
the smart AI. `b83b_hidden_power_tutor.py`: compatibility, price, the 27-entry list, the info box
(both rule sets), the purchase and the move in the FIGHT menu. `b83c_metronome_link.py`: Metronome in a link battle
against a 7.0 partner rerolls `$C0` (both sides, a chain of invalid draws), picks it against an 8.0 partner, ignores
the byte outside a link battle, and picks exactly what the 7.0 build picks. The cable refusals are in
`natures/b76_link_trade.py` and `natures/b76_link_battle.py`.
