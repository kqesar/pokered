# Batch 9 addendum: every modern ability, weather, Attract and weight

Status: **design, 2026-12-02**, read-only study on `2465e359`. It extends [batch9-plan.md](batch9-plan.md) and adds
steps B9.12-B9.14 to its step table.

**User decision (2026-12-02): "tous les talents comme les jeux modernes".** Every GX species gets exactly the
abilities of the latest games (slot 1, slot 2, hidden), from the PokeAPI data pinned at `2829e849` like
`tools/gx/gen_abilities.py`. Every one of them works as it does in modern single battles.

This supersedes parts of the plan:

| Plan item | Was | Now |
|-----------|-----|-----|
| D7 | 96 abilities, stage II can be cut | **127 abilities**, nothing is cut |
| D12 | Mega abilities, except weather and AMOUR FILIAL | the real ones: DRACAUFEU Y SECHERESSE, KANGOUREX AMOUR FILIAL, STEELIX FORCE SABLE, TYRANOCIF SABLE VOLANT |
| D13 | no weather, 8 species get a stand-in | weather is built (B9.13); stand-ins and "hidden ability moved to slot 1" disappear |
| "Abilities that are not kept" | 30 abilities left out | all 30 kept |
| Cut list item 4 | stage II can be cut | removed: B9.10 is required |

D8 (slot storage), D9 (hidden sources), D10 (page 3) and D11 (abilities only under MODERN rules, never by cable)
are unchanged. A slot is still what the save stores, so none of this touches the save.

Every figure below was measured on `2465e359` with `bank_space.py` and the PokeAPI CSVs at the pinned commit
(`pokemon_abilities`, `ability_names`, `pokemon_moves`, `move_names`, `moves`, `move_flag_map`, `pokemon`).

## Decisions of this addendum

The recommended option is adopted unless the user vetoes it.

| # | Subject | Decision | Why, and what was set aside |
|---|---------|----------|-----------------------------|
| W1 | Hail or snow | **Snow** (Gen 9): no damage, Ice-type Defense x1.5, BLIZZARD never misses, SOLARBEAM halved. The move is Snowscape, **CHUTE NEIGE** | Every other rule of GX is "latest games" (abilities, type chart, move data). RIDEAU NEIGE and CORPS GEL are written for snow in Gen 9. Hail would bring a second chip-damage weather for no gain |
| W2 | Weather and the rule sets | The **moves** and their weather work under **both** rule sets, and in a cable battle between two 9.0 games. Weather set by an **ability** follows D11: MODERN only, never by cable | A move is content, like Hidden Power and the held items (D3). A weather move that does nothing under GEN 1 rules would be a dead move. A cable battle always uses GEN 1 rules, so with D11 a cable battle has weather only from moves, which both Game Boys compute the same way (no randomness in weather) |
| W3 | Duration | 5 turns for moves and abilities (Gen 6+). **No weather rocks** | The 4 rocks are Gen 4 items. They would take 4 of the 20 item numbers left for Johto |
| W4 | How the 5 new moves are learned | **Tutor list 2** (any method in any game, the rule of every GX tutor move and TM) **plus level-up** where the latest games teach them by level. No TM | The base data has one spare TM/HM bit (55 of 56 used), and a TM would also take an item number. The tutor list is full at 27 (`wBuffer`): a second list is the cheapest room |
| W5 | Weight | **No new table**: the Pokédex entries already hold every species' weight in 0.1 kg. A 20-entry table adds the Mega weights. Low Kick becomes weight-based **under MODERN rules only** | Worth it: about 200 bytes for HEAVY METAL, LIGHT METAL and a modern Low Kick. GEN 1 rules (and every cable battle) keep the current Low Kick, so a 9.0 and an 8.0 never compute it differently |
| W6 | Attract | **ATTRACTION** works under both rule sets (a move). JOLI SOURIRE and BENET's Attract immunity are abilities: MODERN only | Same split as W2 |
| W7 | Names over 13 letters | Gaz Inhibiteur (14) is **GAZ INHIBIT.** (the ECAILLE SPE. form). Chute de Neige (14) is **CHUTE NEIGE** (drops "de", like the official TEMPETESABLE) | Both can be vetoed at no cost (one line each in the generators) |
| W8 | GLU and GLOUTONNERIE | Implemented as guards, **inert in Kanto**, as in a modern game with the same items and moves | GX has no move that takes an item (Thief, Knock Off, Trick...), and its berries already trigger at 1/2 HP. See [the abilities with no trigger](#abilities-with-no-trigger-in-kanto) |
| W9 | Field effects | **None added.** D11's four (SYNCHRO, OEIL COMPOSE, CORPS ARDENT, RAMASSAGE) stay the only ones | Cute Charm's gender bias and the weather encounter rates of Sand Veil / Snow Cloak are overworld effects; GX has no overworld weather. About 60 bytes in B9.10's wild-DV hook if the user wants Cute Charm's |
| W10 | AMOUR FILIAL | Built (Gen 7+ rule: a second hit at 1/4 power) | Mega Kangaskhan's real ability; it fits the existing multi-hit loop |

## The ability count: 96 to 127

PokeAPI lists **122** distinct abilities for the 193 GX species. The 4 Mega-only abilities of B9.4, plus AMOUR FILIAL,
make **127**. The delta is 31:

- 15 weather abilities;
- 2 double-battle abilities;
- 5 abilities that needed a missing mechanic;
- 8 cost / information abilities;
- AMOUR FILIAL (Mega only).

### Numbering and the stage switch

Numbers 1-96 do not move, so B9.4's constants, tests and the B9.7 / B9.8 work stay valid. The new abilities follow, in
two blocks, so "is it built" stays one compare:

| Numbers | Stage | Built by |
|---------|-------|----------|
| 1-58 | I | B9.8 |
| 59-96 | II (Mega-only 93-96) | B9.10 |
| 97-111 | III: the 15 weather abilities | B9.13 |
| 112-127 | IV: the other 16 (AMOUR FILIAL, Mega-only, last) | B9.14 |

`ABILITIES_STAGE_II` (0 / 1) becomes `ABILITIES_STAGE` (1 to 4), and `ABILITY_LAST_ACTIVE` is 58, 96, 111 or 127. B9.12
introduces it at 1, and each later step raises it. **B9.11 asserts 4**: nothing is cut any more.

The B9.4 invariant "every species' ability 1 is stage I" is no longer true. Bellsprout's ability 1 is CHLOROPHYLLE,
for example. It only existed so that a cut stage II left a working ability. The fallback rule becomes:
- a slot whose ability is not built yet falls back to ability 1;
- ability 1 is returned even when it is not built. It is then **inert** until its step.

Only builds between B9.12 and B9.14 can see an inert ability. `GetMegaAbility` uses the same compare: a Mega
ability that is not built yet returns 0 ("keeps its own").

### The 31 new abilities

Names come from PokeAPI `ability_names.csv` (language 5), in capitals without accents, with "OE" for the ligature. Effects are those of Gen 9.
**Hook** names refer to the [plan's hook table](batch9-plan.md#hook-points) and to the [new hook points](#hook-points-added).

| No. | Talent | Identifier | Family | Species normal / hidden | Effect in GX (MODERN rules) | Hook |
|-----|--------|------------|--------|-------------------------|-----------------------------|------|
| 97 | CHLOROPHYLLE | chlorophyll | WEATHER | 11 / 4 | sun: Speed x2 | turn order |
| 98 | GLISSADE | swift-swim | WEATHER | 9 / 5 | rain: Speed x2 | turn order |
| 99 | VOILE SABLE | sand-veil | WEATHER | 4 / 4 | sand: foe accuracy x0.8; no sand damage | hit test, tick |
| 100 | CUVETTE | rain-dish | WEATHER | 0 / 5 | rain: +1/16 HP at the tick | tick |
| 101 | HYDRATATION | hydration | WEATHER | 2 / 3 | rain: status cured at the tick (REPOS + rain works) | tick |
| 102 | CIEL GRIS | cloud-nine | WEATHER | 2 / 2 | while it is out, weather has no effect (the counter still runs) | `GetEffectiveWeather`, send-out |
| 103 | FEUILLE GARDE | leaf-guard | WEATHER | 3 / 0 | sun: no major status; REPOS fails | status |
| 104 | CORPS GEL | ice-body | WEATHER | 0 / 3 | snow: +1/16 HP at the tick | tick |
| 105 | FORCE SOLEIL | solar-power | WEATHER | 0 / 3 | sun: Sp. Atk x1.5, and -1/8 HP at the tick | stats, tick |
| 106 | SECHERESSE | drought | WEATHER | 0 / 2 + Mega DRACAUFEU Y | sun for 5 turns on entry (and on Mega Evolution) | send-out, Mega |
| 107 | CRACHIN | drizzle | WEATHER | 0 / 1 | rain for 5 turns on entry | send-out |
| 108 | SABLE VOLANT | sand-stream | WEATHER | 1 / 0 + Mega TYRANOCIF | sand for 5 turns on entry | send-out, Mega |
| 109 | FORCE SABLE | sand-force | WEATHER | 0 / 2 + Mega STEELIX | sand: Rock, Ground and Steel moves x1.3; no sand damage | damage, tick |
| 110 | BAIGNE SABLE | sand-rush | WEATHER | 0 / 2 | sand: Speed x2; no sand damage | turn order, tick |
| 111 | RIDEAU NEIGE | snow-cloak | WEATHER | 1 / 1 | snow: foe accuracy x0.8 | hit test |
| 112 | GARDE-AMI | friend-guard | ALLY | 0 / 5 | double battles only: no effect in a single battle | - |
| 113 | COEUR SOIN | healer | ALLY | 0 / 3 | double battles only: no effect in a single battle | - |
| 114 | JOLI SOURIRE | cute-charm | CONTACT | 7 / 0 | hit by contact: 30 % to infatuate the attacker (opposite gender) | after damage |
| 115 | GLU | sticky-hold | DEFENCE | 2 / 0 | the foe cannot take its item (inert: no such move in GX) | `CanFoeTakeItem` guard |
| 116 | HEAVY METAL | heavy-metal | DEFENCE | 0 / 3 | weight x2 | weight |
| 117 | LIGHT METAL | light-metal | DEFENCE | 0 / 1 | weight x0.5 | weight |
| 118 | GLOUTONNERIE | gluttony | TURN_ESCAPE | 0 / 5 | 1/4-HP berries eaten at 1/2 (inert: GX berries already trigger at 1/2) | berry threshold |
| 119 | MIROIR MAGIK | magic-bounce | TYPE_IMMUNITY | 0 / 1 | reflects the 29 "reflectable" status moves | effect dispatch |
| 120 | GAZ INHIBIT. | neutralizing-gas | ENTRY_EXIT | 2 / 0 | while it is out, every other ability has no effect | ability cache |
| 121 | IMPOSTEUR | imposter | ENTRY_EXIT | 0 / 1 | transforms into the foe on entry | send-out |
| 122 | PREDICTION | forewarn | ENTRY_EXIT | 4 / 0 | on entry, reveals the foe's strongest move | send-out |
| 123 | ANTICIPATION | anticipation | ENTRY_EXIT | 0 / 1 | on entry, shudders if the foe has a super-effective or OHKO move | send-out |
| 124 | FOUILLE | frisk | ENTRY_EXIT | 0 / 1 | on entry, reveals the foe's held item | send-out |
| 125 | INFILTRATION | infiltrator | OFFENCE | 0 / 3 | ignores the foe's PROTECTION, MUR LUMIERE, BRUME and CLONAGE | stats, substitute, stat drop |
| 126 | INCONSCIENT | unaware | DEFENCE | 0 / 1 | ignores the foe's stat stages: attack, defence, accuracy, evasion | stats, hit test |
| 127 | AMOUR FILIAL | parental-bond | OFFENCE | Mega KANGOUREX | damaging moves hit twice; the second hit at 1/4 | multi-hit loop |

New families take values 10 (`WEATHER`) and 11 (`ALLY`) of the 4-bit family field (12 of 16 used).

Flags follow the Gen 9 lists restricted to GX:
- **Breakable** gains 9 (34 to 43): sand-veil, snow-cloak, leaf-guard, sticky-hold, heavy-metal, light-metal,
  magic-bounce, unaware, friend-guard.
- **No-Trace** gains imposter and neutralizing-gas.

Abilities 1-96 whose GX effect grows:
- **PEAU SECHE**: rain heals 1/8 at the tick, sun costs 1/8.
- **ENVELOCAPE**: no sand damage.
- **GARDE MAGIK**: no sand, FORCE SOLEIL or PEAU SECHE loss.
- **BENET**: immune to ATTRACTION and JOLI SOURIRE.

Their descriptions, written by B9.4 as "no weather, no Attract", are rewritten by B9.12.

### Species whose abilities change (87)

This replaces the "Note" column of [Appendix A](batch9-plan.md#appendix-a--abilities-of-every-species). B9.12 regenerates
the appendix itself. "-" is no ability.

| No. | Pokémon | Slots 1 / 2 before | Hidden before | Slots 1 / 2 now | Hidden now |
|-----|---------|--------------------|---------------|-----------------|------------|
| 1-3 | BULBIZARRE, HERBIZARRE, FLORIZARRE | ENGRAIS | - | ENGRAIS | CHLOROPHYLLE |
| 4-6 | SALAMECHE, REPTINCEL, DRACAUFEU | BRASIER | - | BRASIER | FORCE SOLEIL |
| 7-9 | CARAPUCE, CARABAFFE, TORTANK | TORRENT | - | TORRENT | CUVETTE |
| 27-28 | SABELETTE, SABLAIREAU | ARMURBASTON (stand-in) | - | VOILE SABLE | BAIGNE SABLE |
| 35, 173 | MELOFEE, MELO | GARDE MAGIK | - | JOLI SOURIRE / GARDE MAGIK | GARDE-AMI |
| 36 | MELODELFE | GARDE MAGIK | - | JOLI SOURIRE / GARDE MAGIK | INCONSCIENT |
| 37-38 | GOUPIX, FEUNARD | TORCHE | - | TORCHE | SECHERESSE |
| 39, 174 | RONDOUDOU, TOUDOUDOU | BATTANT | - | JOLI SOURIRE / BATTANT | GARDE-AMI |
| 40 | GRODOUDOU | BATTANT | - | JOLI SOURIRE / BATTANT | FOUILLE |
| 41, 42, 169 | NOSFERAPTI, NOSFERALTO, NOSTENFER | ATTENTION | - | ATTENTION | INFILTRATION |
| 43 | MYSTHERBE | FUITE | - | CHLOROPHYLLE | FUITE |
| 44 | ORTIDE | PUANTEUR | - | CHLOROPHYLLE | PUANTEUR |
| 45 | RAFFLESIA | POSE SPORE | - | CHLOROPHYLLE | POSE SPORE |
| 50-51 | TAUPIQUEUR, TRIOPIKEUR | PIEGE SABLE | - | VOILE SABLE / PIEGE SABLE | FORCE SABLE |
| 54-55 | PSYKOKWAK, AKWAKWAK | MOITEUR | - | MOITEUR / CIEL GRIS | GLISSADE |
| 60-62 | PTITARD, TETARTE, TARTARD | ABSORBE-EAU / MOITEUR | - | ABSORBE-EAU / MOITEUR | GLISSADE |
| 69-71 | CHETIFLOR, BOUSTIFLOR, EMPIFLOR | ENGRAIS (stand-in) | - | CHLOROPHYLLE | GLOUTONNERIE |
| 72-73 | TENTACOOL, TENTACRUEL | CORPS SAIN / SUINTEMENT | - | CORPS SAIN / SUINTEMENT | CUVETTE |
| 74-76 | RACAILLOU, GRAVALANCH, GROLEM | TETE DE ROC / FERMETE | - | TETE DE ROC / FERMETE | VOILE SABLE |
| 86-87 | OTARIA, LAMANTINE | ISOGRAISSE | - | ISOGRAISSE / HYDRATATION | CORPS GEL |
| 88-89 | TADMORV, GROTADMORV | PUANTEUR | TOXITOUCHE | PUANTEUR / GLU | TOXITOUCHE |
| 96-97 | SOPORIFIK, HYPNOMADE | INSOMNIA | ATTENTION | INSOMNIA / PREDICTION | ATTENTION |
| 102-103 | NOEUNOEUF, NOADKOKO | RECOLTE | - | CHLOROPHYLLE | RECOLTE |
| 108, 463 | EXCELANGUE, COUDLANGUE | TEMPO PERSO / BENET | - | TEMPO PERSO / BENET | CIEL GRIS |
| 109-110 | SMOGO, SMOGOGO | LEVITATION | PUANTEUR | LEVITATION / GAZ INHIBIT. | PUANTEUR |
| 113, 242 | LEVEINARD, LEUPHORIE | MEDIC NATURE / SERENITE | - | MEDIC NATURE / SERENITE | COEUR SOIN |
| 114, 465 | SAQUEDENEU, BOULDENEU | REGE-FORCE | - | CHLOROPHYLLE / FEUILLE GARDE | REGE-FORCE |
| 116, 230 | HYPOTREMPE, HYPOROI | SNIPER | MOITEUR | GLISSADE / SNIPER | MOITEUR |
| 118-119 | POISSIRENE, POISSOROY | IGNIFU-VOILE | PARATONNERRE | GLISSADE / IGNIFU-VOILE | PARATONNERRE |
| 124 | LIPPOUTOU | BENET | PEAU SECHE | BENET / PREDICTION | PEAU SECHE |
| 129 | MAGICARPE | PHOBIQUE | - | GLISSADE | PHOBIQUE |
| 131 | LOKHLASS | ABSORBE-EAU / COQUE ARMURE | - | ABSORBE-EAU / COQUE ARMURE | HYDRATATION |
| 132 | METAMORPH | ECHAUFFEMENT | - | ECHAUFFEMENT | IMPOSTEUR |
| 133 | EVOLI | FUITE / ADAPTABILITE | - | FUITE / ADAPTABILITE | ANTICIPATION |
| 134 | AQUALI | ABSORBE-EAU | - | ABSORBE-EAU | HYDRATATION |
| 138-139 | AMONITA, AMONISTAR | COQUE ARMURE | ARMUROUILLEE | GLISSADE / COQUE ARMURE | ARMUROUILLEE |
| 140-141 | KABUTO, KABUTOPS | ARMURBASTON | ARMUROUILLEE | GLISSADE / ARMURBASTON | ARMUROUILLEE |
| 143, 446 | RONFLEX, GOINFREX | VACCIN or RAMASSAGE / ISOGRAISSE | - | unchanged | GLOUTONNERIE |
| 144 | ARTIKODIN | PRESSION | - | PRESSION | RIDEAU NEIGE |
| 182 | JOLIFLOR | ENGRAIS (stand-in) | - | CHLOROPHYLLE | COEUR SOIN |
| 186 | TARPAUD | ABSORBE-EAU / MOITEUR | - | ABSORBE-EAU / MOITEUR | CRACHIN |
| 196 | MENTALI | SYNCHRO | - | SYNCHRO | MIROIR MAGIK |
| 212 | CIZAYOX | ESSAIM / TECHNICIEN | - | ESSAIM / TECHNICIEN | LIGHT METAL |
| 238 | LIPPOUTI | BENET | - | BENET / PREDICTION | HYDRATATION |
| 246 | EMBRYLEX | CRAN | - | CRAN | VOILE SABLE |
| 248 | TYRANOCIF | TENSION | - | SABLE VOLANT | TENSION |
| 304-306 | GALEKID, GALEGON, GALEKING | FERMETE / TETE DE ROC | - | FERMETE / TETE DE ROC | HEAVY METAL |
| 440 | PTIRAVI | MEDIC NATURE / SERENITE | - | MEDIC NATURE / SERENITE | GARDE-AMI |
| 470 | PHYLLALI | ENGRAIS (stand-in) | - | FEUILLE GARDE | CHLOROPHYLLE |
| 471 | GIVRALI | ISOGRAISSE (stand-in) | - | RIDEAU NEIGE | CORPS GEL |
| 700 | NYMPHALI | PEAU FEERIQUE | - | JOLI SOURIRE | PEAU FEERIQUE |

Slot 1 changes for 34 species, and slot 1 or 2 for 46. No 9.0 save exists yet, so no stored slot changes meaning in a released file. Only
`derived` (slot 0) Pokémon from 8.0 saves read the new table, which is the purpose of storing the slot. Test fixtures
built by B9.3 to B9.10 use the generator's output, so they follow it.

## The five new moves (B9.12 data, B9.13 and B9.14 effects)

Moves and animations share one ID range. Moves end at `$C0` and animations at `$E5`, so `$E6`-`$FE` (25 IDs) are free.
Five new moves take `$C1`-`$C5`. Every animation ID moves up by 5 (all code uses the symbols), and 20 IDs stay free.

| ID | Constant | Nom | Type | Power / Acc. / PP | Effect | Animation (borrowed, type-coloured) |
|----|----------|-----|------|------------------|--------|-------------------------------------|
| `$C1` | `RAIN_DANCE` | DANSE PLUIE | Water | - / - / 5 | rain, 5 turns | B9.12 picks a Gen 1 animation and shows it on a contact sheet (MIST or HAZE, tinted) |
| `$C2` | `SUNNY_DAY` | ZENITH | Fire | - / - / 5 | sun, 5 turns | the same (GROWTH or FLASH) |
| `$C3` | `SANDSTORM` | TEMPETESABLE | Rock | - / - / 10 | sand, 5 turns | SAND_ATTACK, full screen |
| `$C4` | `SNOWSCAPE` | CHUTE NEIGE | Ice | - / - / 10 | snow, 5 turns | HAZE / MIST, white |
| `$C5` | `ATTRACT` | ATTRACTION | Normal | - / 100 % / 15 | infatuation | LOVELY_KISS |

Notes:
- **Sources.** Data comes from PokeAPI `moves.csv`. The names are Crystal FR's (`pokecrystal-mobile-fra`), except CHUTE NEIGE ([W7](#decisions-of-this-addendum)).
- **Move flags.** ATTRACTION has PokeAPI flags `reflectable`, `authentic` (it bypasses a substitute) and `mental`. The weather moves have none.
- **Placeholder effect.** B9.12 gives all five `SPLASH_EFFECT` ("Rien ne se passe!") as a placeholder, so B9.12 changes no
  Battle Core byte. B9.13 gives the weather moves `WEATHER_EFFECT` (free slot `$48`). B9.14 gives ATTRACTION
  `ATTRACT_EFFECT` (`$49`). Both new effects go in `ResidualEffects1`.

### Everything that reads `NUM_ATTACKS` or a move ID range

B8.3 (Hidden Power) listed these consumers. B9.12 updates or checks each one:

| Consumer | Change |
|----------|--------|
| `Moves`, `MoveNames`, `AttackAnimationPointers`, `MoveSoundTable` | 5 rows each |
| `SpecialMoveFlags` (1 bit per move, `gen_move_split.py`) | 24 to 25 bytes; the 5 moves are status moves |
| `MoveFlags` (B9.4, 1 byte per move) | 5 rows. A new bit 5, `MOVEFLAG_REFLECTABLE`, set on 28 GX moves plus ATTRACTION: MIROIR MAGIK's list |
| Metronome (`cp NUM_ATTACKS + 1`) | draws up to `$C5`; in a cable battle, a draw above `wLinkSharedLastMove` is drawn again (8.0 rule, no change) |
| The tutor: `FIRST_TUTOR_MOVE`..`NUM_ATTACKS` (32 moves) and `ASSERT NUM_TUTOR_MOVES <= 27` | two ranges, list 1 `CRUNCH`..`HIDDEN_POWER` (27, unchanged) and list 2 `RAIN_DANCE`..`ATTRACT` (5). `TutorCompatibility` and `TutorMovePrices` keep one row per move from `CRUNCH`, so `CanLearnTutorMove` does not change |
| `GetItemPrice` (ROM0): `cp HM01` | `$C4` and `$C5` are at or above `HM01`, so in `MOVESLISTMENU` they would take a TM price. Skip that test for this list (about 6 bytes of ROM0) |
| `home/names.asm:32` (`cp HM01`) | audit that no path gives it a move ID |
| GXE payload byte 0 ([natures.md](natures.md#extension-block-80)) | becomes `$C5` by itself; an 8.0 partner still yields `min = $C0` |

### How the player learns them

**Tutor list 2.** It uses the same compatibility rule as every GX tutor move and TM: the species learns the move by any
method in any game. Counts are out of 193 species:

| Move | Species | Price (generator tier: status move) |
|------|---------|-------------------------------------|
| DANSE PLUIE | 144 | 1 500 |
| ZENITH | 148 | 1 500 |
| TEMPETESABLE | 52 | 1 500 |
| CHUTE NEIGE | 48: Snowscape (17, SV only) **or** Hail (31 more, Gen 3-8). Snowscape replaced Hail in the Gen 9 TMs | 1 500 |
| ATTRACTION | 174 (all but the genderless ones and a few others) | 1 500 |

Where list 2 is offered:
- Mr. Psychic's house already has 4 NPCs on an 8 x 8 floor. A 5th NPC (the code takes the range from the NPC's
  script) goes there if B9.12 finds a free floor tile.
- Otherwise it goes on the Celadon Dept. Store roof.
- Option set aside: one list of 32 moves in a larger WRAM buffer. `wBuffer` is the only buffer known to be safe
  through the list menu, the party menu and `LearnMove`, so proving another one is riskier than a second list.

**Level-up**, where the latest learnset teaches the move by level: Scarlet / Violet, or Sword / Shield for ONIX and
STEELIX. That makes 36 entries in `evos_moves.asm`, kept in level order (the reminder relies on it):

| Move | Species: level |
|------|----------------|
| DANSE PLUIE | CARAPUCE 21, CARABAFFE 25, TORTANK 25, PTITARD 24, TETARTE 24, RAMOLOSS 42, FLAGADOSS 46, ROIGADA 42, HYPOTREMPE 55, HYPOCEAN 65, HYPOROI 65, LEVIATOR 28, LOKHLASS 50, ELECTHOR 50, MINIDRACO 45, DRACO 53, DRACOLOSSE 53, TARPAUD 1 |
| ZENITH | MAGBY 44, MAGMAR 52, MAGANON 52, SULFURA 50, PHYLLALI 35 |
| TEMPETESABLE | SABELETTE 42, SABLAIREAU 56, TAUPIQUEUR 28, TRIOPIKEUR 30, ONIX 40, STEELIX 40, EMBRYLEX 39, YMPHECT 47, TYRANOCIF 47 |
| CHUTE NEIGE | OTARIA 53, LAMANTINE 65, ARTIKODIN 50, GIVRALI 35 |
| ATTRACTION | none (TM and egg only in the latest games) |

A wild or static Pokémon takes the last moves of its learnset at its level. So these entries **change wild and static
Pokémon**: a wild TRIOPIKEUR at level 31 now knows TEMPETESABLE (`b912_learnsets.py` prints the 34 pairs that change).
**Trainers keep their 8.0 movesets** (review decision, shipped in 9.0; the user can still flip it): `WriteMonMoves` skips the five moves
for an enemy party, so no trainer (gym leader, Elite Four, rival, Giovanni, rematch, generated) has one until the user decides otherwise;
[batch9-plan.md "B9.12 as built"](batch9-plan.md#b912-as-built) says how to flip it.

## Weather (B9.13)

### State

The battle union is full, so the state takes **one byte from the reserved WRAM0 block**, `wBattleWeather`. It is cleared
at battle start, along with B9.3's other bytes:

| Bits | Meaning |
|------|---------|
| 0-2 | `WEATHER_NONE`, `_RAIN`, `_SUN`, `_SAND`, `_SNOW` |
| 3-5 | turns left, 1-5 |
| 6 | tick pending: set when a turn's moves start, cleared by the tick |
| 7 | free |

Two of the 4 free bits of `wBattleGXFlags2` mark a side whose Pokémon **came in after a faint this turn**. That
Pokémon takes no weather damage at this tick, as in the latest games, where it enters after the end of the turn.

B9.3 declares the byte if it has not merged yet: that would be its 8th reserved byte, leaving 6. Otherwise B9.13 adds it,
since no other step of its wave edits `ram/wram.asm`.

Every reader asks **`GetEffectiveWeather`**. It returns `WEATHER_NONE` while either side's effective ability is CIEL
GRIS (MODERN rules only, since abilities are off otherwise). The tick reads the raw byte, so the counter keeps running.

```mermaid
stateDiagram-v2
    [*] --> None
    None --> Active: weather move (both rule sets)<br/>or setter ability on entry / Mega (MODERN)<br/>turns = 5
    Active --> Active: other weather set: replace, turns = 5
    Active --> Active: same weather by move: "Mais échoue!"<br/>same weather by ability: nothing (Gen 6+)
    Active --> Active: tick, turns - 1 > 0: "continues" text, damage, heals
    Active --> None: tick, turns - 1 = 0: "ends" text
    Active --> None: battle ends (byte cleared at the next battle start)
```

### The turn tick

The Gen 1 loop has no end-of-turn step: poison and Leech Seed (`HandlePoisonBurnLeechSeed`) run after each Pokémon's
own move, and the plan keeps RESTES there. The weather has a real end of turn, so it needs one place that every turn
reaches, including a turn cut short by a faint. That place is the **top of `MainInBattleLoop`**, after its two "HP 0"
checks:

```mermaid
flowchart TD
    M[MainInBattleLoop: HP 0 checks] -->|a mon at 0 HP| F[HandlePlayer / EnemyMonFainted<br/>faint hook sets that side's 'came in after a faint' bit<br/>replacement sent out] --> M
    M --> T{"gxhook HOOK_WEATHER_TICK<br/>pending bit set?"}
    T -->|no: first turn, menu cancelled, already done| Menu[battle menu, move choice]
    T -->|yes| K["clear pending; turns - 1<br/>'continues' or 'ends' text (+ the move's animation)<br/>while still active, in speed order:<br/>sand damage 1/16; CUVETTE, CORPS GEL, PEAU SECHE,<br/>FORCE SOLEIL, HYDRATATION"]
    K -->|a mon fainted: carry| M
    K -->|no faint| Menu
    Menu --> S["turn start (MegaTurnStart, no Battle Core byte):<br/>set pending, clear the two 'after a faint' bits"]
    S --> Moves[moves in turn order, Gen 1 residuals after each move] --> M
```

How the tick behaves in the hard cases:
- **Every turn ticks exactly once.** A voluntary switch, an item or a failed escape still goes through `MegaTurnStart`.
  A cancelled menu loops to the top with the pending bit already clear.
- **A faint during the tick** returns carry, and the site jumps back to the top of the loop. The existing HP checks then
  run the normal faint paths (EXP, replacement, victory, black-out) with nothing new to write. A double KO takes the same
  path as a double KO by Explosion.
- **Speed order** is the turn-order comparison. Speeds compare equal only on both Game Boys at once, and the link tie
  rule (`hSerialConnectionStatus`) makes them draw the same `BattleRandom`, so a cable battle stays in step.
- **Cosmetic deviation.** After a faint, the "continues" text shows after the replacement is out, not before as in the
  latest games. The damage and the turn count are exact.
- **Battle Core cost:** 4 bytes at the site (`gxhook` and `jr c`). The pending bit is set by `MegaTurnStart`, which
  is already called at the start of every turn and lives outside the Battle Core.

### What each weather does

Rule-set column: "both" means GEN 1 and MODERN rules, and cable battles between two 9.0 games.

| Effect | Rain | Sun | Sand | Snow | Rule sets | Hook |
|--------|------|-----|------|------|-----------|------|
| Water moves | x1.5 | x0.5 | | | both | damage |
| Fire moves | x0.5 | x1.5 | | | both | damage |
| SOLARBEAM | power x0.5 | no charge turn ("<USER> rayonne!" then the hit) | x0.5 | x0.5 | both | damage; charge-up (new) |
| FATAL-FOUDRE (THUNDER) | never misses | accuracy 50 % | | | both | accuracy |
| BLIZZARD | | | | never misses | both | accuracy |
| Freeze | | cannot be frozen | | | both | status |
| Damage at the tick | | | 1/16 to all but Rock, Ground, Steel, a mon underground (CREUSER), VOILE SABLE, BAIGNE SABLE, FORCE SABLE, ENVELOCAPE, GARDE MAGIK | none (Gen 9) | both (abilities: MODERN) | tick |
| Stat | | | Rock: Sp. Def x1.5 (the Special under GEN 1 rules) | Ice: Defense x1.5 | both | stats (new) |

Notes on the table:
- **"Never misses"** skips the accuracy roll under both rule sets, after the Fly / Dig invulnerability check, as in
  the latest games.
- **Accuracy hook.** If B9.8's accuracy hook already exposes the value before the roll (it needs that for OEIL
  COMPOSE, AGITATION and POUDRE CLAIRE), these two moves join it. Otherwise B9.13 adds a 2-byte site at
  `MoveHitTest.doAccuracyCheck`.
- **Stat modifiers.** They apply to the stat, as in the latest games, at the **stats hook** described
  [below](#hook-points-added), not as a damage multiplier.
- **Not applicable in GX.** Moonlight, Synthesis, Morning Sun, Weather Ball and Hurricane do not exist in GX. CROISSANCE
  (Growth) keeps its Gen 1 effect, so it has no sun bonus. A modern Growth would be a separate change.

### Abilities with weather

These work under MODERN rules only, with the effects listed in the [table of new abilities](#the-31-new-abilities).

Setters (SECHERESSE, CRACHIN, SABLE VOLANT):
- They act at send-out in the plan's entry order: at battle start, the faster side acts first, so the slower setter's weather wins (Gen 6+).
- Two Mega forms set weather at Mega Evolution: DRACAUFEU Y (SECHERESSE) and TYRANOCIF (SABLE VOLANT). They go through B9.10's Mega re-read.
- MEGA STEELIX gets FORCE SABLE.

When GAZ INHIBIT. leaves, the remaining Pokémon's setter acts again ([below](#gaz-inhibit-neutralizing-gas)).

### Texts (French)

The texts come from Crystal FR where they exist. Each line is 18 tiles or fewer.

| When | Text |
|------|------|
| rain starts | "Une forte pluie / commence!" |
| rain continues / ends | "La pluie continue / de tomber." / "La pluie s'est / arrêtée." |
| sun starts | "Le soleil brille!" |
| sun continues / ends | "Les rayons sont / puissants." / "Les rayons / disparaissent." |
| sand starts | "Une TEMPETE de / SABLE se prépare!" |
| sand continues / ends | "La TEMPETE de / SABLE fait rage." / "La TEMPETE de / SABLE se calme." |
| sand damage | "La TEMPETE de / SABLE touche / <USER>!" |
| snow starts, continues, ends (GX, after the rain lines) | "Il commence à / neiger!" / "La neige continue / de tomber." / "La neige s'est / arrêtée." |
| setter ability | B9.8's announce "<TALENT> de / <MON>!", then the "starts" text |
| CIEL GRIS on entry | the announce, then "Les effets de la / météo s'effacent." |
| CUVETTE, CORPS GEL, PEAU SECHE heal | the announce, then "<MON> / récupère des PV!" |
| FORCE SOLEIL, PEAU SECHE loss | "<MON> / perd des PV!" |
| HYDRATATION | the announce, then MUE's cure text (B9.8) |
| same weather already | "Mais échoue!" (`_ButItFailedText`) |

The "continues" text is followed by the move's animation, as in Crystal. When animations are off, only the text shows.
Cutting the animation is the first item of the cut list. There is no HUD icon: Crystal has none.

### Trainer AI

Layer 4 ([trainer-ai.md](trainer-ai.md)):
- +10 for a weather move when that weather is already active.
- +1 for a Fire move in rain or a Water move in sun (like "not very effective").
- -1 for SOLARBEAM in sun, THUNDER in rain and BLIZZARD in snow.

The AI does not plan weather for its team. Gen 2's AI does not either.

## Attract and infatuation (B9.14)

| Part | Design |
|------|--------|
| State | 1 bit per side: the unused **bit 3 of `w*BattleStatus2`** (`INFATUATED`). No WRAM. B9.14 greps every whole-byte write of these two bytes |
| ATTRACTION | Fails ("Mais échoue!") when the two genders are not opposite, either side is genderless, the target is already infatuated, or (MODERN) the target has BENET and the user has no BRISE MOULE. It ignores a substitute (`authentic`). The accuracy test uses the usual `MoveHitTest` |
| Gender | The HUD's sources ([breeding.md](breeding.md#gender-b62)): the player's from its party struct, the enemy's from `wEnemyMonDVs`, or from `wTransformedEnemyMonOriginalDVs` when it is transformed. One `GetBattleMonGender` helper, shared with RIVALITE (B9.10) |
| Each turn | In `Check*StatusConditions`, after confusion and before Disable and full paralysis (the Gen 2 order): "<USER> / est amoureux de / <TARGET>!", heart animation, then 50 % (`BattleRandom`): "L'amour de / <USER> / le paralyse!", and the turn is lost through the full-paralysis exit. A charge, a rampage (Thrash) or PATIENCE (Bide) is cancelled, as with paralysis. **2 sites, about 8 bytes of Battle Core** |
| End | When either Pokémon leaves the field (switch, faint, HURLEMENT / Roar), the other's bit is also cleared, through the plan's withdraw, send-out and faint hooks. BUEE NOIRE (Haze) does not clear it (Gen 2+) |
| JOLI SOURIRE | Hit by a contact move: 30 % to infatuate the attacker, under the same conditions: "JOLI SOURIRE de / <TARGET>!", "<USER> / est amoureux!". Through the after-damage contact hook |
| BENET | "<TARGET> / reste insensible / grâce à BENET!" |
| Cable | 9.0 against 9.0: gender comes from DVs both Game Boys have, and the 50 % roll uses the shared `BattleRandom` in the same order as confusion's |
| AI | Layer 4: +10 when ATTRACTION would fail for any of the reasons above (BENET under MODERN rules only) |

The success text is Crystal FR's `FellInLoveText`: "<TARGET> / est amoureux!". Like Crystal FR, it does not change
with gender.

## Weight and Low Kick (B9.14)

The weight table already exists. Every Pokédex entry (`data/pokemon/dex_entries.asm`) holds a category, a height and
the **weight in 0.1 kg**, the same unit as PokeAPI. Sample values checked: BULBIZARRE 69, ONIX 2 100, RONFLEX 4 600.
Nothing new is needed for the 196 species.

`GetSpeciesWeight` (floating section):
- input: species index;
- `PokedexEntryPointers`, then skip the category string and the height, then read the weight;
- `MegaWeights`: 20 words from PokeAPI `pokemon.csv` (the `-mega` forms), 40 bytes, used when the Pokémon is Mega Evolved;
- the effective ability (MODERN rules) then applies HEAVY METAL x2 or LIGHT METAL x0.5. BRISE MOULE ignores both;
- a transformed Pokémon has its target's weight (Gen 5+).

Low Kick (MODERN rules only) is changed in the move loader (`SetHappinessMovePower`, 0 Battle Core bytes), against the
foe on the field. Its secondary effect becomes `NO_ADDITIONAL_EFFECT` in the move buffer.

| Target weight | < 10 kg | < 25 | < 50 | < 100 | < 200 | >= 200 |
|---------------|---------|------|------|-------|-------|--------|
| Power | 20 | 40 | 60 | 80 | 100 | 120 |

- The FIGHT menu already reloads the move at the cursor, so it shows the real power.
- Under GEN 1 rules, and in every cable battle, Low Kick stays as it is: power 50 and 30 % flinch.

Is it worth it? Yes. It costs about 80 bytes of code and 40 bytes of data, gives HEAVY METAL and LIGHT METAL their only
effect in GX, and makes Low Kick modern for the 8 learnsets and the MACHOC line that know it. GX has no other
weight-based move (Grass Knot, Heavy Slam and Heat Crash are not in the game).

## The other abilities (B9.14)

### Information on entry

These act through the send-out hook (MODERN rules only), in the same entry order as INTIMIDATION.

| Talent | Rule (Gen 9) | Text |
|--------|--------------|------|
| FOUILLE | reveals the foe's held item, if it holds one | "FOUILLE de / <USER>!" then "<TARGET> / tient <ITEM>!" |
| PREDICTION | the foe's move with the highest power. OHKO counts as 150; RIPOSTE (Counter) as 120; variable or fixed damage (Seismic Toss, Psywave, Return, Frustration, Low Kick...) as 80; status moves as 0. A tie is drawn with `BattleRandom` | "PREDICTION de / <USER>!" then "Il détecte / <MOVE>!" |
| ANTICIPATION | the foe knows a super-effective move against it (Hidden Power by its real type, a GX choice) or an OHKO move | "<USER> / frissonne!" |
| IMPOSTEUR | runs `TransformEffect` (bank `$0e`) for its own side, with the TRANSFORM animation. It fails silently behind a substitute or against a semi-invulnerable foe, as TRANSFORM does. The copied ability takes effect without its entry trigger (Gen 5+) | "IMPOSTEUR de / <USER>!" then `_TransformedText` |

Under MODERN rules, a Transform by the move or by IMPOSTEUR also copies the foe's effective ability into the cache (Gen 5+).
This rule also applies to the move TRANSFORM. It is not new code: it is one line in the cache routine B9.8 builds.

### GAZ INHIBIT. (neutralizing gas)

While a Pokémon with it is on the field, the **other** side's effective ability (`wPlayerAbility` or `wEnemyAbility`) is
0. The cache already exists for this purpose.

| Event | Text |
|-------|------|
| on entry | "Un gaz inhibiteur / envahit le / terrain!" |
| when it leaves (switch or faint) | "L'effet du gaz / inhibiteur / disparaît!" |

When it leaves, the other side's ability is recomputed from its struct (`GetMonAbility`), and its entry effect runs
again (INTIMIDATION, a weather setter...): the Gen 8+ rule. CALQUE cannot copy it. No WRAM is needed: the state is "is
it in either cache".

### MIROIR MAGIK (magic bounce)

It reflects the 29 moves flagged `MOVEFLAG_REFLECTABLE`: Growl, Leer, Tail Whip, String Shot, Sand Attack, Smokescreen,
Kinesis, Flash, Screech, Sing, Sleep Powder, Hypnosis, Lovely Kiss, Spore, Stun Spore, Poison Powder, Poison Gas, Toxic,
Thunder Wave, Glare, Supersonic, Confuse Ray, Leech Seed, Disable, Whirlwind, Roar, Charm, Sweet Kiss, Attract.

How it works:
1. **Site.** The single entry of every effect: `JumpMoveEffect` (effects.asm). A hook there costs 2-4 bytes of Battle Core. Every path of a status move passes through it.
2. **Conditions.** The defender has MIROIR MAGIK (MODERN rules), the move is reflectable, the attacker has no BRISE MOULE, and no bounce is in progress.
3. **Bounce.** The hook prints "MIROIR MAGIK de / <TARGET>!" then "<TARGET> / renvoie / <MOVE>!". It then copies the move buffer (6 bytes, on the stack) into the bouncer's buffer, flips `hWhoseTurn`, sets the "bouncing" bit (1 of the 2 free bits of `wBattleGXFlags`) and runs the effect.
4. **Accuracy.** The effect still runs its own `MoveHitTest`, against the original user.
5. **Restore.** Everything is put back afterwards, and the original move does nothing.
6. **No second bounce.** A move already bounced is never bounced again.

### INFILTRATION and INCONSCIENT

Both use the **stats hook**: a 2-byte site in each `GetDamageVarsFor*Attack`, where `hl` holds the offensive stat and
`bc` the defensive one, just before the scaling.

INFILTRATION (attacker):
- **Screens.** The defensive stat is read again without the PROTECTION / MUR LUMIERE doubling.
- **Substitute.** The test at the two `ApplyDamageTo*` sites (`HAS_SUBSTITUTE_UP`) is skipped through a hook, about 8 bytes in all.
- **Mist.** BRUME is skipped through the stat-drop hook (B9.8).
- It prints nothing, as in the latest games.

INCONSCIENT:
- **As attacker**, it uses the stage-free defensive stat. These are the same values the critical-hit path of Gen 1 already
  reads (`GetEnemyMonStat`, the party struct, `w*UnmodifiedSpDef`). A burn and the screens are kept.
- **As defender**, it uses the stage-free offensive stat.
- **Accuracy and evasion** are treated as stage 7 (neutral), on the side that has it, through the accuracy hook (the
  REGARD VIF mechanism).
- BRISE MOULE ignores it on the defender's side.

### AMOUR FILIAL (Mega KANGOUREX)

The Gen 1 multi-hit loop already plays a hit, then the same damage again while `w*NumAttacksLeft` is above 0. A hook
just before `bit ATTACKING_MULTIPLE_TIMES` (2 sites, 4 bytes) works as follows:
- on the first hit of an eligible move: it sets the multi-hit state to 2 hits and the "second hit" bit (the 2nd free
  bit of `wBattleGXFlags`), and divides `wDamage` by 4 for the second hit;
- the loop does the rest and prints "Touché 2 fois!".

Rules (Gen 7+):
- **Not eligible:** status moves, moves that already hit several times, two-turn moves, PATIENCE (Bide) and self-KO moves. The
  user faints after the first hit of a self-KO move. B9.14 checks the list against Showdown's `noparentalbond` and the
  move flags.
- **Fixed-damage moves** hit twice for full damage.
- **Recorded deviations, from Gen 1's loop:** one critical-hit roll and one secondary-effect roll for both hits.

### Abilities with no trigger in Kanto

These abilities are given to their species, and the game shows their name and description. They have no effect, exactly
as in a modern single battle with the same moves and items:

| Talent | Why it never acts | What is built anyway |
|--------|-------------------|----------------------|
| GARDE-AMI, COEUR SOIN | they act on an ally, which a single battle does not have. Their descriptions say "un allié", as the games do | nothing |
| GLU | no GX move takes an item (Thief, Covet, Knock Off, Trick and Bug Bite are not in the game) | `CanFoeTakeItem`, which returns "no" for GLU (MODERN rules), with the text "<TARGET> / garde son objet / grâce à GLU!". It is tested directly. A Johto LARCIN (Thief) would call it with no other change |
| GLOUTONNERIE | it moves the 1/4-HP berries to 1/2. BAIE and BAIE DOREE already trigger at 1/2 (their Oran and Sitrus rule), so modern GLOUTONNERIE does nothing to them either | B9.5's threshold routine gets a "1/4 berry" branch that honours GLOUTONNERIE, ready for the Gen 3 berries |

The user can give GLU a trigger by adding LARCIN (Thief): one more move ID and one more effect, a Gen 2 TM. This addendum
does **not** recommend it in Batch 9, because it opens the question of what happens to an item stolen in a trainer battle.

## Hook points added

This table extends the [plan's hook table](batch9-plan.md#hook-points). "Battle Core" counts the bytes in bank `$0f`.

| Hook | Where | Step | Battle Core | Used by |
|------|-------|------|-------------|---------|
| Weather tick | top of `MainInBattleLoop`, after the HP checks (`gxhook` and `jr c, MainInBattleLoop`) | B9.13 | 4 | the weather counter, its texts, sand damage, weather heals and losses |
| Turn start | `MegaTurnStart` (floating "Mega Evolution" section, already called each turn, owned by B9.10 one wave earlier) | B9.13 | 0 | the pending bit, the "came in after a faint" bits |
| Charge-up | `CheckIf{Player,Enemy}NeedsToChargeUp`, before `cp CHARGE_EFFECT` | B9.13 | 4 | SOLARBEAM in the sun |
| Accuracy (if B9.8 has none before the roll) | `MoveHitTest.doAccuracyCheck` | B9.13 | 0-4 | THUNDER, BLIZZARD, VOILE SABLE, RIDEAU NEIGE, INCONSCIENT |
| Stats (if B9.5 / B9.8 have none) | `GetDamageVarsFor*Attack`, before the scaling | B9.13 | 0-4 | sand Sp. Def, snow Defense, FORCE SOLEIL, INFILTRATION screens, INCONSCIENT (and B9.5's BALLE LUMIERE, MASSE OS, POUDRE METAL, if they want the exact stat) |
| Effects | `WEATHER_EFFECT` pointer, its 3-byte stub, `ResidualEffects1` entry | B9.13 | 6 | the 4 weather moves |
| Infatuation | `Check*StatusConditions`, before `.TriedToUseDisabledMoveCheck` (`gxhook` and `jr c` to the full-paralysis exit) | B9.14 | 8 | ATTRACTION, JOLI SOURIRE |
| Effects | `ATTRACT_EFFECT` pointer, stub, `ResidualEffects1` | B9.14 | 6 | ATTRACTION |
| Bounce | `JumpMoveEffect` entry | B9.14 | 2-4 | MIROIR MAGIK |
| Substitute | the two `ApplyDamageTo*` substitute tests | B9.14 | 8 | INFILTRATION |
| Second hit | before `bit ATTACKING_MULTIPLE_TIMES`, both sides | B9.14 | 4 | AMOUR FILIAL |

These go through hooks the plan already has, for **0** Battle Core bytes:
- **damage:** Fire and Water, SOLARBEAM x0.5, FORCE SABLE;
- **turn order:** the four Speed doublers;
- **status:** freezing in the sun, FEUILLE GARDE;
- **send-out:** the setters, CIEL GRIS, the information abilities, IMPOSTEUR, GAZ INHIBIT.;
- **withdraw and faint:** GAZ INHIBIT. leaving, the end of infatuation;
- **after damage:** JOLI SOURIRE;
- **stat drop:** INFILTRATION and BRUME;
- **move loader:** Low Kick;
- **berry:** GLOUTONNERIE;
- **Mega:** the Mega setters.

**Hook ids.** B9.10 owns `$a0`-`$ef`. B9.12 writes the `const_next` lines (and nothing else) to split it:

| Ids | Owner |
|-----|-------|
| `$a0`-`$b7` | B9.10 |
| `$b8`-`$bf` | B9.12 |
| `$c0`-`$cf` | B9.13 |
| `$d0`-`$df` | B9.14 |
| `$e0`-`$ef` | Johto |

## Budgets

Measured at `2465e359`:
- ROM0: 307 bytes free.
- Battle Core (`$0f`): 239 bytes. The B9.2 target is 640 or more.
- Floating ROMX: 975 230 bytes free.
- Bank `$0e`: 2 271 bytes of room.
- WRAM0: 14 reserved bytes, of which B9.3 takes 7.

| Step | ROM0 | Battle Core | Floating ROMX | Pinned banks | WRAM0 reserved | Item numbers |
|------|------|-------------|---------------|--------------|----------------|--------------|
| B9.12 | about -6 (`GetItemPrice`) | 0 (placeholder effects) | about -4 KB (31 names and descriptions 2.2 KB, flags, 5 moves, tutor list 2, weight code, Mega weights) | `$0e` about -80 (36 learnset entries, moves table) | 0 | 0 |
| B9.13 | 0 | about -20 | about -3 KB (weather engine, 14 texts, abilities, AI) | `$0e` about -60 (AI) | -1 (`wBattleWeather`) | 0 |
| B9.14 | 0 | about -35 | about -3.5 KB (Attract, Magic Bounce, gas, info, weight, Parental Bond, texts) | `$0e` about -40 (AI) | 0 | 0 |
| **after Batch 9** | about 300 free | **about 200-230 free** if B9.2 reaches 640 (the plan said 250 or more); below that, B9.2's fallback (`TypeEffects`, 361 bytes) | about 940 KB free | fine | **6 left** | 20 left |

The "Abilities" section grows from 7 890 to about 10 KB, and still fits one bank.

## Save and cable

**Save: no change.** The struct, v5 and `MigrateToV5` are untouched:
- the new moves are IDs in the existing move bytes;
- weather and infatuation are battle-only WRAM;
- weights are read from ROM;
- the ability slot keeps its D8 meaning.

**Cable.** The new moves are above `$C0`, which the 8.0 mechanism already guards ([hidden-power.md](hidden-power.md#link-cable)):

| Partner | `wLinkSharedLastMove` | A Pokémon that knows DANSE PLUIE... ATTRACTION | Metronome in a cable battle | Weather and Attract in a Colosseum battle |
|---------|----------------------|------------------------------------------------|-----------------------------|----------------------------------------|
| 9.0 | `$C5` | traded, used | may draw them | yes, from moves (abilities stay off, D11) |
| 8.0 | `$C0` | trade refused, Colosseum not started | draws above `$C0` are drawn again on both sides | never reached |
| 7.0, Red / Blue / Yellow | `$BF` | refused | as 8.0 | never reached |

- **One text must change.** The refusal text in `link_gx.asm` names PUISS. CACHEE ("ne connaît pas / PUISS. CACHEE:").
  It must name the move that is refused. **B9.9 owns `link_gx.asm`, so it does it**, and tests it with Hidden Power against 7.0.
  B9.12 then adds a DANSE PLUIE case against the 8.0 build.
- **Low Kick.** Under GEN 1 rules (every cable battle) it does not change, so a 9.0 and an 8.0 still agree on it.

## Steps

The work adds three steps. Lane A (the Battle Core) stays serial, and at most 3 agents run at a time:

| Wave | Lane A (Battle Core) | Lane B | Lane C |
|------|---------------------|--------|--------|
| 3 | B9.8 | B9.9 | **B9.12** (merges last in the wave) |
| 4 | B9.10 (sets `ABILITIES_STAGE` 2) | - | - |
| 5 | **B9.13** | - | - |
| 6 | **B9.14** | - | - |
| 7 | B9.11 (asserts stage 4) | | |

Option, a coordinator decision: B9.13 could run in wave 4 next to B9.10. Its Battle Core edits (the top of
`MainInBattleLoop`, the two charge-up sites, the effect lists) are lines B9.10 does not touch, and its code lives in a
new `weather.asm`. That saves one wave. The cost is that both steps edit `core.asm` and `engine/battle/abilities.asm` in
parallel, against the lane rule.

The rows are in the [plan's step table](batch9-plan.md#batch-9-steps). The file conflicts:
- **B9.12** edits none of the files of lane A (`core.asm`, `effects.asm`, the effect lists). It does change:
  - the species' abilities: so it merges after B9.8 and re-runs `abilities/b98_*`, whose test species must be picked by ability, not by name;
  - `NUM_ATTACKS`: so it merges after B9.9 and re-runs `natures/b76_link_*` and `b99_*`;
  - the stage constant B9.10 sets.

  Its ability data also feeds B9.7's page 3, so it re-runs `status-screen/b97_page3.py` with the longest new name
  (FEUILLE GARDE, 13) and description.
- **B9.13 and B9.14** own `core.asm`, `effects.asm`, the effect lists, `engine/battle/abilities.asm`, `smart_ai.asm`,
  `trainer_ai.asm` and the move loader for their wave.
  - B9.14 edits `happiness.asm` (Low Kick). It has had no other owner since B9.8.
  - Texts go in new files: `data/text/text_gx_weather.asm` (B9.13) and `text_gx_attract.asm` (B9.14).
  - The new page `docs/weather.md` belongs to B9.13. `abilities.md`, `battle-rules.md` (weather and Low Kick rows) and
    `move-tutor.md` are updated by the step that changes them.

## Risks

| Risk | Mitigation |
|------|------------|
| The weather tick misses or doubles a turn (faint paths, cancelled menu, double KO, last Pokémon) | One site and a pending bit. `b913_tick_faint.py` covers a faint by a move, by poison and by sand, a double KO, the last Pokémon of each side, a wild battle, and a cancelled menu |
| A cable desync with weather or Attract between two 9.0 games | No randomness in weather; the speed tie uses the link rule; the Attract roll uses `BattleRandom` like confusion. `b913_gen1_link.py` replays a Colosseum battle with the scripted partner on both sides and compares every byte |
| The animation IDs move by 5 | the B8.3 precedent (they moved by 1). A smoke test plays every animation from `SHOWPIC_ANIM` to the last one |
| Level-up moves change existing teams | B9.12 lists every changed trainer and static moveset; the reviewer reads the list |
| MIROIR MAGIK swaps the turn and the move buffers | each of the 29 moves on both sides, MIROIR MAGIK against MIROIR MAGIK, BRISE MOULE, a bounced ROAR in a wild battle |
| AMOUR FILIAL through the multi-hit loop | each move class (eligible, multi-hit, two-turn, self-KO, fixed damage), on both sides, against the expected HP |
| Battle Core room | about 55 bytes for B9.13 and B9.14; B9.2's fallback if B9.2 lands below 640 |
| Quota: 3 more steps, 2 of them Opus xhigh | lane C does the data in a wave that had a free lane; each step has its own tests; the full suite runs once per commit |

**What can be cut**, in order. No ability effect is on the list: the user decided they all ship.
1. The weather animation each turn (the text stays).
2. Weather moves and hidden weather abilities for bosses (optional polish, B9.13).
3. The AI's -1 preferences (the +10 redundancy check stays).
4. The 5th NPC: list 2 then goes on the Celadon roof.

## Open questions for the user

1. **LARCIN (Thief):** add it to give GLU a trigger? The recommendation is no, for Johto ([above](#abilities-with-no-trigger-in-kanto)).
2. **Two shortened names:** GAZ INHIBIT. and CHUTE NEIGE ([W7](#decisions-of-this-addendum)). Each can be vetoed.

The rest was decided here, following the user's rule "as in the modern games": snow rather than hail, weather moves
under both rule sets, no rocks, the four real Mega abilities including AMOUR FILIAL, and no new field effects.
