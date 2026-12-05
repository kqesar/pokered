"""B9.12 (data): the 87 species whose abilities changed, as the addendum lists them (docs/batch9-abilities-complete.md "Species
whose abilities change (87)"), against MonAbilities in the built ROM. No emulator. It is an independent reading of the same
data b94_data.py checks against Appendix A: the table of the addendum is typed by hand, the appendix is generated.

  changed    every row of the addendum, expanded to its species (dex numbers "1-3", "35, 173", "114, 465"), has the "now" slots 1 / 2 and
             hidden ability in MonAbilities; the rows hold 87 species; "unchanged" rows (RONFLEX, GOINFREX) keep their slots 1 / 2
  stand-ins  no species has a stand-in left: the abilities the addendum calls "(stand-in)" are gone from those species
  reachable  every ability is on at least one species except the five Mega-only ones (93-96, 127: only GetMegaAbility answers
             them); the species of a given ability is found from the table, never by name (the helper the later steps' tests use)
  slots      ability 1 / 2 / hidden counts of the whole table: 193 / 123 / 186; every species has an ability 1"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO, _parse_sym  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def text_of(path):
    return (REPO / path).read_text(encoding="utf-8")


ROM = (REPO / "pokered_debug.gbc").read_bytes()
SYM = _parse_sym(REPO / "pokered_debug.sym")


def rom(label, size):
    bank, addr = SYM[label]
    off = addr if bank == 0 else bank * 0x4000 + (addr - 0x4000)
    return ROM[off:off + size]


ENC, DEC = {}, {}
for line in open(REPO / "constants/charmap.asm", encoding="utf-8"):
    m = re.match(r'\s*charmap "([^"<]+)",\s*\$([0-9a-f]{2})\s', line)
    if m and ord(m.group(1)[0]) < 0x3000:
        ENC[m.group(1)] = int(m.group(2), 16)
        DEC[int(m.group(2), 16)] = m.group(1)
END = ENC["@"]

ids = re.findall(r"^\tconst ABILITY_(?!FAMILY)(\w+)\s*;\s*(\d+)", text_of("constants/ability_ids.asm"), re.M)
ids = ids[:128]  # Lot 13a: stage V (128-144) is data only, see johto/b13a_data
N = len(ids) - 1
raw = rom("AbilityNames", N * 14)
NAME = {}
for i in range(N):
    field = raw[i * 14:(i + 1) * 14]
    NAME[i + 1] = "".join(DEC[b] for b in field[:field.index(END)])
ID = {v: k for k, v in NAME.items()}
check("127 abilities", N == 127, N)

species_names = re.findall(r'^\s*dname "([^"]*)"', text_of("data/pokemon/names.asm"), re.M)
INDEX = {n: i + 1 for i, n in enumerate(species_names)}
consts = text_of("constants/pokemon_constants.asm")
NUM_INDEXES = len(re.findall(r"^\tconst ", consts.split("DEF NUM_POKEMON_INDEXES")[0], re.M)) - 1
table = rom("MonAbilities", (NUM_INDEXES + 1) * 3)
ROW = {i + 1: tuple(table[i * 3:i * 3 + 3]) for i in range(NUM_INDEXES + 1)}


def species_with(ability, slots=(0, 1, 2)):
    """The species indexes that have `ability` (a name or a number) in one of `slots`: how a test picks a species."""
    a = ID[ability] if isinstance(ability, str) else ability
    return sorted(i for i, r in ROW.items() if any(r[s] == a for s in slots))


# ---------------------------------------------------------------- the addendum's table
section = text_of("docs/batch9-abilities-complete.md").split("### Species whose abilities change (87)")[1].split("Slot 1 changes for")[0]


def dex_numbers(cell):
    out = []
    for part in cell.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out += range(int(a), int(b) + 1)
        else:
            out.append(int(part))
    return out


# national dex number -> species name through Appendix A (the only table that has both)
DEX = {int(m.group(1)): m.group(2).strip() for m in re.finditer(r"^\| (\d+) \| ([^|]+?) \| ", text_of("docs/batch9-plan.md").split("## Appendix A")[1], re.M)}
rows_checked, species_changed, bad, stand_in_left = 0, set(), [], []
for line in section.splitlines():
    m = re.match(r"^\| ([\d, -]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", line)
    if not m:
        continue
    nums, names, before, hidden_before, now, hidden_now = (x.strip() for x in m.groups())
    rows_checked += 1
    dex = dex_numbers(nums)
    listed = [n.strip() for n in names.split(",")]
    if len(dex) != len(listed) or [DEX.get(d) for d in dex] != listed:
        bad.append((nums, "names do not match the dex numbers", [DEX.get(d) for d in dex], listed))
        continue
    for name in listed:
        idx = INDEX[name]
        species_changed.add(idx)
        got = ROW[idx]
        if now == "unchanged":
            want = (got[0], got[1], ID[hidden_now])
            if got[2] != ID[hidden_now]:
                bad.append((name, "hidden", NAME.get(got[2]), hidden_now))
            # the slots 1 / 2 keep what they were: the "before" cell lists them ("A or B / C": the species had one of the first two)
            options = [x.strip() for x in re.split(r" or | / ", before)]
            if not (NAME.get(got[0]) in options and (not got[1] or NAME.get(got[1]) in options)):
                bad.append((name, "slots 1 / 2 changed although the row says unchanged", [NAME.get(x) for x in got[:2]], before))
            continue
        a = [x.strip() for x in now.split(" / ")]
        want = (ID[a[0]], ID[a[1]] if len(a) > 1 else 0, ID[hidden_now] if hidden_now != "-" else 0)
        if got != want:
            bad.append((name, [NAME.get(x, "-") for x in got], [NAME.get(x, "-") for x in want]))
        if "stand-in" in before:
            stand_in_left.append((name, before)) if ID[before.split(" (")[0]] in got else None
check("the addendum's table has its 51 rows", rows_checked == 51, rows_checked)
check("the rows hold 87 species", len(species_changed) == 87, len(species_changed))
check("every row's slots 1 / 2 and hidden ability are in MonAbilities (names, dex numbers and abilities all agree)", not bad, bad[:4])
check("no stand-in is left (SABELETTE, CHETIFLOR, JOLIFLOR, PHYLLALI, GIVRALI ... lost their made-up ability)", not stand_in_left, stand_in_left)
check("those five species spot-checked by hand: SABELETTE VOILE SABLE, PHYLLALI FEUILLE GARDE, GIVRALI RIDEAU NEIGE, TARPAUD hidden CRACHIN, EVOLI hidden ANTICIPATION",
      ROW[INDEX["SABELETTE"]][0] == ID["VOILE SABLE"] and ROW[INDEX["PHYLLALI"]][0] == ID["FEUILLE GARDE"]
      and ROW[INDEX["GIVRALI"]][0] == ID["RIDEAU NEIGE"] and ROW[INDEX["TARPAUD"]][2] == ID["CRACHIN"] and ROW[INDEX["EVOLI"]][2] == ID["ANTICIPATION"])

# ---------------------------------------------------------------- reachable, counts
mega_only = [93, 94, 95, 96, 127]
missing = [a for a in range(1, N + 1) if a not in mega_only and not species_with(a)]
check("every ability but the five Mega-only ones is on at least one species", not missing, [NAME[a] for a in missing])
check("the five Mega-only abilities (93-96, 127) are on no species", all(not species_with(a) for a in mega_only), [NAME[a] for a in mega_only])
check("slots 1 / 2 / hidden hold 193 / 123 / 186 species, every species has an ability 1",
      tuple(sum(1 for i, r in ROW.items() if r[s] and i <= NUM_INDEXES) for s in range(3)) == (193, 123, 186),
      tuple(sum(1 for r in ROW.values() if r[s]) for s in range(3)))
print("example, species with FEUILLE GARDE:", [species_names[i - 1] for i in species_with("FEUILLE GARDE")])
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
