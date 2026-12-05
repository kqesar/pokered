# Johto items (Lot 14i)

The converter spells every item a Crystal map names with Crystal's constant, and until Lot 14i an item GX had no id for was `POTION`
([johto-converter.md](johto-converter.md#names-one-table)): a ball, a gift and a mart shelf all gave a Potion. Lot 14i makes the items of the
Lot 14 maps real, as far as the ids allow; **Lot 15d retired the 55 machine ids and gave the room to the 13 items that were left**
(and made Crystal's 35 machines real: [tm-case.md](tm-case.md)).

## Budget: 28 ids, none left (Lot 15d: 13 more, $C4-$D0)

`item_constants.asm` ends at `NUM_ITEMS` and the machines started at `HM01` $C4 until Lot 15d (since then they are numbers, `ITEM_MACHINE` is the marker `$FD`
and `$C4-$FA` are free: [tm-case.md](tm-case.md), [moves16.md](moves16.md#machine-ids-i1)).
After Lot 13a ($A2-$A5, the evolution items) and Lot 14b ($A6-$A7, `SQUIRTBOTTLE` and `SECRETPOTION`, kept as story B committed them),
**28 ids were free: $A8-$C3**. Crystal's maps name 60 items GX lacked besides those two, so the list had to be cut:

```mermaid
flowchart LR
    A["60 placeholder items<br/>(+35 machines)"] --> B{"a GX item does the<br/>same job?"}
    B -->|"13: stand-ins<br/>(no id)"| S["THUNDER_STONE, EXP_ALL, SUPER_POTION,<br/>HYPER_POTION, FULL_HEAL, MAX_REVIVE, ETHER,<br/>GREAT_BALL x6"]
    B -->|no| C{"a Lot 14 map<br/>(New Bark to Cianwood)<br/>needs it?"}
    C -->|"28: real ids $A8-$C3"| R["see the table"]
    C -->|"15: later lots, or no<br/>system for it"| P["still POTION (listed below)"]
```

The rule for the stand-ins is the one the brief gave: reuse an equivalent GX item rather than duplicate it. The herbs are the Gen 1 healers of the
same amount (ENERGYPOWDER 50 HP = SUPER POTION, ENERGY_ROOT 200 HP = HYPER POTION, HEAL_POWDER = FULL HEAL, REVIVAL_HERB = MAX REVIVE: only
Crystal's happiness penalty is lost), THUNDERSTONE is GX's THUNDER_STONE (the name differs), EXP_SHARE is the EXP. ALL, MYSTERYBERRY (restore PP) is an
ETHER, and the six Apricorn balls Kurt makes (Fast, Friend, Heavy, Level, Love, Moon) are GREAT BALLs: Kurt's ball making is parked in the script
VM, so only the stand-in can ever be received. The table is `ITEM_STANDIN` in `tools/gx/crystal_import/r1_names.py`; a name defined later wins
(`IF !DEF`), so the day a real item takes an id the alias falls out when the converter is rerun.

## The 28 real items

Names are the official French ones (pokecrystal-mobile-fra), prices Crystal's. Rows are appended to `ItemNames`, `ItemPrices`, `KeyItemFlags`
and `ItemUsePtrTable` (all end at `NUM_ITEMS`, asserted).

| Id | Item | French | Price | What it does |
|---:|---|---|---:|---|
| $A8 | CLEAR_BELL | GLAS TRANSP. | key | Ecruteak's Tin Tower guard and the Wise Trio check it |
| $A9 | PASS | PASSE | key | the Magnet Train station checks it |
| $AA-$B0 | RED, BLU, YLW, GRN, WHT, BLK, PNK _APRICORN | NOIGRUME RGE .. ROS | 200 | trees, Kurt's checks; no effect |
| $B1 | LURE_BALL | APPAT BALL | 150 | a ball; MODERN rules: x3 catch rate on a Water type, else a Poké Ball; Gen 1 rules: a Poké Ball |
| $B2-$B7 | PSNCURE, PRZCURE, BURNT, ICE, MINT, BITTER _BERRY | BAIE ANTIDOT, ANTIPAR, BRULURE, GEL, MENTHE, AMERE | 10 | held: cures poison, paralysis, freeze, burn, sleep, confusion; eaten |
| $B8 | MOOMOO_MILK | LAIT MEUMEU | 500 | from the bag: +100 HP |
| $B9-$C1 | CHARCOAL, HARD_STONE, MAGNET, MIRACLE_SEED, MYSTIC_WATER, POISON_BARB, SHARP_BEAK, SOFT_SAND, PINK_BOW | CHARBON .. RUBAN ROSE | 100 (CHARCOAL 9,800) | held: x11/10 damage of a move of the item's type (Fire, Rock, Electric, Grass, Water, Poison, Flying, Ground, Normal) |
| $C2-$C3 | STAR_PIECE, STARDUST | MORC. ETOILE, POUSS.ETOILE | 9,800, 2,000 | treasures to sell (no effect) |

Why these 28 and not others: the first group is what the story A and B maps hand out or check (Kurt's Apricorns and Lure Ball, Ecruteak's bell, the
Goldenrod pass), the second what the routes and Ruins item rooms hold (the type boosters of Routes 29-40, the berries of the trees and Route 31,
the milk of Route 39's farm, the Stardust and Star Piece of the Ruins), the third what a Crystal player expects the berries to do.

### Effects

- **Type boosters** (`HeldTypeBoostTypes`, `engine/battle/held_items.asm`): in the existing `HeldDamage_` hook the attacker's item is tested
  after the Batch 9 items; a move of the item's type is multiplied by 11/10 through `HeldMulDamage`, before the damage roll like CEINTURE PRO.
  Link battles have no item effect, as for every held item ([held-items.md](held-items.md)).
- **Status berries** (`HeldCureBerries`): `HeldBerry` finds the berry in a six-row table (the status bits it cures, 1 << CONFUSED or 0) and
  jumps into the routine BAIE MIRACLE already used, now `HeldCureBerry` with those two values (BAIE MIRACLE passes `$ff` and CONFUSED: its
  behaviour is unchanged and tested). The Speed or Attack a paralysis or burn cut is recomputed, a fainted holder keeps its berry.
  The berries are not usable from the bag (the three Batch 9 berries heal from it; the Crystal berries only did for status the Gen 1 bag items
  already cure).
- **MOOMOO_MILK** joins BERRY and GOLD_BERRY in the medicine code before the `cp ZINC` test that sends every higher id to the vitamins, adds 100
  in the heal table and sits in `UsableItems_PartyMenu`.
- **LURE_BALL** is `ItemUseBall`: Gen 1 rules test it beside POKE_BALL (the Rand1 range and BallFactor2; BallFactor is 12 for every ball but the
  Great Ball); `ModernCatchCalc` has a ball row for it. The ball code stored in the Pokémon (`BALL_CODE_*`, five values on the link) is **not**
  extended: `GetNewMonBall` maps an unknown ball to the Poké Ball, so the link protocol and saves are untouched.

### Deviations

- **Lure Ball's condition.** Crystal's x4 is for a Pokémon hooked with a rod. Nothing in GX's battle records that (`wRodResponse` is not reset), so
  the stand-in is a Water-type target. The odds are an exact function of the two types, tested by the roll as `t12` does.
- **Held berries are not bag items.** See above.
- **No Mail.** The six mails have no id and GX has no Mail screen: the marts' mail is dropped by the converter (a clerk would sell a Potion
  under the name), the two gift mails (`FLOWER_MAIL` of a gifted Spearow, `EON_MAIL` of the Goldenrod Pokécenter) stay placeholders.

## Lot 15d: the 13 items of $C4-$D0, and the machines

The ids `$C4-$FA` of the machines are free (a machine is a number now: [tm-case.md](tm-case.md)), and 13 of the items the maps still named took `$C4-$D0`
(`NUM_ITEMS` `$D0`, 44 ids free below `ITEM_MACHINE`). Names are the official French ones (pokecrystal-mobile-fra), prices Crystal's.

| Id | Item | French | Price | What it does |
|---:|---|---|---:|---|
| $C4-$C8 | BLACKBELT_I, BLACKGLASSES, DRAGON_FANG, NEVERMELTICE, SPELL_TAG | CEINT.NOIRE, LUNET.NOIRES, CROC DRAGON, GLACETERNEL, RUNE SORT | 100 | held: x11/10 damage of a Fighting, Dark, Dragon, Ice, Ghost move (`HeldTypeBoostTypes2`, a second range: the treasures `STAR_PIECE` / `STARDUST` sit between the two) |
| $C9-$CD | BASEMENT_KEY, BLUE_CARD, RAINBOW_WING, SILVER_WING, RED_SCALE | CLE SOUS-SOL, CARTE BLEUE, ARCENCI'AILE, AILE ARGENT, ECAILLEROUGE | key | key items, no effect (Lot 15c's Basement Key and Red Scale are items again, below) |
| $CE-$CF | SLOWPOKETAIL, TINYMUSHROOM | QUEUERAMOLOS, PETIT CHAMPI | 9,800, 500 | treasures to sell |
| $D0 | RAGECANDYBAR | BONBON RAGE | 300 | from the bag: +20 HP (the medicine code, `UsableItems_PartyMenu`) |

**Story C gates.** Lot 15c gave the Basement Key and the Red Scale as events (a POTION stand-in would have made `checkitem` true from the first step) and
Wesley's Black Belt as the real FOCUS_BAND. With the ids real, the three patches are gone (`data/johto/story/*.asm`): the fake Director gives the key,
the Underground's door runs Crystal's `checkitem BASEMENT_KEY`, the Red Gyarados gives the scale, Wesley gives BLACKBELT_I with Crystal's French text
(`b15c_tower`, `b15c_lake`). `EVENT_GOT_BASEMENT_KEY_FROM_FAKE_DIRECTOR` and `EVENT_LAKE_OF_RAGE_GOT_RED_SCALE` stay defined (ids are append-only) and are no
longer set. The Radio Tower's Card Key slot still reads `EVENT_RECEIVED_CARD_KEY`: CARD_KEY is the Silph Co. card, which a Kanto champion already holds.

**Still placeholders:** the two gift mails (`EON_MAIL`, `FLOWER_MAIL`: GX has no Mail screen, the marts' mail is dropped by the converter).

**Machines.** The 35 `TM_*` / `HM_*` the maps name are real constants (`MACHINE_BASE` + their number), so the converter writes no `TM_X EQU POTION` alias any
more. A Johto ball, a gift, a mart shelf and a leader's reward give the real machine: `itemball TM_ENDURE`, `verbosegiveitem TM_MUD_SLAP`, `getitemname`
and the marts' `mart_stock` all take the constant and the macros split it into `ITEM_MACHINE, number` ([tm-case.md](tm-case.md)). Waterfall and Whirlpool are
HM07 / HM06 of the case.

## Converter and files

`r1_names.py` (stand-ins, the placeholder comment), `r1_tables.py` (mail leaves the marts; Lot 15d: a stock is `mart_stock items...`, a machine mart starts with the marker), then `cd tools/gx && python3 -m crystal_import.r1`
rewrote `constants/johto_aliases.asm` (345 aliases to 313: the 28 real items and the 4 mails only the marts named fall out; the 13 stand-ins stay as aliases of a GX item, 15 placeholders remained (12 after Lot 15c, below); the
35 machines stay) and `data/johto/marts.asm` (the sources and the output are committed). `item_constants.asm` also defines
`FIRST/LAST_STATUS_BERRY`, `FIRST/LAST_TYPE_BOOST` and `FIRST/LAST_APRICORN` for the range tests.

Save-stable: ids $01-$A7 and every machine keep their values; the new ids were free (no bag or PC box can hold them), `NUM_ITEMS` is $C3 and the link
extension block's item bound follows (`LAST_ITEM_90` $C3: a partner clamps to its own last item as before; a 9.0 partner never sees a new id).

## Tests (`tools/gx/tests/johto/`)

- `b14i_data`: the 28 ids and rows (name, price, key bit, use routine) in both ROMs, the 167 older rows equal to the base build's, the save-stable
  constants, the alias table (12 placeholders, 13 stand-ins, 34 machines after Lot 15c), the marts without mail, the 30 fruit trees.
- `b14i_battle`: the nine boosters on each side and both rule sets (exact factor, other type unchanged), each berry cures only its status, the
  recomputed stats, the fainted holder, BAIE MIRACLE after the refactor, the Lure Ball's odds by the exact roll (and Poké, Great, Ultra unchanged).
- `b14i_world`: on the real maps: the Ruins item room's balls (real berry, two stand-ins), Kurt's Lure Ball, an Apricorn tree, a purchase of CHARCOAL
  at Azalea's mart, the farm's milk bought and drunk from the bag.
- Lot 15d tests: `johto/b15d_machines_teach` (the ids, the 13 items), `b15d_machines_sites`, `save-compat/b15d_save_v7`, `b15c_tower` / `b15c_lake` (the real key, scale and belt).
- Pinned counts that follow `NUM_ITEMS`: `b93_layout`, `b110_v6_freeze`, `b13a_data`, `b71_data`, `b84_mints`,
  `b99_link_unit` and `link_tools.LAST_ITEM_90` (the EXT block `47 58 45 07 c5 c3 ...`).
