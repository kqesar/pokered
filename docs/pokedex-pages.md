# Pokédex data pages

Roadmap step G6 (with proposal 16). The Pokédex DATA screen of an **owned** Pokémon
gets two more pages after its description: **A** turns the pages, **B** leaves at any
time. Code: [engine/menus/pokedex_gx_pages.asm](../engine/menus/pokedex_gx_pages.asm)
(section `Pokedex GX Pages`), called with `farcall` by `ShowPokedexDataInternal` after
the description text.

| Page | Content |
|------|---------|
| Base stats | HP, ATK, DEF, SPE, then SPA / SPD with the modern battle rules (Sp. Def from `BaseSpecialDefense`) or SPC with the GEN 1 rules; TOTAL of the stats shown |
| Evolution (one page per two evolutions) | how, then into what: `LEVEL 16` / IVYSAUR, an item (`FIRE STONE`, `CABLE LINK` for the former trade evolutions, the GX items), `LEVEL 20 IF ATK` / `IF DEF` / `IF EVEN` for Tyrogue (Attack higher, Defense higher, equal); `DOES NOT EVOLVE.` otherwise. Eevee's 8 evolutions take 4 pages |

The font has no `<`, `>`, `=` or `+`, hence the words for Tyrogue's condition.

## How it reads the data

- Base stats: `GetMonHeader` (`wMonHBase*`), Sp. Def with `GetFarByte` in
  `BaseSpecialDefense` (indexed by Pokédex number, `IndexToPokedex`).
- Evolutions: `EvosMovesPointerTable` entries read one byte at a time with
  `GetFarByte`; the pointer is kept in `wBuffer + 4` across page waits. Entry sizes:
  level 3 bytes, item 4 (item, minimum level, species), trade 3, stat 4.
- Names: `GetItemName` / `GetMonName` into `wNameBuffer`.

The pages are skipped when the screen opens right after a capture (`wIsInBattle`
set): A or B then closes it as before, so catching stays quick.

## Not done

The roadmap also listed *where to find it for every method*. Gen 1's AREA entry
already shows grass and water nests on the town map; fishing spots, gifts and
static encounters are not shown yet.

## Test

`tools/gx/tests/g6_pokedex_pages.py`: START > POKéDEX > DATA for Bulbasaur, Kadabra,
Eevee and Tyrogue, every page captured (video `g6_pokedex_pages.mp4`).

The harness gained `call_async`: it starts a ROM routine from a hook on
`DelayFrame.halt` (home bank, interrupts on) and lets the test press buttons while it
runs. A call made from a frame boundary could land inside an interrupt handler,
where the routine would wait forever for a VBlank.
