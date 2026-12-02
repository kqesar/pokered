#!/usr/bin/env python3
"""Regenerates the fixture of a save WRITTEN BY THE 7.0 RELEASE (fixtures/v4_gx70.sav + .rtc + .json; Batch 8 final
review M2).

The v3 fixture (v3_14480da6: 87 Pokémon, eggs, Day Care, bag, PC) is CONTINUEd by the 7.0 release ROM (its v3 -> v4
migration), saved with START > SAUVER, and the file is kept. The JSON holds the byte regions of the v3 fixture's list
plus the whole party and current box, read in WRAM with the 7.0 .sym right after that save: what the 7.0 player had.
The 7.0 build is the gx-7.0 tag made outside the repo (link_tools.ref70_dir: $GX_REF70_DIR, else
$GX_WORKDIR/old-gx-7.0); its release ROM must have the SHA1 of the ROM given to the players.

usage: GX_WORKDIR=/scratch python tools/gx/tests/save-compat/make_v4_70_save.py --regenerate
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402
import link_tools as L  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures"
SRC = "v3_14480da6"
NAME = "v4_gx70"
WHOLE = (("party (whole area)", "wPartyDataStart", "wPartyDataEnd"), ("current box (whole area)", "wBoxDataStart", "wBoxDataEnd"))


def regions(gx):
    out = []
    for r in json.loads((FIX / f"{SRC}.json").read_text())["regions"]:
        a = gx.addr(r["sym"])
        out.append({"name": r["name"], "sym": r["sym"], "bytes": [gx.mem(a + i) for i in range(len(r["bytes"]))]})
    for name, lo, hi in WHOLE:
        a = gx.addr(lo)
        out.append({"name": name, "sym": lo, "bytes": [gx.mem(a + i) for i in range(gx.addr(hi) - a)]})
    return out


def main():
    ref = L.ref70_dir()
    if ref is None:
        sys.exit("the gx-7.0 build cannot be had (tag missing, build failed or SHA1 not 7.0's)")
    tmp = Path(tempfile.mkdtemp(prefix="mk70_", dir=os.environ.get("GX_WORKDIR")))
    gx = GX("mk_v4_gx70", debug=False, rom_dir=ref, sav=FIX / f"{SRC}.sav", rtc=FIX / f"{SRC}.rtc", feature="save-compat")
    gx.encounters = False
    assert gx.continue_game(), "7.0: CONTINUE"
    assert gx.save_game(), "7.0: START > SAUVER"
    assert gx.r8("wGXSaveVersion") & 0x7F == 4, gx.r8("wGXSaveVersion")
    data = {"made_by": f"gx-7.0 release ROM, SHA1 {L.REF70_SHA1}, from fixtures/{SRC}.sav (CONTINUE, START > SAUVER)",
            "version": 4, "map": gx.cur_map(), "x": gx.r8("wXCoord"), "y": gx.r8("wYCoord"), "regions": regions(gx)}
    gx.stop_save(tmp / f"{NAME}.sav", tmp / f"{NAME}.rtc")
    gx.close()
    for ext in ("sav", "rtc"):
        shutil.copy(tmp / f"{NAME}.{ext}", FIX / f"{NAME}.{ext}")
    (FIX / f"{NAME}.json").write_text(json.dumps(data, indent=1) + "\n")
    print("written", FIX / f"{NAME}.sav", hashlib.sha1((FIX / f"{NAME}.sav").read_bytes()).hexdigest())
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    if "--regenerate" not in sys.argv:  # run_tests.sh runs every script of the folder
        sys.exit(print("SKIP fixture generator, not a test: pass --regenerate to rebuild fixtures/"))
    main()
