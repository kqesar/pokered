#!/usr/bin/env python3
"""Cuts a Pokemon GX release: BPS patches, checksums, French notes, releases.json (docs/release.md).

The ROM itself is never distributed. For version V the folder <out>/V/ gets
  pokemon-gx-V.bps              the FULL patch: original Pokemon Red (USA, Europe) -> this GX build
  pokemon-gx-OLD-to-V.bps       one UPGRADE patch per earlier release: that GX build -> this one
  checksums.txt, notes-fr.md, release.json
and <out>/releases.json lists every release (newest first) for the web page.

The original Red ROM is the SHA1-checked build of pret/master (or --base ROM); the target is the
release ROM (`make pokered.gbc`, not the debug one) built from a clean `git archive` of --ref
(or --target ROM). An earlier release's ROM is never stored: it is rebuilt by applying its full
patch to the Red ROM, or, for the build handed out before the patches existed (a "legacy"
release), by building the commit recorded in its release.json and checking its SHA1.
Everything is written to a temp folder next to <out>/V/ and moved into place at the end (a failed run
leaves the old folder as it was, a re-run leaves no stale .bps). A created release also gets a local
annotated git tag gx-V on its commit (never pushed; --no-tag skips it).
Every patch is verified: applying it gives the target byte for byte, and applying it to any
other source ROM is refused by the CRC.

usage:
  make_release.py --version 6.8 --changelog notes.txt --save-compat upgrade --save-note "..." [--ref HEAD]
  make_release.py --rewrite-texts 6.8 [--release-note "..."]   (checksums.txt and notes-fr.md again from release.json)
  make_release.py --register-legacy 5.11=/path/pokemon-gx.gbc --date 2026-11-17 --commit ee879cef --save-version 2
Changelog file: one French line per change ("- " prefix optional, blank lines ignored).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_bps import BpsError, apply_patch  # noqa: E402
from make_bps import create_patch  # noqa: E402
from spoilers import SPOILER  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
RED = {"name": "Pokémon Red Version (USA, Europe)", "sha1": "ea9bcae617fdf159b045185467ae58b2e4a48b9a",
       "crc32": "9f7fdd53", "size": 1048576}
SAVE_COMPAT = ("ok", "upgrade", "break")
COMPAT_FR = {
    "ok": "ta sauvegarde s'ouvre telle quelle : rien à faire.",
    "upgrade": ("ta sauvegarde s'ouvre et est convertie automatiquement au premier CONTINUER : tu ne perds rien. "
                "Le chemin ne va que dans un sens : une fois convertie, ne la rejoue pas avec une ancienne version "
                "(elle ignorerait les nouveautés, et les ŒUFS pourraient être abîmés). Copie tes fichiers .sav et "
                ".rtc avant de mettre à jour."),
    "break": "ta sauvegarde n'est pas compatible : il faut recommencer une partie.",
}
# Save version 4 and later (Batch 7, docs/natures.md "Checksum key and no way back"; Batch 9, docs/save-v5.md): the file is
# converted and written as soon as the main menu appears, then every build older than the first release of the new save
# version calls it destroyed, and a NEW GAME saved there overwrites it. Replaces the "upgrade" line when the target is version
# 4 or later. The text is keyed on the highest crossing: {launched} is the build the player starts (this release), {first}
# the first release of the target's save version, {src} the player's release; a source below 4 also crosses 3 -> 4 and is
# told about the natures (V4_NATURES_FR).
KEYED_UPGRADE_FR = ("ta sauvegarde est convertie automatiquement dès le premier lancement de la {launched}, quand le menu "
                    "CONTINUER / NOUVEAU JEU s'affiche, avant même que tu choisisses quoi que ce soit. Tu ne perds rien{natures}. "
                    "Il n'y a pas de retour possible : une fois convertie, ta sauvegarde ne s'ouvre plus avec une version "
                    "antérieure à la {first} (la {src} comprise), qui affiche « La sauvegarde est détruite ! » (n'y choisis "
                    "surtout pas NOUVEAU JEU). Copie tes fichiers .sav et .rtc avant de mettre à jour.")
V4_NATURES_FR = ", mais chaque Pokémon reçoit une nature, qui peut changer certaines de ses statistiques d'au plus 10 %"
V4_BACK_FR = ("Retour en arrière : dès que la {first} (ou une version plus récente) a ouvert ta sauvegarde, ne serait-ce "
              "qu'une fois, les versions antérieures à la {first} la disent détruite. N'y choisis surtout pas NOUVEAU "
              "JEU : la première sauvegarde de cette nouvelle partie écraserait la tienne sans rien demander. Pour revenir en arrière, reprends la "
              "copie de tes fichiers .sav et .rtc faite avant la mise à jour, avec la version qui les avait écrits.")
OLD_BACK_FR = ("Retour en arrière : ne reviens jamais à la 5.11 (ni à une version plus ancienne) avec une sauvegarde "
               "jouée en 6.x. La 5.11 ne connaît pas les ŒUFS : elle les soignerait au Centre Pokémon et ils "
               "deviendraient des Pokémon ordinaires à la reprise. Ce chemin n'est pas testé et n'est pas pris en charge.")
# README.md "Credits" (test: tooling/release_bps.py checks that every link there is here)
CREDITS_FR = [
    "Pokémon est une marque de Nintendo, Game Freak et Creatures Inc. Pokémon GX est un projet de fan, non officiel et sans lien avec eux ; la ROM n'est pas fournie, seuls des patchs le sont.",
    "Base du jeu : [pret/pokered](https://github.com/pret/pokered), désassemblage de Pokémon Rouge / Bleu.",
    "Sprites, palettes (dont les couleurs de chaque espèce, normale et chromatique, et celles du matin et de la nuit des cartes extérieures, fenêtres allumées et paires de couleurs des toits comprises), cris et animation des chromatiques de 2e génération ; bonheur, horloge, rencontres selon l'heure et écrans de réglage de l'horloge, portés de [pret/pokecrystal](https://github.com/pret/pokecrystal), dont le format des équipes de dresseurs (un octet de drapeaux par équipe, puis niveau et espèce par Pokémon et champs facultatifs) et la classe de dresseur séparée des numéros d'espèce ; plan du carrefour de la route 22, d'après un bâtiment de Cristal ; cartes supplémentaires, avec leurs tuiles, événements, scripts, boutiques et équipes de dresseurs (images de combat, palettes, gains et IA), convertis par un convertisseur de cartes ; plan de la ville, points de Vol, badges et couleurs par environnement et par période ; événements spéciaux portés pour de nouvelles rencontres.",
    "Sprites de 4e génération et suivantes, icônes de l'équipe : [Polished Crystal](https://github.com/Rangi42/polishedcrystal) et ses artistes. Sprites de Pokémon supplémentaires (face et dos) : [DanielOlivaw/pokecrystal16](https://github.com/DanielOlivaw/pokecrystal16) (extension de pokecrystal16 d'aaaaaa123456789 et vulcandth) et ses artistes.",
    "Sprites de 3e génération : [pret/pokeemerald](https://github.com/pret/pokeemerald), convertis en 4 teintes.",
    "Pokémon suiveur (vues de face, de dos et de profil) : réduit des sprites de déplacement de [rh-hideout/pokeemerald-expansion](https://github.com/rh-hideout/pokeemerald-expansion) (RHH, Rom Hacking Hideout) et de leurs artistes.",
    "Icônes de l'équipe : icônes de boîte de 8e génération de [PokeAPI/sprites](https://github.com/PokeAPI/sprites), réduites à la main en 16x16.",
    "Données des Pokémon (types et statistiques de base modernes compris), des talents et des objets tenus : [PokeAPI](https://github.com/PokeAPI/pokeapi) (commit `2829e849`).",
    "Données de Pokémon supplémentaires (attaques apprises, évolutions, capacités d'oeuf, listes de CT) : [pret/pokecrystal](https://github.com/pret/pokecrystal). Leurs noms, catégories et textes de Pokédex en français, et les textes des objets tenus, des talents, de la météo, des scripts standards (infirmière, bibliothèques, panneaux, arbres à baies), des dialogues, panneaux et phrases de dresseurs, et les noms des classes de dresseurs : [gb-mobile/pokecrystal-mobile-fra](https://github.com/gb-mobile/pokecrystal-mobile-fra) (Cristal FR).",
    "Moteur de couleurs : pokered-gbc.",
    "Textes et mise en page en français : [einstein95/pokered-fr](https://github.com/einstein95/pokered-fr).",
    "Sprites, scènes et musique de personnages de Pokémon Jaune : [pret/pokeyellow](https://github.com/pret/pokeyellow) ; leurs répliques : [Narishma-gb/pokeyellow-fr](https://github.com/Narishma-gb/pokeyellow-fr).",
    "JAUNE, la guérisseuse au chapeau de paille, est un personnage du manga Pokémon : La Grande Aventure (Pocket Monsters Special) de Hidenori Kusaka et Mato (Shogakukan) ; son équipe, ses pouvoirs et les grandes lignes de son histoire viennent du manga, les scènes sont celles du jeu. Aucun sprite officiel n'existe : son portrait de combat est une retouche à la main d'une image déjà dans le jeu (portrait du Scout de 2e génération, [pret/pokered](https://github.com/pret/pokered)) et son sprite de la carte est dessiné à la main d'après le design du sprite de [Skeizerr](https://www.deviantart.com/skeizerr/art/Pokemon-Trainer-Yellow-Sprite-Overworld-777945174) (grand chapeau de paille à ruban vert, tunique ; « libre d'utilisation »).",
]


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def crc(b):
    return f"{zlib.crc32(b) & 0xFFFFFFFF:08x}"


def info(b):
    return {"sha1": sha1(b), "crc32": crc(b), "size": len(b)}


def vkey(v):
    return tuple(int(x) for x in v.split("."))


def git(*args, **kw):
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True, text=True, **kw).stdout.strip()


def build_rom(ref, tmp):
    """Release ROM (pokered.gbc) of a clean `git archive` of `ref`, built in a temp dir."""
    src = Path(tmp) / f"build-{re.sub('[^A-Za-z0-9]', '_', ref)}"
    src.mkdir()
    tar = subprocess.Popen(["git", "-C", str(REPO), "archive", ref], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(src)], stdin=tar.stdout, check=True)
    if tar.wait():
        sys.exit(f"git archive {ref} failed")
    subprocess.run(["make", f"-j{os.cpu_count() or 2}", "pokered.gbc"], cwd=src, check=True, stdout=subprocess.DEVNULL)
    return (src / "pokered.gbc").read_bytes()


def save_version(ref):
    text = git("show", f"{ref}:constants/ram_constants.asm")
    return int(re.search(r"DEF GX_SAVE_VERSION EQU (\d+)", text).group(1))


def load_releases(out):
    rel = []
    for p in out.glob("*/release.json"):  # (a ".gxrel-*" temp folder of a run in progress is not a release)
        if not p.parent.name.startswith("."):
            rel.append(json.loads(p.read_text()))
    return sorted(rel, key=lambda r: vkey(r["version"]), reverse=True)


def write_json(path, data):
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def write_index(out):
    rel = load_releases(out)
    write_json(out / "releases.json", {"schema": 1, "game": "Pokémon GX", "base": RED,
                                       "latest": rel[0]["version"] if rel else None, "releases": rel})


def patch_compat(declared, source_version, target_version):
    """save_compat of one upgrade source: derived from the save versions, `declared` only decides `break`.
    The rule: `upgrade` iff GX_SAVE_VERSION rose, `ok` iff it did not, never a lower version."""
    if source_version is None:
        sys.exit("a release without save_version cannot be compared: register it with --save-version")
    if target_version < source_version:
        sys.exit(f"save version {target_version} is lower than {source_version} of an earlier release: "
                 "the save format never goes down")
    if declared == "break":
        return "break"
    return "upgrade" if target_version > source_version else "ok"


def check_declared(declared, previous, target_version):
    """--save-compat against the save versions of the previous release (docs/release.md `save_compat`)."""
    if not previous:
        return
    prev = previous[0]
    derived = patch_compat(declared, prev["save_version"], target_version)
    if declared != "break" and declared != derived:
        sys.exit(f"--save-compat {declared} is wrong: save version {prev['save_version']} ({prev['version']}) -> "
                 f"{target_version} is `{derived}` (use `break` only for a layout change that loses saves)")


def old_rom(release, base_rom, out, tmp, force):
    """ROM of an earlier release, rebuilt (never stored); None only with --force when it cannot be."""
    for p in release["patches"]:
        if p["kind"] == "full":
            rom = apply_patch(base_rom, (out / p["file"]).read_bytes())
            break
    else:
        rom = build_rom(release["commit"], tmp)
    if sha1(rom) != release["sha1"]:
        msg = f"{release['version']} rebuilt with SHA1 {sha1(rom)}, expected {release['sha1']}"
        if not force:
            sys.exit(f"{msg}: no upgrade patch could be made from it (--force skips it)")
        print(f"  warning: {msg}: no upgrade patch from it (--force)")
        return None
    return rom


def register_legacy(args, out):
    version, path = args.register_legacy.split("=", 1)
    rom = Path(path).expanduser().read_bytes()
    folder = out / version
    folder.mkdir(parents=True, exist_ok=True)
    rel = {"version": version, "date": args.date, "commit": args.commit, "label": f"Pokémon GX {version}",
           "kind": "legacy", "rom_size": len(rom), "sha1": sha1(rom), "crc32": crc(rom),
           "save_version": args.save_version, "save_compat": args.save_compat or "ok",
           "save_compat_note": args.save_note or "",
           "notes": [], "patches": [], "distribution": "ROM handed out directly, before the BPS patches"}
    write_json(folder / "release.json", rel)
    write_index(out)
    print(f"registered legacy release {version}: {rel['sha1']} ({len(rom)} bytes)")


def previous_releases(out, version):
    return [r for r in load_releases(out) if vkey(r["version"]) < vkey(version)]


def render_texts(folder, rel, previous):
    """checksums.txt and notes-fr.md of a release, from its release.json."""
    lines = [f"Pokémon GX {rel['version']} ({rel['date']})", "",
             f"ROM de départ : {RED['name']}, version ANGLAISE  SHA1 {RED['sha1']}  CRC32 {RED['crc32']}",
             f"ROM obtenue   : SHA1 {rel['sha1']}  CRC32 {rel['crc32']}  ({rel['rom_size']} octets)", ""]
    for p in rel["patches"]:
        lines.append(f"{Path(p['file']).name}  (depuis {p['from_label']}, SHA1 {p['from_sha1']})  SHA1 {p['sha1']}")
    (folder / "checksums.txt").write_text("\n".join(lines) + "\n")
    md = [f"# Pokémon GX {rel['version']}", "", f"Date : {rel['date']}", "", "## Nouveautés", ""]
    md += [f"- {n}" for n in rel["notes"]]
    md += ["", "## La ROM de départ : Pokémon Rouge ANGLAIS", "",
           f"Le patch complet s'applique sur la ROM **anglaise** « {RED['name']} » : 1 Mo, SHA1 `{RED['sha1']}`, "
           "CRC32 `9f7fdd53`. Une ROM tirée d'une cartouche française (« Pokémon Version Rouge ») a un autre SHA1 : "
           "le patch la **refuse**. Pas d'inquiétude pour la langue : une fois le patch appliqué, le jeu est "
           "entièrement en français.", "",
           "## Quel patch prendre ?", ""]
    for p in rel["patches"]:
        who = (f"Tu pars de la ROM **{RED['name']}** (version anglaise)" if p["kind"] == "full"
               else f"Tu as déjà **{p['from_label']}**")
        md.append(f"- {who} : `{Path(p['file']).name}` ({p['size'] // 1024} Ko, à appliquer sur une ROM de SHA1 `{p['from_sha1']}`).")
    md += ["", "## Ta sauvegarde", ""]
    first = first_keyed_release(rel, previous)
    if previous:
        md.append("Selon la version que tu jouais (le patch complet ne change rien à cela) :")
        md.append("")
        for r in previous:
            md.append(f"- Depuis la **{r['version']}** : {compat_text(r, rel, first)}")
    else:
        md.append("Première version à patchs : commence une partie.")
    if previous and first:
        md += ["", V4_BACK_FR.format(first=first)]
        if any(r["save_version"] < 3 for r in previous):
            md[-1] += " Avec cette copie, ne reviens pas non plus à la 5.11 si tu as joué en 6.x : elle abîmerait les ŒUFS."
    elif previous:
        md += ["", OLD_BACK_FR]
    md += ["", "## Contrôle", "", f"La ROM obtenue doit avoir le SHA1 `{rel['sha1']}`.", "", "## Crédits", ""]
    md += [f"- {c}" for c in CREDITS_FR]
    md.append("")
    hits = sorted(set(SPOILER.findall("\n".join(md))))
    if hits:  # the page and the notes keep the next region a secret (tools/gx/release/spoilers.py)
        sys.exit(f"spoiler in the notes of {rel['version']}: {hits}")
    (folder / "notes-fr.md").write_text("\n".join(md))


def first_keyed_release(rel, previous):
    """The version of the first release of `rel`'s save version, if that version is 4 or later (a keyed checksum: no way
    back). Every build older than it calls a file `rel` has opened destroyed."""
    if rel["save_version"] < 4:
        return None
    return min([r for r in previous if r["save_version"] >= rel["save_version"]] + [rel], key=lambda r: vkey(r["version"]))["version"]


def compat_text(r, rel, first):
    """The save line of an earlier release `r` toward `rel`: an upgrade to version 4 or later has its own
    (KEYED_UPGRADE_FR, with the natures when it crosses 3 -> 4)."""
    if r["_compat"] == "upgrade" and first:
        return KEYED_UPGRADE_FR.format(launched=rel["version"], first=first, src=r["version"],
                                       natures=V4_NATURES_FR if r["save_version"] < 4 else "")
    return COMPAT_FR[r["_compat"]]


def with_compat(previous, target_version, declared):
    """The earlier releases as render_texts reads them: each with its `_compat` toward the target."""
    return [{**r, "_compat": patch_compat(declared, r["save_version"], target_version)} for r in previous]


def create_tag(version, commit, force_ok):
    tag = f"gx-{version}"
    have = subprocess.run(["git", "-C", str(REPO), "rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}"],
                          capture_output=True, text=True)
    full = git("rev-parse", commit)
    if have.returncode == 0:
        if have.stdout.strip() != full:
            sys.exit(f"tag {tag} exists on {have.stdout.strip()[:8]}, not on {commit}: remove it or pick another version")
        return tag
    if not force_ok:
        return None
    git("tag", "-a", tag, full, "-m", f"Pokémon GX {version} (release, see docs/release.md)")
    return tag


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--changelog", help="file, one French line per change")
    ap.add_argument("--save-compat", choices=SAVE_COMPAT)
    ap.add_argument("--save-note", help="evidence for save_compat (English, goes to releases.json)")
    ap.add_argument("--ref", default="HEAD", help="git ref of the build (default HEAD)")
    ap.add_argument("--target", help="release ROM to use instead of building --ref (then --commit and --save-version are needed)")
    ap.add_argument("--base", help="original Red ROM to use instead of building --base-ref")
    ap.add_argument("--base-ref", default="pret/master")
    ap.add_argument("--out", default=str(Path.home() / "Pokemon-GX" / "releases"))
    ap.add_argument("--register-legacy", metavar="VERSION=ROM")
    ap.add_argument("--rewrite-texts", metavar="VERSION", help="checksums.txt and notes-fr.md again from release.json")
    ap.add_argument("--release-note", help="with --rewrite-texts: new save_compat_note")
    ap.add_argument("--commit")
    ap.add_argument("--save-version", type=int)
    ap.add_argument("--force", action="store_true", help="skip an earlier release whose ROM cannot be rebuilt")
    ap.add_argument("--no-tag", action="store_true", help="do not create the local git tag gx-VERSION")
    args = ap.parse_args()
    out = Path(args.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    if args.register_legacy:
        return register_legacy(args, out)
    if args.rewrite_texts:
        return rewrite_texts(args, out)
    if not (args.version and args.save_compat and args.changelog):
        ap.error("--version, --changelog and --save-compat are required")
    if not re.fullmatch(r"\d+\.\d+(\.\d+)?", args.version):
        ap.error("version is BATCH.STEP or BATCH.STEP.FIX, e.g. 6.8 or 6.8.1")
    if args.target and not (args.commit and args.save_version):
        ap.error("--target needs --commit and --save-version (the ROM does not say which commit it is)")
    commit = args.commit or git("rev-parse", "--short=8", args.ref)
    sv = args.save_version or save_version(args.ref)
    previous = previous_releases(out, args.version)
    check_declared(args.save_compat, previous, sv)
    if not args.no_tag:
        create_tag(args.version, commit, False)  # (fails now, not after the build, if the tag is elsewhere)

    work = Path(tempfile.mkdtemp(prefix=".gxrel-", dir=out))  # the release folder is built here, then moved
    try:
        with tempfile.TemporaryDirectory(prefix="gxrel_", dir=os.environ.get("GX_WORKDIR")) as tmp:
            base_rom = Path(args.base).expanduser().read_bytes() if args.base else build_rom(args.base_ref, tmp)
            if sha1(base_rom) != RED["sha1"]:
                sys.exit(f"base ROM is not the original {RED['name']}: SHA1 {sha1(base_rom)}")
            target = Path(args.target).expanduser().read_bytes() if args.target else build_rom(args.ref, tmp)
            sources = [(None, RED["name"], base_rom, "full", None)]
            for r in previous:
                rom = old_rom(r, base_rom, out, tmp, args.force)
                if rom:
                    sources.append((r["version"], r["label"], rom, "upgrade", r["save_version"]))
            shas = [sha1(rom) for _, _, rom, _, _ in sources]
            if len(set(shas)) != len(shas) or sha1(target) in shas:
                sys.exit("two source ROMs (or a source and the target) are byte-identical: a patch could not be told apart")
            patches = []
            for ver, label, rom, kind, src_sv in sources:
                name = f"pokemon-gx-{args.version}.bps" if kind == "full" else f"pokemon-gx-{ver}-to-{args.version}.bps"
                patch = create_patch(rom, target)
                assert apply_patch(rom, patch) == target, f"{name}: round trip failed"
                for other_ver, _, other, _, _ in sources:  # any other source ROM must be refused
                    if other is not rom:
                        try:
                            apply_patch(other, patch)
                            sys.exit(f"{name} was accepted by a wrong ROM ({other_ver})")
                        except BpsError:
                            pass
                (work / name).write_bytes(patch)
                entry = {"kind": kind, "from_version": ver, "from_label": label,
                         **{f"from_{k}": v for k, v in info(rom).items()},
                         "file": f"{args.version}/{name}", "size": len(patch), "sha1": sha1(patch), "crc32": crc(patch)}
                if kind == "upgrade":  # per source: the save of that release against this one
                    entry["from_save_version"] = src_sv
                    entry["save_compat"] = patch_compat(args.save_compat, src_sv, sv)
                patches.append(entry)
                print(f"{name}: {len(patch)} bytes (from {label})")

        notes = [re.sub(r"^[-*]\s*", "", ln.strip()) for ln in Path(args.changelog).read_text().splitlines() if ln.strip()]
        rel = {"version": args.version, "date": args.date, "commit": commit, "label": f"Pokémon GX {args.version}",
               "kind": "patch", "rom_size": len(target), **{k: v for k, v in info(target).items() if k != "size"},
               "save_version": sv, "save_compat": args.save_compat, "save_compat_note": args.save_note or "",
               "notes": notes, "patches": patches}
        if not args.no_tag:
            rel["tag"] = f"gx-{args.version}"
        write_json(work / "release.json", rel)
        render_texts(work, rel, with_compat(previous, sv, args.save_compat))
        final = out / args.version
        old = None
        if final.exists():  # same version again: the old folder goes only once the new one is complete
            old = out / f".{args.version}.old-{os.getpid()}"
            final.rename(old)
        work.rename(final)
        work = None
        if old:
            shutil.rmtree(old)
    finally:
        if work:
            shutil.rmtree(work, ignore_errors=True)
    if not args.no_tag:
        create_tag(args.version, commit, True)
    write_index(out)
    print(f"release {args.version} written to {final}" + ("" if args.no_tag else f", local tag gx-{args.version} (not pushed)"))


def rewrite_texts(args, out):
    """Texts of an existing release again (a label or wording fixed in this script): the patches stay."""
    folder = out / args.rewrite_texts
    rel = json.loads((folder / "release.json").read_text())
    previous = previous_releases(out, rel["version"])
    for p in rel["patches"]:
        if p["kind"] == "full":
            p["from_label"] = RED["name"]
        else:
            src = next(r for r in previous if r["version"] == p["from_version"])
            p["from_save_version"] = src["save_version"]
            p["save_compat"] = patch_compat(rel["save_compat"], src["save_version"], rel["save_version"])
    if args.release_note:
        rel["save_compat_note"] = args.release_note
    if rel["kind"] == "patch" and "tag" not in rel:
        has = subprocess.run(["git", "-C", str(REPO), "rev-parse", "-q", "--verify", f"refs/tags/gx-{rel['version']}"],
                             capture_output=True)
        if has.returncode == 0:
            rel["tag"] = f"gx-{rel['version']}"
    write_json(folder / "release.json", rel)
    render_texts(folder, rel, with_compat(previous, rel["save_version"], rel["save_compat"]))
    write_index(out)
    print(f"texts of {rel['version']} rewritten (patches untouched)")


if __name__ == "__main__":
    main()
