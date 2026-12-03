# Held items outside battle (Batch 9, B9.6)

How a Pokémon gets, keeps and gives back a held item when no battle is running, and where the player finds the items.
The item list, numbers, names and prices are B9.3 ([batch9-plan.md](batch9-plan.md#held-items)); battle effects are B9.5 / B9.7.
The held item is byte 24 of the party and box struct (`MON_ITEM`, 0 = none), see [save-v5.md](save-v5.md).

## Overview

```mermaid
flowchart LR
    Bag[(Bag)] -- "DONNER" --> Mon["Pokémon<br/>MON_ITEM"]
    Mon -- "PRENDRE" --> Bag
    Mon -- "PC release<br/>BoxMonItemToBag" --> Bag
    Mon -. "kept while deposited" .-> DC["Day Care slot<br/>byte 24"]
    Mon -- "EVERSTONE" --> Evo["TryEvolvingMon<br/>skips non-item entries"]
    Mon -- "EVERSTONE on a parent" --> Egg["CreateEgg<br/>InheritEggNature"]
    Mon -- "SOOTHE_BELL" --> Hap["ChangeHappiness<br/>gains x1.5"]
    Src["Marts, prize window, hidden items,<br/>NPC gifts, in-game trade"] --> Bag
```

## The OBJET menu

`engine/menus/held_item_menu.asm` (new section "Held Item Menu", floating ROMX, 612 bytes, bank `$3e` as built). Every routine is
reached with `callfar` from `StartMenu_Pokemon` (`start_sub_menus.asm`), which shows the party menu again afterwards.

- The Pokémon menu reads, from the top: field moves, STATS, ORDRE, OBJET, RETOUR. An egg has no OBJET
  (`PokemonMenuEntriesEgg`, `text_box.asm`). With four field moves the box reaches the top of the screen, as planned.
- OBJET opens DONNER / PRENDRE / RETOUR in a box one column wider than the Pokémon menu ("PRENDRE" is 7 letters and touched the
  border in a first version, found on the contact sheet).
- Texts are Crystal's, in French (`Pris RESTES de ONIX.`, `ONIX ne tient rien.`, `Cet objet ne peut être tenu.`, `Le SAC est plein.`).
  A swap is Crystal's single text `_PokemonSwapItemText` (`pokecrystal-mobile-fra`, `data/text/common_2.asm`): `Pris BAIE / de MEWTWO et / fait tenir / RESTES.`,
  one prompt (`SwapItemText`; the new item's name waits in `wBuffer`, the old one in `wStringBuffer`).

### Which items can be held (`IsItemHoldable`)

Not 0, not a floor or a TM / HM (above `NUM_ITEMS`), not `COIN` (the Game Corner's coins: not a key item, but not a bag item either), not a Mega Stone (`FIRST_MEGA_STONE`..`LAST_MEGA_STONE`), not a key item
(`IsKeyItem`). The **held byte of a Pokémon is never trusted**: it can come from a link partner or a damaged file. `GetHeldItem` /
`CheckHeldByte` treat a byte that is not holdable as "nothing" and clear it, so a key item or a stray `$ff` is never put in the bag.

### DONNER

```mermaid
flowchart TD
    A["bag list (ClearScreen first)"] -->|B| X[return]
    A -->|item| H{"holdable?"}
    H -->|no| T1["Cet objet ne peut être tenu."]
    H -->|yes| O{"already holds one?"}
    O -->|no| R["remove the new item from the bag"]
    O -->|yes| Q["X tient déjà Y. Changer d'objet?"]
    Q -->|NON| X
    Q -->|OUI| R
    R --> G{"old item fits the bag?"}
    G -->|yes| W["write the byte, 'Pris Y de X et fait tenir Z.'"]
    G -->|no| B2["put the new item back,<br/>'Le SAC est plein.', nothing moved"]
```

The new item leaves the bag **first**, so a stack of one frees its slot for the old item; a stack of two does not, and a full bag
refuses the swap with nothing changed (tested both ways).

Two traps of the engine shaped the code:

- The YES / NO box (`TwoOptionMenu_SaveScreenTiles`) overwrites `wBuffer + 0..29`, and the HRAM bytes that look free
  (`hSwapItemID`...) are unions with overworld variables. Nothing is kept across the question: the pick is found again from
  `wListScrollOffset` + the cursor row saved in `wBagSavedMenuItem`, the new item travels on the stack, and the old item is read
  from the Pokémon again.
- `GetPartyMonName2` loads `hl` itself. `GetHolderName` pushes and pops `hl`, because the text to print is already in it (a
  first version printed the nickname table as text and hung).

`DisplayListMenuID` leaves the bag index in `wWhichPokemon`: the party index is restored from `wPartyAndBillsPCSavedMenuItem`.

### PRENDRE

`GiveItem` first. Success: the byte is cleared and "Pris X de Y." Failure: "Le SAC est plein." and the item stays. An item that
stacks onto one already in a full bag has room.

## The PC

`BillsPCRelease` calls `BoxMonItemToBag` after the confirmation. A holdable item goes to the bag with "Pris ... de ..."; with no room
the text "Le SAC est plein." is shown, the Pokémon stays and the box list is shown again. `wCurItem` (the same byte as
`wCurPartySpecies`, needed for the release cry) is saved and restored around the move. Withdrawing and depositing move the
struct whole, so the item follows.

## Evolution

`TryEvolvingMon` (`evos_moves.asm`) skips every entry that is not `EVOLVE_ITEM` while `wLoadedMonItem` is `EVERSTONE`: level,
happiness, Tyrogue's stats **and trade** evolutions. A stone used from the bag still works (the stone path never goes through
the skipped entries). This is Crystal's rule, not a deviation: pokecrystal's `engine/pokemon/evolve.asm` calls
`IsMonHoldingEverstone` for the stat-based (l.95), happiness (l.123), **trade** (l.149) and level (l.190) evolutions, never for
items; the GX check is one comparison that gives the same result.

## Happiness

`ChangeHappiness` multiplies every **positive** delta by 1.5 (`b + b / 2`, so +1 stays +1, +3 becomes +4, +5 becomes +7) when the
Pokémon holds `SOOTHE_BELL`. Losses and zero deltas are unchanged. See [happiness.md](happiness.md).

## Day Care and breeding

See [breeding.md](breeding.md#everstone-held-b96). A deposited Pokémon keeps its item (it is in the struct copy). The keepers
no longer ask about the PIERRE STASE and `sGXBreedFlags` bits 3-4 are no longer written (read nowhere; bit 5, "the old man has
given the stone", is still used). A v4 Day Care that held the stone through those bits was migrated to byte 24 by `MigrateToV5`
([save-v5.md](save-v5.md)), so it gives the same egg (`held-items/b96_v4_egg.py` loads both 8.0 fixtures and checks the nature of the eggs).
`InheritEggBall` gives the egg the ball of its mother (the partner of a Ditto), a MASTER BALL becoming a POKé BALL; the egg holds
nothing. The clamp is B9.7's rule: `InheritEggBall` reads the parent's byte 25 and calls `gxhook HOOK_EGG_BALL` (`GetEggBall`,
[status-page3.md](status-page3.md#the-egg-geteggball--hook_egg_ball-for-b96-and-b910)), which also turns the codes that are not
balls into POKé BALL.

## Where the items come from

| Source | Items | Mechanism |
|--------|-------|-----------|
| Celadon Mart 5F, stat-item clerk | BAIE, BAIE DOREE, BAIE MIRACLE | `script_mart` list (`data/items/marts.asm`) |
| Celadon Mart 5F, mint clerk (after the League) | CEINTURE PRO, ORBE VIE, GRELOT COQUE | appended to the mint stock. `MAX_ITEM_LIST_LENGTH` is now 26 (`wItemList` is a union with the 28-byte Gym statue text, so no WRAM grew) |
| Game Corner, 4th prize window | VIVE GRIFFE, LENTILSCOPE (2000 coins), BOULE FUMEE (800) | the counter block gets a window tile at (8, 2), a `bg_event`, a 4th row in `PrizeDifferentMenuPtrs`; windows 2 and 3 share the "item name" path (`cp 2` / `jr c`) |
| Seafoam Islands B1F (3, 2) | POUDRE CLAIRE | hidden item |
| Celadon Diner (5, 5) | RESTES | hidden item |
| Fighting Dojo, Karate Master | BANDEAU | `FightingDojoGiveFocusBand`, after the Pokémon speech, `EVENT_GOT_FOCUS_BAND`; a full bag: offered again at the next talk |
| Route 16 Gate 2F, Oak's aide (40 species) | PIECE RUNE | `OaksAideScript`, `EVENT_GOT_AMULET_COIN` |
| Route 18 Gate 2F, Oak's aide (100 species) | OEUF CHANCE | same, `EVENT_GOT_LUCKY_EGG` |
| Pokémon Fan Club, Seel fan | GRELOT ZEN | `EVENT_GOT_SOOTHE_BELL`, once |
| Vermilion trade house | CANARTICHO with a BATON | `InGameTrade_GiveHeldItem` writes `STICK` into the received FARFETCHD; every other received Pokémon holds nothing |
| Route 5 old man | PIERRE STASE | unchanged gift; his text now says what it does |

Hidden items need a pair of entries: `data/events/hidden_item_coords.asm` (the flag index) and `data/events/hidden_events.asm`
(the map in `HiddenEventMaps` plus `hidden_events_for`). The new events reuse free gaps of `event_constants.asm`
(`$152`, `$358`, `$4C0`, `$4E0`), the file's convention, instead of growing the flag array.

The two aides are `SPRITE_SCIENTIST` objects added to the gate maps; object text IDs come before `bg_event` ones, so their text
pointer sits before the binoculars'.

## Tests

`tools/gx/tests/held-items/`, helpers in `tools/gx/held_tools.py` (menu driving, bag helpers, the contact-sheet builder):

| Test | Covers |
|------|--------|
| `b96_party_menu.py` | menus on screen (4 rows, field moves, egg), DONNER / PRENDRE / swap / full bag / non-holdable bytes (COIN included), and the edge cases (bottom of a scrolled bag, same item, cancel row, empty bag, B at YES / NO, 4 field moves); writes the contact sheet `~/Images/pokemon-gx-tests/b96/party_menu_sheet.png` |
| `b96_pc_daycare.py` | PC release (item to the bag, full bag, key item byte), no keeper question, item kept in the Day Care, `CreateEgg` with the real `Random` (natures, 50 / 50, egg ball, empty hands), the old man |
| `b96_evolution.py` | stopped level / happiness / Tyrogue evolutions, a stone from the bag, every happiness event with the bell |
| `b96_sources.py` | marts, prize window purchases, hidden items, Dojo, aides, Fan Club, the CANARTICHO trade |

`breeding/b77_everstone.py` was replaced by `b96_pc_daycare.py` (its prompts and bits no longer exist). The migrated v4 Day
Care is covered by `save-compat/b93_v5_migration.py` (byte 24) and `held-items/b96_v4_egg.py` (the egg's nature).
