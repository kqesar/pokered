"""Lot 15d, as of Lot 16: Johto is in the RELEASE ROM, the debug-only content is not (was: byte-identical to the base commit's release).

Lot 16 removed the `IF DEF(_DEBUG)` gates that kept Johto out of the release. What stays debug-only is test content: the three test species, the
two GXJ test maps, the debug menu and the dispatcher's own hook tests. Checked on the symbol file of `make pokered.gbc`, and that it is still the
2 MB MBC3 image the emulators expect. Skipped (exit 0) when no release ROM is built."""
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[4]
rom, sym = REPO / "pokered.gbc", REPO / "pokered.sym"
if not rom.exists() or not sym.exists():
    print("SKIP: no release build (make pokered.gbc)")
    sys.exit(0)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


text = sym.read_text()


def has(label):
    return f" {label}\n" in text


for label in ("JohtoRoamHook", "JohtoRoamEncounter", "JohtoUpdateRoamMons", "JohtoStrengthScript", "GXStoneCheck", "JohtoCarpetWarp", "JohtoMonCheck",
              "JohtoGiveDratini", "JohtoHopAheadHook", "ChenLetterOakTalk", "NewBarkTown_h", "Route44_h", "IcePath1F_h"):
    check(f"the release has {label}", has(label), "")
for label in ("GxjTestA_h", "GxjTestB_h", "GXHookTestSite0", "GXHookTestRegs", "TestMon1EvosMoves"):
    check(f"the release has no {label} (debug-only test content)", not has(label), "")
data = rom.read_bytes()
check("the release ROM is 2 MB, MBC3+TIMER+RAM+BATTERY (cartridge type $10), 128 banks", len(data) == 2 * 1024 * 1024 and data[0x147] == 0x10 and data[0x148] == 0x06,
      (len(data), hex(data[0x147]), hex(data[0x148])))
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
