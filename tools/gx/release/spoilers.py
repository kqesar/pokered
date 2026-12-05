"""The spoiler filter of the release texts and of the showcase page (user rule, 2026-12-03: Johto stays a secret).

Everything a player reads before launching a release (notes-fr.md, the credits, the save texts) and every data file of the page
(releases.json, features.json, ideas.json) must not match SPOILER: no region or place name, no Gen 2 species name, no legendary beast,
no Jessie / James battle, no new-bosses arc. A vague teaser is fine. docs/release.md "Spoiler filter" says how to extend it.

Matching is on folded text (lower case, no accents, plain apostrophes) and on whole words, so "Écorcia" and "ECORCIA" are one term.
Users: tools/gx/release/make_release.py (render_texts refuses a match), tools/gx/tests/tooling/b17_spoilers.py (the list covers the
ROM's own tables), ~/Pokemon-GX/gdoc-build/vitrine/build.py (the page builder).
"""
import re
import unicodedata


def fold(text):
    """Lower case, accents removed, typographic apostrophes and dashes made plain, '@' (the games' terminator) dropped."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return text.replace("’", "'").replace("–", "-").replace("—", "-").replace("@", "")


# Johto and what names it (English and French): data/maps/johto/landmarks.asm (the 46 landmarks of the French town map), the story's
# towns and dungeons, the region's own words.
PLACES = [
    "johto", "mont argent", "silver cave", "grotte argentee",
    "bourg geon", "ville griotte", "mauville", "ecorcia", "doublonville", "rosalia", "oliville", "irisia", "acajou", "ebenelle",
    "bois aux chenes", "caves jumelles", "antre noire", "antre du dragon", "lac colere", "mont creuset", "parc naturel",
    "puits ramoloss", "route de glace", "ruines d'alpha", "tourb' ?iles", "tour cendree", "tour chetiflor", "tour de combat",
    "tour ferraille", "tour radio", "sanctuaire du dragon", "sanctuaire", "route (?:29|3\\d|4[0-6])",
    "new bark", "cherrygrove", "violet city", "azalea", "goldenrod", "ecruteak", "olivine", "cianwood", "mahogany", "blackthorn",
    "ilex forest", "tin tower", "burned tower", "bell tower", "radio tower", "ruins of alpha", "mt\\.? mortar", "whirl islands",
    "dragon'?s den", "dragon shrine", "ice path", "slowpoke well", "lake of rage", "national park", "bug contest", "union cave",
    "dark cave", "battle tower", "sprout tower",
]
# The 94 species Johto adds (data/pokemon/johto/names.asm, French names), the legendary ones included.
SPECIES = [
    "germignon", "macronium", "meganium", "hericendre", "feurisson", "typhlosion", "kaiminus", "crocrodil", "aligatueur", "fouinette",
    "fouinar", "hoothoot", "noarfang", "coxy", "coxyclaque", "mimigal", "migalos", "loupio", "lanturn", "togepi", "togetic", "natu",
    "xatu", "wattouat", "lainergie", "pharamp", "marill", "azumarill", "simularbre", "granivol", "floravol", "cotovol", "capumain",
    "tournegrin", "heliatronc", "yanma", "axoloto", "maraiste", "cornebre", "feuforeve", "zarbi", "qulbutoke", "girafarig",
    "pomdepik", "foretress", "insolourdo", "scorplane", "snubbull", "granbull", "qwilfish", "caratroc", "scarhino", "farfuret",
    "teddiursa", "ursaring", "limagma", "volcaropod", "marcacrin", "cochignon", "corayon", "remoraid", "octillery", "cadoizo",
    "demanta", "airmure", "malosse", "demolosse", "phanpy", "donphan", "cerfrousse", "queulorior", "ecremeuh", "raikou", "entei",
    "suicune", "lugia", "ho-oh", "celebi", "azurill", "okeoke", "capidextre", "magireve", "corboss", "manzai", "babimanta", "dimoret",
    "togekiss", "yanmega", "scorvol", "mammochon", "cerbyllin", "ursaking", "farigiraf", "deusolourd",
]
# The people and the arcs: Professor Elm, the two characters of the new battles, the legendary beasts, the new bosses, the HMs and
# the League's diploma that only Johto uses, the generation of the species.
TERMS = [
    "orme", "silver", "gold", "heart ?gold", "soul ?silver", "hgss", "jessie", "james", "ho-oh",
    "betes? legendaires?", "chiens? legendaires?", "pokemon errants?", "errants?", "nouvelle ligue", "nouveaux? boss", "nouveaux? champions?",
    "siphon", "diplome[^.;:]{0,40}kanto", "kanto[^.;:]{0,40}diplome",
    "(?:especes?|pokemon)[^.;:]{0,40}(?:2e|2nde|deuxieme|seconde) generation", "(?:2e|2nde|deuxieme|seconde) generation[^.;:]{0,40}especes?",
    "nouveaux?[^.;:]{0,30}team rocket", "team rocket[^.;:]{0,30}nouveau",
]
# Terms that match inside a longer word or a URL too ("Mont Argenté", serebii.net/heartgoldsoulsilver/).
LOOSE = ["johto", "mont argent", "heart ?gold", "soul ?silver"]
_ALL = [t for t in PLACES + SPECIES + TERMS if t not in LOOSE]
_RE = re.compile(r"(?<![a-z0-9])(?:" + "|".join(_ALL) + r")(?![a-z0-9])|" + "|".join(LOOSE))


class _Spoiler:
    """Drop-in for a compiled regex: .search / .findall work on folded text."""

    def search(self, text):
        return _RE.search(fold(text))

    def findall(self, text):
        return [m.group(0) for m in _RE.finditer(fold(text))]

    def __call__(self, text):
        return bool(self.search(text))


SPOILER = _Spoiler()
