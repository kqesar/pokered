"""Lot 13, first slice: the Johto species import pipeline (docs/johto-species-import.md).

`python3 -m johto_species` (run from tools/gx/) lifts the data of the 78 Gen 2 species GX lacks and of 16 cross-generation
relatives from the ~/wd clones and PokeAPI, and writes GX-format files into data/pokemon/johto_staging/ and
gfx/pokemon/johto_staging/. Nothing there is assembled or linked: the 16-bit species engine arrives in Lot 11.
"""
