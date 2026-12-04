"""11.4 (g), Kanto parity of the follower, the icons, the cries, the pictures and the colours: the same scripted session on the debug ROM of
the build before this sub-step (lot11-int, `GX_BASE_DIR`, default /var/tmp/gx/114g/base: pokered_debug.gbc and its .sym) and on this one, with only
Kanto species, gives the same log: the party menu in the three palette styles (screen, object palettes, icon tiles), the status screens (normal and
shiny), a wild battle (screen, palettes, cries; normal and shiny), the follower (tiles, palette 6, drawn OAM), an evolution, a hatching and a trade
animation (every picture loaded, the colours at the fades, the cries, the screens at fixed points). Skipped (exit 0) when the base build is missing.
usage: b114g_kanto_parity.py"""
import hashlib
import zlib
import json
import os
import subprocess
import sys
import pathlib

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
BASE = pathlib.Path(os.environ.get("GX_BASE_DIR", "/var/tmp/gx/114g/base"))


def session(which, out):
    from harness import GX, REPO
    from battle16_tools import Battle16
    import evolution16_tools as V
    import hatch_tools as H
    import species16_g_tools as G
    g = GX(f"b114g_parity_{which}", debug=True, rom_dir=BASE if which == "base" else REPO, feature="species16-g")
    g.boot_debug()
    g.encounters = False
    # the player's ID is rolled at boot (frame-timed Random) and the status screens show it: the same in both builds
    g.w8("wPlayerID", 0x12)
    g.w8("wPlayerID", 0x34, 1)
    C = g.const
    B = Battle16(g)
    ev = V.Evo16(g, B)
    S = B.S
    log = []

    def screen():
        return g.pb.screen.image.convert("RGB").copy()

    shots = {"n": 0}

    def sh(img):
        h = hashlib.sha1(img.tobytes()).hexdigest()
        if os.environ.get("GX_PARITY_SHOTS"):  # debugging: every hashed screen as a PNG, to diff two builds
            img.save(pathlib.Path(os.environ["GX_PARITY_SHOTS"]) / f"{which}_{shots['n']:03d}_{h[:6]}.png")
            shots["n"] += 1
        return h

    def pals():
        return [G.bg_palette(g, i) for i in range(8)] + [G.obj_palette(g, i) for i in range(8)]

    def vram(addr, n, bank=0):
        return bytes(g.pb.memory[bank, addr + i] if bank else g.pb.memory[addr + i] for i in range(n)).hex()

    def hook(label, fn):
        b, a = g.sym[label]
        g.pb.hook_register(b, a, fn, None)

    # Random is a seeded LCG (the call from VBlank is a no-op), so the run does not depend on the timing of the two builds. One generator per
    # CALLER (the label that contains the return address, `Parent.local` names stripped to the parent): the draws of the overworld's NPC walk, whose
    # number depends on the frames a step takes (11.5: a few cycles more in AddPartyMon shifted them), no longer move the draws of the code under test
    state = {}
    rf, mem = g.pb.register_file, g.pb.memory
    timing_call = g.timing_random_caller()
    HADD, HSUB = g.addr("hRandomAdd"), g.addr("hRandomSub")
    by_bank = {}
    for n, (bk, ad) in g.sym.items():
        if "." not in n and not n.startswith("w") and not n.startswith("h") and ad < 0x8000:
            by_bank.setdefault(bk if ad >= 0x4000 else 0, []).append((ad, n))
    for v in by_bank.values():
        v.sort()

    def caller(ret):
        import bisect
        lst = by_bank.get(g.r8("hLoadedROMBank") if ret >= 0x4000 else 0, [])
        i = bisect.bisect_right([x[0] for x in lst], ret) - 1
        return lst[i][1] if i >= 0 else "?"

    def rnd_hook(_):
        sp = rf.SP
        ret = mem[sp] | mem[sp + 1] << 8
        rf.PC = ret
        rf.SP = sp + 2
        if timing_call(ret):
            return
        who = caller(ret)
        x = (state.get(who, 0x1234567 ^ zlib.crc32(who.encode()) & 0xFFFF) * 1103515245 + 12345) & 0x7FFFFFFF
        state[who] = x
        v = x >> 13
        mem[HADD], mem[HSUB], rf.A = v & 0xFF, (v >> 8) & 0xFF, v & 0xFF

    g.pb.hook_register(0, g.sym["Random"][1], rnd_hook, None)
    VF = g.addr("vFrontPic")
    cries = []
    hook("_PlayCry", lambda _: cries.append([g.pb.register_file.D << 8 | g.pb.register_file.E, g.r8("wCryPitch"), g.r8("wCryPitch", 1), g.r8("wCryLength"), g.r8("wCryLength", 1)]))
    hook("CopyUncompressedPicToHL", lambda _: log.append(["pic", g.r8("wCurPartySpecies"), vram(VF, 784), pals()[0]]))
    hook("NightFadeIn", lambda _: log.append(["fade", g.r8("wWholeScreenPaletteMonSpecies"), G.bg_palette(g, 0)]))
    hook("Evolution_CryAnd", lambda _: log.append(["evo", sh(screen())]))
    hook("HatchFragments", lambda _: log.append(["hatch", sh(screen())]))
    bank2, addr2 = g.sym["Trade_ShowAnimation"]
    g.pb.hook_register(bank2, addr2, lambda _: log.append(["poof", g.pb.register_file.A, vram(VF, 784), pals()[0], sh(screen())]) if g.pb.register_file.A == C("TRADE_BALL_POOF_ANIM") else None, None)
    g.watch("DisplayPartyMenu", "HandleMenuInput")
    def make(mons):
        """A party with fixed DVs, no EVs, a neutral nature: the stats on the screens do not depend on the RNG."""
        ev.make(mons)
        for i in range(len(mons)):
            g.set_evs(i, [0] * 6)
        g.call("RecalcPartyStats")
        for i in range(len(mons)):
            a = g.mon_addr(i)
            for k in range(2):
                g.set_mem(a + C("MON_HP") + k, g.mem(a + C("MON_MAXHP") + k))

    names = ["PIKACHU", "BULBASAUR", "CHARIZARD", "MEWTWO", "RHYDON", "KANGASKHAN"]
    shiny = G.SHINY_DVS

    def party(shiny_slots=()):
        make([(n, 30) for n in names])
        for i in shiny_slots:
            g.w8("wPartyMon1DVs", shiny[0], i * S)
            g.w8("wPartyMon1DVs", shiny[1], i * S + 1)
        # (the nicknames, OT, stats differ by RNG-free AddPartyMon: the screens below show names and HP, equal in both builds)

    def end(tag):
        log.append(["end", tag, cries[:], g.r8("wCurSpeciesHi"), g.r8("wPokedexNumHi")])
        cries.clear()

    # ---- the party menu, three palette styles
    for style in (0, C("PALETTE_STYLE_RED"), C("PALETTE_STYLE_YELLOW")):
        g.w8("wOptions2", (g.r8("wOptions2") & ~C("PALETTE_STYLE_MASK")) | style)
        party((2,))
        g.start_menu("POKéMON")
        assert g.until(lambda: "Sélectionnez" in g.screen_text(0, 14), None, max_frames=900)
        g.tick(40)
        log.append(["party", style, sh(screen()), pals(), vram(0x8000, 6 * 64) + vram(0x8000 + 0x400, 6 * 64)])
        for _ in range(4):
            g.press("b", after=30)
        g.settle(stable=40)
    g.w8("wOptions2", g.r8("wOptions2") & ~C("PALETTE_STYLE_MASK"))
    end("party")

    # ---- the status screens
    for slot in (1, 2, 3):
        for sv in (False, True):
            party((slot,) if sv else ())
            g.start_menu("POKéMON")
            g.until_called("DisplayPartyMenu", None)
            g.until_called("HandleMenuInput", None, max_frames=120)
            g.tick(30)
            for _ in range(slot):
                g.press("down", after=10)
            g.press("a")
            g.tick(20)
            g.press("a")
            g.tick(120)
            log.append(["status", slot, sv, sh(screen()), pals()[:8]])
            for _ in range(4):
                g.press("b", after=30)
            g.settle(stable=40)
    end("status")

    # ---- a wild battle, normal and shiny
    for esv, lsv in ((False, False), (True, True)):
        make([("PIKACHU", 30), ("BULBASAUR", 30)])
        B.start_wild(C("CHARIZARD"), 25)
        g.tick(30)
        for a, d in (("wBattleMonDVs", shiny if lsv else (0x88, 0x88)), ("wEnemyMonDVs", shiny if esv else (0x88, 0x88))):
            g.w8(a, d[0])
            g.w8(a, d[1], 1)
        g.call("RunPaletteCommand", regs={"B": C("SET_PAL_BATTLE")})
        g.tick(20)
        log.append(["battle", esv, sh(screen()), pals()[:8]])
        g.run_away(tries=15)
        g.settle(stable=40)
    end("battle")

    # ---- the follower
    for i in range(15):
        g.w8("wSprite01StateData1PictureID", 0, 16 * i)
    for name in ("CHARIZARD", "PIKACHU"):
        for sv in (False, True):
            B.make_party((C(name), 30))
            if sv:
                g.w8("wPartyMon1DVs", shiny[0])
                g.w8("wPartyMon1DVs", shiny[1], 1)
            g.tick(60)
            log.append(["follower", name, sv, g.r8("wFollowerTilesSpecies"), vram(0x8000, 24 * 16, 1), G.obj_palette(g, C("FOLLOWER_PALETTE"))])
    end("follower")

    # ---- the hatching (before anything that leaves the overworld unredrawn)
    h = H.Hatch(g)
    for sv in (False, True):
        B.make_party((C("BULBASAUR"), 5))
        g.w8("wPartySpecies", C("EGG"))
        a = g.mon_addr(0)
        g.set_mem(a + 1, 0)
        g.set_mem(a + 2, 0)
        g.set_mem(a + C("MON_HAPPINESS"), 1)
        nick = g.addr("wPartyMonNicks")
        for i, ch in enumerate("OEUF"):
            g.set_mem(nick + i, 0x80 + ord(ch) - ord("A"))
        g.set_mem(nick + 4, 0x50)
        if sv:
            g.w8("wPartyMon1DVs", shiny[0])
            g.w8("wPartyMon1DVs", shiny[1], 1)
        h.scenes = g.hits["HatchOne"]
        g.w8("wHappinessStepCount", 0x7F)
        next(d for d in ("down", "right", "left", "up") if g.step(d))
        log.append(["hatched", sv, h.run(("no",))])
        g.settle(stable=40, button="b")
    end("hatch")

    # ---- an evolution
    for sv in (False, True):
        ev.make([("PIDGEY", 18)])
        if sv:
            g.w8("wPartyMon1DVs", shiny[0])
            g.w8("wPartyMon1DVs", shiny[1], 1)
        g.w8("wCurEnemyLevel", 18)
        log.append(["evolved", sv, ev.try_evolving(0), ev.party_word(0)])
        g.settle(stable=40, button="b")
    end("evolution")

    # ---- the trade animation, both clocks
    g.pb.memory[g.addr("hTileAnimations")] = 0
    for external in (False, True):
        B.make_party((C("PIKACHU"), 30))
        for a, v in (("wTradedPlayerMonSpecies", C("CHARIZARD")), ("wTradedEnemyMonSpecies", C("MEWTWO"))):
            g.w8(a, v)
        g.call("ExternalClockTradeAnim" if external else "InternalClockTradeAnim", max_frames=9000)
        g.settle(stable=40, button="b")
        end(f"trade {external}")
    g.close()
    pathlib.Path(out).write_text(json.dumps(log, default=lambda o: o.hex() if isinstance(o, bytes) else str(o)))
    print(which, "entries", len(log))


if len(sys.argv) > 1 and sys.argv[1] == "run":
    session(sys.argv[2], sys.argv[3])
    sys.exit(0)

if not (BASE / "pokered_debug.gbc").exists():
    print(f"SKIP: no base debug build in {BASE}")
    sys.exit(0)
work = pathlib.Path(os.environ.get("GX_WORKDIR", "/tmp"))
outs = {w: work / f"b114g_parity_{w}.json" for w in ("base", "branch")}
procs = {w: subprocess.Popen([sys.executable, str(HERE), "run", w, str(outs[w])]) for w in outs}
rc = {w: p.wait() for w, p in procs.items()}
if any(rc.values()):
    print(f"FAIL a session failed: {rc}")
    sys.exit(1)
a, b = (json.loads(outs[w].read_text()) for w in ("base", "branch"))
bad = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
good = len(a) == len(b) and not bad
print(("OK  " if good else "FAIL") + f" Kanto parity of icons, follower, cries, pictures and colours: the two logs are equal ({len(a)} entries)"
      + ("" if good else f": lengths {len(a)}/{len(b)}, first difference at {bad[:1]}: {str(a[bad[0]])[:200] if bad else ''} / {str(b[bad[0]])[:200] if bad else ''}"))
kinds = {}
for e in a:
    kinds[e[0]] = kinds.get(e[0], 0) + 1
print("    ", kinds)
sys.exit(0 if good else 1)
