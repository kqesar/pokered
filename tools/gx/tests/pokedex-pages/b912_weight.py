"""B9.12 GetSpeciesWeight (engine/pokemon/weight.asm), the weight reader B9.14 uses for Low Kick and HEAVY / LIGHT METAL.

  b = species index, c = Mega form (0 = none); hl = weight in 0.1 kg.
  species   every species the game has answers the weight of its Pokédex entry (read from the source, `dw` after the
            category and the height), checked on all of them; PIKACHU 60, SNORLAX 4600, MAGIKARP 100, ONIX 2100 as known
            values of the games
  mega      the 20 Mega Evolutions answer their own weight: data/pokemon/mega_weights.asm (20 words in MEGA_* order) and five
            PokeAPI values written here by hand; a form number that does not exist gives the species' own weight
  edge      index 0, an index past the last Pokémon and the egg give 0; bc is kept"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b912_weight", video=False)
gx.boot_debug()
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def text(path):
    return (gx.src / path).read_text(encoding="utf-8")


def weight(species, mega=0):
    r = gx.call("GetSpeciesWeight", {"B": species, "C": mega})
    return r["HL"], r["B"] << 8 | r["C"]


# the Pokédex entries of the source: label -> weight
entries = dict(re.findall(r"^(\w+DexEntry):\n\tdb \"[^\"]*@\"[^\n]*\n\tdb \d+\n\tdw (\d+)", text("data/pokemon/dex_entries.asm"), re.M))
order = re.findall(r"^\tdw (\w+DexEntry)$", text("data/pokemon/dex_entries.asm"), re.M)
check("one entry per Pokédex index", len(order) == C("NUM_POKEMON_INDEXES") and set(order) <= set(entries), (len(order), len(entries)))
bad = []
for i, label in enumerate(order, 1):
    w, bc = weight(i)
    if w != int(entries[label]) or bc != i << 8:
        bad.append((i, label, w, entries[label]))
check(f"all {len(order)} species answer the weight of their entry (bc kept)", not bad, bad[:5])
for name, known in (("PIKACHU", 60), ("SNORLAX", 4600), ("MAGIKARP", 100), ("ONIX", 2100)):
    check(f"{name} weighs {known / 10} kg", weight(C(name))[0] == known, weight(C(name))[0])

# Mega forms
megas = re.findall(r"^\tdw\s+(\d+) ; (MEGA_\w+)$", text("data/pokemon/mega_weights.asm"), re.M)
check("20 Mega weights in the table", len(megas) == C("NUM_MEGA_FORMS") == 20, len(megas))
bad = [(n, weight(C("PIKACHU"), C(n))[0], int(w)) for w, n in megas if weight(C("PIKACHU"), C(n))[0] != int(w)]
check("every Mega form answers its own weight whatever the species passed", not bad, bad[:5])
bad = [(n, C(n)) for _, n in megas if C(n) != 1 + [m for _, m in megas].index(n)]
check("the table is in MEGA_* order", not bad, bad[:3])
for name, known in (("MEGA_CHARIZARD_X", 1105), ("MEGA_MEWTWO_Y", 330), ("MEGA_STEELIX", 7400), ("MEGA_AERODACTYL", 790), ("MEGA_GENGAR", 405)):
    check(f"{name} weighs {known / 10} kg (PokeAPI)", weight(1, C(name))[0] == known, weight(1, C(name))[0])
check("a form that does not exist (21, 255) gives the species' own weight", weight(C("SNORLAX"), 21)[0] == 4600 and weight(C("SNORLAX"), 255)[0] == 4600)

# edge
check("index 0 gives 0", weight(0)[0] == 0)
check("an index past the last Pokémon gives 0", weight(C("NUM_POKEMON_INDEXES") + 1)[0] == 0 and weight(255)[0] == 0)
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
