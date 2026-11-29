"""B6.4: where an egg is excluded (unit checks of the routines, eggs injected in the debug
party: slots 1 and 2 are eggs of a Pikachu with 3 cycles left and an Eevee with 30).

  - IsPartyMonEgg: z for the eggs only, bc / de / hl kept;
  - HealParty leaves the eggs at 0 HP and heals the rest; ChangeHappiness and HappinessStep
    leave the hatch counter (the happiness byte) alone;
  - field moves: an egg knowing Cut is not the mon FindPartyMonWithMove finds, the START
    menu lists no field move for it, CanUseFieldMoveWithHM says no;
  - PartyMenuChosen: an egg picked in the menus of items / TMs / stones / Move Tutor / the
    no-egg menus is refused with its text; the START menu, the battle menu and the swap
    let it through (and wCurPartySpecies = EGG); a mon that is not an egg is always accepted;
  - PrintNoWillText: "an egg cannot fight" for an egg, "no will to fight" otherwise;
  - CountPartyNonEggs, PartyHasEgg, CheckDepositKeepsAMon (the PC), GetFirstNonEggHappiness
    (its value and its party index);
  - Hall of Fame record numbers without the eggs;
  - FollowerHidden for an egg lead, even with HP;
  - tables: name OEUF, dex number 0, no evolution nor move; PlayCry(EGG) does nothing."""
import re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

gx = GX("b64_egg_matrix", video=False)
gx.boot_debug()
C = gx.const
EGG = C("EGG")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def carry(r):
    return bool(r["F"] & 0x10)


def zero(r):
    return bool(r["F"] & 0x80)


def species(i):
    return gx.mem(gx.addr("wPartySpecies") + i)


def mon(field, i):
    return gx.r8("wPartyMon1" + field, i * 44)


def set_mon(field, i, v):
    gx.w8("wPartyMon1" + field, v, i * 44)


def hp(i):
    return gx.r16("wPartyMon1HP", i * 44)


def party():
    n = gx.r8("wPartyCount")
    assert n == 6, n
    gx.make_egg(1, cycles=3, species="PIKACHU")
    gx.make_egg(2, cycles=30, species="EEVEE")
    for i in (0, 3, 4, 5):
        set_mon("Happiness", i, 70)


def screen():
    return " | ".join(gx.screen_text(0, r).strip() for r in range(12, 18) if gx.screen_text(0, r).strip())


def call_text(label, regs=None, frames=600):
    """Run a routine that prints a text: (registers on exit, the longest box text seen).
    A is pressed every 40 frames once some text is on screen."""
    done = gx.call_async(label, regs)
    seen, since = "", 0
    for _ in range(frames):
        gx.tick()
        if done():
            break
        s = " ".join(gx.screen_text(1, r, 18).strip() for r in range(13, 17)).strip()
        if s:
            since += 1
            if len(s) > len(seen):
                seen = s
            if since % 40 == 0:
                gx.press("a", after=0)
    else:
        raise TimeoutError(label)
    return done.result, seen


party()
EGGS = (1, 2)

# ---------------------------------------------------------------- the helper
for i in range(6):
    r = gx.call("IsPartyMonEgg", {"A": i, "B": 0x12, "C": 0x34, "D": 0x56, "E": 0x78, "HL": 0x9ABC})
    check(f"IsPartyMonEgg({i})", zero(r) == (i in EGGS) and r["A"] == species(i)
          and (r["B"], r["C"], r["D"], r["E"], r["HL"]) == (0x12, 0x34, 0x56, 0x78, 0x9ABC),
          f"z={zero(r)} a={r['A']:#x}")

# ---------------------------------------------------------------- tables
rom = (REPO / "pokered_debug.gbc").read_bytes()


def rom_at(label, off=0, n=1):
    bank, addr = gx.sym[label]
    o = (bank * 0x4000 + addr - (0x4000 if bank else 0)) + off
    return rom[o:o + n]


names = rom_at("MonsterNames", (EGG - 1) * 10, 10)
check("name of EGG", names == bytes([0x8E, 0x84, 0x94, 0x85, 0x50, 0x50, 0x50, 0x50, 0x50, 0x50]), names.hex())
check("dex number of EGG", rom_at("PokedexOrder", EGG - 1)[0] == 0)
ptr = int.from_bytes(rom_at("EvosMovesPointerTable", (EGG - 1) * 2, 2), "little")
bank, base = gx.sym["EggEvosMoves"]
check("EGG: no evolution, no move", ptr == base and rom_at("EggEvosMoves", 0, 2) == b"\x00\x00", hex(ptr))
gx.w8("wPokedexNum", 0x77)
gx.call("PlayCry", {"A": EGG})
check("PlayCry(EGG) returns at once", gx.r8("wPokedexNum") == 0x77)
gx.call("PlayCry", {"A": C("PIKACHU")})
check("PlayCry(species) goes on", gx.r8("wPokedexNum") != 0x77)

# ---------------------------------------------------------------- healing and happiness
for i in range(6):
    gx.w16("wPartyMon1HP", 0 if i in EGGS else 1, i * 44)
gx.call("HealParty")
check("HealParty: eggs stay at 0 HP", all(hp(i) == 0 for i in EGGS), [hp(i) for i in range(6)])
check("HealParty: the others are healed", all(hp(i) == gx.r16("wPartyMon1MaxHP", i * 44) > 1 for i in (0, 3, 4, 5)))

for i in (0, 1, 2):
    gx.call("ChangeHappiness", {"D": i, "E": C("HAPPINESS_GAINLEVEL")})
check("ChangeHappiness: the counter of an egg stays", (mon("Happiness", 1), mon("Happiness", 2)) == (3, 30),
      (mon("Happiness", 1), mon("Happiness", 2)))
check("ChangeHappiness: a mon gains", mon("Happiness", 0) > 70, mon("Happiness", 0))

gx.w8("wHappinessStepCount", 0xFF)
gx.w8("wGXSaveVersion", gx.r8("wGXSaveVersion") | 0x80)  # the phase bit falls back to 0 on this step
before = [mon("Happiness", i) for i in range(6)]
gx.call("HappinessStep")
after = [mon("Happiness", i) for i in range(6)]
check("HappinessStep: eggs unchanged, the others +1",
      all(after[i] == before[i] for i in EGGS) and all(after[i] == before[i] + 1 for i in (0, 3, 4, 5)),
      (before, after))

# ---------------------------------------------------------------- field moves
CUT = C("CUT")
for i in range(6):
    for k in range(4):
        gx.w8("wPartyMon1Moves", 0, i * 44 + k)
gx.w8("wPartyMon1Moves", CUT, 1 * 44)  # the Pikachu egg knows Cut
r = gx.call("FindPartyMonWithMove", {"D": CUT})
check("FindPartyMonWithMove: only an egg knows Cut: nobody", not carry(r))
gx.w8("wPartyMon1Moves", CUT, 3 * 44)
r = gx.call("FindPartyMonWithMove", {"D": CUT})
check("FindPartyMonWithMove: the Kadabra, not the egg", carry(r) and gx.r8("wWhichPokemon") == 3,
      gx.r8("wWhichPokemon"))
gx.w8("wWhichPokemon", 1)
gx.w8("wMoveNum", CUT)
r = gx.call("CanUseFieldMoveWithHM")
check("CanUseFieldMoveWithHM: no for an egg", not carry(r))
for k in range(5):
    gx.w8("wFieldMoves", 0x55, k)
gx.w8("wWhichPokemon", 1)
gx.call("GetMonFieldMoves")
vals = [gx.r8("wFieldMoves", k) for k in range(5)]
check("GetMonFieldMoves: nothing for an egg (only STATS / ORDRE / RETOUR)", vals == [0x55] * 5,
      f"{vals}: the list was not even touched, the routine returned first")

# ---------------------------------------------------------------- the party menu
TYPES = {"NORMAL": 0, "USE_ITEM": 1, "BATTLE": 2, "TMHM": 3, "SWAP_MONS": 4, "EVO_STONE": 5,
         "TUTOR": 6, "NOEGG": 7, "DAYCARE": 8}
assert all(C(k + "_PARTY_MENU") == v for k, v in TYPES.items())
REFUSE = {"USE_ITEM": "Cela ne s'utilise", "TMHM": "Cela ne s'utilise", "EVO_STONE": "Cela ne s'utilise",
          "TUTOR": "Un OEUF ne peut", "NOEGG": "Un OEUF ne peut", "DAYCARE": "Un OEUF ne peut"}
for name, t in TYPES.items():
    for slot in (1, 3):
        gx.w8("wPartyMenuTypeOrMessageID", t)
        gx.w8("wCurrentMenuItem", slot)
        gx.w8("wWhichPokemon", 0)
        r, seen = call_text("PartyMenuChosen")
        egg_refused = slot == 1 and name in REFUSE
        check(f"PartyMenuChosen {name} slot {slot}: {'refused' if egg_refused else 'accepted'}",
              carry(r) == egg_refused and gx.r8("wWhichPokemon") == slot
              and gx.r8("wCurPartySpecies") == (EGG if slot == 1 else species(3))
              and gx.r8("wBattleMonSpecies2") == gx.r8("wCurPartySpecies")
              and (REFUSE[name] in seen if egg_refused else seen == ""), seen)
        gx.settle()
        gx.tick(20)

# ---------------------------------------------------------------- battle text
for slot, want in ((1, "se battre"), (4, "veut pas")):
    gx.w16("wPartyMon1HP", 0, slot * 44)
    gx.w8("wWhichPokemon", slot)
    r, text = call_text("PrintNoWillText")
    check(f"PrintNoWillText slot {slot}", want in text, text)
    gx.settle()
gx.w16("wPartyMon1HP", 100, 4 * 44)
gx.w16("wPartyMon1MaxHP", 100, 4 * 44)

# ---------------------------------------------------------------- counts, PC
r = gx.call("CountPartyNonEggs")
check("CountPartyNonEggs", r["E"] == 4, r["E"])
r = gx.call("PartyHasEgg")
check("PartyHasEgg: yes", carry(r))
saved = [species(i) for i in range(6)]
set_mon("Happiness", 0, 111)
r = gx.call("GetFirstNonEggHappiness")
check("GetFirstNonEggHappiness: slots 1-2 are eggs, the first mon is slot 0 (111, index 0)",
      not carry(r) and r["E"] == 111 and r["D"] == 0, (r["E"], r["D"]))
gx.set_mem(gx.addr("wPartySpecies"), EGG)
set_mon("Happiness", 0, 12)
set_mon("Happiness", 3, 200)
r = gx.call("GetFirstNonEggHappiness")
check("GetFirstNonEggHappiness: slots 0-2 are eggs, the first mon is slot 3 (200, index 3)",
      not carry(r) and r["E"] == 200 and r["D"] == 3, (r["E"], r["D"]))
for i in range(6):
    gx.set_mem(gx.addr("wPartySpecies") + i, EGG)
r = gx.call("GetFirstNonEggHappiness")
check("GetFirstNonEggHappiness: only eggs: carry", carry(r))
for i in range(6):
    gx.set_mem(gx.addr("wPartySpecies") + i, saved[i])


def deposit(selected, others_eggs):
    """CheckDepositKeepsAMon with slot `selected` chosen, the slots in others_eggs eggs."""
    for i in range(6):
        gx.set_mem(gx.addr("wPartySpecies") + i, EGG if i in others_eggs else saved[i] if i not in EGGS else EGG)
    gx.w8("wWhichPokemon", selected)
    gx.w8("wCurPartySpecies", gx.mem(gx.addr("wPartySpecies") + selected))
    r, text = call_text("CheckDepositKeepsAMon")
    deposit.text = text
    return carry(r)


check("PC: a mon with others that fight: allowed", not deposit(0, ()))
check("PC: an egg: allowed", not deposit(1, ()))
check("PC: the only mon that is not an egg: refused", deposit(0, (3, 4, 5)) and "combattre" in deposit.text, deposit.text)
check("PC: the other one of two: allowed", not deposit(0, (4, 5)))
for i in range(6):
    gx.set_mem(gx.addr("wPartySpecies") + i, saved[i])
gx.settle()

# ---------------------------------------------------------------- Hall of Fame
for idx, want in ((0, 0), (3, 1), (4, 2), (5, 3)):
    gx.w8("wHoFPartyMonIndex", idx)
    r = gx.call("EggHoFRecordIndex")
    check(f"HoF record number of party slot {idx}", r["E"] == want, r["E"])
r = gx.call("EggHoFRecordCount")
check("HoF record count", r["E"] == 4, r["E"])

# ---------------------------------------------------------------- follower
gx.set_bit("wOptions3", C("BIT_FOLLOWER_OFF"), False)
gx.w16("wPartyMon1HP", 50, 0)
gx.set_mem(gx.addr("wPartySpecies"), EGG)
gx.w8("wFollowerTilesSpecies", EGG)
r = gx.call("FollowerHidden")
check("FollowerHidden: an egg lead (even with HP)", carry(r))
# (the other conditions of FollowerHidden: position, OAM room... make a mon's follower
# state depend on the map; the egg branch is the first test of the species)
gx.close()
print("all OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
