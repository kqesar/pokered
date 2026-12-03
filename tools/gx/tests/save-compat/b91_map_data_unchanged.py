"""9.0.1 hotfix: no map data differs from the 9.0 release (the gx-9.0 tag).

The 9.0.1 loader (engine/overworld/saved_map.asm) reloads every ROM-derived field of the map from the ROM, and the files 9.0
wrote hold the 9.0 values. If no map header, object file, block file, script, map text or map constant changes, a 9.0 file
is the ROM's own for its map ("nothing moved"), a 9.0.1 file loads in 9.0 as before, and the 9.0.1 diff to 9.0 stays the C1 fix.
Pure Python (git). Skips (exit 0, says so) when the tag is not in the repository."""
import subprocess
import sys
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[4]
TAG = "gx-9.0"
PATHS = ["data/maps", "maps", "scripts", "text", "constants/map_constants.asm", "constants/tileset_constants.asm",
         "data/tilesets", "gfx/blocksets"]

if subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{TAG}^{{commit}}"], capture_output=True).returncode:
    print(f"SKIP: the {TAG} tag is not in this repository")
    sys.exit(0)
ok = True
for path in PATHS:
    changed = subprocess.run(["git", "-C", str(REPO), "diff", "--name-only", TAG, "--", path], capture_output=True,
                             text=True, check=True).stdout.split()
    print(f"OK   {path}: identical to {TAG}" if not changed else f"FAIL {path}: {changed[:5]}")
    ok &= not changed
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
