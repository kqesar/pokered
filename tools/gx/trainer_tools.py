"""Lot 11.2 helpers for the trainer tests: a build of the commit that 11.2 started from (the "base"), the number of
parties of each class in an old or a new parties.asm, and a dump of what ReadTrainer builds. The parity test
(tests/trainers/b112_parity.py) runs the dump on the base ROM and on the current one and compares the bytes."""
import os
import re
import shutil
import sys
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
# The 11.1-era tree 11.2 was cut from: the merge of 11.0 and P1 on top of 10.0.
BASE_REV = "f6854775"
OLD_OPP_ID_OFFSET = 200
CACHE = Path(os.environ.get("GX_PARITY_CACHE") or "/var/tmp/gx-parity-cache")


def build_base(rev=BASE_REV):
    """The tree of `rev` built (both ROMs, kept in a cache dir); returns the dir. $GX_PARITY_BASE_DIR points to a
    tree that is already built."""
    pre = os.environ.get("GX_PARITY_BASE_DIR")
    if pre:
        return Path(pre)
    dest = CACHE / rev
    if (dest / "pokered_debug.gbc").exists() and (dest / "pokered_debug.sym").exists():
        return dest
    tmp = CACHE / f"{rev}.partial"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    tar = subprocess.run(["git", "archive", rev], cwd=REPO, check=True, capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", str(tmp)], input=tar, check=True)
    jobs = os.environ.get("GX_JOBS", "4")
    subprocess.run(["make", f"-j{jobs}", "pokered_debug.gbc", "pokered.gbc"], cwd=tmp, check=True, capture_output=True)
    shutil.rmtree(dest, ignore_errors=True)
    tmp.rename(dest)
    return dest


def old_source(rev=BASE_REV):
    return subprocess.run(["git", "show", f"{rev}:data/trainers/parties.asm"], cwd=REPO, check=True,
                          capture_output=True, text=True).stdout


def party_counts(text, new):
    """[(class label, number of parties)] in the order of TrainerDataPointers, for the old format
    (`db ..., 0` lines) or the 11.2 one (trainer_party / party_flat lines)."""
    classes = re.findall(r"^\tdw (\w+)Data$", text, re.M)
    counts = {}
    cur = None
    pat = r"^\t(?:trainer_party|party_flat)\b" if new else r"^\tdb\b"
    for line in text.split("\n"):
        m = re.match(r"^(\w+)Data:$", line)
        if m:
            cur = m.group(1)
            counts[cur] = 0
        elif cur and re.match(pat, line):
            counts[cur] += 1
    return [(c, counts[c]) for c in classes]


def old_special_classes(text):
    """The classes (labels) that have a party in the old "$FF" format."""
    out = []
    cur = None
    for line in text.split("\n"):
        m = re.match(r"^(\w+)Data:$", line)
        if m:
            cur = m.group(1)
        elif cur and re.match(r"^\tdb \$FF", line, re.I) and cur not in out:
            out.append(cur)
    return out


def dump_party(g, new, cls, no, lone=0, starter=0, hard=False):
    """What ReadTrainer builds for class `cls` (an id), party `no`: the enemy party count and species, every
    struct and nickname of it, the prize money and the last level. `new`: the 11.2 ROM (wTrainerClass) or the base
    (wCurOpponent = the class + OPP_ID_OFFSET)."""
    offset = 0 if new else OLD_OPP_ID_OFFSET  # a fact of the base tree (g.const would read the current sources: cwd first)

    def start():
        g.w8("wLinkState", 0)
        g.w8("wTrainerNo", no)
        g.w8("wLoneAttackNo", lone)
        g.w8("wRivalStarter", starter)
        g.w8("wGameSettings", 1 if hard else 0)
        g.w8("wTrainerBaseMoney", 0x00)
        g.w8("wTrainerBaseMoney", 0x10, 1)
        if new:
            g.w8("wTrainerClass", cls)
        else:
            g.w8("wCurOpponent", cls + offset)

    g.call("ReadTrainer", on_start=start, on_return=lambda: g.w8("wCurOpponent", 0))
    n = g.r8("wEnemyPartyCount")
    out = bytearray([n])
    out += bytes(g.r8("wEnemyPartySpecies", i) for i in range(7))
    base = g.addr("wEnemyMon1")
    out += bytes(g.mem(base + i) for i in range(n * 44))
    nick = g.addr("wEnemyMonNicks")
    out += bytes(g.mem(nick + i) for i in range(n * 11))
    out += bytes(g.r8("wAmountMoneyWon", i) for i in range(3))
    out.append(g.r8("wCurEnemyLevel"))
    return bytes(out)


def parse_parties(text):
    """The parties of a 11.2 data/trainers/parties.asm: [dict(label, cls, no, flags, mons)], in order. `cls` is the
    class constant name, `flags` the set of PARTY_* names, a mon is dict(level, species, item, nature, moves) with the
    optional fields as the source writes them (None when the party has none)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from convert_trainer_parties import CLASS_FIX
    out = []
    label = None
    no = 0
    cur = None
    for line in text.split("\n"):
        line = line.split(";")[0].rstrip()
        m = re.match(r"^(\w+)Data:$", line)
        if m:
            label, no = m.group(1), 0
            continue
        if label is None:
            continue
        m = re.match(r"^\ttrainer_party (.+)$", line)
        if m:
            no += 1
            cur = dict(label=label, cls=CLASS_FIX[label], no=no, flags={f.strip() for f in m.group(1).split("|")}, mons=[])
            out.append(cur)
            continue
        m = re.match(r"^\tparty_flat (.+)$", line)
        if m:
            no += 1
            args = [a.strip() for a in m.group(1).split(",")]
            out.append(dict(label=label, cls=CLASS_FIX[label], no=no, flags=set(),
                            mons=[dict(level=int(args[0]), species=sp, item=None, nature=None, moves=None) for sp in args[1:]]))
            continue
        m = re.match(r"^\tparty_mon (.+)$", line)
        if m:
            a = [x.strip() for x in m.group(1).split(",")]
            mon = dict(level=int(a[0]), species=a[1], item=None, nature=None, moves=None)
            rest = a[2:]
            if "PARTY_ITEM" in cur["flags"]:
                mon["item"], rest = rest[0], rest[1:]
            if "PARTY_NATURE" in cur["flags"]:
                mon["nature"], rest = rest[0], rest[1:]
            if "PARTY_MOVES" in cur["flags"]:
                mon["moves"], rest = rest[:4], rest[4:]
            assert not rest, line
            cur["mons"].append(mon)
    return out
