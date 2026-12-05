"""Lot 12.2b: Kanto is untouched by the field effects of region 1 (docs/johto-field-moves.md).
Needs a checkout of the commit before 12.2b built with `make pokered.gbc pokered_debug.gbc` ($GX_BASE_ROM_DIR, default
/var/tmp/gx/122b-base; skipped without it). Everything 12.2b added is under IF DEF(_DEBUG) or gated on region 1, so:
  - (until Lot 15d the release ROM was byte-identical to the base's; Lot 16 put Johto in it: b15d_release_parity checks what it holds instead)
  - the debug ROM's Kanto session (Pallet Town walked at 30 and 60 fps, a sign's text box, the START menu, Red's house) is pixel-for-pixel
    the base's, by running b122_kanto_parity against the same base build;
  - the Kanto party menu has no CASCADE / SIPHON entry for a Pokemon that knows WATERFALL or WHIRLPOOL (b122b_waterfall, b122b_whirlpool)."""
import hashlib
import os
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO  # noqa: E402

BASE = pathlib.Path(os.environ.get("GX_BASE_ROM_DIR", "/var/tmp/gx/122b-base"))
if not (BASE / "pokered.gbc").exists() or not (BASE / "pokered_debug.gbc").exists():
    print(f"SKIP: no base build at {BASE} (GX_BASE_ROM_DIR)")
    sys.exit(0)

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


env = dict(os.environ, GX_BASE_ROM_DIR=str(BASE))
r = subprocess.run([sys.executable, str(REPO / "tools/gx/tests/johto/b122_kanto_parity.py")], env=env, capture_output=True, text=True)
fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL")]
check("b122_kanto_parity against the base: no difference", r.returncode == 0 and not fails, "; ".join(fails[:3]) or r.stdout.strip().splitlines()[-1])

print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
