"""Pokédex order of Pokémon GX beyond the 151 Gen 1 species.

Each entry: (CONSTANT, national dex number). The GX dex number is the
position in GEN1 + EXTRA (1-based).
"""

EXTRA = [
    ("STEELIX", 208),
    ("PICHU", 172),
    ("CLEFFA", 173),
    ("IGGLYBUFF", 174),
    ("CROBAT", 169),
    ("BELLOSSOM", 182),
    ("POLITOED", 186),
    ("ESPEON", 196),
    ("UMBREON", 197),
    ("SLOWKING", 199),
    ("SCIZOR", 212),
    ("KINGDRA", 230),
    ("PORYGON2", 233),
    ("TYROGUE", 236),
    ("HITMONTOP", 237),
    ("SMOOCHUM", 238),
    ("ELEKID", 239),
    ("MAGBY", 240),
    ("BLISSEY", 242),
    ("LARVITAR", 246),
    ("PUPITAR", 247),
    ("TYRANITAR", 248),
    ("ARON", 304),
    ("LAIRON", 305),
    ("AGGRON", 306),
    ("BAGON", 371),
    ("SHELGON", 372),
    ("SALAMENCE", 373),
    ("MIME_JR", 439),
    ("HAPPINY", 440),
    ("MUNCHLAX", 446),
    ("MAGNEZONE", 462),
    ("LICKILICKY", 463),
    ("RHYPERIOR", 464),
    ("TANGROWTH", 465),
    ("ELECTIVIRE", 466),
    ("MAGMORTAR", 467),
    ("LEAFEON", 470),
    ("GLACEON", 471),
    ("PORYGON_Z", 474),
    ("SYLVEON", 700),
    ("ANNIHILAPE", 979),
]


def national_ids(count=None):
    """National dex numbers in GX dex order (first `count` entries)."""
    ids = list(range(1, 152)) + [n for _, n in EXTRA]
    return ids if count is None else ids[:count]
