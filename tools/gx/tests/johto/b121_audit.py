"""Lot 12.1: the wCurMap audit as a static check (tools/gx/region_audit.py, docs/regions.md "The wCurMap audit").

  audit     every reader of wCurMap in the sources is converted (ld_kanto_map, a region table, a bank switch) or marked
            `region: ...` with its reason: 0 unmarked; at least the 82 readers of the plan's count
  checker   the checker itself: an unmarked read in a scratch tree fails it, a marked one, a macro use and a comment pass
  macro     ld_kanto_map clobbers the flags in the debug ROM (it is a call): no site may use the flags of an earlier
            instruction after it (the next instruction is not a conditional jump, return or carry arithmetic)
  release   the release ROM has the region code (Lot 16); the byte wLastBlackoutRegion sits where the unnamed
            byte did (wRivalStarter + 1, $d722). (A Kanto map id keeps its value: the save-compat tests b103b and b102)
"""
import pathlib
import re
import subprocess
import sys
import tempfile
import os

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import region_audit  # noqa: E402
from harness import REPO  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# ------------------------------------------------------------------------------------------------ audit
found = region_audit.scan(REPO)
bad = [f for f in found if f[3] is None]
files = {f[0] for f in found}
check("audit: every reader of wCurMap is converted or marked", not bad, [f"{r}:{n}" for r, n, _, _ in bad])
check("audit: the plan counted 82 readers in 36 files; the tree has at least that many", len(found) >= 82 and len(files) >= 36,
      (len(found), len(files)))
kinds = {k: sum(1 for f in found if f[3] == k) for k in ("aware", "Kanto id", "Kanto-only")}
check("audit: the three kinds are all used (a macro per Kanto id, a reason per aware site)", all(kinds.values()), kinds)
r = subprocess.run([sys.executable, str(REPO / "tools/gx/region_audit.py")], capture_output=True, text=True)
check("audit: the checker exits 0 on the tree", r.returncode == 0, r.stdout.strip())

# ------------------------------------------------------------------------------------------------ the checker
with tempfile.TemporaryDirectory(dir=os.environ.get("GX_WORKDIR")) as d:
    root = pathlib.Path(d)
    (root / "engine").mkdir()
    (root / "engine/a.asm").write_text("\tld a, [wCurMap]\n")
    r = subprocess.run([sys.executable, str(REPO / "tools/gx/region_audit.py"), "--root", d], capture_output=True, text=True)
    check("checker: an unmarked read fails (exit 1, the line is named)", r.returncode == 1 and "UNMARKED engine/a.asm:1" in r.stdout, r.stdout.strip())
    (root / "engine/a.asm").write_text("\tld a, [wCurMap] ; region: aware, a test\n; region: Kanto-only, above\n\tld a, [wCurMap]\n"
                                        "\tld_kanto_map\n; ld a, [wCurMap] in a comment\n\tld a, [wCurMapWidth]\n")
    r = subprocess.run([sys.executable, str(REPO / "tools/gx/region_audit.py"), "--root", d], capture_output=True, text=True)
    check("checker: a tag in the line or in the comment above, a macro use, a comment and wCurMapWidth all pass",
          r.returncode == 0 and "3 readers" in r.stdout, r.stdout.strip())

# ------------------------------------------------------------------------------------------------ macro
FLAG_USERS = re.compile(r"^\s*(jr|jp|ret|call)\s+(n?[zc])\b|^\s*(adc|sbc|rla|rra|rl|rr|daa)\b")
bad = []
for rel, n, text, kind in found:
    if text.startswith("ld_kanto_map"):
        lines = (REPO / rel).read_text().split("\n")
        nxt = next(ln for ln in lines[n:] if ln.strip() and not ln.strip().startswith(";"))
        if FLAG_USERS.match(nxt):
            bad.append((str(rel), n, nxt.strip()))
check("macro: no site uses flags that the call to GetKantoMap would have clobbered", not bad, bad)

# ------------------------------------------------------------------------------------------------ release
sym = (REPO / "pokered.sym").read_text()
dbg = (REPO / "pokered_debug.sym").read_text()
names = ("GetKantoMap", "GetR1MapAttr", "GetR1Environment", "Region1MapAttributes", "Region1FlyWarpDataPtr", "RegionFlyWarpCopy",
         "GetTownMapPlace")
check("release: all the region helpers are in the release ROM (Lot 16: Johto is released)", all(re.search(rf"\b{n}\b", sym) for n in names),
      [n for n in names if not re.search(rf"\b{n}\b", sym)])
check("debug: all of them are in the debug ROM", all(re.search(rf"\b{n}\b", dbg) for n in names),
      [n for n in names if not re.search(rf"\b{n}\b", dbg)])


def addr(text, name):
    m = re.search(rf"^[0-9a-f]+:([0-9a-f]+) {name}$", text, re.M)
    return int(m[1], 16)


for label, text in (("release", sym), ("debug", dbg)):
    check(f"{label}: wLastBlackoutRegion is the byte after wRivalStarter (the unnamed byte, $d722 in the v6 plan)",
          addr(text, "wLastBlackoutRegion") == addr(text, "wRivalStarter") + 1 == 0xD722 and addr(text, "wPlayerStarter") == 0xD723,
          hex(addr(text, "wLastBlackoutRegion")))

sys.exit(0 if ok else 1)
