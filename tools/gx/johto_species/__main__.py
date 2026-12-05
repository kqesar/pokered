"""python3 -m johto_species [options]   (run from tools/gx/)

Lifts the Johto species into data/pokemon/johto_staging/ and gfx/pokemon/johto_staging/ (nothing is assembled) and
writes the contact sheet. The sources are read-only clones in ~/wd and the PokeAPI CSV pin of Batches 7-9; the build
never runs this.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image

from . import art, emit, report, retouch, sheet
from .build import Import
from .pokeapi import POKEAPI_REF

REPO = Path(__file__).resolve().parents[3]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wd", default="~/wd", help="the folder of the reference clones")
    ap.add_argument("--csv", default="/var/tmp/gx/lot13/csv", help="PokeAPI CSV cache (downloaded when missing)")
    ap.add_argument("--rhh", required=True, help="a pokeemerald-expansion checkout at the commit of docs/follower.md")
    ap.add_argument("--stats", choices=("crystal", "modern"), default="modern",
                    help="base stats, catch rate, exp, growth, gender, cycles, egg groups: PokeAPI's (default) or Crystal's")
    ap.add_argument("--sheet", default="~/Images/pokemon-gx-tests/johto/species_import_sheet.png")
    ap.add_argument("--report", default=str(REPO / "docs/johto-species-import.md"), help="the generated report")
    args = ap.parse_args(argv)
    wd = Path(args.wd).expanduser()
    imp = Import(wd / "pokecrystal", wd / "pokecrystal-mobile-fra", args.csv, args.stats).run()
    roots = {"polished": wd / "polishedcrystal", "daniel": wd / "pokecrystal16-danielolivaw"}
    gfx = REPO / "gfx/pokemon/johto_staging"
    for sub in ("gsfront", "gsback", "icons", "follower_views"):
        (gfx / sub).mkdir(parents=True, exist_ok=True)
    rhh = Path(args.rhh).expanduser()
    followers = art.Followers(rhh, gfx / "icons")
    for r in imp.species:
        front, back, colors = art.pic_pair(r, roots)
        r["colors"] = colors
        r["pic_size"] = (front.size, back.size)
        front.save(gfx / "gsfront" / f"{r['key']}.png")
        back.save(gfx / "gsback" / f"{r['key']}b.png")
        art.icon_of(r, roots, rhh).save(gfx / "icons" / f"{r['key']}.png")
        r["follower_pal"] = followers.palette(r["key"])
        followers.write_png(r["key"], followers.views(r["key"]), gfx / "follower_views")
    retouch.apply()  # Lot 13b: the review pass of the follower views
    emit.Emitter(REPO, imp).all()
    summary = {"missing": imp.missing, "notes": imp.notes, "stats_from": imp.stats_from}
    emit.Emitter(REPO, imp).manifest(summary)
    sheet.make_sheet(imp, gfx, Path(args.sheet).expanduser())
    head = (rhh / ".git/HEAD").read_text().strip() if (rhh / ".git/HEAD").exists() else "unknown"
    report.write(imp, args.report, {"pokeapi": POKEAPI_REF, "rhh": head})
    print(f"{len(imp.species)} species, staging written, sheet at {args.sheet}")
    return imp


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
