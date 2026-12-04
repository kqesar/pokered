"""Batch 7 final review, B1: the Cable Club exchange no longer overwrites the save version (release ROM).

The 424-byte block exchange of CableClub_DoBattleOrTradeAgain receives at wSerialEnemyDataBlock: its last byte lands
on wGXSaveVersion and the $FE written after it on wHappinessStepCount. Up to 6.9 the next save stored the partner's
byte (its wPokedexOwned + 2) as the version; 7.0 then refused the file (a version above 4) or ran the old upgrade
steps (version 0-2: the Day Care slot 2 emptied, every happiness byte reset). Since the fix the exchange keeps both
bytes, and the loader takes a plain-checksum file with a garbage version as version 3 (save-compat/b7f_plain_version.py).
link_tools.Partner answers the exchanges (no trade, ANNULER), as in natures/b76_link_trade.py.

  1. 7.0, a partner whose byte 423 is $15 (it owns PIDGEOTTO, RATTATA, SPEAROW): wGXSaveVersion (phase bit set) and
     wHappinessStepCount unchanged after the exchange; START > SAUVER and a power cycle: CONTINUE, version 4 with the
     phase bit, the counter, the Day Care slot 2 Pokemon and the happiness bytes as they were.
  2. the same with a partner byte of 0 (it owns none of #17-#24).
  3. the 6.9 build ($GX_OLD_ROM_DIR, else built from `git archive 60ead444`; skipped without the commit): the same
     session there still writes the partner's byte into a plain-checksum file (the shipped defect); 7.0 loads that
     file as version 3: CONTINUE, version 4, the slot 2 Pokemon and the happiness bytes kept (partner bytes $15 and 0)."""
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT, REPO
import link_tools as L
import save_tools as S

# The squash of 2026-12-02 renamed release 6.9 from 14480da6 to 60ead444 (same tree); fixture file names keep the old id.
SHA = "60ead444"
FIX = REPO / "tools/gx/tests/save-compat/fixtures"
SAV, RTC = FIX / "v3_14480da6.sav", FIX / "v3_14480da6.rtc"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b7f_", dir=os.environ.get("GX_WORKDIR")))
PHASE = 0x80
COUNTER = 0x5A
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}", flush=True)


def old_build():
    env = os.environ.get("GX_OLD_ROM_DIR")
    if env:
        return pathlib.Path(env)
    if subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{SHA}^{{commit}}"], capture_output=True).returncode:
        return None
    src = TMP / "old_src"
    src.mkdir()
    tar = subprocess.Popen(["git", "-C", str(REPO), "archive", SHA], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(src)], stdin=tar.stdout, check=True)
    tar.wait()
    subprocess.run(["make", f"-j{os.environ.get('GX_JOBS', '4')}", "pokered.gbc"], cwd=src, check=True, capture_output=True)
    return src


def link_session(gx, last):
    """The Cable Club exchange against a scripted partner (3 Pokemon) whose block ends with `last`, then ANNULER."""
    C = gx.const
    species = [C("RATTATA"), C("PIDGEY"), C("PIKACHU")]
    rng = random.Random(1)
    structs = [L.random_red_struct(rng, sp) for sp in species]
    block, lst = L.partner_block(bytes([0x91, 0x84, 0x83, 0x50]), 3, species, structs, [bytes([0x81, 0x50])] * 3,
                                 [bytes([0x90, 0x50])] * 3)
    block = block[:423] + bytes([last])
    L.Partner(gx, block, lst, choices=[0, 15])
    gx.watch("TradeCenter_SelectMon")
    gx.w8("wLinkState", C("LINK_STATE_START_TRADE"))
    gx.w8("hSerialConnectionStatus", C("USING_EXTERNAL_CLOCK"))
    done = gx.call_async("CableClub_DoBattleOrTrade")
    for _ in range(6000):
        if gx.hits["TradeCenter_SelectMon"] >= 1 or done():
            break
        if gx.hits[PROMPT] > gx._prompts_done:
            gx.tick(6)
            gx.press("a", after=0)
        gx.tick()
    reached = gx.hits["TradeCenter_SelectMon"] >= 1
    after = gx.r8("wGXSaveVersion"), gx.r8("wHappinessStepCount")
    gx.tick(30)
    for _ in range(12):
        if gx.tile(1, 16) == 0xED:  # the filled arrow on ANNULER
            break
        gx.press("down", after=12)
    gx.press("a", after=10)
    for _ in range(3000):
        if done():
            break
        gx.tick()
    gx.w8("wLinkState", 0)
    gx.w8("hSerialConnectionStatus", 0)
    gx.tick(60)
    gx.settle()
    return reached, after


def happiness(gx):
    return [gx.r8("wPartyMon1Happiness", i * 44) for i in range(gx.r8("wPartyCount"))]


def session_and_save(label, last, rom_dir=None):
    """CONTINUE on the v3 fixture (the build of rom_dir), version phase and step counter set to known values, the link
    session, START > SAUVER. Returns (version and counter after the exchange, happiness, the saved .sav, .rtc)."""
    g = GX(label, debug=False, sav=SAV, rtc=RTC, feature="b7-final", rom_dir=rom_dir)
    g.encounters = False
    assert g.continue_game(), "CONTINUE"
    g.settle(stable=20)
    g.w8("wGXSaveVersion", g.r8("wGXSaveVersion") | PHASE)
    g.w8("wHappinessStepCount", COUNTER)
    before = g.r8("wGXSaveVersion")
    reached, after = link_session(g, last)
    check(f"{label}: the trade menu after the exchange", reached)
    happy = happiness(g)
    assert g.save_game(), "SAUVER"
    out, rtc = TMP / f"{label}.sav", TMP / f"{label}.rtc"
    g.stop_save(out, rtc)
    g.close()
    return before, after, happy, out, rtc


def reload_checks(label, out, rtc, happy, phase=True):
    """The current build loads the file: CONTINUE, version 4 (phase bit as saved), the slot 2 Pokemon, happiness."""
    g = GX(f"{label}_reload", debug=False, sav=out, rtc=rtc, feature="b7-final")
    g.encounters = False
    check(f"{label}: CONTINUE on the reloaded file", g.continue_game())
    g.settle(stable=20)
    v = g.r8("wGXSaveVersion")
    check(f"{label}: wSaveFileStatus 2, the current version (6 since Lot 11.1)" + (" with the step phase bit" if phase else ""),
          g.r8("wSaveFileStatus") == 2 and v == 6 | (PHASE if phase else 0), hex(v))
    check(f"{label}: the Day Care slot 2 Pokemon is still there", g.sram(1, g.addr("sGXDayCare2InUse"))[0] == 1)
    check(f"{label}: every happiness byte as it was (eggs: the hatch counter)", happiness(g) == happy, (happy, happiness(g)))
    check(f"{label}: every WRAM struct v4", g.assert_v4_structs())
    g.close()


# 1, 2: the current build
for last in (0x15, 0x00):
    label = f"b7f_70_{last:02x}"
    before, after, happy, out, rtc = session_and_save(label, last)
    check(f"{label}: wGXSaveVersion and wHappinessStepCount kept by the exchange (partner byte 423 = ${last:02x})",
          after == (before, COUNTER), (hex(before), [hex(x) for x in after]))
    f = bytearray(out.read_bytes())
    main = S.fpos(1, S.A("sMainData")) - S.A("wMainDataStart")
    check(f"{label}: the saved file: keyed, version byte $85 (B9.3), counter ${COUNTER:02x}",
          S.main_sum_kind(f) == "keyed" and f[main + S.A("wGXSaveVersion")] == S.CURRENT | PHASE
          and f[main + S.A("wHappinessStepCount")] == COUNTER,
          (S.main_sum_kind(f), hex(f[main + S.A("wGXSaveVersion")]), hex(f[main + S.A("wHappinessStepCount")])))
    reload_checks(label, out, rtc, happy)

# 3: a 6.9 file written after a link session, then 7.0
OLD = old_build()
if OLD is None:
    print(f"SKIP 3: commit {SHA} not available (shallow clone) and no $GX_OLD_ROM_DIR")
else:
    for last in (0x15, 0x00):
        label = f"b7f_69_{last:02x}"
        before, after, happy, out, rtc = session_and_save(label, last, rom_dir=OLD)
        f = bytearray(out.read_bytes())
        check(f"{label}: 6.9 still stores the partner's byte: plain checksum, version byte ${last:02x}",
              after[0] == last and S.main_sum_kind(f) == "plain" and S.version(f) == last & 0x7F,
              ([hex(x) for x in after], S.main_sum_kind(f), S.version(f)))
        # the phase bit of the file is the partner's bit 7 ($15 and 0: clear)
        reload_checks(label, out, rtc, happy, phase=False)

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
