#!/usr/bin/env python3
"""B5.2: import the official French text of einstein95/pokered-fr.

The French repo is a snapshot of pret/pokered (commit fbcf7d0e, "Repair Iwata Asks URL")
with the French text and a few engine tweaks. The import is a 3-way merge per file:
    base   = pret/pokered at fbcf7d0e      (the English the French team started from)
    theirs = pokered-fr                    (base + French)
    ours   = this repo                     (GX on top of a later pret)
so the French changes land wherever GX did not touch the same lines; conflicts are
resolved by hand (GX removals kept, pret-version noise dropped). The name tables are
aligned by difflib instead (GX inserts species, moves and items in them).

    import_fr.py merge  <pokered-fr clone>      3-way merge of every text / engine file
    import_fr.py names  <pokered-fr clone>      species / move / item names
    import_fr.py todo   <out file>              GX strings still in English

Run once, the result is committed (this script documents how)."""
import collections, difflib, os, re, subprocess, sys
from pathlib import Path

BASE = "fbcf7d0e"          # pret/pokered, the French snapshot's ancestor
MB = "af519899"            # merge base of this repo with pret/master (start of GX)
ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = ("audio", "vc", "gfx", "macros", "ram")        # not text, or save layout


def git_show(rev, path):
    r = subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True, text=True, cwd=ROOT)
    return r.stdout if r.returncode == 0 else None


def merge(fr):
    """git merge-file per file; prints the files with conflicts (resolve by hand)."""
    for f in subprocess.run(["git", "ls-files"], capture_output=True, text=True, cwd=fr).stdout.split():
        if not f.endswith(".asm") or f.split("/")[0] in SKIP_DIRS:
            continue
        base, ours = git_show(BASE, f), ROOT / f
        theirs = Path(fr) / f
        if base is None or not ours.exists() or base == theirs.read_text(encoding="utf-8"):
            continue
        tmp = ROOT / (f + ".base")
        tmp.write_text(base, encoding="utf-8")
        rc = subprocess.run(["git", "merge-file", "-L", "ours", "-L", "base", "-L", "theirs",
                             str(ours), str(tmp), str(theirs)], cwd=ROOT).returncode
        tmp.unlink()
        if rc:
            print("conflict:", f)
    # GX removed the Virtual Console patches: drop the vc_hook lines the merge brought in
    subprocess.run("git diff --name-only | xargs sed -i '/^\\s*vc_hook\\b/d'", shell=True, cwd=ROOT)


NAME_TABLES = (("data/moves/names.asm", "li", "li"), ("data/items/names.asm", "li", "li"),
               ("data/pokemon/names.asm", "db|dname", "dname"))


def entries(text, kinds):
    out = []
    for i, line in enumerate(text.split("\n")):
        m = re.match(r'\s*(?:%s)\s+"((?:[^"\\]|\\.)*)"' % kinds, line)
        if m:
            out.append((i, m.group(1).rstrip("@")))
    return out


def names(fr):
    """French names for every entry GX did not add; the others stay English (B5.3)."""
    for path, kinds, out in NAME_TABLES:
        ours = (ROOT / path).read_text(encoding="utf-8")
        eo, eb = entries(ours, kinds), entries(git_show(BASE, path), kinds)
        ef = entries((Path(fr) / path).read_text(encoding="utf-8"), kinds)
        assert len(eb) == len(ef)
        new = {}
        sm = difflib.SequenceMatcher(None, [s for _, s in eb], [s for _, s in eo], autojunk=False)
        for tag, i1, i2, j1, _ in sm.get_opcodes():
            if tag == "equal":
                for k in range(i2 - i1):
                    new[j1 + k] = ef[i1 + k][1]
        lines = ours.split("\n")
        for j, (i, s) in enumerate(eo):
            lines[i] = re.sub(r'(db|li|dname)\s+"[^"]*"', lambda m: f'{out} "{new.get(j, s)}"', lines[i], count=1)
        (ROOT / path).write_text("\n".join(lines), encoding="utf-8")


def todo(out_file):
    """Lines GX added (diff against the merge base) that are still in the tree and hold
    a string: they were not in the French repo, B5.3 translates them."""
    diff = subprocess.run(["git", "diff", "-U0", "--no-color", MB, "HEAD", "--", "text/*.asm", "data/*.asm", "engine/*.asm",
                           "home/*.asm", "scripts/*.asm", "color/*.asm", ":!data/pokemon/base_stats*"],
                          capture_output=True, text=True, cwd=ROOT).stdout
    gx, cur = collections.defaultdict(set), None
    for line in diff.split("\n"):
        if line.startswith("+++ b/"):
            cur = line[6:]
        elif line.startswith("+") and not line.startswith("+++") and cur:
            gx[cur].add(line[1:].strip())
    rows = []
    for f in sorted(gx):
        label = ""
        for i, line in enumerate((ROOT / f).read_text(encoding="utf-8").split("\n"), 1):
            m = re.match(r"^([A-Za-z_][\w.@#]*)::?", line)
            label = m.group(1) if m else label
            s = line.strip()
            strings = re.findall(r'"([^"]*)"', s.split(";")[0])
            if s in gx[f] and "INCBIN" not in s and any(re.search(r"[A-Za-z]{2}", re.sub(r"<[^>]*>", "", x)) for x in strings):
                rows.append(f"{f}:{i}\t{label}\t{s}")
    Path(out_file).write_text("\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    {"merge": merge, "names": names, "todo": todo}[cmd](arg)
