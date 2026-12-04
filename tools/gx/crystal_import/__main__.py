"""python3 -m crystal_import [--pokecrystal ~/wd/pokecrystal] [--out <repo>]   (run from tools/gx/)

Rewrites gfx/tilesets/johto/ and maps/johto/ and prints the per-map report. The sources are committed: the
build never runs this.
"""
import argparse
import sys
from pathlib import Path

import json

from .allmaps import survey
from .crystal import Crystal
from .emit import write_job, write_manifest
from .jobs import JOBS, VARIANTS
from .subset import MAX_TILES, build_subset

REPO = Path(__file__).resolve().parents[3]


def run(crystal, out):
    gfx, maps = out / "gfx/tilesets/johto", out / "maps/johto"
    gfx.mkdir(parents=True, exist_ok=True)
    maps.mkdir(parents=True, exist_ok=True)
    reports, subsets = {}, {}
    for job in JOBS:
        sub = build_subset(crystal, job)
        roof_pair = sum(crystal.roof_colors(job.roof_group), ()) if job.roof_group else None  # day pair, then night pair
        reports[job.name] = write_job(crystal, sub, gfx, maps, roof_pair)
        subsets[job.name] = sub
    variants = {}
    for job in VARIANTS:
        r = build_subset(crystal, job).report
        variants[job.name] = {k: r[k] for k in ("blocks_used", "graphics", "tiles", "tiles_over_budget")}
        if "tiles_without_scripted" in r:
            variants[job.name]["tiles_without_scripted"] = r["tiles_without_scripted"]
        variants[job.name]["hard_conflicts"] = len(r["conflicts_hard"])
    write_manifest(maps / "manifest.json", {"subsets": reports, "variants": variants,
                                            "tile_budget": MAX_TILES})
    all_maps = survey(crystal)
    (maps / "all_maps_report.json").write_text(json.dumps(all_maps, indent=1, sort_keys=True) + "\n")
    return reports, variants


def print_report(reports, variants, file=sys.stdout):
    for r in reports.values():
        b = r["bytes"]
        print(f"{r['subset']:18} {r['tileset']:14} blocks {r['blocks_used']:3} -> {r['blocks_after_merge']:3}  "
              f"tiles {r['tiles']:2}/{MAX_TILES} (over {r['tiles_over_budget']}, +{r['duplicated_for_collision']} "
              f"for collision, {r['tiles_with_gaps']} gaps)  hard conflicts {len(r['conflicts_hard'])}  "
              f"soft {len(r['conflicts_soft'])}  bytes {b['total']}", file=file)
        for mname, m in r["maps"].items():
            print(f"    map {mname}: {m['width']}x{m['height']} blocks, border ${m['border_block']:02x}, "
                  f"{m['bytes']} B + {sum(e['bytes'] for e in m['edges'])} B edges", file=file)
    for name, v in variants.items():
        print(f"variant {name}: {v}", file=file)
    for r in reports.values():
        for w in r["warnings"]:
            print(f"WARNING {r['subset']}: {w}", file=file)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pokecrystal", default="~/wd/pokecrystal")
    ap.add_argument("--out", default=str(REPO))
    args = ap.parse_args()
    reports, variants = run(Crystal(args.pokecrystal), Path(args.out))
    print_report(reports, variants)


if __name__ == "__main__":
    main()
