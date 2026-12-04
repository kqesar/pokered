#!/usr/bin/env python3
"""Unreferenced labels: global labels of the build that no source names, with their size in ROM.

Reads the release `.sym` (every label the link kept; the debug `.sym` next to it tells debug-only code apart) and
`.map` (section ends, for the sizes), and tokenizes every `.asm` / `.inc` file of the repository and the Python of
`tools/gx/` (the tests reach routines by name). A label's size runs to the next global label (its local labels are
its own). A label is:

- **referenced** when its name appears anywhere but before the colon of its own definition, or when the code above
  it runs into it (an instruction that is not an unconditional `ret` / `jp` / `jr`);
- **tests only** when only `tools/gx/*.py` names it (a test entry point: kept, not a candidate);
- **built** when a macro or an interpolation can make its name: it is never written out in full (`\\1_Blocks::`,
  struct fields), or it is a prefix written before `{` / `\\1` (`ToggleData_{...}`) or a suffix written after
  `}` / `\\1` (`\\1_Blocks`) around a rest that the sources name (`PalletTown` of `PalletTown_Blocks`). The tool
  cannot tell whether such a name is used: not a candidate;
- **allowed** when it matches `tools/gx/unreferenced_allowlist.txt` (one regex per line, a `#` reason after it):
  entry points the hardware or the linker reaches (vectors, the header), tables reached by pointer arithmetic;
- otherwise a **candidate**: defined, and never named again. Dead code or data to reclaim, or a missing reference.

Then reachability: from the roots (allowed, tests only, built, and every name written outside any label: a macro
body, a constant, the top of an included file), follow "label X names label Y" (a name under X's code or data, or
X running into Y). A referenced label that no root reaches is **reached** (dead with the dead labels that name it,
cycles included: the channels of a song nobody plays); one that only debug-only code reaches is **debug only**
(kept). A dead label that starts at the same address as a live one is an **alias** (its bytes are live). An
`assert` names a label without using it. RAM labels have no size: a RAM label can share its bytes with a live one.

`make check` prints a two-line summary; `--list` prints every candidate and reached label with its file and size.
The report never fails the build. An allowlist line that matches no label is reported as stale. Known blind spots:
a label reached only by a computed address (a table indexed from another label: allowlist it), and code that a
macro unknown to `falls_through` runs into the next label.

Usage: unreferenced_labels.py [--list] [--sym FILE] [--map FILE]
See docs/tooling.md.
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALLOWLIST = ROOT / "tools/gx/unreferenced_allowlist.txt"
IDENT = re.compile(r"[A-Za-z_][\w#@]*")
DEFINE = re.compile(r"\s*([A-Za-z_][\w#@]*)(::?)")
SKIP_DIRS = {".claude", ".git", "node_modules", "__pycache__"}


def strip_comment(line):
    out, quote = [], False
    for ch in line:
        if ch == '"':
            quote = not quote
        elif ch == ";" and not quote:
            break
        out.append(ch)
    return "".join(out)


def source_files(root):
    for path in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts) or not path.is_file():
            continue
        if path.suffix in (".asm", ".inc"):
            yield path, "asm"
        elif path.suffix == ".py" and path.relative_to(root).parts[:2] == ("tools", "gx"):
            yield path, "py"


MNEMONICS = set("""ld ldh ldi ldd push pop add adc sub sbc and or xor cp inc dec daa cpl ccf scf nop halt stop di ei
rlca rla rrca rra rlc rl rrc rr sla sra srl swap bit set res jp jr call ret reti rst""".split())
CODE_MACROS = {"callfar", "farcall", "callab", "callba", "homecall", "homecall_sf", "predef", "gxhook", "lb",
               "ldpal", "tx_pre", "tx_pre_id", "jpfar_cond"}
TERMINAL_MACROS = {"jpfar", "farjp", "predef_jump", "jumptable", "tx_pre_jump"}


def falls_through(line, before, audio=False):
    """Whether execution can run past `line` into the next label: code that is not an unconditional ret / jp / jr.
    A line with no statement keeps the previous answer; data and unknown macros stop it (a table runs into its
    next label by address, not by execution). In an audio stream (`audio`: the music, sound effect and cry data of
    crysaudio/) the sound engine reads on until `sound_ret`, `sound_jump` or an endless `sound_loop 0, ...`."""
    words = line.split(None, 1)
    while words and words[0].startswith(".") and words[0].endswith(":"):     # a local label first
        words = words[1].split(None, 1) if len(words) > 1 else []
    if not words:
        return before
    head, ops = words[0].lower(), (words[1] if len(words) > 1 else "").strip()
    if audio:
        return head not in ("sound_ret", "sound_jump") and not (head == "sound_loop" and ops.split(",")[0] == "0")
    if head in ("ret", "reti"):
        return bool(ops)                 # `ret z` may fall through, `ret` never
    if head in ("jp", "jr"):
        return "," in ops                # `jp nz, X` may fall through, `jp X` / `jp hl` never
    if head in TERMINAL_MACROS:
        return False
    return head in MNEMONICS or head in CODE_MACROS


class Scan:
    """Token counts of the sources. `asm[name]`: occurrences outside its own definition; `py[name]`: in tools/gx
    Python; `defs[name]`: its definition lines; `refs[name]`: the global label under which each occurrence sits
    (None outside any label: a constant, a macro body, the top of a file); `prefixes` / `suffixes`: the pieces
    that macro text glues to an argument or an interpolation."""

    def __init__(self, root):
        self.asm, self.py, self.defs = Counter(), Counter(), defaultdict(list)
        self.refs = defaultdict(Counter)
        self.prefixes, self.suffixes = set(), set()
        for path, kind in source_files(root):
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                text = path.read_text(encoding="latin-1")
            if kind == "py":
                self.py.update(IDENT.findall(text))
            else:
                self.read_asm(path.relative_to(root), text)

    def read_asm(self, rel, text):
        owner, falls = None, False
        audio = rel.parts[0] == "crysaudio" and rel.name != "engine.asm"
        for no, raw in enumerate(text.splitlines(), 1):
            line = strip_comment(raw)
            head = line.split(None, 1)[0] if line.split() else ""
            if head.upper() in ("MACRO", "SECTION", "ENDM", "ENDSECTION"):
                owner, falls = None, False   # a macro body or a new section belongs to no label
            if head.upper() in ("ASSERT", "STATIC_ASSERT"):
                continue                     # a link-time check names a label without using it
            m = DEFINE.match(line)
            if m and not line.lstrip().startswith(("DEF ", "def ", "MACRO", "SECTION")):
                name = m.group(1)
                self.defs[name].append(f"{rel}:{no}")
                if falls and owner is not None and owner != name:
                    self.asm[name] += 1      # the code above runs into this label: the label above reaches it
                    self.refs[name][owner] += 1
                owner = name
                line = line[m.end():]
            falls = falls_through(line, falls, audio)
            for t in IDENT.finditer(line):
                name, end, start = t.group(0), t.end(), t.start()
                self.asm[name] += 1
                self.refs[name][owner] += 1
                if line[end:end + 1] in ("{", "\\"):
                    self.prefixes.add(name)
                if (start and line[start - 1] == "}") or re.search(r"\\(\d|@|<[^>]*>)$", line[:start]):
                    self.suffixes.add(name)


def parse_sym(path):
    labels = []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"([0-9a-fA-F]{2}):([0-9a-fA-F]{4}) (\S+)", line)
        if m:
            labels.append((int(m.group(1), 16), int(m.group(2), 16), m.group(3)))
    return labels


def section_ends(mapfile):
    """{(bank, start): end} of the ROM sections."""
    ends, bank = {}, None
    for line in open(mapfile, encoding="utf-8"):
        m = re.match(r"(ROM0|ROMX) bank #(\d+):", line)
        if m:
            bank = int(m.group(2))
            continue
        if re.match(r"(WRAM|SRAM|HRAM|VRAM|OAM)", line):
            bank = None
        m = re.match(r"\tSECTION: \$([0-9a-f]+)(?:-\$([0-9a-f]+))?", line)
        if m and bank is not None:
            ends[(bank, int(m.group(1), 16))] = int(m.group(2) or m.group(1), 16)
    return ends


def label_sizes(labels, ends):
    """{name: bytes up to the next global label of the bank or the end of its section} for ROM labels."""
    rom = sorted((b, a, n) for b, a, n in labels if a < 0x8000 and "." not in n)  # locals belong to their label
    starts = defaultdict(list)
    for (b, s), e in ends.items():
        starts[b].append((s, e))
    sizes = {}
    for i, (b, a, n) in enumerate(rom):
        end = next((e for s, e in starts[b] if s <= a <= e), a)
        nxt = rom[i + 1][1] if i + 1 < len(rom) and rom[i + 1][0] == b else end + 1
        sizes[n] = max(min(nxt, end + 1) - a, 0)
    return sizes


def built(name, asm, prefixes, suffixes):
    """True when macro text can make `name`: prefix + rest, rest + suffix, or prefix + middle + suffix, where the
    rest or the middle is a name the sources write (a macro argument). One-character pieces are ignored."""
    pre = [p for p in prefixes if len(p) > 1 and name.startswith(p)]
    suf = [s for s in suffixes if len(s) > 1 and name.endswith(s)]
    if any(asm[name[len(p):]] for p in pre) or any(asm[name[:-len(s)]] for s in suf):
        return True
    return any(len(p) + len(s) < len(name) and asm[name[len(p):-len(s)]] for p in pre for s in suf)


def load_allowlist(path):
    rules = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            rule = line.split("#", 1)[0].strip()
            if rule:
                rules.append(re.compile(rule))
    return rules


def classify(root=ROOT, symfile=None, mapfile=None, allowlist=ALLOWLIST, debug_symfile=None):
    """({kind: [label record]}, stale allowlist lines). Kinds: referenced, allowed, tests only, built, candidate;
    then reachability from the roots (allowed, tests only, built, and every name written outside a label): a
    referenced label no root reaches is "reached" (dead: named only by dead code, cycles included), one that only
    debug-only code reaches is "debug only", and a dead label at the address of a live one is an "alias"."""
    symfile = Path(symfile or root / "pokered.sym")
    mapfile = Path(mapfile or root / "pokered.map")
    debug_symfile = Path(debug_symfile or symfile.with_name(symfile.stem + "_debug.sym"))
    labels = parse_sym(symfile)
    debug = {n for _, _, n in parse_sym(debug_symfile)} if debug_symfile.exists() else set()
    sizes = label_sizes(labels, section_ends(mapfile))
    s = Scan(root)
    rules = load_allowlist(Path(allowlist))
    used_rules = set()
    kinds, records, group = {}, {}, defaultdict(list)
    for bank, addr, name in labels:
        if "." in name or name.startswith("@") or name in records:
            continue
        ram = addr >= 0x8000
        if s.asm[name]:
            kind = "referenced"
        elif any(r.fullmatch(name) and not used_rules.add(r.pattern) for r in rules):
            kind = "allowed"
        elif s.py[name]:
            kind = "tests only"
        elif not s.defs.get(name) or built(name, s.asm, s.prefixes, s.suffixes):
            kind = "built"
        else:
            kind = "candidate"
        kinds[name] = kind
        records[name] = {"name": name, "bank": bank, "addr": addr, "ram": ram, "size": sizes.get(name, 0),
                         "where": (s.defs.get(name) or ["?"])[0]}
        group[(bank, addr)].append(name)
    edges = defaultdict(set)              # owner -> the labels named under it
    for name, owners in s.refs.items():
        if name in records:
            for o in owners:
                edges[o].add(name)

    def spread(seeds, seen):
        """Every release label reachable from `seeds` (the labels at one address share their code)."""
        todo = list(seeds)
        while todo:
            x = todo.pop()
            if x in records:
                r = records[x]
                for y in group[(r["bank"], r["addr"])]:
                    if y not in seen:
                        seen.add(y)
                        todo.append(y)
            for z in edges[x]:
                if z not in seen:
                    seen.add(z)
                    todo.append(z)
        return seen

    roots = {n for n, k in kinds.items() if k in ("allowed", "tests only", "built") or s.py[n]}
    roots |= edges[None]                  # named outside any label: a macro body, a constant, the top of a file
    live = spread(roots, set(roots))
    debug_owners = {o for o in edges if o is not None and o not in records and o in debug}
    debug_live = spread(debug_owners, set(debug_owners)) - live
    for name, kind in kinds.items():
        if name in live:
            if kind == "candidate":
                kinds[name] = "alias"     # a live label at the same address keeps the bytes
        elif name in debug_live:
            kinds[name] = "debug only"
        elif kind == "referenced":
            kinds[name] = "reached"       # named only under dead labels: dead with them (cycles included)
    out = defaultdict(list)
    for name, kind in kinds.items():
        out[kind].append(records[name])
    stale = [r.pattern for r in rules if r.pattern not in used_rules]
    return out, stale


def main(argv):
    opt = {}
    args = list(argv)
    for flag in ("--sym", "--map", "--allowlist"):
        if flag in args:
            i = args.index(flag)
            opt[flag] = args[i + 1]
            del args[i:i + 2]
    out, stale = classify(ROOT, opt.get("--sym"), opt.get("--map"), opt.get("--allowlist", ALLOWLIST))
    cand, reached = out["candidate"], out["reached"]
    rom = [c for c in cand if not c["ram"]]
    ram = [c for c in cand + reached if c["ram"]]
    dead_rom = [c for c in cand + reached if not c["ram"]]
    by_file = Counter()
    for c in dead_rom:
        by_file[str(Path(c["where"].split(":")[0]).parent)] += c["size"]
    print(f"unreferenced_labels: {len(rom)} ROM labels never referenced ({sum(c['size'] for c in rom)} bytes), "
          f"{len(dead_rom)} with the labels only they name ({sum(c['size'] for c in dead_rom)} bytes of dead code and data), "
          f"{len(ram)} RAM labels; {len(out['allowed'])} allowed, {len(out['tests only'])} named by tests only")
    print("unreferenced_labels: largest: " + ", ".join(f"{f} ({n})" for f, n in by_file.most_common(4))
          + (f"; WARNING: {len(stale)} stale allowlist line(s): {', '.join(stale)}" if stale else ""))
    if "--list" in args:
        for c in sorted(cand + reached, key=lambda c: (c["ram"], c["where"])):
            tag = "" if c in cand else "  (named only by dead labels)"
            print(f"  {c['where']:<48} {c['name']:<40} {'RAM' if c['ram'] else c['size']:>6}  "
                  f"${c['bank']:02x}:{c['addr']:04x}{tag}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
