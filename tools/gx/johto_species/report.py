"""Writes docs/johto-species-import.md from the import (the tables are generated, so they cannot drift)."""
from collections import Counter
from pathlib import Path

from .art import STAGING_OVERRIDES
from .build import EXCLUDED_REGIONAL, RELATIVE_EVOS

PROSE_TOP = """# Johto species import (Lot 13, first slice)

`tools/gx/johto_species/` lifts the data of **94 species** into **staging** folders: the 78 Gen 2 species GX lacks and 16
cross-generation relatives. Nothing is linked into the ROM: the 16-bit species engine arrives in Lot 11
([johto-engine-plan.md](johto-engine-plan.md), "10.5d as built", model H), so the output is GX-format text and PNG files
that Lot 11/13 will wire, and the release ROM is byte-identical (`make check`, SHA-1 unchanged).

```sh
cd tools/gx && python3 -m johto_species --rhh <pokeemerald-expansion checkout at f878591d> [--stats modern|crystal]
GX_WORKDIR=/var/tmp/gx/x python3 tools/gx/tests/johto/b13_species_import.py     # no emulator
```

| Output | What |
|---|---|
| `data/pokemon/johto_staging/` | `base_stats/<species>.asm` (GX layout), `evos_moves.asm`, `names.asm`, `names_english.asm`, `dex_entries.asm`, `dex_text.asm`, `base_special_defense.asm`, `ev_yields.asm`, `abilities.asm`, `wild_items.asm`, `breeding.asm`, `tutor_compat.asm`, `cries.asm`, `palettes.asm`, `follower_palettes.asm`, `pics.asm`, `icons_views.asm`, `constants.asm`, `manifest.json` (every field and its source) |
| `gfx/pokemon/johto_staging/` | `gsfront/`, `gsback/` (4-shade PNGs, built into `.pic` by the Makefile rule when wired), `icons/` (16x32), `follower_views/` (16x96) |
| `~/Images/pokemon-gx-tests/johto/species_import_sheet.png` | contact sheet: front, back, icon, 3 follower views per species |

The lists are in national dex order. Dex numbers and species ids are Lot 11's: the files use constants (`DEX_CHIKORITA`,
`CHIKORITA`) and `Johto`-prefixed table labels.

## What was reused (nothing was rewritten)

| Data | Lifted from | Through |
|---|---|---|
| Base stats (hp, atk, def, spd, **sat -> GX Special**, **sdf -> BaseSpecialDefense**), catch rate, base exp, growth, gender, egg cycles, egg groups | PokeAPI at the pin of `gen_modern_stats.py` (decision: modern for every species); pokecrystal `data/pokemon/base_stats` stays the cross-check (`--stats crystal`) | `build.py` (`crystal.py` for the 78 species' other data) |
| Level-up learnsets, evolutions, egg moves | pokecrystal `evos_attacks.asm`, `egg_moves.asm` | `crystal.py`, GX evolution formats (`EVOLVE_ITEM` carries the min level 1, `EVOLVE_TRADE` too) |
| Cries | pokecrystal `cries.asm` (a header over base cries GX has since crysaudio) | `crystal.py` |
| Pictures and normal / shiny colours | pokecrystal `gfx/pokemon/*/front.png`, `back.png`, `shiny.pal` | `convert_sprites.py` functions (`strip_first_frame`, `gray_from_indexed4`) |
| French names, categories, heights, weights, Pokédex texts | pokecrystal-mobile-fra (`names.asm`, `dex_entries/`) | `crystal.py`; the text is copied verbatim |
| English names | pokecrystal `names.asm` | `crystal.py` |
| Abilities (slot 1, slot 2, hidden), EV yields, wild held items, TM / HM and tutor compatibility | PokeAPI at the pin of Batches 7-9 (`2829e849`) | `pokeapi.py`, the same rules as `gen_abilities.py`, `gen_ev_yields.py`, `gen_wild_items.py`, the TM flags and `gen_tutor.py` |
| Types | PokeAPI latest | GX's chart is the modern one, and every species added after Kanto has its modern types |
| Relatives: stats, learnset, French name and text | PokeAPI latest (`gen_mons.py`'s rules) | `build.py` |
| Relatives: pictures | Polished Crystal (15 of 16), pokecrystal16-danielolivaw (Ursaluna) | `convert_sprites.py` functions |
| Party icons | Polished Crystal `gfx/icons` (as `convert_icons.py` did for Kanto); Dudunsparce from pokeemerald-expansion | `convert_icons.gen3_icon` |
| Follower views and colours | pokeemerald-expansion (RHH) at `f878591d`, as for Kanto | `follower_views.auto_views`, `gen_follower_palettes` (redirected to the staging icons) |
| Text-width check | `tools/gx/check_text.py` | `make check` scans the staging text too |

"""

CREDITS = """## Credits to add (README Credits and `CREDITS_FR` of `tools/gx/release/make_release.py`, kept in step by a test)

Not added by this slice (the staging data is not shipped); they come with the lot that wires it. Already credited today:
pret/pokecrystal (Gen 2 sprites, palettes, cries), Polished Crystal (Gen 4+ sprites, party icons), pokeemerald-expansion
(follower views), and pokecrystal-mobile-fra (French texts of items, abilities and weather). To add or widen:

- **README**: "Johto species data (stats, learnsets, evolutions, egg data, cries): [pret/pokecrystal]; French species
  names and Pokédex texts: [gb-mobile/pokecrystal-mobile-fra]; Ursaluna's sprites:
  [DanielOlivaw/pokecrystal16] (expansion of aaaaaa123456789 and vulcandth's pokecrystal16)."
- **CREDITS_FR**: "Données des espèces de Johto (statistiques, attaques, évolutions, élevage, cris) :
  [pret/pokecrystal]. Noms et textes de Pokédex en français : [gb-mobile/pokecrystal-mobile-fra] (Cristal FR).
  Sprites d'Ursaking : [DanielOlivaw/pokecrystal16]."
- Widen the existing "Gen 4+ sprites and icons" line to say that it covers the relatives (Polished Crystal and its
  artists), and the follower line to the 94 new species.
- PokeAPI (abilities, EV yields, relatives' data) is already the data source of Batches 7-9; no new credit.
"""


def table(rows, header):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def write(imp, path, sources):
    sp, notes, miss, gx = imp.species, imp.notes, imp.missing, imp.gx
    gen2_missing = sorted(n for i, n in imp.c.moves().items() if n not in gx.moves)
    out = [PROSE_TOP]

    out.append("## The 94 species\n\n")
    out.append(f"**78 Gen 2 species** (national #152-251 minus the 22 GX already has: Pichu, Cleffa, Igglybuff, Crobat, Bellossom,\n"
               f"Politoed, Espeon, Umbreon, Slowking, Scizor, Kingdra, Porygon2, Tyrogue, Hitmontop, Smoochum, Elekid, Magby,\n"
               f"Blissey, Larvitar, Pupitar, Tyranitar, Steelix) and **16 relatives**, by the rule of `new-pokemon.md` (every\n"
               f"evolution and pre-evolution of a Gen 2 species, except the ones that only exist as a regional form): "
               f"{', '.join(r['name_en'].title() for r in sp if r['origin'] == 'relative')}.\n\n"
               f"Left out on purpose: {', '.join(EXCLUDED_REGIONAL)} (regional forms only), and Kleavor, a relative of Scyther "
               f"(Gen 1), which the Gen 1 rule of Batch 5 did not add either. Both are one line each to add if wanted.\n\n")

    rows = []
    for r in sp:
        hp, atk, df, spd, spc = r["stats"]
        ab = "/".join(a.title().replace("_", " ") for a in r["abilities"] if a != "NONE")
        n_miss = sum(1 for _, m in r["learn"] if m not in gx.moves) + sum(1 for m in r["egg_moves"] if m not in gx.moves)
        rows.append((r["national"], r["name_fr"], r["name_en"], "/".join(dict.fromkeys(t.replace("_TYPE", "").title() for t in r["types"])),
                     f"{hp}/{atk}/{df}/{spd}/{spc}/{r['spdef']}", ab, "".join(map(str, r["ev"])), n_miss,
                     {"crystal": "pokecrystal"}.get(r["origin"], r.get("pic_from", "Polished").split(" ")[0])))
    out.append(table(rows, ("#", "FR", "EN", "Types", "HP/Atk/Def/Spe/SpA/SpD", "Abilities", "EV (HP..SpD)", "Moves missing in GX",
                            "Pics")))
    out.append("\nEV digits: HP, Atk, Def, Spe, SpA, SpD. \"Moves missing\" counts the level-up and egg moves GX lacks "
               "(they are emitted by name and marked `MISSING in GX`).\n\n")

    # ------------------------------------------------------------------ missing
    out.append("## What is missing\n\n### Moves\n\n")
    uses = Counter()
    for m, who in miss["moves"].items():
        uses[m] = len(set(who))
    out.append(f"GX lacks **{len(gen2_missing)} of Crystal's 251 moves** (the plan's 70 counts the move ids; the table below is what the "
               f"94 species actually use). The species' learnsets and egg lists name them; step 11.5 adds them as 9-bit moves "
               f"(`$100-$145`), after which the staging data assembles unchanged. **{len(miss['moves'])} of them are used** "
               f"(species using each in brackets):\n\n")
    out.append(", ".join(f"`{m}` ({uses[m]})" for m in sorted(miss["moves"])) + ".\n\n")
    out.append("Unused by any of the 94: " + ", ".join(f"`{m}`" for m in gen2_missing if m not in miss["moves"]) + ".\n\n")
    dm = sum(len(v) for v in notes["dropped_moves"].values())
    out.append(f"The relatives' learnsets come from the latest games: {dm} level-up entries are **dropped** because the move is "
               f"newer than Gen 2 and will not exist in GX (as `gen_mons.py` did for the 42 earlier extras); Gen 2 moves GX lacks "
               f"are kept by name. A level 1 list keeps 4 moves.\n\n")

    out.append("### Items\n\n")
    out.append("Evolution items GX lacks (named in `evos_moves.asm`, marked `item MISSING in GX`; the item list is step 11.5's): "
               + ", ".join(f"`{i}` (for {', '.join(sorted(set(w)))})" for i, w in sorted(miss["items"].items())) + ".\n\n")
    kept = Counter(i for r in sp for i in r["wild"] if i)
    out.append(f"Wild held items: {len(sp) - sum(1 for r in sp if not any(r['wild']))} species hold one of GX's 23 items "
               f"({', '.join(f'{i} {n}' for i, n in kept.most_common())} slots). Crystal's own held items (Miracle Seed, Charcoal, "
               f"Mystic Water, Hard Stone, ...) have no GX item, so {len(notes['dropped_items'])} PokeAPI items are dropped, as the "
               f"Kanto table does.\n\n")

    out.append("### Abilities\n\n")
    out.append(f"The 127 abilities of Batch 9 cover every Kanto and extra species. The Johto species use **{len(miss['abilities'])} more** "
               f"(the games' abilities, same rule as `gen_abilities.py`). The files name them, so the assembly fails until a decision "
               f"is taken: implement them (each is an effect, 127 -> {127 + len(miss['abilities'])}), or fall back to the other slot for the "
               f"species concerned.\n\n")
    out.append(table([(a.title().replace("_", " "), len(set(w)), ", ".join(sorted(set(w)))) for a, w in
                      sorted(miss["abilities"].items(), key=lambda kv: -len(set(kv[1])))],
                     ("Ability", "Species", "Used by")))

    out.append("\n### Art\n\n")
    out.append("No art is missing: every species has a front pic, a back pic, an icon and follower views. Quality limits are under "
               "[Pictures](#pictures-and-followers).\n\n")

    # ------------------------------------------------------------------ conflicts
    out.append("## Decisions and open points\n\n")
    out.append(f"1. **Modern numbers (decided).** Base stats, catch rate, base exp, growth, gender, egg cycles and egg groups of every "
               f"species are PokeAPI's, at the pin of `gen_modern_stats.py` / `gen_ev_yields.py` (same as Kanto and the 42 earlier extras). "
               f"`--stats crystal` still builds Crystal's numbers for comparison. Crystal's differ for: base stats of "
               f"{len(notes['diffs'].get('stats', []))} species "
               f"({', '.join(c for c, *_ in notes['diffs'].get('stats', []))}), egg cycles of {len(notes['diffs'].get('cycles', []))}, "
               f"and base exp of {len(notes['diffs'].get('exp', []))} (Crystal's scale is Gen 1-4; PokeAPI's is the Gen 5+ one).\n")
    types = notes["diffs"].get("types", [])
    out.append(f"2. **Types are modern (decided)**, not Crystal's, because GX's type chart has Fairy and every species added after Kanto is typed "
               f"by the latest games. {len(types)} species changed: "
               + ", ".join(f"{c} ({'/'.join(dict.fromkeys(a))} -> {'/'.join(dict.fromkeys(b))})" for c, a, b in types)
               + ". Kanto uses modern types too since step 10.6c, so the whole dex is consistent.\n")
    out.append("3. **Eggs.** `EggSpecies` follows GX's rule (lowest stage of the chain, 0 for the undiscovered group), which Crystal does "
               "not: Marill, Sudowoodo, Wobbuffet and Mantine now hatch Azurill, Bonsly, Wynaut and Mantyke, as Pikachu gives Pichu. A baby takes the egg "
               "moves of the species that evolves from it (that is where Crystal wrote them).\n")
    out.append("4. **Evolutions of the relatives are simplified**, as Tangrowth (level 33) and Annihilape (level 35) were: GX has no "
               "\"holds an item at night\", \"knows a move\" or \"with a Pokémon in the party\" condition. A proposal, to confirm:\n\n")
    rows = []
    for parent, lst in RELATIVE_EVOS.items():
        for kind, val, target, fallback, why in lst:
            ev = next(e for r in sp if r["const"] == parent for e in r["evos"] if e[2] == target)
            rows.append((parent.title(), target.title(), why, f"{ev[0].lower()} {ev[1]}"))
    out.append(table(rows, ("From", "To", "The games", "GX (staging)")))
    out.append("\n5. **The 22 Gen 2 species GX already has** are untouched. Their French names agree with pokecrystal-mobile-fra "
               f"({len(notes['conflicts'])} differences); their Pokédex texts are GX's own (Poképédia, Gen 4), the mobile-fra ones would be "
               "Crystal's. No chain links a staging species to a GX species except through names already in GX, so no GX table needs a new "
               "evolution when this lands.\n")
    out.append("6. **Unown** is one species with picture A (pokecrystal has 26 letter pictures; Crystal derives the letter from the DVs, which GX's "
               "Pokédex and battle do not do). Forms are the plan's \"+16 if kept\", left out.\n")
    out.append("7. **Names and categories too long for the 10-tile field**, shortened by hand: "
               + ", ".join(f"{c}: {a} -> {b}" for c, a, b in notes["name_fixes"]) + ".\n")
    out.append("8. **Cries of the relatives are provisional**: the header of the related Johto species with a pitch / length shift "
               "(\"evolution: pitch goes down, length goes up\"). The memory rule asks for an audio check, which only a ROM can do: part of the "
               "wiring slice. The 78 Crystal cries are exact.\n\n")

    # ------------------------------------------------------------------ French
    wide = 0
    out.append("## French text checks\n\n")
    out.append("- **Names**: 78 from pokecrystal-mobile-fra, verbatim; 16 from PokeAPI's French names, upper-cased without accents like "
               "every GX name. All fit the 10-tile field (`NAME_LENGTH - 1`); two are shortened (item 7 above).\n"
               "- **Pokédex texts**: the 78 are copied verbatim (3 lines per page, 2 pages, `#MON` for the Pokémon word, hyphenation as in the "
               "official text). The 12 relatives with French text in PokeAPI are folded to GX's charmap and re-wrapped to 18 tiles (the most recent "
               f"text that fits 6 lines; {sum(1 for r in sp if r.get('dex_how') == 'first sentences')} had to be cut to their first sentences); the 4 newest "
               "(Wyrdeer, Ursaluna, Farigiraf, Dudunsparce) have no French text yet in PokeAPI: **hand translations of the English text, to be "
               "reviewed by a native reader**.\n"
               "- **Checker**: `python3 tools/gx/check_text.py data/pokemon/johto_staging` reports 0 too-wide lines (the whole-repo run of "
               "`make check` includes the folder); the test also checks that every non-ASCII character is in `constants/charmap.asm` "
               "(GX prints é à è ù ç â ê î ô û ï ë; `œ` and `ü` are not in it and none is used).\n"
               "- **Categories** (the \"species\" word of the dex page): 10 tiles at most; three relatives' official ones are longer "
               "(Azurill, Togekiss, Mamoswine) and are shortened by hand.\n\n")

    # ------------------------------------------------------------------ pictures
    cnt = Counter(("pokecrystal" if r["origin"] == "crystal" else r.get("pic_from", "?").split(" ")[0]) for r in sp)
    out.append("## Pictures and followers\n\n")
    out.append(f"- **Front and back pics**: {cnt['pokecrystal']} from pokecrystal (the first frame of the animation strip, its 4 colours "
               f"mapped to GX's 4 shades), {cnt.get('polishedcrystal', 0)} from Polished Crystal (grey strips, same conversion), "
               f"{cnt.get('pokecrystal16-danielolivaw', 0)} from pokecrystal16-danielolivaw (Ursaluna, absent from Polished). All are "
               "Gold/Silver/Crystal style (40, 48 or 56 px). Review: every pic was looked at on the contact sheet; none needed a fix.\n"
               "- **Palettes**: the normal and shiny colours come with the pictures (Crystal's own for the 78: the colours of "
               "`front.png` and `shiny.pal`). They are data for Lot 11.3's per-species RGB; GX's `PAL_*` ids are all used.\n"
               "- **Party icons**: Polished Crystal's, already 16x32 in 4 shades (GX's format). Dudunsparce has none there: reduced from "
               "pokeemerald-expansion's icon.\n"
               f"- **Follower views**: all 94 reduced from pokeemerald-expansion's overworld sheets by `follower_views.auto_views` with colours "
               f"from `gen_follower_palettes` (the same code as Kanto, pointed at the staging icons). The first review showed four wrong colour "
               f"picks (a Togepi in olive, Houndoom and Houndour in peach, Raikou in teal), fixed with palette overrides "
               f"({', '.join(STAGING_OVERRIDES)} in `art.py`). The others are automatic reductions, **not hand-retouched like the "
               "Kanto ones that needed it** (`RETOUCH_*` in `follower_views.py`): they read well on the sheet at 16x16, but a few "
               "(Cyndaquil and Quilava, for instance) lose some body colour; a retouch pass belongs to the wiring slice.\n"
               f"- Space: pics about 640 B, icon 256 B, views 384 B per species, **{len(sp)} species = about "
               f"{round(len(sp) * (640 + 256 + 384) / 1024)} KiB** before the data tables, in line with the plan's 1.37 KiB per species.\n\n")

    out.append("## For the next slices\n\n")
    out.append("- **Lot 11 (species engine)** gives each species its id (`$0100` and up) and a dex number, merges the tables (the labels "
               "carry a `Johto` prefix to avoid clashes), turns `tutor_compat.asm` into bit arrays, and takes the 9-bit moves and the items "
               "of step 11.5. Everything marked `MISSING in GX` is the list to close.\n"
               "- **Wiring checks to write then**: `base_stats` entries assemble, `BANK(...PicFront) == BANK(...PicBack)`, table lengths, "
               "and the same text-width check (already in `make check`).\n"
               "- **Decisions waiting**: the 17 extra abilities, the relatives' evolutions (4), the "
               "Unown forms, Kleavor.\n\n")
    out.append(CREDITS)
    out.append("\n## Sources and pins\n\n")
    out.append("pokecrystal and pokecrystal-mobile-fra, pokecrystal16-danielolivaw and Polished Crystal: read-only clones in `~/wd` "
               f"(`REFERENCE-REPOS.md`); PokeAPI CSV `{sources['pokeapi']}`; pokeemerald-expansion `{sources['rhh']}`.\n")
    Path(path).write_text("".join(out), encoding="utf-8")
