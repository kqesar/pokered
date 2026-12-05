"""Lot 14t: the Johto trainer classes as real classes (docs/johto-trainers.md): the ids, every table of the ROM, every party.

  ids        the 49 classes of 11.x keep their ids (compared with the commit this lot started from, b5fd717a), the Johto ones are appended
             from $32, one a Crystal class, in order; NUM_TRAINERS grows by 53 and no id is inserted in the middle
  tables     in the debug ROM and in the release ROM: the names, the picture-and-money rows (pointer flags, money), the AI rows
             (count and routine), the move-choice rows, the palette rows, the party pointers: every Johto row is what the sources say
  parties    ReadTrainer builds every one of the 341 Johto parties (Lot 16b: +1, Gold's team; Lot 16a: +5 hand-written ones, Lot 15c: +3, Silver's Radio Tower team of the three starters) (all the party numbers the converted maps name): species, levels, items,
             moves (the 9-bit ones, PARTY_MOVES_HI) as the source lists them; the numbers are named (R1PARTY_*, asserted by the build)
  engine     the engine's lists by class (smart send-out, switching, rematch switching), the music (gym leader theme for the leaders, the
             last battle for Red), the defeat-speech name of a Johto class (SaveTrainerName)"""
import re
import subprocess
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO, _parse_sym
import gxvm_tools

BASE = "b5fd717a"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def src(path):
    return (REPO / path).read_text()


gx = GX("b14t_classes", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
CM = gxvm_tools.charmap()
END = bytes([CM["@"]])

# ------------------------------------------------------------------------------------------------ ids
base_consts = re.findall(r"^\s*trainer_const (\w+)", subprocess.run(["git", "show", f"{BASE}:constants/trainer_constants.asm"], cwd=REPO, check=True,
                                                                   capture_output=True, text=True).stdout, re.M)
check("ids: the base has 50 entries (NOBODY and 49 classes)", len(base_consts) == 50, len(base_consts))
check("ids: every class of the base keeps its id", all(C(n) == i for i, n in enumerate(base_consts)),
      [(n, C(n), i) for i, n in enumerate(base_consts) if C(n) != i][:3])
johto = re.findall(r"trainer_const (J_\w+)", src("constants/johto_trainer_classes.asm"))
check("ids: 53 Johto classes, appended from $32 in a run", len(johto) == 53 and [C(n) for n in johto] == list(range(0x32, 0x32 + 53)),
      (len(johto), C(johto[0])))
check("ids: NUM_TRAINERS = 49 + 53", C("NUM_TRAINERS") == 102 and C("FIRST_JOHTO_CLASS") == 0x32, (C("NUM_TRAINERS"), C("FIRST_JOHTO_CLASS")))
check("ids: each class has an R1CLASS_ alias for its Crystal name", all(C("R1CLASS_" + k) == C(n) for k, n in
      re.findall(r"DEF R1CLASS_(\w+) EQU (\w+)", src("constants/johto_trainer_constants.asm"))))

# ------------------------------------------------------------------------------------------------ the tables, in both ROMs
rows = {k: re.findall(pat, src(path), re.M) for k, (path, pat) in {
    "names": ("data/trainers/johto_names.inc", r'li "([^"]+)"'),
    "pics": ("data/trainers/johto_pic_money.inc", r"pic_money (\w+)( [|-] TRAINER_PIC_JOHTO_[12])?, (\d+)"),
    "ai": ("data/trainers/johto_ai_pointers.inc", r"dbw (\d+), (\w+) ;"),
    "choices": ("data/trainers/johto_move_choices.inc", r"move_choices ?([\d, ]*) ;"),
    "pals": ("data/trainers/johto_palettes.inc", r"db (PAL_\w+)"),
    "data": ("data/trainers/johto_party_pointers.inc", r"dw (\w+)"),
}.items()}
check("tables: the sources have 53 rows each", all(len(v) == 53 for v in rows.values()), {k: len(v) for k, v in rows.items()})


def rom_reader(rom_path, sym):
    data = pathlib.Path(rom_path).read_bytes()

    def at(label, n, off=0):
        bank, addr = sym[label]
        o = (bank * 0x4000 + addr - 0x4000 if bank else addr) + off
        return data[o:o + n]
    return at


def name_bytes(name):
    return bytes(CM[ch] for ch in name) + END


for tag, rom, symfile in (("debug", REPO / "pokered_debug.gbc", REPO / "pokered_debug.sym"), ("release", REPO / "pokered.gbc", REPO / "pokered.sym")):
    sym = _parse_sym(symfile)
    at = rom_reader(rom, sym)
    n_all, n_k = C("NUM_TRAINERS"), 49
    # names: the list, '@'-terminated
    blob = at("TrainerNames", 2000)
    entries = blob.split(END)[:n_all]
    check(f"tables ({tag}): TrainerNames has the 102 names, the Johto ones as the sources say", len(entries) == n_all
          and entries[n_k:] == [name_bytes(x)[:-1] for x in rows["names"]], (len(entries), entries[n_k:n_k + 2]))
    bad = []
    for i, (label, flag, money) in enumerate(rows["pics"]):
        row = at("TrainerPicAndMoneyPointers", 5, (n_k + i) * 5)
        ptr = row[0] | row[1] << 8
        want = sym[label][1]
        if "JOHTO_1" in flag:
            want |= 0x8000
        elif "JOHTO_2" in flag:
            want = (want - 0x4000) & 0xFFFF
        want_money = bytes.fromhex(f"{int(money):06d}")
        if ptr != want or row[2:] != want_money:
            bad.append((johto[i], hex(ptr), hex(want), row[2:].hex(), money))
    check(f"tables ({tag}): the picture and money rows (pointer flags, 3 BCD bytes)", not bad, bad[:3])
    bad = []
    for i, (count, routine) in enumerate(rows["ai"]):
        row = at("TrainerAIPointers", 3, (n_k + i) * 3)
        if row[0] != int(count) or row[1] | row[2] << 8 != sym[routine][1]:
            bad.append((johto[i], row.hex(), count, routine))
    check(f"tables ({tag}): the AI rows (count, routine)", not bad, bad[:3])
    pal_row = at("TrainerPalettes", n_all + 1)
    check(f"tables ({tag}): the palette rows", list(pal_row[n_k + 1:]) == [C(p) for p in rows["pals"]], pal_row[n_k + 1:n_k + 4].hex())
    ptrs = at("TrainerDataPointers", n_all * 2)
    got = [ptrs[2 * (n_k + i)] | ptrs[2 * (n_k + i) + 1] << 8 for i in range(53)]
    check(f"tables ({tag}): the party pointers", got == [sym[lab][1] for lab in rows["data"]], got[:3])
    # the move choices: consecutive lists of layer numbers ended by 0, one per class
    mc = at("TrainerClassMoveChoiceModifications", 400)
    lists = []
    cur = []
    for b in mc:
        if b == 0:
            lists.append(cur)
            cur = []
        else:
            cur.append(b)
        if len(lists) == n_all:
            break
    want_mc = [[int(x) for x in re.findall(r"\d", r)] for r in rows["choices"]]
    check(f"tables ({tag}): the move-choice rows", lists[n_k:] == want_mc, (lists[n_k:n_k + 3], want_mc[:3]))
    # the lists by class: a Johto class of each kind is in the ROM's list
    smart = at("SmartSendOutTrainers", 80).split(b"\xff")[0]
    check(f"tables ({tag}): the smart send-out list holds the leaders, the Elite Four, Red, Silver, the executives and the Cooltrainers",
          all(C(n) in smart for n in ("J_FALKNER", "J_CLAIR", "J_WILL", "J_CHAMPION", "J_RED", "J_SILVER", "J_EXECUTIVEM", "J_COOLTRAINERF"))
          and C("J_YOUNGSTER") not in smart and C("J_GRUNTM") not in smart, smart.hex())
    sw = at("SmartSwitchTrainers", 40).split(b"\xff")[0]
    swr = at("SmartSwitchRematchTrainers", 40).split(b"\xff")[0]
    check(f"tables ({tag}): the Elite Four, the Champion and Red switch, the gym leaders only at rematches",
          all(C(n) in sw for n in ("J_WILL", "J_KOGA", "J_BRUNO", "J_KAREN", "J_CHAMPION", "J_RED")) and C("J_FALKNER") not in sw
          and all(C(n) in swr for n in ("J_FALKNER", "J_WHITNEY", "J_BUGSY", "J_MORTY", "J_CHUCK", "J_JASMINE", "J_PRYCE", "J_CLAIR")), (sw.hex(), swr.hex()))

# ------------------------------------------------------------------------------------------------ the parties
parties = {}
for block in re.split(r"\n(?=\w+JData:)", src("data/trainers/johto_parties.asm")):
    m = re.match(r"(\w+)JData:", block)
    if not m:
        continue
    for pm in re.finditer(r"; (\w+) (\w+)\n\tr1_party (R1PARTY_\w+)\n((?:\t(?:party_flat|trainer_party|party_mon|end_party)[^\n]*\n)+)", block + "\n"):
        mons, flags = [], ""
        for line in pm.group(4).splitlines():
            line = line.strip()
            if line.startswith("trainer_party"):
                flags = line.split(None, 1)[1]
            elif line.startswith("party_flat"):
                a = [x.strip() for x in line.split(None, 1)[1].split(",")]
                mons += [(int(a[0]), sp, None, None) for sp in a[1:]]
            elif line.startswith("party_mon"):
                a = [x.strip() for x in line.split(None, 1)[1].split(",")]
                rest = a[2:]
                item = rest.pop(0) if "PARTY_ITEM" in flags else None
                if "PARTY_NATURE" in flags:
                    rest.pop(0)  # (Lot 16: the hand-written parties carry a nature after the item)
                mons.append((int(a[0]), a[1], item, rest[:4] if "PARTY_MOVES" in flags else None))
        parties[pm.group(3)] = (pm.group(1), m.group(1), mons)
check("parties: 341 parties in the lists, one constant each", len(parties) == 341 == len(re.findall(r"DEF R1PARTY_", src("constants/johto_trainer_constants.asm"))),
      len(parties))
by_class = {}
for const, (key, label, mons) in parties.items():
    by_class.setdefault(key, []).append(const)
check("parties: the numbers are 1..n in each class's list (the build asserts the position too)",
      all(sorted(C(c) for c in cs) == list(range(1, len(cs) + 1)) for cs in by_class.values()), {k: len(v) for k, v in by_class.items()})

MON = 44
bad = []
hi_moves = 0
for const, (key, label, mons) in parties.items():
    gx.w8("wLinkState", 0)
    gx.w8("wTrainerClass", C("R1CLASS_" + key))
    gx.w8("wTrainerNo", C(const))
    gx.w8("wGameSettings", 0)
    gx.call("ReadTrainer", on_return=lambda: gx.w8("wCurOpponent", 0))
    n = gx.r8("wEnemyPartyCount")
    if n != len(mons):
        bad.append((const, "count", n, len(mons)))
        continue
    base = gx.addr("wEnemyMon1")
    for i, (lv, sp, item, mv) in enumerate(mons):
        o = base + i * MON
        species = gx.mem(o + C("MON_SPECIES")) | gx.mem(o + C("MON_SPECIES_HI")) << 8
        if species != C(sp):
            bad.append((const, i, "species", species, sp))
        if gx.mem(o + C("MON_LEVEL")) != lv:
            bad.append((const, i, "level", gx.mem(o + C("MON_LEVEL")), lv))
        if item is not None and gx.mem(o + C("MON_ITEM")) != C(item):
            bad.append((const, i, "item", item))
        if mv is not None:
            ball = gx.mem(o + C("MON_BALL"))
            for j, m in enumerate(mv):
                got = gx.mem(o + C("MON_MOVES") + j) | ((ball >> (C("MOVE_HI_SHIFT") + j)) & 1) << 8
                hi_moves += C(m) > 255
                if m != "NO_MOVE" and got != C(m):
                    bad.append((const, i, j, got, m))
check("parties: ReadTrainer builds all 341 parties as the sources list them (species words, levels, items, moves)", not bad, bad[:5])
check("parties: moves of 256 and above are in the parties (PARTY_MOVES_HI is exercised)", hi_moves > 50, hi_moves)
check("parties: the Kanto classes' lists have no Johto party any more", "r1_parties_" not in src("data/trainers/parties.asm"))

# ------------------------------------------------------------------------------------------------ music
rf = gx.pb.register_file
songs = []
bank, addr = gx.sym["PlayMusic"]
gx.pb.hook_register(bank, addr, lambda _: songs.append(rf.A), None)
wrong = []
for n in johto:
    songs.clear()
    gx.w8("wGymLeaderNo", 0)
    gx.w8("wCurOpponent", C("OPPONENT_TRAINER"))
    gx.w8("wTrainerClass", C(n))
    gx.call("PlayBattleMusic", on_return=lambda: gx.w8("wCurOpponent", 0))
    leader = n in ("J_FALKNER", "J_WHITNEY", "J_BUGSY", "J_MORTY", "J_PRYCE", "J_JASMINE", "J_CHUCK", "J_CLAIR", "J_WILL", "J_KOGA", "J_BRUNO", "J_KAREN", "J_CHAMPION")
    want = C("MUSIC_GYM_LEADER_BATTLE") if leader else C("MUSIC_FINAL_BATTLE") if n == "J_RED" else C("MUSIC_TRAINER_BATTLE")
    if songs[-1:] != [want]:
        wrong.append((n, songs, want))
check("music: the 13 leaders (gym, Elite Four, Champion) play the leader theme, Red the last battle, the rest the trainer theme", not wrong, wrong[:3])
for n, want in (("RIVAL3", "MUSIC_FINAL_BATTLE"), ("LANCE", "MUSIC_GYM_LEADER_BATTLE"), ("YOUNGSTER", "MUSIC_TRAINER_BATTLE"), ("YELLOW", "MUSIC_TRAINER_BATTLE")):
    songs.clear()
    gx.w8("wCurOpponent", C("OPPONENT_TRAINER"))
    gx.w8("wTrainerClass", C(n))
    gx.call("PlayBattleMusic", on_return=lambda: gx.w8("wCurOpponent", 0))
    check(f"music: the Kanto class {n} is unchanged", songs[-1:] == [C(want)], songs)

# ------------------------------------------------------------------------------------------------ the defeat-speech name
for n, want in (("J_FALKNER", None), ("YOUNGSTER", "GAMIN")):
    gx.w8("wTrainerClass", C(n))
    for k, ch in enumerate(name_bytes("ALBERT") + b"\x00" * 6):
        gx.w8("wTrainerName", ch, k)
    gx.call("SaveTrainerName")
    got = bytes(gx.r8("wNameBuffer", k) for k in range(8)).split(END)[0]
    if want is None:
        check(f"SaveTrainerName: a Johto class answers the trainer's own name ({n})", got == bytes(CM[c] for c in "ALBERT"), got)
    else:
        check(f"SaveTrainerName: a Kanto class still answers its own string ({n})", got == bytes(CM[c] for c in want), got)

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
