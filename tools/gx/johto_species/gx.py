"""What GX already has, read from the repository: moves, items, abilities, cries, species, the charmap.

The importer never edits any of these files; it only needs to know what exists so that it can emit a GX constant
when there is one and a plain name (listed as missing) when there is not.
"""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools/gx"))

from add_moves import NEW_MOVES  # noqa: E402
from check_text import width  # noqa: E402  (the text-width checker of `make check`)
from gx_dex import national_ids  # noqa: E402


def read(rel):
    return (REPO / rel).read_text(encoding="utf-8")


class GX:
    def __init__(self):
        moves = re.findall(r"^\tconst (\w+)\s*; ([0-9a-f]{2})$", read("constants/move_constants.asm"), re.M)
        self.moves = {n: int(h, 16) for n, h in moves if n != "NO_MOVE"}
        self.move_by_pokeapi_id = {i: n for n, i in self.moves.items() if i <= 165}      # Gen 1 ids are PokeAPI's
        self.move_by_pokeapi_id.update({})                                                 # (GX moves follow below)
        self.new_moves = {const: ident for const, _, ident, *_ in NEW_MOVES}
        self.tm_moves = re.findall(r"^\tadd_(?:tm|hm) +(\w+)", read("constants/item_constants.asm"), re.M)
        first_tutor = self.moves["CRUNCH"]
        self.tutor_moves = [n for n, i in sorted(self.moves.items(), key=lambda kv: kv[1]) if i >= first_tutor]
        self.items = set(re.findall(r"^\tconst (\w+)\s", read("constants/item_constants.asm"), re.M))
        self.abilities = set(re.findall(r"^\tconst ABILITY_(\w+)\s*;", read("constants/ability_ids.asm"), re.M))
        self.cries = set(re.findall(r"^\tconst (CRY_\w+)", read("crysaudio/cry_constants.asm"), re.M))
        self.species = re.findall(r"^\tconst (\w+)\s*; \$([0-9A-F]+)", read("constants/pokemon_constants.asm"), re.M)
        self.species = {n: int(h, 16) for n, h in self.species if n != "NO_MON"}
        self.names = re.findall(r'^\tdname "([^"]*)"', read("data/pokemon/names.asm"), re.M)
        self.national = national_ids()
        self.charmap = set(re.findall(r'^\s*charmap "([^"]+)"', read("constants/charmap.asm"), re.M))

    def move_const_from_pokeapi(self, pokeapi_id, identifier):
        """The GX constant of a PokeAPI move, or None when GX does not have it."""
        if pokeapi_id <= 165 and pokeapi_id in self.move_by_pokeapi_id:
            return self.move_by_pokeapi_id[pokeapi_id]
        for const, ident in self.new_moves.items():
            if ident == identifier:
                return const
        return None

    def unsupported_chars(self, text):
        """Characters of a text that the GX charmap cannot print (control tokens and the terminator excluded)."""
        return sorted({c for c in text if c not in "@#\n" and c not in self.charmap and c != " "
                       and not ("A" <= c <= "Z" or "a" <= c <= "z" or "0" <= c <= "9")})
