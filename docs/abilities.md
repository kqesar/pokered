# Abilities: data, slots and battle effects (Batch 9, B9.4, B9.8, B9.10, B9.12, B9.13 and B9.14; Lot 13c)

Gen 3 gave every Pokémon one or two abilities, and Gen 5 a hidden third. Batch 9 brings them to GX in
three layers; this page covers the data layer (B9.4), the effects in battle of the 58 first abilities (B9.8) and of the 38 next ones (B9.10), and the effects outside the battle (B9.10):

| Step | Layer | Page |
|------|-------|------|
| **B9.4** | the data: which abilities exist, who has which, the slot a Pokémon is born with, and the routines that answer both | this page |
| B9.7 | the status screen page 3 ("INFOS": name and description) | [status-page3.md](status-page3.md) |
| **B9.8** | the effects in battle of abilities 1-58 (stage I), MODERN rules, never in a link battle | [In battle](#in-battle-b98-stage-i) |
| **B9.10** | stage II (abilities 59-96) in battle, and the field effects (wild nature and items, egg cycle, RAMASSAGE, the egg's ability) | [Stage II](#stage-ii-b910) and [Field effects](#field-effects-b910) |
| **Lot 13c** | stage V (abilities 128-144, the Johto species') in battle | [Stage V](#stage-v-lot-13c) |

The decisions behind it (the storage of the slot, hidden abilities, Mega abilities) are
[D7 to D13 of the Batch 9 plan](batch9-plan.md#d7--nombre-de-talents), and B9.12 widened the set from 96 to **127**
(every modern ability, no weather or double-battle ability left out: [the addendum](batch9-abilities-complete.md)); the list of every species'
abilities is its [Appendix A](batch9-plan.md#appendix-a--abilities-of-every-species). This page is the *how it is built*.

## What a Pokémon has

```mermaid
flowchart LR
    N["nature byte (MON_NATURE)<br/>bits 5-6 = slot"] --> G[GetMonAbility]
    S[species index] --> T["MonAbilities<br/>3 bytes per species:<br/>ability 1, ability 2, hidden"]
    T --> G
    D["DVs and trainer ID<br/>(slot 0 only)"] --> G
    G -->|"slot 0: derive 1 or 2<br/>slot missing or not built: ability 1"| A[ability number 0-127]
    A --> NM[AbilityNames, AbilityDescriptions<br/>AbilityFlags]
```

A species has up to three abilities. They are numbers `ABILITY_*` (1 to 127, 0 = none), listed per species index in
`MonAbilities`. A Pokémon does not store its ability, it stores its **slot**, in bits 5-6 of the nature byte that
B7.3 already reserved for it:

| Slot bits | Meaning |
|-----------|---------|
| 0 | derived: a Pokémon of a save v4 or older (no migration needed) |
| 1 | ability 1 |
| 2 | ability 2 |
| 3 | the hidden ability |

`NATURE_MASK` (`%00011111`) and the v4 marker (bit 7) ignore these bits, so nothing that reads a nature changes.
Storing the slot rather than the ability means a table fix (or the weather, later) changes the ability of existing
Pokémon without touching a save.

### Falling back

`GetSpeciesAbility` never fails: a slot the species lacks answers **ability 1**. Three cases reach it:

1. ability 2 of a species with one ability, or a hidden slot of a species without a hidden ability;
2. an ability of a stage that is not built yet (II to IV, see [the switch](#the-stage-switch));
3. the derived slot (0), which picks 1 or 2: ability 2 when the species has one and bit 0 of
   `DV1 xor DV2 xor trainer ID high xor trainer ID low` is set. The DVs and the trainer ID never change, so the
   answer never does. (The special DV's low bit varies freely for one trainer, so a shiny can have either ability.)

Species 0, the egg and anything above `EGG` have no ability (0).

## The slot of a new Pokémon

`GetNewMonAbilitySlot` (b = species, c = origin `ABILITY_ORIGIN_*`, d = the boss byte) returns bits 5-6 in place,
ready to be OR-ed into the nature byte by the one routine that fills the GX bytes of a new Pokémon (B9.3).

| Origin | Slot |
|--------|------|
| wild, static encounter, gift (`ABILITY_ORIGIN_WILD`) | 1 or 2 at random; 1 when the species has no ability 2 |
| alpha | the hidden slot when the species has one **and stage II is built** (`ABILITIES_STAGE >= 2`, true since B9.10); else as wild |
| egg | not drawn here: `CreateEgg` gives the slot of the parent that gives the species, 60 % hidden or 80 % the same slot ([Field effects](#field-effects-b910), [breeding.md](breeding.md#the-eggs-ability)); the `ABILITY_ORIGIN_EGG` draw is the fallback, as wild |
| regular trainer | `((species xor trainer number xor party slot) and 1) + 1`, so the same team has the same abilities at every fight |
| boss | bits 5-6 of the nature byte of its party record (`PARTY_NATURE`, was `boss_natures`); 0 there means as a regular trainer |
| in-game trade | 1 |

The trainer rule reads `wTrainerNo` and `hNewPartyLength - 1` itself, the same inputs as `TrainerNatureHash`, so the
two never disagree about which Pokémon is being added.

Two choices the plan left open:
- **A stored slot always points at an ability the species has.** The plan writes the trainer rule as "slot 1 or 2";
  here slot 2 is only stored for a species that has an ability 2, and a boss byte that names a slot the species lacks
  becomes slot 1. The effective ability is the same (the fallback would give ability 1 anyway), but a later table that
  gives that species a second ability does not retroactively change trainers' Pokémon.
- **The stored slot does not depend on the stage.** Only what a slot *means* does, so switching a stage on later
  changes no save and no cable byte.

## The 127 abilities

B9.4 numbered 96 abilities (the first 96 below); B9.12 added 31 (the weather ones and others the plan had left out) and
gave every species **exactly the abilities of the latest games**: slot 1, slot 2 and hidden, as PokeAPI lists them, with no
stand-in. They are numbered in four stages, in the order of the plan's family table and of the addendum's:

| Numbers | Stage | Content | Built by |
|---------|-------|---------|----------|
| 1-58 | **I** | the first ability of most species, and the second ones that are stage I too | B9.8 |
| 59-92 | **II** | second, hidden and Mega abilities | B9.10 (can be cut) |
| 93-96 | II, **Mega-only** | PEAU CELESTE, MEGA BLASTER, GRIFFE DURE, MARQUE OMBRE | B9.10 |
| 97-111 | **III** | the weather abilities (15) | B9.13 |
| 112-127 | **IV** | the others (16): GAZ INHIBIT., MIROIR MAGIK, IMPOSTEUR, INFILTRATION, INCONSCIENT... AMOUR FILIAL (127, Mega KANGOUREX) last | B9.14 |

Ability 1 may now be of a later stage (FEUILLE GARDE of PHYLLALI, CHLOROPHYLLE of the Bellsprout line): it is returned
even when its stage is not built, and is then inert until its step. A slot that points to an unbuilt ability falls back to
ability 1. So a cut of stage II is still harmless: whatever the slot, a species ends up with the ability 1 it was born with.
What the player sees is the effective ability: page 3 of the status screen shows FEUILLE GARDE on PHYLLALI, which did nothing
until B9.13 built stage III.

### Flags (`AbilityFlags`)

One byte per ability. The low nibble holds flags, the high nibble the **family**, the hook group of the plan's
table (type immunity, status immunity, stat guards, stat reactions, contact, pinch, offence, defence, entry and exit,
turn order and escape), so the B9.8 family tests and a hook can select a group without a second table.

| Bit | Name | Meaning |
|-----|------|---------|
| 0 | `BIT_ABILITY_BREAKABLE` | Mold Breaker ignores it on the target. 43 abilities: those that act on an incoming move or effect (the Showdown / Bulbapedia list; B9.12 added 9) |
| 1 | `BIT_ABILITY_NO_INTIMIDATE` | Intimidate does nothing to it: BENET, TEMPO PERSO, ATTENTION, QUERELLEUR (the Gen 8 rule) |
| 2 | `BIT_ABILITY_NO_TRACE` | Calque cannot copy it: CALQUE itself, IMPOSTEUR and GAZ INHIBIT. (B9.12) |
| 3 | `BIT_ABILITY_STAGE_II` | stage II or later: not built by B9.8 (set for 59-127; the name is older than the four stages) |
| 4-7 | `ABILITY_FAMILY_*` | 0-9, then the families of B9.12 (weather...) |

ILLUMINATE (LUMIATTIRANCE) is flagged breakable like KEEN EYE, which the plan says it copies; the games differ on
whether Mold Breaker ignores it, so this is a choice, not a fact.

### Texts

- **Names** (`AbilityNames`, 14 bytes each: 13 letters and `@`): the official French names from PokeAPI
  (`ability_names.csv`, language 5) in capitals without accents, like every name of the game. One is shortened
  by hand: Écaille Spéciale (16 letters) is `ECAILLE SPE.`, the official short name of the Gen 3-5 games, and Gaz Inhibiteur
  (neutralizing-gas) is `GAZ INHIBIT.` The longest of the 127 is FEUILLE GARDE (13 letters, rendered on page 3).
- **Descriptions** (`AbilityDescriptions`, 3 lines of 19 bytes: 18 tiles and `@`): written by hand from the French
  Gen 8-9 flavour text and shortened. They say what the ability does *in GX*, not in the later games: no Attract and no
  double battle (the weather ones work since B9.13). Stats use the in-game names (ATTAQUE,
  DEFENSE, ATQ.SPE, VITESSE, PRECISION, ESQUIVE; VIT once, as the battle messages print it), a flinch is "la trouille" and a
  +2 "monte à fond" as in the battle texts, moves are in capitals, types are nouns ("Feu", "Electrik"; there is
  no accented capital in the font). Fixed-width fields cost some padding but make the page 3 reader a
  multiplication instead of a scan.

### The stage switch

`ABILITIES_STAGE` in `constants/ability_constants.asm` (1 to 5) is the one constant that decides which stages exist. It
is **5**: B9.10 set 2, B9.13 set 3 (the weather abilities, [weather.md](weather.md)), B9.14 set 4 (the first 127 abilities active, B9.11 asserts it) and
Lot 13c sets 5, the 17 abilities of the Johto species (128-144: the data came with Lot 13a, the effects are [Stage V](#stage-v-lot-13c)).
`ABILITIES_STAGE_II` (= `ABILITIES_STAGE >= 2`) is kept as an alias so that code written for the older switch still builds.
Everything below follows from it:

| `ABILITIES_STAGE` | 1 (B9.8) | 2 (B9.10) | 3 (B9.13) | 4 (B9.14) | 5 (13c, now) |
|-|-|-|-|-|-|
| `ABILITY_LAST_ACTIVE` | 58 | 96 | 111 | 127 | 144 (`LAST_STAGE_V_ABILITY` = `NUM_ABILITIES`) |
| `GetSpeciesAbility` on a slot above it | ability 1 | ability 1 | ability 1 | ability 1 above 127 | the ability |
| alpha Pokémon | wild slot | the hidden slot, when the species has one | same | same | same |
| `GetMegaAbility` on an ability above it | 0: the form keeps its own ability | the ability | the ability | the ability | the ability (no Mega form has a stage V ability: the table is unchanged) |

`b94_slots.py` reads the switch from the build, so the same test runs against every stage.

## The tables

| Table | File | Shape |
|-------|------|-------|
| `MonAbilities` | `data/pokemon/abilities.asm` | 3 bytes per species index (entry = species - 1), 197 entries: the 196 indexes and the egg. The fossils, the ghost, MISSINGNO. and the egg are all 0 |
| `AbilityNames` | `data/abilities/names.asm` | 127 x 14 |
| `AbilityDescriptions` | `data/abilities/descriptions.asm` | 127 x 57 |
| `AbilityFlags` | `data/abilities/flags.asm` | 127 x 1 |
| `MegaAbilities` | `data/abilities/mega.asm` | 20 x 1, entry = `MEGA_*` - 1; 0 = it keeps its own ability |
| `MoveFlags` | `data/moves/flags.asm` | 197 x 1, entry = move - 1 |
| `MegaWeights` | `data/pokemon/mega_weights.asm` | 20 x 2, entry = `MEGA_*` - 1, weight in 0.1 kg (read by `GetSpeciesWeight`, `engine/pokemon/weight.asm`, in bank `$10` with the Pokédex entries; nothing calls it before B9.14) |

All but the weights live in one floating section, "Abilities" (about 10.5 KB). Lookups use `(id - 1) * width`; a caller in another bank
must switch to `BANK(AbilityNames)` first (or use `callfar` on the routines below).

`MoveFlags` holds six bits, as in the latest games (PokeAPI `move_flags`): `MOVEFLAG_CONTACT`, `_SOUND`, `_PUNCH`,
`_PULSE`, `_POWDER` and, since B9.12, `_REFLECTABLE` (29 moves: the ones MIROIR MAGIK bounces, ATTRACTION included). They are what
ANTI-BRUIT, ENVELOCAPE, POING DE FER, MEGA BLASTER, MIROIR MAGIK and the contact abilities read.
The GX moves (CRUNCH and after) take the flags of the PokeAPI move they were built from
(`tools/gx/add_moves.py`).

The Mega table is the plan's [Mega Evolution abilities](batch9-plan.md#mega-evolution-abilities): since B9.12 all 20 forms
have their **real** ability (AMOUR FILIAL for KANGOUREX, FORCE SABLE for STEELIX, SABLE VOLANT for TYRANOCIF...), each built with its
stage; until then `GetMegaAbility` answers 0 and the form keeps its own ability.

## The routines (`engine/pokemon/abilities.asm`)

| Routine | In | Out | Clobbers |
|---------|----|-----|----------|
| `GetMonAbility` | `hl` = a box Pokémon struct (party, box, enemy party) | `a` = ability | `bc` (keeps `de`, `hl`) |
| `GetSpeciesAbility` | `b` = species, `c` = slot (0 and 4+ count as 1) | `a` = ability, `hl` = its `MonAbilities` row | `hl` (keeps `bc`, `de`) |
| `GetNewMonAbilitySlot` | `b` = species, `c` = origin, `d` = boss byte | `a` = `ABILITY_SLOT_1`, `_2` or `_HIDDEN` | nothing (keeps `bc`, `de`, `hl`) |
| `GetMegaAbility` | `a` = `MEGA_*` form | `a` = ability, 0 = keep (also when the ability is above `ABILITY_LAST_ACTIVE`) | `hl` |
| `CacheBattleAbility` | `e` = side (0 player, 1 enemy) | writes `wPlayerAbility` / `wEnemyAbility`: the ability of the active Pokémon (or of its Mega form), 0 under GEN 1 rules or in a link battle (B9.8) | `a`, `bc`, `hl` (keeps `de`) |
| `GetSpeciesWeight` | `b` = species, `c` = Mega form (0 = none) | `hl` = weight in 0.1 kg (0 for no species) | `a`, `de` (keeps `bc`) |

They are one bank with the tables, so they read them with plain loads. The battle (B9.8) caches the result at
send-out (`CacheBattleAbility`), as the plan's rules describe, rather than calling `GetMonAbility` per hit.

## In battle (B9.8, stage I)

The 58 first abilities (`ABILITY_LAST_ACTIVE`, numbers 1-58) work in battle. The code is
`engine/battle/abilities.asm`, included at the end of the floating section `"Held Items"` (it shares that section's
helpers: `HeldHeal`, `HeldMulDamage`, `HeldTurnFlip`...) and its texts are `data/text/text_gx_abilities.asm`. The Battle
Core only carries `gxhook HOOK_ABILITY_*` sites ([hooks.md](hooks.md)), and the sites that held items already hook
(damage, accuracy, after damage, end of turn, survive, send-out loads) call the ability routine from the same place.

### The rules every hook obeys

- **MODERN rules only, never in a link battle.** `ModernRulesActive` answers non-zero for MODERN rules outside a link
  battle. Every hook starts with it, and `AbilityOfSide` (the one reader of the cache) answers 0 otherwise, so a GEN 1
  battle and a cable battle read no ability at all, on either side. A cable partner may run a build without abilities,
  so the link battle is a hard off, as it is for held items.
- **A cache, not a lookup.** `CacheBattleAbility` (`engine/pokemon/abilities.asm`, `e` = side) writes the ability of the
  active Pokémon into `wPlayerAbility` / `wEnemyAbility` when it is sent out (`HeldLoadPlayer_` / `HeldLoadEnemy_` call it).
  The player's comes from its party struct (`GetMonAbility`), the enemy's from its species and the slot bits of
  `wEnemyMonNature` (wild Pokémon and trainers alike). A Mega Evolution that is on the field has the ability of its form
  (`GetMegaAbility`, stage I abilities only) and `HOOK_ABILITY_MEGA` refreshes the cache when it happens. The cache is 0
  under GEN 1 rules.
- **`hWhoseTurn` is the attacker.** Texts print `<USER>` for `hWhoseTurn`'s Pokémon and `<TARGET>` for the other, so a
  routine that makes the *defender* speak flips `hWhoseTurn` for the length of the text (`AbilityAnnounceFor`,
  `AbilityPrintFor`) and puts it back.
- **WRAM.** Two cache bytes, three bits of `wBattleGXFlags` (`FLASH_FIRE_PLAYER` / `_ENEMY`: TORCHE is on until the Pokémon
  leaves; `ABILITY_TEXT`: an ability already said why a move failed; `ENEMY_ENTRY`: the enemy's entry ability waits for
  the player's Pokémon at the start of a battle) and `wBattleGXFlags2` (the berry each side ate, for RECOLTE). All of it is
  cleared in `InitBattleVariables`.

```mermaid
flowchart TD
    A["send-out<br/>HOOK_ABILITY_ENTRY_PLAYER / _ENEMY"] --> E["INTIMIDATION, CALQUE, PRESSION, TENSION"]
    M["move chosen<br/>SetHappinessMovePower: HOOK_ABILITY_MOVE_LOAD"] --> P["PEAU FEERIQUE"]
    M --> H["MoveHitTest<br/>HOOK_ABILITY_HIT_TEST"]
    H -->|"immune, absorbed, MOITEUR"| T["announce + text<br/>HOOK_ABILITY_MISS_TEXT hides 'Pas d'effet'"]
    H --> D["AdjustDamageForMoveType<br/>HeldDamage -> AbilityDamage"]
    D --> S["ApplyDamageTo*<br/>HeldSurvive -> AbilitySturdy"]
    S --> R["after the damage text<br/>HeldAfterDamage -> AbilityAfterDamage<br/>contact, CORPS MAUDIT, PHOBIQUE, PUANTEUR"]
    R --> X["JumpMoveEffect<br/>EFFECT_PRE: status and stat guards, SHIELD DUST, ROCK HEAD<br/>EFFECT_POST: SYNCHRO, BATTANT, MATINAL"]
    X --> Z["end of turn<br/>HeldEndTurn -> AbilityEndTurn<br/>MUE, RECOLTE; HOOK_ABILITY_RESIDUAL: GARDE MAGIK"]
```

### What each ability does

Under Gen 1 mechanics with the Special split (the GX rule set). Chances are over 256 draws of `BattleRandom`.

| Family | Abilities | Effect |
|--------|-----------|--------|
| Type immunity | LEVITATION (Ground), ABSORBE-EAU (Water), ABSORBE-VOLT (Electric), TORCHE (Fire), PARATONNERRE (Electric), MOTORISE (Electric) | a **damaging** move of the type does nothing and the ability says so. ABSORBE-EAU and ABSORBE-VOLT heal 1/4 of the max HP, PARATONNERRE gives Sp. Atk +1, MOTORISE Speed +1, TORCHE sets a flag: the holder's Fire moves do x1.5 until it leaves |
| Other move immunity | ANTI-BRUIT, MOITEUR, FERMETE | ANTI-BRUIT: the sound moves (`MOVEFLAG_SOUND`) fail. MOITEUR: neither side can use Explosion or Selfdestruct (it fails, its user keeps its HP). FERMETE: the one-hit KO moves fail, and a hit that would faint a full-HP holder leaves 1 HP (before BANDEAU) |
| Status immunity | ECHAUFFEMENT (paralysis), INSOMNIA and ESPRIT VITAL (sleep), VACCIN (poison), IGNIFU-VOILE (burn), TEMPO PERSO (confusion), ATTENTION (flinch) | the effect fails ("TALENT de X" then "Pas d'effet"), as a status move and as a side effect of a damaging move |
| Stat guards | CORPS SAIN (every drop), HYPER CUTTER (Attack), REGARD VIF and LUMIATTIRANCE (accuracy) | the drop caused by a foe's move does not happen. REGARD VIF and LUMIATTIRANCE also ignore the target's evasion stage |
| Secondary effects | ECRAN POUDRE | the status, stat drop and flinch side effects of a foe's damaging move do not apply |
| Stat reactions | BATTANT, PHOBIQUE | BATTANT: a drop caused by a foe's move gives Sp. Atk +2 (not HAZE, which resets both sides). PHOBIQUE: a Bug, Ghost or Dark hit, or INTIMIDATION, gives Speed +1 |
| Contact | STATIK (paralysis), POINT POISON (poison), CORPS ARDENT (burn), POSE SPORE (poison, paralysis or sleep, 1/3 each), CORPS MAUDIT, PUANTEUR | when a contact move (`MOVEFLAG_CONTACT`) hits the holder: 30 % (77/256) the attacker gets the status. CORPS MAUDIT: 30 %, the attacker's move is disabled for 4 turns (uses the Disable fields). PUANTEUR (the holder attacks): 10 % (26/256) a flinch, unless the move has its own flinch chance. None of them reacts to a hit that an intact substitute took (a substitute that broke lets them through). A Steel attacker cannot be poisoned and an Electric one cannot be paralysed (M1: `AbilityCanInflict` tests the type, so SYNCHRO and POSE SPORE obey it too) |
| Pinch | ENGRAIS, BRASIER, TORRENT, ESSAIM | x1.5 on the Grass, Fire, Water, Bug moves of a holder at 1/3 of its max HP or less |
| Offence | CRAN, ADAPTABILITE, SNIPER, PEAU FEERIQUE, OEIL COMPOSE | CRAN: x1.5 with a status (the burn's halving of physical Attack is undone, except on a critical hit, which already reads the Attack of the party struct without it: x1.5 only). ADAPTABILITE: STAB x2 instead of x1.5. SNIPER: a critical hit does x1.5 more. PEAU FEERIQUE: a damaging Normal move becomes Fairy, power x1.2. OEIL COMPOSE: accuracy x1.3 |
| Defence | ISOGRAISSE, ARMURBASTON, COQUE ARMURE, GARDE MAGIK, TETE DE ROC | ISOGRAISSE: Fire and Ice damage taken halved. ARMURBASTON and COQUE ARMURE: no critical hit against the holder. GARDE MAGIK: no poison, burn, leech seed or ORBE VIE damage. TETE DE ROC: no recoil (Struggle excepted) |
| Entry | INTIMIDATION, CALQUE, PRESSION, TENSION | INTIMIDATION: the foe's Attack -1 unless it has a substitute, the `NO_INTIMIDATE` flag, CORPS SAIN or HYPER CUTTER. CALQUE: copies the foe's ability (not CALQUE itself) and that ability's entry effect works. PRESSION: the player's moves cost one more PP (below). TENSION: the foe cannot eat its berry |
| Leaving | MEDIC NATURE, REGE-FORCE | on a voluntary switch (and the enemy's): MEDIC NATURE cures the status, REGE-FORCE heals 1/3 of the max HP |
| End of turn | MUE, RECOLTE, MATINAL, SYNCHRO | MUE: 1/3 to cure its status. RECOLTE: 1/2 to get back a berry **it** ate earlier (the record of a side is cleared when a Pokémon is sent out; the berry is eaten again at once if its condition still holds). MATINAL: every sleep counter it gets is halved (rounded up): a foe's move, REPOS, POSE SPORE. SYNCHRO: a poison, burn or paralysis it just got goes back to the foe |
| Escape | FUITE, PIEGE SABLE, MAGNEPIEGE | FUITE: a wild battle can always be left, **even trapped** (Gen 3 order: BOULE FUMEE, then FUITE, then the trap). PIEGE SABLE traps a grounded foe (not Flying, not LEVITATION), MAGNEPIEGE a Steel foe: no escape from a wild battle ("Fuite impossible!", the trapper is announced) and no voluntary switch (the player's text says which ability; the Smart AI does not withdraw a trapped Pokémon). A trapped run goes back to the menu **without costing the turn**, as in Gen 3 (`BattleScript_PrintCantEscapeFromBattle` returns to `STATE_BEFORE_ACTION_CHOSEN`); a run that fails its speed roll still costs it. FUITE does not free a Pokémon from a switch-out trap |
| Weather (stage III, B9.13) | SECHERESSE, CRACHIN, SABLE VOLANT, CIEL GRIS, CHLOROPHYLLE, GLISSADE, BAIGNE SABLE, CUVETTE, CORPS GEL, PEAU SECHE, FORCE SOLEIL, HYDRATATION, FEUILLE GARDE, VOILE SABLE, RIDEAU NEIGE, FORCE SABLE | all in [weather.md](weather.md#the-abilities-modern): setters on entry and Mega Evolution, Speed doubled in the weather, heals and losses at the tick, status guard in the sun, accuracy and damage changes. MODERN only, like every ability |
| None in battle | RAMASSAGE | no effect in battle (its field effect is B9.10's: [Field effects](#field-effects-b910)). BENET has the `NO_INTIMIDATE` flag and, since B9.14, stops ATTRACTION and JOLI SOURIRE |

PRESSION: when the foe has it, the player's move costs 2 PP instead of 1 (not Struggle, not a move that cost none such as the
second turn of a charge or a thrash, not at 0 PP). The enemy's PP is not tracked in Gen 1, so PRESSION on the player's side only
shows its text.

### How a move is stopped

`HOOK_ABILITY_HIT_TEST` runs first in `MoveHitTest`, for **damaging** moves: it checks the types, the sound flag, MOITEUR and
FERMETE against the defender's ability, prints the announce ("TALENT de / <MON>!") and the result, sets
`BIT_BATTLE_ABILITY_TEXT` and returns carry, which jumps to `.moveMissed`. `HOOK_ABILITY_MISS_TEXT` at the top of
`PrintMoveFailureText` sees the flag and returns, so the generic "Pas d'effet" is not printed twice. A **status** move reaches
`JumpMoveEffect`: `HOOK_ABILITY_EFFECT_PRE` looks the effect up in `AbilityEffectRules` (effect, up to three abilities that
stop it), announces the holder and says "Pas d'effet", and returns carry to skip `_JumpMoveEffect`. When it does not stop it
it snapshots the target (sum of its stat stages, its status) so that `HOOK_ABILITY_EFFECT_POST` can see what the effect did
(SYNCHRO, BATTANT, MATINAL).

### The announce text

`AbilityAnnounce` (a = ability, `hWhoseTurn` = the holder) prints "TALENT de / <MON>!" and waits 45 frames
(`ABILITY_ANNOUNCE_FRAMES`) instead of a button: the 18 tiles of "RHINOFEROS ennemi!" do not leave room for the `▼` that a
`prompt` puts on the last tile, and `tools/gx/check_text.py` refuses a prompt on an 18-tile row. `AbilityAnnounceSide`
(a = ability, d = side) and `AbilityAnnounceFor` (d = side, e = ability) are the entries other steps use: B9.13 and B9.14 call
them for their own abilities. The names come from `AbilityNames` through `AbilityLoadName` (copies the 14 bytes to
`wNameBuffer`, which `text_ram` prints).

### Deviations and choices

- **The Smart AI** (`HOOK_ABILITY_AI` in `AISmartMoveAdjustment`, at `.typeCheck` and at the start of `.statusMove`) rates a move
  as useless when the player's ability makes it do nothing: a damaging move of a type the ability absorbs or is immune to, a
  one-hit KO against FERMETE, a sound move against ANTI-BRUIT (the Kanto sound moves are status moves, so this is checked first,
  before the power), a status move whose effect the ability stops (`AbilityEffectRules`: THUNDER WAVE into ECHAUFFEMENT, TOXIC
  into VACCIN, HYPNOSIS into INSOMNIA...). A trainer whose every move is useless still picks one. `HOOK_ABILITY_AI_WITHDRAW` in `SwitchEnemyMon`
  stops the enemy from leaving when the player has PIEGE SABLE / MAGNEPIEGE against it, without a text (the AI would repeat it
  every turn).
- **MOLD BREAKER is stage II** (B9.10 reads the `BREAKABLE` flag: [Stage II](#stage-ii-b910)); stage I ignores it.
- **The absorb and immunity abilities act on damaging moves only.** A status move of the type (THUNDER WAVE on a Ground type
  is already immune by type in Gen 1) goes through the effect rules.
- **EXPLOSION and MOITEUR.** The Explosion animation still plays before the "but it failed" text: the hit test runs after the move
  is announced.
- **Contact abilities, PUANTEUR, CORPS MAUDIT and PHOBIQUE do not trigger on an intact substitute** (Gen 3 needs the holder to be damaged); they do when the hit broke it (the engine cannot tell it from no substitute), and not when the holder faints. ROCHE ROYALE follows the same rule, and ATTENTION and ECRAN POUDRE stop it. PUANTEUR and ROCHE ROYALE end the foe's recharge, as `FlinchSideEffect` does.
- **BATTANT triggers only if the stat sum decreased** (a drop that did nothing at -6 does not count) and the move is not HAZE.
- **Entry order.** At the start of a battle the enemy's entry ability waits on `ENEMY_ENTRY` until the player's Pokémon is out. When both
  sides' entry abilities run together (a double entry after a faint), `AbilityEntryPlayer_` orders them by Speed (`WeatherEnemyFirst`, a tie drawn),
  doublers of the weather included. When a trainer sends out its next Pokémon its entry ability works at once, except in "shift"
  style when the player chose to switch (`wCurrentMenuItem` is 0): it waits on `ENEMY_ENTRY` too, so INTIMIDATION hits the
  Pokémon that comes in, not the one that leaves. After a double KO the player's replacement is sent out before the foe's: its
  entry ability waits on `BIT_BATTLE_PLAYER_ENTRY` (`wBattleGXFlags` bit 5) and runs after the next foe's own entry, so it never
  acts on a fainted foe.
- **The trap check does not apply on the shift prompt** (a Pokémon that fainted is replaced freely) or to the Pokémon that
  is switched in by a forced replacement.
- **PEAU FEERIQUE gets no STAB** (the move's type is Fairy; the holder's own types decide STAB, as in the games).
- **TRANSFORM copies the ability** of its target into the cache (`AbilityTransform`, Gen 3 and later); the next send-out or Mega Evolution recomputes it.
- **GUTS is a damage multiplier** (x1.5, plus x2 for a burned holder's physical move, undoing the halving), not a stat change:
  no hook on the stat load, which would have to survive Mega Evolution and Transform (the same choice as the held items).
- **TORCHE's bonus lasts until the Pokémon leaves** (the bit is cleared when the side's ability is cached again).
- **REGARD VIF and LUMIATTIRANCE** ignore the evasion stage entirely, not only the drop.
- **The ability text comes before the move animation** when a move is stopped (the hit test runs before the animation).

### Cost

| Where | Bytes |
|-------|-------|
| Battle Core (`$0f`) | -49 (736 to 687 free): 10 sites in `core.asm`, `ModernCriticalHitTest`, `JumpMoveEffect` (two sites around the effect), the escape branch (the review fix swapped its two hooks and added a label: 0 bytes) and the `jr` turned into `jp` (`.trainerBattle`; the other branches are new `jp`) |
| `trainer_ai.asm` (`$0e`) | -14 (3 sites, the withdraw check) |
| `mega_evolution.asm`, `init_battle_variables.asm` (`$14`) | -3 |
| `SetHappinessMovePower` (`"Happiness"`, floating) | +4 (the move loader hook) |
| `"Held Items"` (floating) | 2 114 to 5 995 bytes (+3 881: code, tables, texts) |
| `"Abilities"` (floating) | +131 bytes (`CacheBattleAbility`, `GetMegaAbility`) |
| stack | 129 bytes at the deepest ability path of a turn (contact status inside a hit, SYNCHRO), 127 free |

### Tests

`abilities/b98_families.py` (one scripted turn per ability family, both sides, trainer and wild battles, the effects that
`BattleRandom` rolls scanned on seeds with and without the ability; routines called alone: entry, escape, trap, withdrawal,
accuracy, critical hits, the move loader, the cache and the Mega override), `b98_gen1_off.py` (29 ability and move pairs on
both sides, as target and user, wild and trainer: the turn of GEN 1 is the turn without ability), `b98_link_off.py` (every hook
inert with `wLinkState` at battling), `b98_stack.py` (stack depth), `b98_texts.py` (contact sheets in
`~/Images/pokemon-gx-tests/b98/`), `b98_review.py` (the review fixes: Mega on both sides, TWINEEDLE, shift style, double KO, escape order, RECOLTE, BATTANT / HAZE, substitute, AI, GUTS on a critical hit, ROCHE ROYALE, MATINAL, TRANSFORM), `trainer-ai/b98_ai_immunity.py`.

## Stage II (B9.10)

Abilities 59-96 (`ABILITIES_STAGE` 2, `ABILITY_LAST_ACTIVE` 96) work in battle: the second, hidden and Mega abilities, the four
Mega-only ones (93-96) last. Same code (`engine/battle/abilities.asm`), same rules as stage I: MODERN rules only, never in a
link battle, both sides, wild and trainer. A Mega Evolution puts its form's ability on the field (`GetMegaAbility` answers the
table for every form whose ability is built); the form with AMOUR FILIAL (KANGASKHAN) kept its Pokémon's own ability until B9.14, which built it. Since
B9.13 the forms with a weather ability (CHARIZARD Y, TYRANITAR, STEELIX) have it too.

### What each ability does

| Family | Abilities | Effect |
|--------|-----------|--------|
| Damage of the holder | TECHNICIEN, SANS LIMITE, AGITATION, POING DE FER, TEMERAIRE, LENTITEINTEE, ANALYSTE, RIVALITE, MEGA BLASTER, GRIFFE DURE, PEAU CELESTE | TECHNICIEN: power 1-60 x1.5. SANS LIMITE: x1.3 for a move with a secondary effect (the list ECRAN POUDRE stops), and **that effect never happens** (silently). AGITATION: physical x1.5 and accuracy x0.8. POING DE FER: punch (`MOVEFLAG_PUNCH`) x1.2. TEMERAIRE: recoil move (not Struggle) and Jump Kick x1.2. LENTITEINTEE: not very effective x2. ANALYSTE: x1.3 when the foe moved earlier this turn. RIVALITE: x1.25 same gender, x0.75 opposite, x1 when either is genderless. MEGA BLASTER: pulse (`MOVEFLAG_PULSE`) x1.5. GRIFFE DURE: contact x1.3. PEAU CELESTE: a damaging Normal move becomes Flying with power x1.2 (PEAU FEERIQUE's twin) |
| Damage of the target | PEAU SECHE, FILTRE, SOLIDE ROC, MULTIECAILLE, ECAILLE SPE. | PEAU SECHE: Fire x1.25 (Water is absorbed, 1/4 healed, as ABSORBE-EAU). FILTRE and SOLIDE ROC: super effective x0.75. MULTIECAILLE: x0.5 at full HP. ECAILLE SPE.: a physical hit on a holder with a status x2/3 (Defense x1.5) |
| Type chart | QUERELLEUR | a Normal or Fighting move of the holder hits a Ghost type (`HOOK_ABILITY_TYPE_CHART` replaces the Ghost type of the defender by one no row of the chart names) |
| Accuracy | ANNULE GARDE, PIEDS CONFUS, PEAU MIRACLE | ANNULE GARDE: every move of the holder, and every move aimed at it, hits (accuracy 255 hits for sure under MODERN rules, and BRIGHTPOWDER cannot lower it: `AbilityAccuracy` answers carry and `HeldAccuracy` stops there; a Pokémon in the air or underground (Fly, Dig) is still out of reach, unlike Gen 4+). PIEDS CONFUS: a confused holder is hit half as often. PEAU MIRACLE: a status move aimed at the holder rolls 50 % at most |
| Immunities | ENVELOCAPE, COEUR DE COQ | ENVELOCAPE: powder moves (`MOVEFLAG_POWDER`) fail. COEUR DE COQ: a foe's move cannot lower the Defense |
| Hit reactions | ACHARNE, COLERIQUE, COEUR NOBLE, ARMUROUILLEE, TOXITOUCHE, BOOM FINAL | ACHARNE: a drop of any stat by a foe's move gives Attack +2 (BATTANT's twin, not HAZE). COLERIQUE: a critical hit gives Attack +6 (the maximum). COEUR NOBLE: a Dark hit gives Attack +1. ARMUROUILLEE: a physical hit gives Defense -1 and Speed +2. TOXITOUCHE (the holder attacks): a contact move poisons 30 % of the time (not through ECRAN POUDRE or the foe's immunities). BOOM FINAL: the holder knocked out by a contact move costs the attacker 1/4 of its max HP (not with MOITEUR on the field, and not for an attacker with GARDE MAGIK). The substitute rule of stage I applies |
| After a KO | IMPUDENCE | the attacker's Attack +1 when its hit knocks the foe out |
| Flinch | IMPASSIBLE | a flinch gives Speed +1 (`HOOK_ABILITY_FLINCH`, after the "flinched" text, in both `Check*StatusConditions`) |
| Drain | SUINTEMENT | a drain move (`DRAIN_HP_EFFECT`, `DREAM_EATER_EFFECT`) on the holder hurts its user by half the damage (at least 1) instead of healing it, and the seeder of a Leech Seed loses the HP it would have taken (the holder loses them too). Both are announced The seeder is checked after the seeded Pokémon's residual (two sites in `core.asm`): one knocked out there faints before it can move. GARDE MAGIK on the one that would lose the HP (the drainer, the seeder) blocks the loss and the heal. |
| Side effects | SERENITE | the draw of the chance of a poison, burn, freeze, paralysis, flinch, confusion or stat-drop side effect is **halved**, so the effect happens exactly twice as often (`HOOK_ABILITY_SIDE_RANDOM`, which replaces six `call BattleRandom`) |
| Multi-hit | MULTI-COUPS | the two-to-five hit moves of the holder hit 5 times |
| Order | PIED VELOCE, DELESTAGE | PIED VELOCE: a status gives Speed x1.5 (the paralysis halving of MODERN rules is undone first). DELESTAGE: the item used up, Speed x2 (a flag set by `HeldEatItem`, cleared by RECOLTE's give-back and when the Pokémon leaves). They decide the order of equal priorities **only** (the escape formula reads the Speed stat), through the Quick Claw hook (`AbilitySpeedOrder`) |
| Trap | MARQUE OMBRE | traps any foe that does not have it too, wild escape and voluntary switch (PIEGE SABLE's rules) |
| Entry | TELECHARGE, BRISE MOULE | TELECHARGE: Attack +1 when the foe's Defense is lower than its Sp. Def, else Sp. Atk +1. BRISE MOULE: announced at entry; the abilities of the foe flagged `BREAKABLE` (`AbilityFlags`) are ignored while the holder attacks: `AbilityOfFoe` answers 0 for them, and `AbilitySturdy` and the Smart AI read through it |

### The new hooks

| Hook | Where | Why |
|------|-------|-----|
| `HOOK_ABILITY_TURN_START` | start of `MegaTurnStart` | clears "has moved" (ANALYSTE) and "took a critical hit" (COLERIQUE) |
| `HOOK_ABILITY_FLINCH` | after `FlinchedText`, both sides | IMPASSIBLE |
| `HOOK_ABILITY_TYPE_CHART` | `AdjustDamageForMoveType`, before the chart | QUERELLEUR (d, e = the defender's types) |
| `HOOK_ABILITY_LEECH_SEED` | `HandlePoisonBurnLeechSeed`, after the seeded Pokémon lost its HP | SUINTEMENT (carry skips the heal) |
| `HOOK_ABILITY_SIDE_RANDOM` | six side-effect draws of `effects.asm` | SERENITE |

The others reuse stage I's: SANS LIMITE, MULTI-COUPS and the effect rules ride on `HOOK_ABILITY_EFFECT_PRE` / `_POST` (SANS LIMITE removes the effect, MULTI-COUPS rewrites the hit count once `TwoToFiveAttacksEffect` drew it), ANALYSTE and COLERIQUE on the move loader and the damage hook, the speed order on `HOOK_HELD_QUICK_CLAW` (no Battle Core byte), the KO reactions on `HOOK_ABILITY_AFTER_DAMAGE`. The field hooks are in [Field effects](#field-effects-b910). `wBattleGXFlags` bits 2-3 are DELESTAGE's (player, enemy), and `wBattleGXFlags2` bits 4-6 note that a side moved this turn and that COLERIQUE's holder took a critical hit.

### Deviations and choices

- **`wMoveType` is a scratch byte** (it shares its address with `wTypeEffectiveness`, `wNamedObjectIndex` and the name buffers): it is only good while the damage routine runs. The after-hit reactions read the move's own bytes (`AbilityMoveType`), which also fixes PHOBIQUE (stage I), which read it after the hit.
- **ANALYSTE needs the foe to have used a move this turn** (Gen 5's "moves last" is read as "the foe moved first"): a Pokémon that moves first, or whose foe did not act, gets nothing. The "has moved" bit is set when a move is loaded (`AbilityMoveLoad_`).
- **PIED VELOCE and DELESTAGE decide the order only.** `AbilitySpeedOrder` answers 0 (the engine's rule) unless one of them changes a side's Speed; a tie after the factor is the engine's draw.
- **SERENITE halves the draw** (`srl a`): exactly twice the chance. The games double the stored percentage and cap it.
- **COLERIQUE uses the "greatly" text** of a +6 change (`AbilityChangeStat`), not a text of its own.
- **RIVALITE reads the gender from the DVs** (`GetBattleMonGender`: the player's from its party struct, the enemy's from the DVs it was born with, as the HUD does).
- **`AbilityEffectiveness` rates a pair the way the AI's chart does** (every matching row applied), enough for LENTITEINTEE, FILTRE and SOLIDE ROC.
- **The weather parts** of PEAU SECHE (rain heal, sun damage) and ENVELOCAPE (sand immunity) are B9.13's, done ([weather.md](weather.md)).
- **BRISE MOULE ignores `BREAKABLE` abilities only while attacking**, and its announce is the entry text; no per-move text.
- **A KO runs only IMPUDENCE and BOOM FINAL**; the other reactions need a living defender.
## In battle (B9.14, stage IV)

ATTRACTION, Low Kick by weight and the last 16 abilities (`ABILITY_LAST_ACTIVE` 127). All the code and texts are in the
floating section `"Abilities IV"` (`engine/battle/attract.asm`, `engine/battle/abilities_iv.asm`,
`data/text/text_gx_attract.asm`; 2 084 bytes), reached by `gxhook` ids `$d0`-`$db` ([hooks.md](hooks.md)). The sections
`"Held Items"` and `"Abilities"` gain no code (B9.13 fills `"Held Items"` to the end of its bank). The existing ability hooks
are retargeted to wrappers in the new section that handle the new abilities and then reach the B9.8 routine with `callfar`
(or `jpfar`). The section has its own copies of the few helpers it needs (`IvAbilityOfSide`, `IvHeldItem`, `IvAnnounce`...): a
routine in a ROMX section cannot switch the bank it runs in, and `callfar` loses `a`.

### ATTRACTION and infatuation

| Part | Behaviour |
|------|-----------|
| State | bit 3 of `w*BattleStatus2` (`INFATUATED`), no WRAM. The send-out code of each side (`SendOutMon`, `EnemySendOutFirstMon`) clears the **other** side's bit, so the love ends when its object leaves the field (the vanilla send-out already clears the new Pokémon's own bits). Haze does not clear it |
| The move | `ATTRACT_EFFECT` (`$49`, `ResidualEffects1`) is `AttractEffect_`: the usual hit test, then it fails ("Mais échoue!") when either gender is unknown, both are equal, or the target is already in love. Under MODERN rules BENET stops it (text) unless the user has BRISE MOULE. It ignores a substitute. Under GEN 1 rules the move works and BENET does nothing |
| Gender | `IvGender`: the player's from its party struct DVs, the enemy's from `wEnemyMonDVs` (the original DVs while transformed), through `GetGender` (thunk `HOOK_GET_GENDER`) |
| Each turn | `HOOK_INFATUATION`, after the confusion check and before Disable and full paralysis: "<USER> / ne pense qu'à / <TARGET>", the LOVELY_KISS animation, then `BattleRandom < 128`: "L'amour de / <USER> / le paralyse!" and the turn is lost through the full-paralysis exit (a charge, a rampage or PATIENCE is cancelled as by paralysis) |
| JOLI SOURIRE | after a contact hit on its holder, 30 % (77/256), same conditions, "JOLI SOURIRE de / <MON>!" then "<MON> / est amoureux!" (BENET of the attacker stops it with its text). Through `HOOK_HELD_AFTER_DAMAGE` (`AfterDamageIV`) |
| AI | `AbilityAIIV` rates ATTRACTION useless when `AttractReason` finds a reason (genders, already in love, BENET); layer 3 of the trainer AI skips `ATTRACT_EFFECT` (a Normal-type status move must not be favoured by type) |

### Low Kick by weight (MODERN rules)

`SetHappinessMovePower` (the move loader) jumps to `LowKickPower` (`HOOK_LOW_KICK`) for LOW_KICK: power from the target's weight
(`GetSpeciesWeight`, `HOOK_SPECIES_WEIGHT`, bank `$10`), table `LowKickPowers`: under 10 kg 20, 25 kg 40, 50 kg 60, 100 kg 80,
200 kg 100, else 120 (the upper bound is excluded). Mega forms use `MegaWeights`; HEAVY METAL doubles the weight and LIGHT METAL
halves it (BRISE MOULE ignores both). The secondary effect is dropped. The FIGHT menu reloads the move, so it shows the real
power. GEN 1 rules and link battles keep 50 and the flinch.

### The 16 abilities

| Ability | Behaviour |
|---------|-----------|
| FOUILLE | on entry, "FOUILLE de / <MON>!" and "<FOE> / tient <ITEM>!" when the foe holds an item |
| PREDICTION | on entry, names the foe's strongest move (`ForewarnScore`): OHKO 150, RIPOSTE 120, SEISMIC TOSS, NIGHT SHADE, PSYWAVE, SUPER FANG, DRAGON RAGE, SONICBOOM, RETURN, FRUSTRATION and LOW KICK 80 (`ForewarnVariable`), any other move its power; a status move scores 0 and is never named; a tie is drawn with `BattleRandom` (`cp 50 percent` replaces the kept move) |
| ANTICIPATION | on entry, "<MON> / frissonne!" when a foe's move is super-effective against it (Hidden Power is not read by its real type) or is an OHKO move |
| IMPOSTEUR | on entry, runs `TransformEffect_` for its side with the animation and copies the foe's ability. It fails silently (no text) when either Pokémon is already transformed, or the foe is behind a substitute or in the air or underground (`INVULNERABLE`) |
| GAZ INHIBIT. | on entry "Un gaz inhibiteur / envahit le / terrain!" and `BIT_BATTLE_GAS_*` (`wBattleGXFlags4`). While the holder is on the field `AbilityOfSide` answers 0 for the other side (`AbilityGasHook`, a filter on the cache read: the caches stay intact). When it leaves, "L'effet du gaz / inhibiteur / disparaît!" is not printed (see deviations) and the foe's entry ability runs again (`HOOK_ABILITY_ENTRY_RERUN`) |
| MIROIR MAGIK | a status move of the 29 `MOVEFLAG_REFLECTABLE` moves aimed at the holder is sent back: "MIROIR MAGIK de / <MON>!", "<MON> / renvoie / <MOVE>!". `AbilityEffectPreIV` exchanges the 6-byte move buffers, flips `hWhoseTurn`, sets `BIT_BATTLE_BOUNCING` (`wBattleGXFlags4`) and runs the effect through `HOOK_ABILITY_PRE_STAGE_I` (the B9.8 routine); everything is restored afterwards. A bounced move is never bounced again, BRISE MOULE passes |
| INFILTRATION | the foe's substitute does not stop its damage (`HOOK_INFILTRATOR` at both substitute tests), nor does Mist stop its stat drops, and the foe's PROTECTION (Reflect) or MUR LUMIERE (Light Screen) does not halve its damage: `StatsHookIV` halves the doubled defensive stat back (not on a critical hit, which reads the unmodified stat already). No text |
| INCONSCIENT | ignores the other side's stat stages: `HOOK_STATS_IV` in both `GetDamageVarsFor*Attack` reads the unmodified stats (the burn of the attacker still halves a physical attack: `StatsHookIV` halves the copy kept in `hProduct + 2`), and the foe's evasion is ignored in `AbilityEvasionIV` |
| AMOUR FILIAL | a damaging move hits twice (the second at 1/4 of the damage) through the vanilla multi-hit loop (`HOOK_PARENTAL_BOND` after `HandleBuildingRage`); status moves, multi-hit moves, OHKO, trapping and self-KO moves, the two-turn moves (charge, Fly, Dig) and BIDE (by its move number: the release leaves no effect byte) hit once. A fixed-damage move hits twice in full (SEISMIC TOSS 2 x 50) and recoil follows each hit |
| GLU, GLOUTONNERIE, GARDE-AMI, COEUR SOIN | assigned, no trigger: GX has no move that steals or knocks off an item, no double battle and no ally |

### Deviations and choices

- **INCONSCIENT uses the unmodified stats** (`wPlayerMonUnmodified*`): no badge boost, and the screens do not count against it. The attacker's burn is kept. It ignores the evasion of the foe but not the defender-side accuracy stage of its own target.
- **INFILTRATION bypasses the substitute for damage only.** The contact abilities of the target are skipped when it has a substitute, as for any hit on a substitute.
- **AMOUR FILIAL** rolls one critical hit and one secondary effect for both hits.
- **ANTICIPATION**: `AnticipationDanger` reads the answer of `CalcTypeEffectivenessFar` from `wTypeEffectiveness` (a `callfar` loses `a`) and gives `wMoveType`, which shares that byte, back. The first version compared the bank number and shuddered or not by accident; found by the review's test (KARATE CHOP on a Normal type).
- **A double KO that removes the gas holder**: the side whose entry ability runs forgets the foe's announced gas (`GasEntryRuns`), so `GasCheck` does not run the replacement's entry a second time.
- **GAZ INHIBIT. leaving** by switch or faint reruns the foe's entry ability; a gas holder that disappears by Mega Evolution or Transform is noticed at the next `GasCheck` (after the next entry hook), not at once, and the "disparaît" text is not printed.
- **MIROIR MAGIK** rolls the accuracy of a bounced move once, against the original user.
- **ANTICIPATION** does not read the real type of Hidden Power; the AI's Low Kick still uses the table power 50.
- **The test harness** (`tools/gx/held_battle.py`) now draws `held_rnd` from the `"Abilities IV"` section as well as `"Held Items"`.

### Cost

| Where | Bytes |
|-------|-------|
| Battle Core (`$0f`) | -20 (686 to 666 free): type chart (2), flinch (4), leech seed (4), the six side-effect draws (`effects.asm` is part of this bank: -6) and the turn start net -4, then the two seeder checks of the review (+16) |
| `$04` (`"Battle Engine 1"`) | -2 (1 302 to 1 300 free) |
| ROM0 | 0 (302 free) |
| `"Held Items"` (floating, holds `abilities.asm`) | 5 995 to 7 466 (+1 471) |
| `"Abilities"` (floating) | 10 641 to 11 109 (+468: the field routines) |
| `"Breeding Data"` (floating) | +110 (`InheritEggAbility`, `GetBattleMonGender`) |
| floating ROMX | 962 419 to 960 173 free (-2 246) |
| stack | 119 bytes at the deepest stage II path (`b910_stack.py`), 137 free |

### Tests

`abilities/b910_families.py` (one scripted turn per ability family, both sides, wild and trainer: every damage factor against the turn without the ability, SANS LIMITE and SERENITE over 40 seeds, MULTI-COUPS, the hit reactions and the KO, TOXITOUCHE with forced draws, SUINTEMENT on a drain and a leech seed, ACHARNE and COEUR DE COQ, accuracy, trap, the order routine and an end-to-end order, DELESTAGE's flag, the Mega forms put on the field), `b910_off.py` (36 ability and move pairs on both sides in GEN 1: the same turn as without the ability; the new hooks called alone in a GEN 1 and a link battle), `b910_stack.py`, `b910_texts.py` (contact sheets in `~/Images/pokemon-gx-tests/b910/`), `b910_field.py` (below), and `b98_review.py` (the stage II Mega forms).

## Stage V (Lot 13c)

The 17 abilities of the Johto species (128-144, `ABILITIES_STAGE` 5) work in battle: MODERN rules only, never in a link battle (every entry point goes
through a routine that already tested `ModernRulesActive`, or reads the ability with `AbilityOfSide`, which answers 0 otherwise).

**Why the code is where it is.** A routine that needs `HeldHeal`, `AbilityChangeStat` or `AbilityAnnounce` takes its arguments in `bc` and `d`, and a
`callfar` cannot pass them (it loads `b` with the bank, and `a` is lost). So the new routines are the file `engine/battle/abilities_v.asm`, **in the section of
`held_items.asm` and `abilities.asm`** (`"Held Items"`, floating, 9.7 KB before: it has the room), with its two texts (`data/text/text_gx_abilities_v.asm`).
Most abilities are one row or one case in the existing stage I routines, the rest are entry points those routines jump to; two hooks are retargeted in
`engine/gx/hooks.asm`. One new hook id (`HOOK_ABILITY_MOVE_PRIORITY`) reaches the Johto Moves bank's `JMovePriority`, so that the priority of a move has one source of truth.

| Ability | Rule (the latest games' unless said) | Where |
|---------|--------------------------------------|-------|
| HERBIVORE (Sap Sipper) | a Grass damaging move does nothing and gives Attack +1; a Grass status move that goes against the holder (a reflectable one: LEECH SEED, SPORE...) is absorbed the same way; BRISE MOULE ignores it | a row of `AbilityTypeImmunities` (`ABILITY_ACT_ATTACK`), so the trainer AI knows it; `AbilityBlockedV` for the status moves |
| CHANCEUX (Super Luck) | +1 critical-hit stage, on top of a high-critical move, FOCUS ENERGY and the items (stage 1 is 1/8) | `CritBonusV`, the new target of `HOOK_HELD_CRIT_BONUS`: `HeldCritBonus`, then +1 |
| PLUS (Plus) | **inert in a single battle**: it needs an ally with PLUS or MINUS (GX has no double battle) | data only |
| COLOFORCE (Huge Power) | the Attack x2: a physical move's damage x2, as a damage factor like AGITATION's and GUTS's (the formula's constant term is not doubled, so the result is within a point or two of a doubled stat) | `AbilityDamageII` |
| LUNATIQUE (Moody) | at the end of the holder's turn a random stat that can still rise goes +2, then another that can still fall goes -1 (Attack, Defense, Speed, Special, Accuracy, Evasion, Sp. Def). Each draw (`HOOK_BATTLE_RANDOM`, mod 7) picks a start and the first stat that qualifies is taken: no rejection loop, a capped stat is skipped | `AbilityEndTurnV` -> `AbilityMoody` |
| TURBO (Speed Boost) | Speed +1 at the end of each turn the holder moved in (silent at +6). The end-of-turn call is made for the Pokémon that just attacked, so the turn a Pokémon comes in on (it has no move) gives no boost: Gen 7+'s rule | `AbilityEndTurnV` |
| TELEPATHE (Telepathy) | **inert in a single battle**: it protects from an ally's attacks | data only |
| PICKPOCKET (Pickpocket) | after a hit that makes contact the holder takes the attacker's item, if it holds nothing itself, the attacker has an item and no COLLANT (Sticky Hold), and the holder is still up behind no substitute. The attacker loses it (cache, party struct, DELESTAGE's flag; **not** the berry record, so RECOLTE does not regrow a stolen berry) and the holder gets it (`AbilityGiveBack`) | `AbilityPickpocket`, jumped to from `AbilityAfterDamage` |
| ARMUMAGMA (Magma Armor) | cannot be frozen (Ice Beam, Blizzard, Powder Snow...); BRISE MOULE ignores it | `WeatherFreeze` (`HOOK_WEATHER_FREEZE`) |
| FARCEUR (Prankster) | its status moves go at priority +1 (two +1 moves tie: the speeds decide); they fail against a Dark type (reflectable moves only, the ones that go against the foe) | `PriorityV` (new target of `HOOK_J_PRIORITY`), `AbilityBlockedV` |
| CONTESTATION (Contrary) | stat changes are reversed: the holder's own raises (SWORDS DANCE...) lower, a foe's drops (GROWL, PSYCHIC's side effect...) raise, an ability's change (INTIMIDATION...) too | the first lines of `AbilityChangeStat` (every ability-made change), `AbilityBlockedV` for the moves (below) |
| CHERCHE MIEL (Honey Gather) | **inert**: it picks Honey up in the overworld and GX has no Honey | data only |
| VENTOUSE (Suction Cups) | ROAR and WHIRLWIND fail against the holder ("Sans effet"); TELEPORT, which has the same effect but acts on the user, is untouched | `AbilityBlockedV` |
| SOIN POISON (Poison Heal) | a poisoned or badly poisoned holder gains 1/8 of its max HP at the end of the turn instead of losing any (nothing at full HP; a burn still hurts) | `AbilityResidual` -> `AbilityPoisonHeal` |
| PARE-BALLES (Bulletproof) | EGG BOMB, BARRAGE, SHADOW BALL, SLUDGE BOMB, OCTAZOOKA and ZAP CANNON do nothing to the holder. `MoveFlags` has no ball flag, so it is a short list of GX move ids (`BulletproofMoves`: low byte and high bit) | `AbilityHitTestV` |
| RUMINANT (Cud Chew) | the berry the holder ate comes back at the end of the **next** turn, once: BAIE and BAIE DOREE heal 10 / 30 HP whenever there is room (no half-HP condition), BAIE MIRACLE cures a status or confusion | state below |
| ARMURE CAUDAL (Armor Tail) | the foe's moves with priority above 0 fail against the holder: QUICK ATTACK, MACH PUNCH, EXTREMESPEED, and a reflectable status move boosted by FARCEUR. Self-targeting priority moves (PROTECT) are not affected | `AbilityHitTestV` (damaging), `AbilityBlockedV` (status) |

**Edits to the stage I code** (small; the existing tests and the parity test prove they changed nothing for the first 127 abilities): rows in `AbilityTypeImmunities`;
`AbilityHitTest_` calls `AbilityHitTestV` after the flag immunities; `AbilityEffectBlocked` calls `AbilityBlockedV` at `.target` (keeps `bc`, returns carry = skip); the
`.others` chain of `AbilityAfterDamage` gets PICKPOCKET; `AbilityEndTurn`'s `ret nz` became `jp nz, AbilityEndTurnV` (+0 bytes); `AbilityResidual`, `AbilityDamageII` and
`AbilityChangeStat` get a case each; `AbilityTurnStart` calls `AbilityTurnStartV`; `AbilityLoad` clears RUMINANT's bits; `AbilityRecordBerry` ends with `jp AbilityCudChewAte`;
`HeldEatItem` gets a second label, `HeldDropItem`, after its call to `AbilityRecordBerry` (PICKPOCKET removes an item without recording a berry); `WeatherFreeze` checks ARMUMAGMA.
A trap met on the way: after `cp X` / `ret nz` the carry is left set when `a < X`, and every hook here answers in the carry, so a "no" always goes through `and a` or an explicit `jp nz, .none`.

**CONTESTATION and the stat moves.** `StatModifierUpEffect` / `StatModifierDownEffect` (the Battle Core's `effects.asm`) have no hook, and the drop move runs its own accuracy
test inside the effect. Rather than add a site there, the `HOOK_ABILITY_EFFECT_PRE` path takes the effect over when the affected side has CONTESTATION: it decodes the effect id
(`ContraryDecode`: the 6 +1, 6 +2, 6 -1, 6 -2 and 4 side effects, the Special going to Sp. Def for AMNESIA and every drop, as `RemapSpecialStatMod` does), calls `AbilityChangeStat`
with the move's own direction (which reverses it) and skips the vanilla effect. A drop move first does what the effect would have done: a substitute leaves the effect to fail as
usual, then `callfar MoveHitTest`; an invulnerable target or a miss prints the miss text (`ConditionalPrintButItFailed`); a side effect rolls its 33 % through
`HOOK_ABILITY_SIDE_RANDOM`. Differences from the vanilla texts: the stat text is the abilities' ("gagne / perd") and the stat animation is not played.

**RUMINANT's state** is four bits of `wBattleGXFlags4` (3-6: "ate" and "armed" for each side, cleared at battle start and at each send-out). `AbilityRecordBerry` sets "ate" when a berry goes,
`AbilityTurnStart` turns "ate" into "armed" at the start of the next turn, and the holder's end of turn (`AbilityCudChew`) eats the armed berry. A berry is only eaten in the berry phase of an end
of turn, so "ate" always precedes the next turn start and the second meal is at the end of the next turn, whichever side attacked first. (A tick at the end of each Pokémon's own turn could not
do this: the first attacker's tick comes before the second attacker's berry phase, so the two sides would differ by a turn.)

**Not done, on purpose.** LEECH SEED does not drain a poisoned SOIN POISON holder in the same turn (the residual hook skips poison, burn and seed together, as GARDE MAGIK needs); the trainer AI
does not know PARE-BALLES, ARMURE CAUDAL or FARCEUR's priority when it chooses a move; the three inert abilities have no code.

**Hook ids.** One: `HOOK_ABILITY_MOVE_PRIORITY` (`constants/gx_hook_constants.asm`, after `HOOK_ABILITY_AI_WITHDRAW`, in B9.8's block), whose table entry is `JMovePriority`. Two retargets in
`engine/gx/hooks.asm`: `HOOK_HELD_CRIT_BONUS` -> `CritBonusV`, `HOOK_J_PRIORITY` -> `PriorityV` (it is `JohtoPriority` when no FARCEUR is out, under GEN 1 rules and in a link battle).
No site was added to `core.asm`, `effects.asm` or any file of the move lot.

### Tests

`abilities/b13c_abilities.py` (each ability on both sides in a trainer battle: the same turn with and without it, LUNATIQUE's draws given, 40 seeds for CHANCEUX, a seed search for the freeze and the stat
side effect, the 9-bit moves through the routines, `PriorityV` for the brackets of the old and new moves and an end-to-end order, the three inert abilities against a plain turn, and each
ability's turn under GEN 1 rules), `b13c_off.py` (link battle: every entry point called with the ability in both caches), `b13c_parity.py` (a sample of 44 abilities of stages I-IV, 9 scenes, both sides, on
this build and on a base build: the same HP, stages, status, items and texts; and the ability of the 193 Kanto species in the three slots), `b13c_stack.py` (the deepest of each new path).

## Field effects (B9.10)

`engine/pokemon/ability_field.asm`, in the floating section `"Abilities"` (it calls `GetMonAbility` directly); the callers in other
banks use `gxhook` or `callfar`. **Under GEN 1 rules every one is off** (`ModernRulesActive`). The lead is the first Pokémon of
the party **whatever its HP** (Gen 3-4); an egg has no ability.

| Effect | Where | Rule |
|--------|-------|------|
| SYNCHRO (wild nature) | `HOOK_ABILITY_WILD_NATURE` in `PickEnemyMonDVsAndNature`, after `RandomNature` | a wild encounter (not a trainer's Pokémon, not a gift): 50 % (a draw below 128) the wild Pokémon takes the lead's nature |
| OEIL COMPOSE (wild items) | `WildItemRates`, `callfar` from `HeldWildRoll` | the thresholds of the wild item roll go from 50 % / 5 % (128 / 141) to **60 % / 20 %** (153 / 204) when the lead has it |
| CORPS ARDENT (eggs) | `HOOK_ABILITY_EGG_CYCLE` replaces `farjp EggStep` in `HappinessStep` | with the ability on any Pokémon of the party that is not an egg, an egg cycle runs `EggStep` twice: the eggs hatch twice as fast |
| RAMASSAGE | `HOOK_ABILITY_AFTER_BATTLE` in `EndOfBattle`, after a won battle (`wBattleResult` 0, which is also the value when a wild Pokémon flees; a capture and the player's own run give nothing) | each Pokémon with it, **holding nothing** and not an egg, finds an item 10 % of the time (a draw below 26): the row of its level (20 levels per row, the last row from level 60), 8 items per row (`AbilityPickupItems`), "NOM ramasse / OBJET!" |
| The egg's ability | `HOOK_EGG_ABILITY` in `InheritEggAbility` (`CreateEgg`) | [breeding.md](breeding.md#the-eggs-ability) |

RAMASSAGE is a simplification: the games pick up in battle, from a level table of 100 items. Here the table is 32 items that make
sense for Kanto, and it applies after a win only. A held item is never replaced.

`b910_field.py` forces every draw (`ForcedRandom`): the wild nature (a draw of 127 / 128, a trainer battle, GEN 1, an egg or another
lead), the item thresholds and the roll at their edges, the egg cycle (an egg at 1 or 2, two eggs, no egg), RAMASSAGE (each level
row, a held item, an egg, GEN 1, a party of three) and the egg's slot (every branch of `GetEggAbilitySlot`), and an alpha encounter (the hidden ability every time, never for a plain one); it also runs 300
`CreateEgg` per case with a Ditto (the mother in either Day Care slot, a derived slot, the other parent not counting).
| Battle Core (`$0f`) | -42 (686 to 644 free): infatuation 2 sites, `HOOK_PARENTAL_BOND` 2, `HOOK_STATS_IV` 2, `HOOK_INFILTRATOR` 4, the send-out bit clears, the `ATTRACT` stub |
| `trainer_ai.asm` (`$0e`) | -4 (layer 3 skips `ATTRACT_EFFECT`) |
| `init_battle_variables.asm` (`$14`) | -3 (clears `wBattleGXFlags4`) |
| `SetHappinessMovePower` (`"Happiness"`) | +7 (the Low Kick branch) |
| `"Abilities"` | +15 (stage 4 tables, `ABILITIES_STAGE`) |
| `"Held Items"` | 0 (`AbilityOfSide` rewritten, one hook site added) |
| `"Abilities IV"` (new, floating) | 2 084 bytes after the review fixes (1 876 before) |
| stack | 179 bytes at the deepest path (IMPOSTEUR entering), 216 with the AI's withdrawal that reaches it: 40 free |

### Tests

`abilities/b914_attract.py` (the move, every refusal, the turn and its draws, JOLI SOURIRE, the love ending, the AI),
`b914_abilities.py` (Low Kick and its flinch, FOUILLE, PREDICTION's whole table and its tie, ANTICIPATION, IMPOSTEUR and its failures, GAZ INHIBIT. and the double KO,
MIROIR MAGIK on six moves and ATTRACTION in both directions and both battle kinds, INFILTRATION with the screens, INCONSCIENT with a burn,
AMOUR FILIAL's exclusions, the inert four, GEN 1 and link guards), `b914_stack.py` (stack), `b914_texts.py` (contact sheets in
`~/Images/pokemon-gx-tests/b914/`).

## Generating the data

```sh
python -I tools/gx/gen_abilities.py <csv dir>   # downloads the CSVs at the pinned commit if they are not there
```

```mermaid
flowchart LR
    P["PokeAPI at 2829e849<br/>pokemon_abilities, abilities, ability_names,<br/>pokemon, moves, move_flag_map, move_flags"] --> G[gen_abilities.py]
    H["tools/gx/ability_data.py<br/>stages, families, flags, French descriptions,<br/>Mega table, abilities not kept, stand-ins"] --> G
    X["constants/*.asm, data/pokemon/dex_order.asm<br/>(species indexes and dex order)"] --> G
    G --> O["constants/ability_ids.asm<br/>data/pokemon/abilities.asm<br/>data/abilities/{names,descriptions,flags,mega}.asm<br/>data/moves/flags.asm"]
```

How the abilities of a species are chosen (the rules behind [Appendix A](batch9-plan.md#appendix-a--abilities-of-every-species)):

1. take PokeAPI's slot 1, slot 2 and hidden ability of the default form, as of the latest games;
2. nothing is left out and nothing is replaced (B9.12): all 127 abilities exist, so the weather abilities and the others B9.4
   had to leave out are there, and the stand-ins (the Bellsprout line, Sandshrew line, Leafeon, Glaceon...) are gone.

The result has 193 first abilities, 123 second abilities and 186 hidden ones (B9.4: 93 and 114). 87 species changed
since B9.4: [the addendum](batch9-abilities-complete.md#species-whose-abilities-change-87) lists them, and
`tools/gx/gen_abilities.py` now also rewrites Appendix A of the plan, so the appendix is generated, not typed. The generator
is offline at build time: it reads the CSVs from the directory it is given (`<csv dir>`, a cache of the pinned commit). `ability_data.py` is also where a description is corrected: edit it and run the generator again.
The tooling pins PokeAPI at the same commit as the EV yields (`gen_ev_yields.py`), so a run is reproducible.

## Tests

| Script | What it checks |
|--------|----------------|
| `tools/gx/tests/abilities/b94_data.py` | reads the ROM tables: every species equals the plan's Appendix A (names, 1 / 2 / hidden), the "species normal / hidden" counts, family and stage of the 127 abilities against the plan's table and the addendum's, names (13 or fewer, bytes = charmap), descriptions (3 x 18 tiles, French, bytes = source), the Mega table against the plan's, move flags, the stage constant (1-5: 58, 96, 111, 127, 144) |
| `tools/gx/tests/abilities/b912_data.py` | the addendum's hand-typed table of the 87 changed species against `MonAbilities` (an independent reading of the generated appendix), no stand-in left, every ability reachable but the five Mega-only ones, species picked by ability (never by name) |
| `tools/gx/tests/abilities/b910_*.py` | stage II and the field effects: see [Stage II](#stage-ii-b910) and [Field effects](#field-effects-b910) |
| `tools/gx/tests/abilities/b94_slots.py` | runs the routines: `GetMonAbility` for 202 species indexes x 3 slots against a model, the derived slot (360 cases), fallbacks, `GetNewMonAbilitySlot` for every origin (draws of 40, trainer and boss rules on 784 and 60 cases, registers kept), `GetMegaAbility` |
