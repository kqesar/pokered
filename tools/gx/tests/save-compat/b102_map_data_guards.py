"""B10.2 follow-up (C1 review): static guards on the map data a save depends on, against the last release (the gx-9.0 tag).

A save keeps the map id, the script step of the map, the toggleable objects and, until the first load by a newer
build, ROM addresses (engine/overworld/saved_map.asm, docs/save-v5.md "ROM-derived fields refreshed on load").
What the loader cannot repair, the data must not change; this test fails the day a lot does:

  1. the map ids of 9.0 are the same (same names, same values): a save names its map by id;
  2. a map whose size changed since 9.0 has a warp (the loader sends such a player to warp 1; without a warp it would
     send the player to the last heal point instead, which is fine for a bug, not for a design);
  3. no map script table is shorter than in 9.0: a saved script step is an index into it (the loader keeps it as is).

Pure Python, no emulator. Skips (exit 0, says so) when the gx-9.0 tag is not in the repository."""
import re
import subprocess
import sys
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[4]
TAG = "gx-9.0"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True).stdout


if subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{TAG}^{{commit}}"], capture_output=True).returncode:
    print(f"SKIP: the {TAG} tag is not in this repository")
    sys.exit(0)


def old(path):
    return git("show", f"{TAG}:{path}")


def new(path):
    return (REPO / path).read_text()


def maps(text):
    """{name: (id, width, height)} from constants/map_constants.asm (map_const: ids follow each other)."""
    out, i = {}, 0
    for m in re.finditer(r"^\s*map_const\s+(\w+),\s*(\d+),\s*(\d+)", text, re.M):
        out[m[1]] = (i, int(m[2]), int(m[3]))
        i += 1
    return out


def warps(name, read):
    """Number of warps of a map's object file (data/maps/objects/<Name>.asm), by the map constant's CamelCase name."""
    return len(re.findall(r"^\s*warp_event\s", read(f"data/maps/objects/{name}.asm"), re.M))


m_old, m_new = maps(old("constants/map_constants.asm")), maps(new("constants/map_constants.asm"))
check("1: the map ids of 9.0 are unchanged", all(m_new.get(k, (None,))[0] == v[0] for k, v in m_old.items()),
      [k for k, v in m_old.items() if m_new.get(k, (None,))[0] != v[0]][:5])

# the object file of a map: from its header (map_header Name, CONST, ...)
objs = {}
for f in (REPO / "data/maps/headers").glob("*.asm"):
    m = re.search(r"map_header\s+(\w+),\s*(\w+),", f.read_text())
    objs[m[2]] = m[1]
resized = [k for k, v in m_old.items() if k in m_new and m_new[k][1:] != v[1:]]
bare = [k for k in resized if k in objs and warps(objs[k], new) == 0]
check("2: every map whose size changed since 9.0 has a warp", not bare, f"resized: {resized}, without warps: {bare}")


def tables(read, files):
    """{(file, table label): number of entries} for every def_script_pointers table."""
    out = {}
    for f in files:
        label = None
        lines = read(f).splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"(\w+):", line)
            if m:
                label = m[1]
            if line.strip() == "def_script_pointers":
                n = 0
                for nxt in lines[i + 1:]:
                    if not re.match(r"\s*dw_const\s", nxt):
                        break
                    n += 1
                out[(f, label)] = n
    return out


files = [f for f in git("ls-tree", "-r", "--name-only", TAG, "scripts/").split() if f.endswith(".asm")]
t_old = tables(old, files)
t_new = tables(new, [f for f in files if (REPO / f).exists()])
short = [(k, t_old[k], t_new.get(k)) for k in t_old if t_new.get(k, 0) < t_old[k]]
check(f"3: no map script table is shorter than in 9.0 ({len(t_old)} tables)", not short, short[:5])

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
