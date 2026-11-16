"""B5.8: the wild data as written in data/wild (no emulator). Every map with grass has 3
encounter rates and 3 tables of 10 slots (morning, day, night) with valid species and
levels; a map with no grass has 0, 0, 0 and no table; levels are the same slot by slot in
the three tables; the GX 4 % slot (docs/new-pokemon.md) holds the same species in all
three; the day table is the table the game had before the change (git, a859c106) and the
morning / night ones are what tools/gx/gen_timed_wild.py makes of it; water blocks are
single (not time-based); the ROM has no more than the files say."""
import re, subprocess, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import wild_data
import gen_timed_wild as gen

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


species = wild_data.species_constants()
maps = wild_data.wild_maps()
gx_slot = gen.gx_slot_species()
grass_maps = {m: r for m, r in maps.items() if any(r["rates"])}
none_maps = {m: r for m, r in maps.items() if not any(r["rates"])}
print(f"{len(maps)} map entries, {len(grass_maps)} with grass")
check("there are maps with grass and maps without", len(grass_maps) > 40 and len(none_maps) >= 1)

bad = []
for m, r in sorted(grass_maps.items()):
    if len(r["grass"]) != 3 or any(len(t) != 10 for t in r["grass"]):
        bad.append((m, "tables"))
    if len(r["rates"]) != 3 or not all(1 <= x <= 255 for x in r["rates"]):
        bad.append((m, "rates", r["rates"]))
    for t in r["grass"]:
        for lv, sp in t:
            if sp not in species or not 1 <= lv <= 100:
                bad.append((m, lv, sp))
check("every grass map: 3 rates in 1-255, 3 tables of 10, valid species and levels", not bad, bad[:5] or "ok")

check("a map with no grass: rates 0, 0, 0 and no table",
      all(r["rates"] == [0, 0, 0] and r["grass"] == [] for r in none_maps.values()), sorted(none_maps)[:3])

bad = [m for m, r in grass_maps.items()
       if any(r["grass"][0][i][0] != r["grass"][1][i][0] or r["grass"][2][i][0] != r["grass"][1][i][0] for i in range(10))]
check("levels are the same slot by slot in the three tables", not bad, bad)

bad = [(m, i) for m, r in grass_maps.items() for i in range(10)
       if r["grass"][1][i][1] in gx_slot and i == gen.GX_SLOT
       and not (r["grass"][0][i] == r["grass"][1][i] == r["grass"][2][i])]
holders = sorted(m for m, r in grass_maps.items() if r["grass"][1][gen.GX_SLOT][1] in gx_slot)
check(f"the GX 4 % slot ({gen.GX_SLOT}) holds the same species in the 3 tables", not bad and len(holders) >= 12,
      f"{len(holders)} maps: {', '.join(holders)}")
check("the GX 4 % species list is read from the docs", {"PICHU", "CLEFFA", "IGGLYBUFF", "TYROGUE", "MUNCHLAX", "MIME_JR"} <= gx_slot,
      sorted(gx_slot))

# the 10-slot odds stay (probabilities.asm): the 4 % slot is the 9th
prob = (REPO / "data/wild/probabilities.asm").read_text()
odds = [int(x) for x in re.findall(r"^\twild_chance +(\d+)", prob, re.M)]
check("the encounter slot odds are unchanged (10 slots, sum 256)", len(odds) == 10 and sum(odds) == 256 and odds[8] == 11, odds)

# the day table is the pre-change table
try:
    old = {}
    for f in sorted((REPO / "data/wild/maps").glob("*.asm")):
        text = subprocess.run(["git", "-C", str(REPO), "show", f"a859c106:data/wild/maps/{f.name}"],
                              capture_output=True, text=True, check=True).stdout
        for label, body in zip(re.findall(r"^(\w+WildMons):", text, re.M), re.split(r"^\w+WildMons:\n", text, flags=re.M)[1:]):
            old[label] = body
    have_git = True
except subprocess.CalledProcessError:
    have_git = False
if have_git:
    new = wild_data._blocks()
    bad = []
    for label, body in old.items():
        o = re.search(r"def_grass_wildmons (\d+)", body)
        oentries = [(int(a), b) for a, b in re.findall(r"^\tdb +(\d+), (\w+)", body[:body.index("end_grass_wildmons")], re.M)]
        n = wild_data.parse_record(new[label])
        if int(o.group(1)) == 0:
            if any(n["rates"]):
                bad.append((label, "gained grass"))
        elif n["grass"][1] != oentries or n["rates"][1] != int(o.group(1)):
            bad.append((label, "day table changed"))
        ow = body[body.index("def_water_wildmons"):]
        nw = new[label][new[label].index("def_water_wildmons"):]
        if ow != nw and label != "SeaRoutesWildMons":  # (its table was missing: see below)
            bad.append((label, "water changed"))
    check(f"day table + rate and water block equal the ones of a859c106, in all {len(old)} records", not bad, bad[:5] or "ok")
else:
    print("SKIP day table vs a859c106 (no git history here)")

# the files are what the generator makes of their day tables
bad = []
for path in sorted((REPO / "data/wild/maps").glob("*.asm")):
    head, rates, day, water = gen.parse(path)
    if not any(rates):
        continue
    crystal, night_rules, morning_rules = gen.CRYSTAL.get(path.stem, (None, {}, {}))
    exp = [gen.transform(day, morning_rules, gx_slot), day, gen.transform(day, night_rules, gx_slot)]
    got = wild_data.parse_record(path.read_text())["grass"]
    if exp != got:
        bad.append(path.stem)
check("every table = the generator's output for its day table (gen_timed_wild.py is up to date)", not bad, bad)

# the rates: 1 : 1 : 1 except where Crystal differs
odd = {m: r["rates"] for m, r in grass_maps.items() if len(set(r["rates"])) > 1}
check("encounter rates differ between the periods only in Diglett's Cave (Crystal 4 : 2 : 8)",
      list(odd) == ["DIGLETTS_CAVE"] and odd["DIGLETTS_CAVE"][0] == 2 * odd["DIGLETTS_CAVE"][1]
      and odd["DIGLETTS_CAVE"][2] == 4 * odd["DIGLETTS_CAVE"][1], odd)

# water: one block, 0 or 10 entries, no night variant
bad = [m for m, r in maps.items() if len(r["water"]) not in (0, 10) or (r["water_rate"] == 0) != (not r["water"])]
check("water (Surf): a single rate and table per map, not time-based", not bad, bad)
check("Routes 19 / 20 (SeaRoutes) have their surf table: it was missing before B5.8 and the engine read the next record's bytes",
      len(maps["ROUTE_19"]["water"]) == 10 and maps["ROUTE_19"]["water_rate"] == 5)
check("some maps have surf data", sum(1 for r in maps.values() if r["water_rate"]) >= 5)

# changed maps (the doc table lists them): some night tables differ from the day one
changed = sorted(m for m, r in grass_maps.items() if r["grass"][2] != r["grass"][1])
night_only = {sp for m in changed for lv, sp in grass_maps[m]["grass"][2]} - {sp for m in changed for lv, sp in grass_maps[m]["grass"][1]}
check("at least 12 maps change at night", len(changed) >= 12, f"{len(changed)}: {', '.join(changed)}")
count = lambda period, sp: sum(1 for m in grass_maps.values() for t in [m["grass"][period]] for _, s in t if s == sp)
check("night brings Venonat, Oddish, Gastly, Haunter (not there by day on the changed maps)",
      {"VENONAT", "ODDISH", "GASTLY", "HAUNTER"} <= night_only, sorted(night_only))
check("more Zubat, Rattata and Meowth at night, fewer Pidgey, Spearow, Ekans (Crystal's night / day species)",
      count(2, "ZUBAT") > count(1, "ZUBAT") and count(2, "RATTATA") > count(1, "RATTATA") and count(2, "MEOWTH") > count(1, "MEOWTH")
      and count(2, "PIDGEY") < count(1, "PIDGEY") and count(2, "SPEAROW") < count(1, "SPEAROW") and count(2, "EKANS") < count(1, "EKANS"),
      {s: (count(1, s), count(2, s)) for s in ("ZUBAT", "RATTATA", "MEOWTH", "PIDGEY", "SPEAROW", "EKANS")})
check("Route 2 changes in the morning (Crystal: Ledyba / Ledian)", grass_maps["ROUTE_2"]["grass"][0] != grass_maps["ROUTE_2"]["grass"][1])
check("Route 1: Pidgey by day, Zubat by night (Crystal: Pidgey / Hoothoot)",
      "PIDGEY" in {s for _, s in grass_maps["ROUTE_1"]["grass"][1]} and "PIDGEY" not in {s for _, s in grass_maps["ROUTE_1"]["grass"][2]}
      and "ZUBAT" in {s for _, s in grass_maps["ROUTE_1"]["grass"][2]})

# the sources of the grid: the macro asserts the size of each block at assembly time
macro = (REPO / "macros/asserts.asm").read_text()
check("def_grass_wildmons / end_grass_wildmons assert the block size", "GRASSDATA_LENGTH == x" in macro and "3 == x" in macro)

sys.exit(0 if ok else 1)
