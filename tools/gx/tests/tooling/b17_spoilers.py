"""12.0 final review I3: the spoiler filter of the release texts and the page is a real list, not one word.

  coverage   every species name of data/pokemon/johto/names.asm and every place of data/maps/johto/landmarks.asm (bar the generic "phare")
             matches; so do the terms the review found slipping through the old regex (the credits' "Tour Ferraille", "Deusolourd",
             "bêtes légendaires", "78 espèces de 2e génération" ...)
  no false   Kanto words are not caught: the Diploma, the Eevee evolutions, "Pokémon Rouge", Team Rocket, Jadielle
  release    CREDITS_FR and the rendered notes of a 12.0 (the texts of docs/release.md "Release 12.0") do not match; a notes line that does
             is refused by render_texts
  page       the page's data files (features.json, releases-fr.json, drive.json, releases.json, the latest notes) do not match (skipped
             when ~/Pokemon-GX is absent)
No emulator."""
import pathlib
import re
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools/gx/release"))
import make_release as MR  # noqa: E402
from spoilers import SPOILER, fold  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail != '' else ''}")


# ---------------------------------------------------------------------------------------------- coverage
names = re.findall(r'dname "([^"]+)"', (REPO / "data/pokemon/johto/names.asm").read_text(encoding="utf-8"))
check("the species table has the 94 names", len(names) == 94, len(names))
miss = [n for n in names if not SPOILER.search(f"un {n} sauvage")]
check("every one of the 94 species names matches", not miss, miss)
lm = re.findall(r'\.name\d+:\s*\n?\s*db "([^"]+)"', (REPO / "data/maps/johto/landmarks.asm").read_text(encoding="utf-8"))
if not lm:
    lm = re.findall(r'db "([A-Z0-9\' ]+)@"', (REPO / "data/maps/johto/landmarks.asm").read_text(encoding="utf-8"))
GENERIC = {"phare"}
miss = [n for n in lm if fold(n) not in GENERIC and not SPOILER.search(f"à {n.replace('@', '')} ")]
check(f"every landmark of the town map matches ({len(lm)})", len(lm) >= 40 and not miss, miss)
for text in ("tilesets de Johto", "vérifications de la Tour Ferraille", "Minidraco du Sanctuaire du Dragon", "d'Azurill à Deusolourd",
             "Sprites d'Ursaking", "portés pour les bêtes légendaires", "tables des 78 espèces de 2e génération", "Pokémon errants",
             "À Écorcia", "ÉBÈNELLE", "ROUTE 44", "la Ligue de Johto", "une nouvelle Ligue", "Jessie et James", "le Mont Argent", "HO-OH",
             "Ruines d’Alpha", "CS Cascade et Siphon", "le diplôme n'exige que le Pokédex de Kanto", "SILVER", "Tin Tower"):
    check(f"matches: {text}", SPOILER.search(text), fold(text))

# ---------------------------------------------------------------------------------------------- no false positives
for text in ("Le diplôme quand ton Pokédex est complet", "MENTALI le jour, NOCTALI la nuit", "ta ROM de Pokémon Rouge", "la Team Rocket",
             "CHARME CHROMA", "l'ARENE de JADIELLE a rouvert", "Route 22, la route 2 et la route 25", "Salamèche, Pikachu et Mewtwo",
             "des bêtes sauvages", "les revanches des champions d'arène", "un phare", "la 2e génération de sprites"):
    check(f"does not match: {text}", not SPOILER.search(text), SPOILER.findall(text))

# ---------------------------------------------------------------------------------------------- the release texts
check("CREDITS_FR: no spoiler", not SPOILER.search("\n".join(MR.CREDITS_FR)), SPOILER.findall("\n".join(MR.CREDITS_FR)))
docs = (REPO / "docs/release.md").read_text(encoding="utf-8")
block = docs.split("## Release 12.0")[1].split("Not written anywhere public")[0]
bullets = re.findall(r"^- (?:Teaser|Rematches|Cable|Save)[^\n]*(?:\n  [^\n]*)*", block, re.M)
check("docs/release.md: the four French notes of 12.0", len(bullets) == 4, len(bullets))
check("docs/release.md: the four notes are spoiler-free", not SPOILER.search("\n".join(bullets)), SPOILER.findall("\n".join(bullets)))
notes = [re.sub(r"^- \w+: ", "", " ".join(b.split())).strip(" «»") for b in bullets]
history = [{"version": "11.0", "save_version": 6}, {"version": "10.0", "save_version": 5}, {"version": "9.0.1", "save_version": 5}]


def render(note_lines):
    rel = {"version": "12.0", "date": "2026-12-06", "sha1": "0" * 40, "crc32": "0" * 8, "rom_size": 1, "save_version": 7,
           "save_compat": "upgrade", "notes": note_lines, "patches": []}
    with tempfile.TemporaryDirectory() as d:
        MR.render_texts(pathlib.Path(d), rel, MR.with_compat(history, 7, "upgrade"))
        return (pathlib.Path(d) / "notes-fr.md").read_text(encoding="utf-8")


text = render(notes)
check("a 12.0 notes-fr.md with those notes and the credits is spoiler-free", not SPOILER.search(text) and "Crédits" in text, SPOILER.findall(text))
try:
    render(notes + ["Un nouveau monde : Johto et ses Pokémon."])
    refused = False
except SystemExit as e:
    refused = "spoiler" in str(e)
check("render_texts refuses a notes line that names the region", refused)

# ---------------------------------------------------------------------------------------------- the page's files
GX = pathlib.Path.home() / "Pokemon-GX"
files = [GX / "gdoc-build/vitrine/features.json", GX / "gdoc-build/vitrine/releases-fr.json", GX / "gdoc-build/vitrine/drive.json",
         GX / "releases/releases.json"] + sorted((GX / "releases").glob("*/notes-fr.md"))
files = [f for f in files if f.exists()]
if files:
    bad = {f.name: SPOILER.findall(f.read_text(encoding="utf-8")) for f in files if SPOILER.search(f.read_text(encoding="utf-8"))}
    check(f"the page's data files and the published notes ({len(files)}) hold no spoiler", not bad, bad)
else:
    print("SKIP page data: no ~/Pokemon-GX")

print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
