"""11.4 (f), generated trainer parties and party records with a species of 256 and above (docs/species16.md "11.4 (f)"). Debug ROM.

  record    ReadTrainer on the debug YOUNGSTER party (data/trainers/debug_parties.asm: party_flat 30, TEST_MON_1, TEST_MON_2): the party record
            carries the species WORD (11.2), the list holds the low bytes, struct byte 26 the high byte
  random    the post-game random trainer: RandomTrainerPool is a table of words (the debug ROM appends the three test species); with a seeded
            Random the six picks are exactly the pool entries the draws choose, 256+ ones included, in the list (low byte) and in byte 26;
            a duplicate is rejected by WORD (a pool entry that shares its low byte with another one is no duplicate: KANGASKHAN and TEST_MON_2)
            and by the real duplicate (the same word again is drawn again)
  mirror    the mirror match copies a party of 256+ words
usage: b114f_trainers.py"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
from battle16_tools import Battle16

gx = GX("b114f_trainers", feature="species16")
gx.boot_debug()
gx.encounters = False
C = gx.const
B = Battle16(gx)
S, HI = B.S, B.HI
T1, T2, T3 = B.T1, B.T2, B.T3
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def enemy_words():
    return [gx.r8("wEnemyMons", i * S) | gx.r8("wEnemyMons", i * S + HI) << 8 for i in range(gx.r8("wEnemyPartyCount"))]


# ================================================================ a party record
parties = (REPO / "data/trainers/parties.asm").read_text()
youngsters = parties.split("YoungsterData:")[1].split("IF DEF(_DEBUG)")[0]
n_youngster = len(re.findall(r"^\s+(?:party_flat|trainer_party)\b", youngsters, re.M))
gx.w8("wTrainerClass", C("YOUNGSTER"))
gx.w8("wTrainerNo", n_youngster + 1)
gx.call("ReadTrainer")
check("ReadTrainer, the debug YOUNGSTER party: two Pokémon, the words of TEST_MON_1 and TEST_MON_2 (list low bytes, struct byte 26), level 30",
      enemy_words() == [T1, T2] and gx.r8("wEnemyPartySpecies", 0) == T1 & 0xFF and gx.r8("wEnemyPartySpecies", 1) == T2 & 0xFF
      and gx.r8("wEnemyPartySpecies", 2) == 0xFF and gx.r8("wEnemyMons", S + 33) == 30, [hex(w) for w in enemy_words()])
check("... and no high byte is left in the argument bytes", gx.r8("wCurSpeciesHi") == 0 and gx.r8("wPokedexNumHi") == 0)
gx.w8("wTrainerNo", 1)
gx.call("ReadTrainer")
check("a Kanto YOUNGSTER party right after: Kanto words only (byte 26 = 0)", all(w < 0x100 for w in enemy_words()) and gx.r8("wEnemyPartyCount") > 0,
      [hex(w) for w in enemy_words()])

# ================================================================ the random trainer, seeded
pool_src = (REPO / "data/trainers/random_pool.asm").read_text()
body = pool_src.split("RandomTrainerPool:")[1]
kanto = re.findall(r"\b([A-Z][A-Z_0-9]+)\b", body.split("IF DEF")[0].replace("RANDOM_TRAINER_POOL_KANTO", ""))
pool = [C(n) for n in kanto] + [T1, T2, T3]
POOL = len(pool)
bank, addr = gx.sym["RandomTrainerPool"]
rom = gx.rom_path.read_bytes()
raw = rom[bank * 0x4000 + (addr - 0x4000 if bank else addr):][:2 * POOL]
check("the pool is a table of words in the ROM: the Kanto species, then the three test species (debug ROM), at most 255 entries",
      [raw[2 * i] | raw[2 * i + 1] << 8 for i in range(POOL)] == pool and len(kanto) == 88 and POOL < 256, (len(kanto), POOL))

queue = []
rf, mem = gx.pb.register_file, gx.pb.memory
vb_lo, vb_hi = gx.sym["VBlank"][1], gx.sym["DelayFrame"][1]
used = []


def rnd_hook(_):
    sp = rf.SP
    ret = mem[sp] | mem[sp + 1] << 8
    rf.PC = ret
    rf.SP = sp + 2
    if vb_lo <= ret < vb_hi:
        return
    v = queue.pop(0) if queue else 0
    used.append(v)
    mem[gx.addr("hRandomAdd")], mem[gx.addr("hRandomSub")], rf.A = v, v, v


gx.pb.hook_register(0, gx.sym["Random"][1], rnd_hook, None)


def random_trainer(draws, best_level=40):
    """ReadTrainer for RANDOM_TRAINER_NO with `draws` as the successive values of Random; the player's best level is `best_level`."""
    B.make_party((C("PIKACHU"), best_level))
    gx.w8("wTrainerNo", C("RANDOM_TRAINER_NO"))
    gx.w8("wTrainerClass", C("YOUNGSTER"))
    queue[:] = draws
    used.clear()
    gx.call("ReadTrainer")
    return enemy_words(), len(queue)


idx = lambda sp: pool.index(sp)
# pool indexes, then the level draws (0: the level is the best level)
draws = []
for sp in (T1, T2, T3, C("KANGASKHAN"), C("PIKACHU") if C("PIKACHU") in pool else C("SNORLAX"), C("MR_MIME")):
    draws += [idx(sp) if sp != C("KANGASKHAN") else idx(sp) + POOL, 0]  # (the draw is reduced modulo the size: + POOL stays the same index)
words, left = random_trainer(draws)
want = [T1, T2, T3, C("KANGASKHAN"), C("SNORLAX"), C("MR_MIME")]
check("the random trainer, six seeded picks: the words are the pool entries drawn (TEST_MON_1, 2, 3 and three Kanto species), all kept",
      words == want and left == 0, ([hex(w) for w in words], [hex(w) for w in want], left))
check("the list holds the low bytes and struct byte 26 the high bytes (the 256+ ones are 1)",
      [gx.r8("wEnemyPartySpecies", i) for i in range(6)] == [w & 0xFF for w in want]
      and [gx.r8("wEnemyMons", i * S + HI) for i in range(6)] == [w >> 8 for w in want])
check("KANGASKHAN (pool) and TEST_MON_2 (low byte KANGASKHAN) are two different species: both are in the party",
      C("KANGASKHAN") in words and T2 in words and T2 & 0xFF == C("KANGASKHAN"))
check("levels: the best level (40) minus the draw (0), at least 5", all(gx.r8("wEnemyMons", i * S + 33) == 40 for i in range(6)),
      [gx.r8("wEnemyMons", i * S + 33) for i in range(6)])

# a real duplicate (the same word twice) is drawn again; a duplicate of a 256+ species too
d2 = [idx(T3), 1, idx(T3), idx(T3), idx(T3), idx(C("MR_MIME")), 2, idx(T3), idx(C("SNORLAX")), 3, idx(T1), 0, idx(C("MR_MIME")), idx(C("DITTO")), 0, idx(C("DITTO")), idx(C("JYNX")), 0]
words, left = random_trainer(d2, best_level=30)
check("a duplicate (TEST_MON_3 drawn three times, MR_MIME twice) is rejected by its word and drawn again; the party has six different species",
      len(words) == 6 and len(set(words)) == 6 and words[0] == T3 and words[1] == C("MR_MIME") and T1 in words, ([hex(w) for w in words], left))
check("... the levels follow the draws (30 minus 1, 2, 3, 0...), at least 5", [gx.r8("wEnemyMons", i * S + 33) for i in range(2)] == [29, 28],
      [gx.r8("wEnemyMons", i * S + 33) for i in range(6)])

# the pool of the release: only Kanto words, and it is the old list byte for byte
src_old = pool_src
check("the release pool has no 256+ species (the debug ROM's three come after the Kanto ones, under IF DEF(_DEBUG))",
      "IF DEF(_DEBUG)" in src_old and "TEST_MON_1" in src_old.split("IF DEF(_DEBUG)")[1] and "TEST_MON" not in src_old.split("IF DEF(_DEBUG)")[0])

# ================================================================ the mirror match
B.make_party((T1, 33), (C("PIKACHU"), 20), (T3, 50))
gx.w8("wTrainerNo", C("MIRROR_TRAINER_NO"))
gx.w8("wTrainerClass", C("YOUNGSTER"))
gx.call("ReadTrainer")
check("the mirror match copies the party: the words, the levels (33, 20, 50) and the moves of each", enemy_words() == [T1, C("PIKACHU"), T3]
      and [gx.r8("wEnemyMons", i * S + 33) for i in range(3)] == [33, 20, 50]
      and all(gx.r8("wEnemyMons", i * S + 8, ) == gx.r8("wPartyMon1Moves", i * S) for i in range(3)), [hex(w) for w in enemy_words()])

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
