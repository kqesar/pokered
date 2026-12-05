# Pokédex data pages

Roadmap step G6 (with proposal 16). The Pokédex DATA (INFO) screen of an **owned** Pokémon
gets two more pages after its description: **A** turns the pages, **B** leaves at any
time. The entry's own menu reads INFO / CRI / ZONE / RET. Code: [engine/menus/pokedex_gx_pages.asm](../engine/menus/pokedex_gx_pages.asm)
(section `Pokedex GX Pages`), called with `farcall` by `ShowPokedexDataInternal` after
the description text.

| Page | Content |
|------|---------|
| Base stats (title STATS DE BASE) | PV, FOR, DEF, VIT, then A.SP / D.SP with the modern battle rules (Sp. Def from `BaseSpecialDefense`) or SPE with the GEN 1 rules; TOTAL of the stats shown |
| Evolution (one page per two evolutions) | how, then into what: `NIV. 16` / HERBIZARRE (IVYSAUR), an item (`PIERRE FEU`, `CABLE LINK` for the former trade evolutions, the GX items), `NIV. 20 SI FOR` / `SI DEF` / `SI EGAL` for Tyrogue / DEBUGANT (Attack higher, Defense higher, equal); the title of the page is EVOLUTION and the trade label ECHANGE; `BONHEUR`, `BONHEUR JOUR` (morning or day) or `BONHEUR NUIT` for the happiness evolutions; `N'EVOLUE PAS.` otherwise. Eevee's 8 evolutions take 4 pages |

The font has no `<`, `>` or `=`, hence the words for Tyrogue's condition (`+` exists since B5.1, it is the French "ATTAQUE +" glyph).

## How it reads the data

- Base stats: `GetMonHeader` (`wMonHBase*`), Sp. Def with `GetFarByte` in
  `BaseSpecialDefense` (indexed by Pokédex number, `IndexToPokedex`).
- Evolutions: `EvosMovesPointerTable` entries read one byte at a time with
  `GetFarByte`; the pointer is kept in `wBuffer + 4` across page waits. Entry sizes:
  level 3 bytes, item 4 (item, minimum level, species), trade 3, stat 4, happiness 3 (time condition, species).
- Names: `GetItemName` / `GetMonName` into `wNameBuffer`.

The pages are skipped when the screen opens right after a capture (`wIsInBattle`
set): A or B then closes it as before, so catching stays quick.

## AREA: super rod spots

Gen 1's AREA entry (ZONE) shows the grass and surf nests found in `WildDataPointers` (the grass ones of the current time of day only, as in Crystal: see [day-night.md](day-night.md#encounters-b58)). GX
adds the **Super Rod** spots (`SuperRodData`, data/wild/super_rod.asm), where the GX
water species (Kingdra, Politoed, Slowking) and most fish come from.

| Piece | Where |
|---|---|
| After the land / water scan, every `SuperRodData` map whose group holds the species is appended | `FindWildLocationsOfMon` (`engine/items/item_effects.asm`) |
| Appending skips a map already listed and stops at 29 entries | `AddWildLocation` (same file) |

Why the cap: the list lives in `wBuffer` (30 bytes, `$ff`-terminated) and Gen 1 never
checked its length. Grass + surf + fishing maps reach 23 entries for Goldeen once the
duplicates are skipped (a map listed for surfing and fishing); without the
deduplication on insertion it reached the 29-entry cap and dropped real spots.

Not shown, as before or by choice:

- **Old Rod / Good Rod**: they work on any water, so every water map would light up.
- **Pallet Town** (map 0): `ZeroOutDuplicatesInList` marks removed entries with 0, so
  map 0 can never be listed. Its super rod group is Viridian City's.
- **Cerulean Cave**: `DisplayWildLocations` hides it on purpose (Mewtwo's cave, a
  post-game secret). Kingdra, Politoed and Slowking bite only there (super rod group
  11, level 60), so their AREA (ZONE) still reads "ZONE INCONNUE": they are found through
  evolution before that. Seadra also bites on Route 23 (group 9).
- Gifts, trades and static encounters (no table to read).

## Tests

`tools/gx/tests/pokedex-pages/g6_area_fishing.py` (video `g6_area_fishing.mp4`): for every species of
`SuperRodData`, `FindWildLocationsOfMon` lists all its super rod maps without
duplicates and within the buffer; ZONE of Horsea (HYPOTREMPE, 17 nests) and Seadra (HYPOCEAN) in the Pokédex.

`tools/gx/tests/pokedex-pages/g6_pokedex_pages.py`: START > POKéDEX > INFO for Bulbasaur, Kadabra,
Eevee and Tyrogue, every page captured (video `g6_pokedex_pages.mp4`).

The harness gained `call_async`: it starts a ROM routine from a hook on
`DelayFrame.check` (home bank, interrupts on) and lets the test press buttons while it
runs. A call made from a frame boundary could land inside an interrupt handler,
where the routine would wait forever for a VBlank.
