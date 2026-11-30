#!/usr/bin/env python3
"""Regenerates the fixture of the DELIVERED Batch 5 build (fixtures/v2_ee879cef.sav + .rtc + .json).

Commit ee879cef is the build given to the players on 2026-11-17 (its release ROM has the SHA1
DELIVERED_SHA1 of delivered_upgrade.py; asserted here after the rebuild). It is a save version 2 build
like 205ed4d4 (make_v2_save.py) with the same party, box, bag, money, badges and Day Care
content, so this script only reuses make_v2_save.main() on another commit: the old build is
rebuilt outside the repo ($GX_OLD_ROMS, default $GX_WORKDIR/old-ee879cef), the state is written
by its debug ROM, then saved again by its release ROM (CONTINUE, one step, START > SAUVER).

usage: GX_WORKDIR=/scratch python tools/gx/tests/save-compat/make_delivered_save.py --regenerate
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_v2_save as m  # noqa: E402

m.COMMIT = "ee879cef"
m.RELEASE_SHA1 = "09f1ac171b322317cc697fe1655172e18f3e7ef7"
m.OLD = Path(os.environ.get("GX_OLD_ROMS") or m.WORK / f"old-{m.COMMIT}")

if __name__ == "__main__":
    if "--regenerate" not in sys.argv:  # run_tests.sh runs every script of the folder
        sys.exit(print("SKIP fixture generator, not a test: pass --regenerate to rebuild fixtures/"))
    m.FIXTURES.mkdir(parents=True, exist_ok=True)
    m.main()
