"""11.4 (e), Kanto parity of the Pokédex: one seeded session on the RELEASE ROM of the build before this sub-step (lot11-int, `GX_BASE_DIR`, default
/var/tmp/gx/114e/base: pokered.gbc and its .sym) and on this one gives the same log. `Random` is a seeded LCG (the call from VBlank is a no-op).
Both sessions run in parallel from the same v5 fixture with the dex emptied. Logged after each step: the 18 rows of the screen, the 50 flag bytes,
and the bytes that carry a species or a number (wPokedexNum, wPokedexNumHi, wCurPartySpeciesHi):

  seen         wild battles against 6 Kanto species (the enemy HUD, the flags)
  owned        AddPartyMon (party and box), GivePokemon (a gift, party and box), a hatch, a Rare Candy evolution (the evolved species is flagged), the capture
               of a wild Pokémon with a Poké Ball, DisplayPokedex (an NPC's entry: marked seen), the status screen's number
  the list     the Pokédex menu with a pattern of seen and owned flags: the first page, Right to the end and back with Left, Down and Up past the page, the
               panel counts, the side menu (INFO of a species of the first and of the last rows, CRY, AREA), the data screen and its two pages
  counts       the START menu's save screen (PrintNumOwnedMons / PrintNumSeenMons), DisplayDexRating (the counts, the rating text, hDexRatingNumMonsOwned) at 4
               counts, the owned count the Oak's aides and the posters read (CountSetBits there, CountDexOwnedSat here: the same number below 256)
Skipped (exit 0) when the base build is missing.  usage: b114e_kanto_parity_dex.py"""
import json
import os
import subprocess
import sys
import pathlib

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parents[1] / "happiness"))
BASE = pathlib.Path(os.environ.get("GX_BASE_DIR", "/var/tmp/gx/114e/base"))
FIXTURE = HERE.parents[1] / "save-compat/fixtures/v5_gx100_base"


def session(which, out):
    from harness import GX, PROMPT, REPO
    import evolution_tools as E
    rom_dir = BASE if which == "base" else REPO
    g = GX(f"b114e_parity_{which}", debug=False, rom_dir=rom_dir, sav=f"{FIXTURE}.sav", rtc=f"{FIXTURE}.rtc", feature="species16", video=False)
    g.encounters = False
    C = g.const
    log = []
    state = {"x": 0xD3C1EB, "n": 0}
    rf, mem = g.pb.register_file, g.pb.memory
    timing_call = g.timing_random_caller()  # VBlank and NPC walking calls are frame-timed: no-ops (tests/README.md)
    HADD, HSUB = g.addr("hRandomAdd"), g.addr("hRandomSub")

    def rnd_hook(_):
        sp = rf.SP
        ret = mem[sp] | mem[sp + 1] << 8
        rf.PC = ret
        rf.SP = sp + 2
        if timing_call(ret):
            return
        state["x"] = (state["x"] * 1103515245 + 12345) & 0x7FFFFFFF
        v = state["x"] >> 13
        mem[HADD], mem[HSUB], rf.A = v & 0xFF, (v >> 8) & 0xFF, v & 0xFF
        state["n"] += 1

    assert g.continue_game()
    g.settle(stable=20)
    g.pb.hook_register(0, g.sym["Random"][1], rnd_hook, None)
    g.watch("HandleMenuInput", "PokedexGXShowPage", "ShowPokedexDataInternal", "PokedexGXWaitForButton")
    S = C("PARTYMON_STRUCT_LENGTH")
    owned, seen = g.addr("wPokedexOwned"), g.addr("wPokedexSeen")

    def flags():
        return bytes(g.mem(owned + i) for i in range(50)).hex()

    def rows():
        return [g.screen_text(0, r, 20) for r in range(18)]

    def snap(tag, screen=True):
        # (wPokedexNum is wNumSetBits, the scratch of the counts: its leftover after a count is not a behaviour, the base's last CountSetBits and
        # this build's last CountSetBits (the SRAM range) differ in it)
        num = None if tag.startswith(("counts", "rating")) else g.r8("wPokedexNum")
        log.append([tag, flags(), [num, g.r8("wPokedexNumHi"), g.r8("wCurPartySpeciesHi")], rows() if screen else None, state["n"]])

    def clear_dex(pattern=None):
        for i in range(50):
            g.set_mem(owned + i, 0)
        for n in pattern or ():
            kind, n = n
            a = (owned if kind == "o" else seen) + (n - 1) // 8
            g.set_mem(a, g.mem(a) | 1 << ((n - 1) % 8))

    def run_call(label, regs=None, max_frames=3600):
        done = g.call_async(label, regs)
        for _ in range(max_frames):
            if done():
                return done.result
            if g.on_screen("surnom") and g.on_screen("OUI") and g.on_screen("NON"):
                g.tick(10)
                g.press("down", after=6)
                g.press("a", after=20)
                continue
            if g.hits[PROMPT] > g._prompts_done:
                g.tick(6)
                g.press("a", after=0)
            g.tick()
        raise TimeoutError("run_call " + label)

    def party(*mons):
        g.w8("wPartyCount", 0)
        g.w8("wPartySpecies", 0xFF)
        for sp, lv in mons:
            g.w8("wCurPartySpecies", C(sp))
            g.w8("wCurPartySpeciesHi", 0)
            g.w8("wCurEnemyLevel", lv)
            g.w8("wMonDataLocation", 0x40)
            g.call("AddPartyMon")
            g.w8("wMonDataLocation", 0)

    # ---- seen: wild battles
    party(("PIKACHU", 40))
    clear_dex()
    for sp in ("RATTATA", "PIDGEY", "ZUBAT", "MEWTWO", "EEVEE", "PORYGON"):
        g.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
        g.w8("wCurEnemyLevel", 12)
        g.w8("wCurOpponent", C(sp))
        assert g.battle_menu()
        snap(f"wild-{sp}")
        g.run_away()
        g.settle(stable=30, button="b")
    snap("after-wild", False)

    # ---- owned: AddPartyMon, box, gifts
    clear_dex()
    for sp in ("BULBASAUR", "MEW", "PORYGON", "ANNIHILAPE", "KANGASKHAN"):
        party(("PIKACHU", 40), (sp, 7))
        snap(f"add-{sp}", False)
    g.w8("wPartyCount", 6)
    for sp in ("RHYDON", "NIDORAN_M"):
        g.w8("wBoxCount", 0)
        g.w8("wBoxSpecies", 0xFF)
        clear_dex()
        run_call("GivePokemon", {"B": C(sp), "C": 9})
        g.settle(stable=30)
        snap(f"gift-box-{sp}", False)
    party(("PIKACHU", 40))
    clear_dex()
    for sp in ("CHARMANDER", "SYLVEON"):
        run_call("GivePokemon", {"B": C(sp), "C": 5})
        g.settle(stable=30)
        snap(f"gift-party-{sp}", False)
        g.w8("wPartyCount", 1)
        g.w8("wPartySpecies", 0xFF, 1)

    # ---- the hatch (the struct of an egg of a species, HatchMakeMon marks it owned and seen)
    party(("PIKACHU", 40), ("PIDGEY", 5))
    clear_dex()
    g.w8("wWhichPokemon", 1)
    g.call("HatchMakeMon", max_frames=3000, button="b")
    snap("hatch-PIDGEY", False)

    # ---- an evolution (Rare Candy: the new species is marked)
    E.at_time(g, 12)
    g.give_item("RARE_CANDY", 9)
    E.make_mon(g, 1, "PIDGEY", 17, 0, ["TACKLE"])
    clear_dex()
    E.use_item_on(g, "RARE_CANDY", 1)
    g.settle(stable=30, button="b")
    snap("evolve-PIDGEY")
    g.settle(stable=30, button="b")

    # ---- DisplayPokedex (an NPC shows an entry and marks it seen) and the status screen's number
    clear_dex()
    done = g.call_async("DisplayPokedex", regs={"A": C("MEW")})
    for i in range(1200):
        g.tick()
        if done():
            break
        if i % 50 == 49:
            g.press("b", after=4)
    snap("DisplayPokedex-MEW", False)
    g.settle(stable=30, button="b")

    # ---- the list
    pat = [("s", n) for n in range(1, 194, 3)] + [("o", n) for n in range(1, 194, 5)] + [("s", 193), ("s", 192), ("o", 150), ("s", 150)]
    clear_dex(pat)
    g.start_menu("POKéDEX")
    g.until_called("HandleMenuInput", None, max_frames=600)
    g.tick(40)
    snap("list-first")
    for _ in range(40):
        g.press("right", after=5)
    g.tick(8)
    snap("list-right-end")
    g.press("down", after=6)
    snap("list-down-at-end", False)
    for _ in range(3):
        g.press("left", after=5)
    g.tick(8)
    snap("list-left-3")
    for _ in range(9):
        g.press("down", after=6)
    g.tick(8)
    snap("list-down-9")
    for _ in range(20):
        g.press("up", after=6)
    g.tick(8)
    snap("list-up-20")
    # the side menu of the first row (BULBASAUR, owned): the data screen and its pages
    for _ in range(40):
        g.press("left", after=4)
    g.press("a", after=30)
    g.tick(30)
    snap("side-menu")
    g.press("a")
    assert g.until_called("PokedexGXWaitForButton", "a", max_frames=2400)
    g.tick(20)
    snap("data-1")
    for k in range(2):
        shown = g.hits["PokedexGXShowPage"]
        g.press("a")
        g.until(lambda: g.hits["PokedexGXShowPage"] > shown, None, max_frames=600)
        g.tick(30)
        snap(f"data-page-{k + 2}")
    g.press("a")
    g.tick(90)
    snap("back-to-list")
    g.press("b", after=30)
    g.press("b", after=30)
    g.settle(stable=30, button="b")
    snap("after-list", False)

    # ---- counts
    for k, (n_s, n_o) in enumerate(((3, 1), (40, 12), (150, 120), (193, 193))):
        clear_dex([("s", n) for n in range(1, n_s + 1)] + [("o", n) for n in range(1, n_o + 1)])
        done = g.call_async("PrintNumSeenMons", regs={"HL": g.addr("wTileMap") + 20 * 4 + 4})
        for _ in range(40):
            g.tick()
            if done():
                break
        done = g.call_async("PrintNumOwnedMons", regs={"HL": g.addr("wTileMap") + 20 * 5 + 4})
        for _ in range(40):
            g.tick()
            if done():
                break
        snap(f"counts-{n_s}-{n_o}")
        if which == "base":
            g.call("CountSetBits", regs={"HL": owned, "B": 25})
            sat = g.r8("wNumSetBits")
        else:
            sat = g.call("CountDexOwnedSat")["A"]
        log.append(["oak-count", n_o, sat])
        # DisplayDexRating: the first box (the counts and the rating text), read while it is up
        g.give_item("POKE_BALL", 1)
        done = g.call_async("DisplayDexRating")
        shots = []
        for i in range(1400):
            g.tick()
            if done():
                break
            if g.hits[PROMPT] > g._prompts_done and i % 3 == 0:
                shots.append(rows())
                g.press("a", after=2)
        snap(f"rating-{n_s}-{n_o}", False)
        log.append(["rating-texts", n_s, n_o, shots, g.r8("hDexRatingNumMonsOwned")])
        g.settle(stable=20, button="b")
    log.append(["rng", state["n"]])
    g.close()
    pathlib.Path(out).write_text(json.dumps({"log": log}))
    print(which, "entries", len(log), "rng calls", state["n"])


if len(sys.argv) > 1 and sys.argv[1] == "run":
    session(sys.argv[2], sys.argv[3])
    sys.exit(0)

if not (BASE / "pokered.gbc").exists():
    print(f"SKIP: no base release build in {BASE}")
    sys.exit(0)
work = pathlib.Path(os.environ.get("GX_WORKDIR", "/tmp"))
outs = {w: work / f"b114e_parity_{w}.json" for w in ("base", "branch")}
procs = {w: subprocess.Popen([sys.executable, str(HERE), "run", w, str(outs[w])]) for w in outs}
rc = {w: p.wait() for w, p in procs.items()}
if any(rc.values()):
    print(f"FAIL a session failed: {rc}")
    sys.exit(1)
da, db = (json.loads(outs[w].read_text()) for w in ("base", "branch"))
a, b = da["log"], db["log"]
bad = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
ok = len(a) == len(b) and not bad
print(("OK  " if ok else "FAIL") + f" Kanto parity of the Pokédex (flags, counts, list, data screen and pages, rating): the two logs are equal ({len(a)} entries)"
      + ("" if not bad else f": first difference at {bad[0]} ({a[bad[0]][0]}): {str(a[bad[0]])[:300]} / {str(b[bad[0]])[:300]}"))
sys.exit(0 if ok else 1)
