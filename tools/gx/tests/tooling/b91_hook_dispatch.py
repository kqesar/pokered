"""B9.1: the rst $30 hook dispatcher (home/gx_hook.asm, docs/hooks.md).

  vectors   $0030 is `jp GXHookDispatch` in both ROMs; $0028 is inside IsPartyMonEgg (rst $28 is not free);
            $0038-$003f are still the pad bytes (the crash vector: no floating ROM0 section landed there).
  table     every HOOK_* constant has a GXHookTable entry that names its hook_target routine (bank, address);
            the entries are in id order; the skipped ids point to GXHookNone; each step's ids stay in its block.
  sites     the debug test hooks (engine/gx/hook_tests.asm, banks $7c-$7e), from a ROM0 site and from a ROMX
            site (bank $7d): the hook gets a, f, bc, de and hl as at the site, runs in its own bank; the site
            gets the hook's a, f (carry and zero, both ways), bc, de and hl, its own ROM bank (hLoadedROMBank and
            the mapped bank) and the stack as before; flags in f reach the hook.
  nested    a hook (bank $7c) that runs another hook (bank $7e): each level finds its own bank on return.
  interrupt a timer interrupt (through InterruptWrapper, which maps hLoadedROMBank again on exit) swept over every
            M-cycle of the dispatch, single and nested: the interrupted PCs cover every instruction of the vector,
            the dispatcher and SetRomBank; registers, flags and banks are the same as without it.
  assert    link-time guard of `gxhook` (macros/gx_hook.asm): a site whose id has no hook_target line at that id
            fails the LINK (a missing entry, an id past the end, an id inside the table); the complete table links.
  stack     the stack low-water mark of ReadTrainer through the hook (harness stack_paint / stack_depth).
  real      the release ROM: ReadTrainer of a boss party goes through HOOK_FIND_BOSS_NATURE (the site in
            WriteNewMonNature is rst $30 + the id) and gets the table's natures."""
import re
import subprocess
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO, _parse_sym

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


CARRY, ZERO = 0x10, 0x80
RST30 = 0xF7


def hook_ids(debug):
    """{HOOK_* name: id} of constants/gx_hook_constants.asm, as rgbasm sees them (debug: -D _DEBUG)."""
    names = re.findall(r"^\tconst (HOOK_\w+)", (REPO / "constants/gx_hook_constants.asm").read_text(), re.M)
    work = pathlib.Path(gx.work)
    src = work / "hooks_const.asm"
    src.write_text('INCLUDE "includes.asm"\n' + "".join(f'IF DEF({n})\nPRINTLN "{n}=", {n}\nENDC\n' for n in names))
    flags = ["-D", "_RED"] + (["-D", "_DEBUG"] if debug else [])
    out = subprocess.run(["rgbasm", *flags, "-I", str(REPO), "-o", str(work / "hooks_const.o"), str(src)],
                         capture_output=True, text=True, check=True).stdout
    return {k: int(v.lstrip("$"), 16) for k, v in (line.split("=") for line in out.split())}


# ---------------------------------------------------------------- static: vectors and table, both ROMs
gx = GX("b91_hook_dispatch", video=False)
TARGETS = re.findall(r"^\thook_target (HOOK_\w+), (\w+)", (REPO / "engine/gx/hooks.asm").read_text(), re.M)
BLOCKS = [int(v, 16) for v in re.findall(r"^\tconst_next \$([0-9a-f]+)", (REPO / "constants/gx_hook_constants.asm").read_text(), re.M)]
for rom, debug in (("pokered", False), ("pokered_debug", True)):
    data = (REPO / f"{rom}.gbc").read_bytes()
    sym = _parse_sym(REPO / f"{rom}.sym")
    pad = 0xFF if debug else 0x00
    disp = sym["GXHookDispatch"][1]
    check(f"{rom}: $0030 = jp GXHookDispatch", data[0x30:0x33] == bytes([0xC3, disp & 0xFF, disp >> 8]), data[0x30:0x33].hex())
    egg = sym["IsPartyMonEgg"][1]
    check(f"{rom}: $0028 is inside IsPartyMonEgg (rst $28 is not a free vector)", egg <= 0x28 < 0x2C, hex(egg))
    check(f"{rom}: $0038-$003f are the pad bytes (the crash vector is untouched)", data[0x38:0x40] == bytes([pad]) * 8,
          data[0x38:0x40].hex())
    ids = hook_ids(debug)
    tbank, taddr = sym["GXHookTable"]
    base = tbank * 0x4000 + taddr - 0x4000
    none = sym["GXHookNone"]

    def entry(i):
        b = data[base + 3 * i:base + 3 * i + 3]
        return b[0], b[1] | b[2] << 8

    bad = []
    in_rom = [(h, r) for h, r in TARGETS if h in ids]
    for h, r in in_rom:
        if entry(ids[h]) != sym[r]:
            bad.append((h, r, entry(ids[h]), sym[r]))
    check(f"{rom}: each hook_target entry is its routine's bank and address", in_rom and not bad, bad)
    check(f"{rom}: every HOOK_* constant has a hook_target line", set(ids) == {h for h, _ in in_rom},
          set(ids) ^ {h for h, _ in in_rom})
    order = [ids[h] for h, _ in in_rom]
    check(f"{rom}: the table is in id order, one entry per id", order == sorted(set(order)), order)
    end = sym["GXHookTableEnd"][1] - taddr
    used = set(order)
    holes = [i for i in range(end // 3) if i not in used and entry(i) != none]
    check(f"{rom}: the table ends after the last id; the skipped ids are GXHookNone",
          end == 3 * (max(order) + 1) and not holes, (end, holes))
    # a block that overflows into the next one does not assemble (const_next cannot go backwards)
    if debug:
        check(f"{rom}: the test ids are in the debug block ($f0-$f7, the script VM's are $f8-)", all(0xF0 <= ids[h] < 0xF8 for h in ids if h.startswith("HOOK_TEST")),
              {h: ids[h] for h in ids if h.startswith("HOOK_TEST")})
    site = sym["WriteNewMonNature.trainer"]
    off = site[0] * 0x4000 + site[1] - 0x4000
    check(f"{rom}: WriteNewMonNature's boss lookup is rst $30, HOOK_FIND_BOSS_NATURE",
          data[off:off + 2] == bytes([RST30, ids["HOOK_FIND_BOSS_NATURE"]]), data[off:off + 2].hex())
    m = re.search(r"SECTION: \$([0-9a-f]+)-\$([0-9a-f]+) \(\$([0-9a-f]+) bytes\) \[\"GX Hook Dispatch\"\]",
                  (REPO / f"{rom}.map").read_text())
    size = int(m.group(3), 16) - (3 if debug else 0)  # the debug ROM0 test site is 3 bytes
    check(f"{rom}: the dispatcher is 66 bytes of ROM0 (+ 3 for the vector)", size == 66, size)

# ---------------------------------------------------------------- dynamic: the debug test hooks
gx.boot_debug()
rf = gx.pb.register_file
ROM = gx.rom_path.read_bytes()


def mapped_bank_is(bank):
    """The switchable ROM area shows `bank`: its first 256 bytes read through the MBC equal that bank's."""
    return all(gx.pb.memory[0x4000 + i] == gx.pb.memory[bank, 0x4000 + i] for i in range(256))


def switch(b):
    gx.w8("hLoadedROMBank", b)
    gx.pb.memory[0x2000] = b


SEEN = {}


CALLER_BANK_ROM0 = 0x12  # any bank: a ROM0 site keeps whatever bank was mapped


def spy(label):
    """Record the registers, hLoadedROMBank and whether the label's own bank is mapped (for ROM0: the bank
    the ROM0 test sets before its site runs), each time it runs."""
    bank = gx.sym[label][0]
    own = bank or CALLER_BANK_ROM0

    def cb(_):
        SEEN.setdefault(label, []).append({
            "A": rf.A, "F": rf.F, "BC": rf.B << 8 | rf.C, "DE": rf.D << 8 | rf.E, "HL": rf.HL, "SP": rf.SP,
            "hbank": gx.r8("hLoadedROMBank"), "mapped": mapped_bank_is(own)})
    gx.pb.hook_register(bank, gx.sym[label][1], cb, None)


SPIED = ("GXHookTestRegs", "GXHookTestNested", "GXHookTestNested.after", "GXHookTestSite0", "GXHookTestSite0.done",
         "GXHookTestSiteX", "GXHookTestSiteX.done", "GXHookTestSiteNested", "GXHookTestSiteNested.done")
for label in SPIED:
    spy(label)


def run(site, a, f, bc, de, hl):
    """Call a test site with these registers; returns SEEN for this run."""
    SEEN.clear()
    regs = {"A": a, "F": f, "B": bc >> 8, "C": bc & 0xFF, "D": de >> 8, "E": de & 0xFF, "HL": hl}

    def start():
        if site == "GXHookTestSite0":
            switch(CALLER_BANK_ROM0)
    gx.call(site, regs=regs, on_start=start)
    return {k: list(v) for k, v in SEEN.items()}


def expect_regs(got, a, f_in, bc, de, hl, plus):
    """The values a hook returns: + plus on a, + 1 on bc, de and hl; carry / zero of `cp $80` on a + 1."""
    a1 = (a + 1) & 0xFF
    want = {"A": (a + plus) & 0xFF, "BC": (bc + 1) & 0xFFFF, "DE": (de + 1) & 0xFFFF, "HL": (hl + 1) & 0xFFFF}
    flags = (CARRY if a1 < 0x80 else 0) | (ZERO if a1 == 0x80 else 0)
    if plus == 2:  # inc a after the nested hook: zero from inc, carry kept
        flags = (flags & CARRY) | (ZERO if want["A"] == 0 else 0)
    bad = {k: (hex(got[k]), hex(v)) for k, v in want.items() if got[k] != v}
    if (got["F"] & (CARRY | ZERO)) != flags:
        bad["F"] = (hex(got["F"]), hex(flags))
    return bad


CASES = [  # a, f, bc, de, hl
    (0x10, 0x00, 0x1234, 0x5678, 0x9ABC),  # carry set on return
    (0x7F, 0xF0, 0xFFFF, 0x0000, 0xC000),  # a + 1 = $80: zero set, carry clear; f all set at the site
    (0xC0, 0x10, 0x00FF, 0xFF00, 0xFFFF),  # carry clear, zero clear
    (0xFF, 0x80, 0xBEEF, 0xCAFE, 0x0001),  # a + 1 = 0: carry set
]


def check_single(site, res, case, caller_bank):
    a, f, bc, de, hl = case
    problems = []
    hook = res.get("GXHookTestRegs", [])
    entry, done = res.get(site, []), res.get(site + ".done", [])
    if len(hook) != 1 or len(entry) != 1 or len(done) != 1:
        return [("runs", len(entry), len(hook), len(done))]
    h, e, d = hook[0], entry[0], done[0]
    if (h["A"], h["F"], h["BC"], h["DE"], h["HL"]) != (a, f, bc, de, hl):
        problems.append(("hook got", hex(h["A"]), hex(h["F"]), hex(h["BC"]), hex(h["DE"]), hex(h["HL"])))
    if h["hbank"] != 0x7E or not h["mapped"]:
        problems.append(("hook bank", hex(h["hbank"]), h["mapped"]))
    if h["SP"] >= e["SP"]:
        problems.append(("hook stack", hex(h["SP"]), hex(e["SP"])))
    r = expect_regs(d, a, f, bc, de, hl, 1)
    if r:
        problems.append(("site got", r))
    if d["hbank"] != caller_bank or not d["mapped"]:
        problems.append(("site bank", hex(d["hbank"]), d["mapped"]))
    if d["SP"] != e["SP"]:
        problems.append(("site stack", hex(d["SP"]), hex(e["SP"])))
    return problems


for site, bank in (("GXHookTestSite0", CALLER_BANK_ROM0), ("GXHookTestSiteX", 0x7D)):
    bad = []
    for case in CASES:
        p = check_single(site, run(site, *case), case, bank)
        if p:
            bad.append((case, p))
    where = "ROM0" if bank == CALLER_BANK_ROM0 else "ROMX bank $7d"
    check(f"sites: from {where}, the hook (bank $7e) gets a, f, bc, de, hl; the site gets the hook's a, f "
          f"(carry, zero), bc, de, hl, its bank and its stack ({len(CASES)} cases)", not bad, bad[:2])


def check_nested(res, case):
    a, f, bc, de, hl = case
    problems = []
    names = ("GXHookTestSiteNested", "GXHookTestNested", "GXHookTestRegs", "GXHookTestNested.after", "GXHookTestSiteNested.done")
    if any(len(res.get(n, [])) != 1 for n in names):
        return [("runs", {n: len(res.get(n, [])) for n in names})]
    e, n, h, aft, d = (res[n][0] for n in names)
    for rec, bank, what in ((n, 0x7C, "outer hook"), (h, 0x7E, "inner hook"), (aft, 0x7C, "outer after"), (d, 0x7D, "site")):
        if rec["hbank"] != bank or not rec["mapped"]:
            problems.append((what, "bank", hex(rec["hbank"]), rec["mapped"]))
    if (n["A"], n["F"], n["BC"], n["DE"], n["HL"]) != (a, f, bc, de, hl) or \
            (h["A"], h["F"], h["BC"], h["DE"], h["HL"]) != (a, f, bc, de, hl):
        problems.append(("hooks got", hex(n["A"]), hex(h["A"]), hex(h["F"])))
    if aft["SP"] != n["SP"] or d["SP"] != e["SP"]:
        problems.append(("stack", hex(aft["SP"]), hex(n["SP"]), hex(d["SP"]), hex(e["SP"])))
    r = expect_regs(aft, a, f, bc, de, hl, 1)
    if r:
        problems.append(("outer after", r))
    r = expect_regs(d, a, f, bc, de, hl, 2)
    if r:
        problems.append(("site got", r))
    return problems


bad = []
for case in CASES:
    p = check_nested(run("GXHookTestSiteNested", *case), case)
    if p:
        bad.append((case, p))
check("nested: a hook in bank $7c runs a hook in bank $7e; each level gets its bank, registers and stack back",
      not bad, bad[:2])

# ---------------------------------------------------------------- interrupts at every instruction boundary
# The timer interrupt goes through InterruptWrapper, which saves hLoadedROMBank on entry and maps it again on exit
# (SetRomBank): an interrupt between the two writes of a bank switch, or a dispatcher that wrote rROMB first, would
# leave the wrong bank. The test arms the timer at the site (DIV reset: a known phase), TIMA overflowing after k steps
# of 4 M-cycles, and enters the site 0-3 nops early, so the interrupt lands on every M-cycle of the dispatch. A hook
# on Timer records the interrupted PC (the stack of InterruptWrapper): the union must cover every instruction of the
# vector, the dispatcher and SetRomBank. No PyBoy hook sits on the dispatch path meanwhile (a hook is a breakpoint
# stepped over: an interrupt taken during that step wedged PyBoy).
for label in list(SPIED):
    gx.pb.hook_deregister(gx.sym[label][0], gx.sym[label][1])
LEN2 = {0x06, 0x0E, 0x16, 0x1E, 0x26, 0x2E, 0x36, 0x3E, 0x18, 0x20, 0x28, 0x30, 0x38, 0xC6, 0xCE, 0xD6, 0xDE,
        0xE6, 0xEE, 0xF6, 0xFE, 0xE0, 0xF0, 0xE8, 0xF8, 0xCB, 0x10}
LEN3 = {0x01, 0x11, 0x21, 0x31, 0x08, 0xC2, 0xC3, 0xC4, 0xCA, 0xCC, 0xCD, 0xD2, 0xD4, 0xDA, 0xDC, 0xEA, 0xFA}


def boundaries(start, end):
    out, a = [], start
    while a < end:
        out.append(a)
        op = ROM[a]
        a += 3 if op in LEN3 else 2 if op in LEN2 else 1
    return out


disp = gx.sym["GXHookDispatch"][1]
disp_end = gx.sym["GXHookTestSite0"][1]  # the debug test site follows the dispatcher in its section
srb = gx.sym["SetRomBank"][1]
MUST = set([0x30] + boundaries(disp, disp_end) + boundaries(srb, srb + 6))
check("interrupt: the instruction boundaries found end on the dispatcher's last ret and SetRomBank's ret",
      ROM[max(boundaries(disp, disp_end))] == 0xC9 and ROM[max(boundaries(srb, srb + 6))] == 0xC9, len(MUST))
hit = []


def on_timer(_):
    sp = rf.SP
    hit.append(gx.pb.memory[sp + 10] | gx.pb.memory[sp + 11] << 8)  # .ret, de, bc, af, hl, then the interrupted PC


gx.pb.hook_register(0, gx.sym["Timer"][1], on_timer, None)


def run_timer(site, case, k):
    a, f, bc, de, hl = case
    regs = {"A": a, "F": f, "B": bc >> 8, "C": bc & 0xFF, "D": de >> 8, "E": de & 0xFF, "HL": hl}
    hit.clear()

    def start():
        gx.pb.memory[0xFF07] = 0  # timer off while it is set up
        gx.pb.memory[0xFF0F] = gx.pb.memory[0xFF0F] & ~0x04
        gx.pb.memory[0xFF06] = 0
        gx.pb.memory[0xFF05] = 0x100 - k
        gx.pb.memory[0xFF04] = 0  # DIV reset: the phase is the same at every run
        gx.pb.memory[0xFF07] = 0b101  # on, one step every 16 clocks (4 M-cycles)

    def stop():
        gx.pb.memory[0xFF07] = 0
        gx.pb.memory[0xFF0F] = gx.pb.memory[0xFF0F] & ~0x04
    return gx.call(site, regs=regs, on_start=start, on_return=stop), list(hit)


def bad_regs(got, case, plus, bank_site):
    a, f, bc, de, hl = case
    rec = {"A": got["A"], "F": got["F"], "BC": got["B"] << 8 | got["C"], "DE": got["D"] << 8 | got["E"], "HL": got["HL"]}
    r = expect_regs(rec, a, f, bc, de, hl, plus)
    if bank_site:
        r.pop("BC", None)
        if (got["B"], got["C"]) != (0x7D, 0x7D):
            r["bank"] = (hex(got["B"]), hex(got["C"]))
    return r


for nested in (False, True):
    case = CASES[1] if nested else CASES[0]
    steps = 120 if nested else 60  # the dispatch takes about 190 M-cycles, nested about 400
    seen, bad, runs = set(), [], 0
    for bank_site in (False, True):
        if bad:
            break  # after a crash the game state is lost
        name = {(False, False): "GXHookTestSiteX", (False, True): "GXHookTestSiteBank",
                (True, False): "GXHookTestSiteNested", (True, True): "GXHookTestSiteNestedBank"}[nested, bank_site]
        for delay in range(4):
            if bad:
                break
            for k in range(1, steps):
                try:
                    got, pcs = run_timer(name + (str(delay) if delay else ""), case, k)
                except TimeoutError:  # the site never came back: a wrong bank ran garbage
                    bad.append((name, delay, k, [hex(x) for x in hit], "no return"))
                    break
                runs += 1
                seen.update(pcs)
                r = bad_regs(got, case, 2 if nested else 1, bank_site)
                if r:
                    bad.append((name, delay, k, [hex(x) for x in pcs], r))
    missing = sorted(MUST - seen)
    what = "nested (a hook in $7c running a hook in $7e)" if nested else "single"
    check(f"interrupt, {what}: a timer interrupt on every instruction of the vector, the dispatcher and SetRomBank "
          f"({runs} runs)", not missing, [hex(x) for x in missing])
    check(f"interrupt, {what}: registers, flags, bank (hLoadedROMBank and mapped) as without it, in every run",
          not bad, bad[:2])
gx.close()

# ---------------------------------------------------------------- the link-time guard of gxhook
GUARD = """INCLUDE "macros/gx_hook.asm"
DEF HOOK_A EQU 0
DEF HOOK_B EQU 1
DEF HOOK_C EQU 2
SECTION "GX Hooks", ROMX
GXHookTable::
	hook_target HOOK_A, RoutA
IF DEF(WITH_B)
	hook_target HOOK_B, RoutB
ENDC
IF DEF(WITH_C)
	hook_target HOOK_C, RoutC
ENDC
GXHookTableEnd::
GXHookNone: ret
RoutA: ret
RoutB: ret
RoutC: ret
SECTION "Site", ROMX
	gxhook HOOK_A
IF DEF(SITE_B)
	gxhook HOOK_B
ENDC
IF DEF(SITE_C)
	gxhook HOOK_C
ENDC
"""


def links(*defs):
    """(rgbasm ok, rgblink ok, rgblink's complaint) for the GUARD source with the given -D symbols."""
    d = pathlib.Path(gx.work)
    (d / "guard.asm").write_text(GUARD)
    asm = subprocess.run(["rgbasm", "-I", str(REPO), *sum((["-D", x] for x in defs), []),
                          "-o", str(d / "guard.o"), str(d / "guard.asm")], capture_output=True, text=True)
    if asm.returncode:
        return False, False, asm.stderr
    lnk = subprocess.run(["rgblink", "-o", str(d / "guard.gbc"), str(d / "guard.o")], capture_output=True, text=True)
    return True, lnk.returncode == 0, lnk.stderr


ok_a, ok_l, err = links("SITE_B", "WITH_B")
check("guard: a complete table links (sites on ids 0 and 1, entries for both)", ok_a and ok_l, err)
ok_a, ok_l, err = links("SITE_B")
check("guard: a site whose id has NO hook_target line fails the link (id past the end of the table)",
      ok_a and not ok_l and "GXHookEntry_HOOK_B" in err, err.strip()[:200])
ok_a, ok_l, err = links("SITE_B", "WITH_C")
check("guard: a site whose id lies INSIDE the table, on a GXHookNone padding entry, fails the link",
      ok_a and not ok_l and "GXHookEntry_HOOK_B" in err, err.strip()[:200])
ok_a, ok_l, err = links("SITE_B", "WITH_B", "WITH_C")
check("guard: ...and links once the entry exists (all three ids)", ok_a and ok_l, err)

# ---------------------------------------------------------------- the real hook in the release ROM
rel = GX("b91_hook_dispatch_release", debug=False, video=False)
rel.tick(600)
C = rel.const
sys.path.insert(0, str(REPO / "tools/gx"))
import trainer_tools as T
brock2 = next(p for p in T.parse_parties((REPO / "data/trainers/parties.asm").read_text()) if (p["cls"], p["no"]) == ("BROCK", 2))
want = [0x80 | C(m["nature"]) for m in brock2["mons"]]
rel.watch("FindBossNature")
rel.stack_paint()
rel.call("ReadTrainer", on_start=lambda: (rel.set_opponent_trainer("BROCK"), rel.w8("wTrainerNo", 2),
                                          rel.w8("wLinkState", 0)),
         on_return=lambda: rel.w8("wCurOpponent", 0))
got = [rel.nature_byte(i, "enemy") & 0x9F for i in range(rel.r8("wEnemyPartyCount"))]  # (bits 5-6: the ability slot, B9.3)
check("real: release ROM, ReadTrainer of BROCK 2 runs FindBossNature through the hook, once per Pokémon, "
      "and writes the table's natures", got == want and rel.hits["FindBossNature"] == len(want),
      ([hex(g) for g in got], rel.hits["FindBossNature"]))
depth = rel.stack_depth()
check("stack: ReadTrainer through the hook keeps the stack under 96 bytes (low-water mark, harness stack_depth)",
      0 < depth < 96, depth)
rel.close()

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
