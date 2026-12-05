"""Lot 14t: the Kanto trainers are untouched (parity with the commit this lot started from, b5fd717a, built from git).

  parties    ReadTrainer of the base ROM and of this one build the same enemy party for every Kanto trainer (the 49 classes' parties, every
             struct byte, nicknames, prize money), normally, under HARD, and with every gym lone move on the leaders' parties
  tables     the 49 Kanto rows of the name list, of the picture-and-money table (the picture by its label, the money bytes), of the AI table
             (count and routine by name), of the move choices and of the palettes are the base's, in the debug ROM and in the release ROM
  engine     the Kanto classes' music, defeat-speech names and the lists by class give what the base gave"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO, _parse_sym
import trainer_tools as T

BASE = "b5fd717a"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


base_dir = T.build_base(BASE)
old = GX("b14t_parity_old", video=False, rom_dir=base_dir)
new = GX("b14t_parity_new", video=False)
for g in (old, new):
    g.boot_debug()
    g.encounters = False
    g.w8("wPlayerID", 0x12)  # the player's ID is rolled at boot and is the OT ID of every trainer mon: the same in both builds
    g.w8("wPlayerID", 0x34, 1)

oc = T.party_counts(T.old_source(BASE), True)
nc = T.party_counts((REPO / "data/trainers/parties.asm").read_text(), True)
# Lot 14a: the Slowpoke Well party of Jessie and James (debug ROM only) is the fifth; Lot 15c adds their HQ and Radio Tower parties (6, 7) and Giovanni's fifth; Lot 16a the League, Viridian and Mahogany ones (8-10)
nc = [(c, n - {"JessieJames": 6, "Giovanni": 1, "Yellow": 1}.get(c, 0)) for c, n in nc]  # (Lot 16b: Yellow's last fight is her second party)
check("parties: the same classes in the same order with the same number of parties (49 classes)", oc == nc and len(oc) == 49, (len(oc), len(nc)))
labels = [c for c, _ in oc]
cls_id = {lab: i + 1 for i, lab in enumerate(labels)}
LONE = {"Brock", "Misty", "LtSurge", "Erika", "Koga", "Sabrina", "Blaine", "Giovanni"}
starters = [new.const("STARTER2"), new.const("STARTER3"), new.const("STARTER1")]
rival3 = cls_id["Rival3"]
bad, runs = [], 0
for lab, count in oc:
    cid = cls_id[lab]
    for no in range(1, count + 1):
        starter = starters[(no - 1) % 3] if cid == rival3 else 0
        combos = [(0, False), (0, True)] + ([(lone, False) for lone in range(1, 9)] if lab in LONE else [])
        for lone, hard in combos:
            a = T.dump_party(old, True, cid, no, lone, starter, hard)
            b = T.dump_party(new, True, cid, no, lone, starter, hard)
            runs += 1
            if a != b:
                bad.append((lab, no, lone, hard))
check(f"parties: {runs} dumps of the Kanto parties (normal, HARD, every lone move on the leaders) are byte for byte the base's", not bad, bad[:5])

# ---- the tables
CM = {}
for line in open(REPO / "constants/charmap.asm", encoding="utf-8"):
    m = re.match(r'\s*charmap "([^"]+)",\s*\$([0-9a-fA-F]{2})', line)
    if m and m.group(1) not in CM:
        CM[m.group(1)] = int(m.group(2), 16)
END = CM["@"]


def reader(rom, symfile):
    data = pathlib.Path(rom).read_bytes()
    sym = _parse_sym(symfile)
    inv = {}
    for k, (b, a) in sym.items():
        inv.setdefault((b, a), k)

    def at(label, n, off=0):
        bank, addr = sym[label]
        o = (bank * 0x4000 + addr - 0x4000 if bank else addr) + off
        return data[o:o + n]
    return at, sym, inv


def label_at(sym_inv, sym, ptr):
    """The label (a global one) that is at a ROMX address `ptr`, in whatever bank."""
    return [k for k, (b, a) in sym.items() if a == ptr and "." not in k][:4]


N = 49
for tag, rom, symname in (("debug", "pokered_debug.gbc", "pokered_debug.sym"), ("release", "pokered.gbc", "pokered.sym")):
    o_at, o_sym, _ = reader(base_dir / rom, base_dir / symname)
    n_at, n_sym, _ = reader(REPO / rom, REPO / symname)
    names_o = o_at("TrainerNames", 1200).split(bytes([END]))[:N]
    names_n = n_at("TrainerNames", 2000).split(bytes([END]))[:N]
    check(f"tables ({tag}): the 49 Kanto names", names_o == names_n, [(a, b) for a, b in zip(names_o, names_n) if a != b][:2])
    bad = []
    for i in range(N):
        ro, rn = o_at("TrainerPicAndMoneyPointers", 5, i * 5), n_at("TrainerPicAndMoneyPointers", 5, i * 5)
        po, pn = ro[0] | ro[1] << 8, rn[0] | rn[1] << 8
        lo = {k for k, (b, a) in o_sym.items() if a == po and k.endswith("Pic")}
        ln = {k for k, (b, a) in n_sym.items() if a == pn and k.endswith("Pic")}
        if lo != ln or ro[2:] != rn[2:]:
            bad.append((i + 1, lo, ln, ro[2:].hex(), rn[2:].hex()))
    check(f"tables ({tag}): the picture (by label) and money rows of the 49 classes", not bad, bad[:3])
    bad = []
    for i in range(N):
        ro, rn = o_at("TrainerAIPointers", 3, i * 3), n_at("TrainerAIPointers", 3, i * 3)
        lo = {k for k, (b, a) in o_sym.items() if a == ro[1] | ro[2] << 8 and k.endswith("AI") and not k.startswith("GXHookEntry")}
        ln = {k for k, (b, a) in n_sym.items() if a == rn[1] | rn[2] << 8 and k.endswith("AI") and not k.startswith("GXHookEntry")}
        if ro[0] != rn[0] or lo != ln or not lo:
            bad.append((i + 1, ro.hex(), rn.hex(), lo, ln))
    check(f"tables ({tag}): the AI rows (count, routine by name)", not bad, bad[:3])
    check(f"tables ({tag}): the palette rows", o_at("TrainerPalettes", N + 1) == n_at("TrainerPalettes", N + 1))

    def move_choices(at):
        out, cur = [], []
        for b in at("TrainerClassMoveChoiceModifications", 400):
            if b == 0:
                out.append(cur)
                cur = []
                if len(out) == N:
                    break
            else:
                cur.append(b)
        return out
    check(f"tables ({tag}): the move-choice rows", move_choices(o_at) == move_choices(n_at))
    for lst in ("SmartSendOutTrainers", "SmartSwitchTrainers", "SmartSwitchRematchTrainers"):
        po = o_at(lst, 60).split(b"\xff")[0]
        pn = n_at(lst, 80).split(b"\xff")[0]
        check(f"tables ({tag}): {lst}: the base's classes are all there, in the same order", pn[:len(po)] == po, (po.hex(), pn.hex()))

# ---- music, the defeat names, the engagement lists
for g, label in ((old, "old"), (new, "new")):
    rf = g.pb.register_file
    g.songs = []
    bank, addr = g.sym["PlayMusic"]
    g.pb.hook_register(bank, addr, lambda _, g=g, rf=rf: g.songs.append(rf.A), None)
mism = []
for cls in range(1, 50):
    res = []
    for g in (old, new):
        g.songs.clear()
        g.w8("wGymLeaderNo", 0)
        g.w8("wCurOpponent", g.const("OPPONENT_TRAINER"))
        g.w8("wTrainerClass", cls)
        g.call("PlayBattleMusic", on_return=lambda g=g: g.w8("wCurOpponent", 0))
        res.append(tuple(g.songs[-1:]))
    if res[0] != res[1]:
        mism.append((cls, res))
check("music: every Kanto class plays what the base played", not mism, mism[:3])
mism = []
for cls in range(1, 50):
    res = []
    for g in (old, new):
        g.w8("wTrainerClass", cls)
        g.call("SaveTrainerName")
        res.append(bytes(g.r8("wNameBuffer", k) for k in range(14)))
    if res[0] != res[1]:
        mism.append((cls, res))
check("defeat names: SaveTrainerName answers the same for every Kanto class", not mism, mism[:2])
for lst in ("FemaleTrainerList", "EvilTrainerList", "HappinessGymLeaders"):
    o = {k: v for k, v in _parse_sym(base_dir / "pokered_debug.sym").items()}
    po = (base_dir / "pokered_debug.gbc").read_bytes()
    pn = (REPO / "pokered_debug.gbc").read_bytes()

    def lst_bytes(rom, sym):
        bank, addr = sym[lst]
        off = bank * 0x4000 + addr - 0x4000 if bank else addr
        return rom[off:off + 60].split(b"\xff")[0]
    a = lst_bytes(po, o)
    b = lst_bytes(pn, _parse_sym(REPO / "pokered_debug.sym"))
    check(f"lists: {lst} keeps the base's classes first, in order", b[:len(a)] == a and len(b) > len(a), (a.hex(), b.hex()))

for g in (old, new):
    g.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
