"""B6.3: a power cut in the middle of a save never pairs the extension block with the party of
another save (release ROM).

SaveGameData writes the main data (SaveMainData), the current box (SaveCurrentBoxData), then
the party (SavePartyAndDexData), each followed by the main checksum: a file cut between two of
them still loads. The extension block (second Day Care slot, egg state) goes with the party,
since a Pokemon moves between the two. So it is written last: a cut anywhere before leaves the
OLD party with the OLD block, never one of them with the other's Pokemon.

A deposit in the second slot is simulated on a version 3 save: the last party mon is removed and
a block with the slot in use is written to the play copy. START > SAVE, with the cartridge RAM
captured at the entry of SaveCurrentBoxData and of SavePartyAndDexData (a cut there):
  - the main checksum is right (the file would load);
  - the party in the file is the old one, the saved block is the old one with its checksum;
the cut file is loaded: CONTINUE gives the old party (the mon is back) and the old block (the
slot is empty), so the mon is in one place only. After the complete save, the file has the new
party and the new block."""
import os
import sys
import pathlib
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
V2 = (FIX / "v2_205ed4d4.sav").read_bytes()
RTC = FIX / "v2_205ed4d4.rtc"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b63p_", dir=os.environ.get("GX_WORKDIR")))
OLD = bytearray(S.block(41))
OLD[0] = 0  # second slot empty (the reserved bytes keep a pattern: "old" is not "cleared")
OLD = bytes(OLD)
NEW = S.block(42)  # the deposited mon in the second slot
PARTY_COUNT = S.fpos(1, S.A("sPartyData"))  # wPartyCount is the first byte of the party data
CUTS = ("SaveCurrentBoxData", "SavePartyAndDexData")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def dump(gx):
    return bytes(gx.pb.memory[bank, a] for bank in range(4) for a in range(0xA000, 0xC000))


base = bytearray(V2)
base[S.fpos(1, S.A("sMainData")) + S.A("wGXSaveVersion") - S.A("wMainDataStart")] = 3
S.fix_main_sum(base)
S.set_ext(base, play=OLD, saved=OLD)
(TMP / "base.sav").write_bytes(bytes(base))

gx = GX("b63_power_cut", debug=False, sav=TMP / "base.sav", rtc=RTC)
gx.encounters = False
check("CONTINUE on the version 3 save", gx.continue_game())
gx.settle(stable=20)
count = gx.r8("wPartyCount")
check("the old party has 2 mons or more, the old block is the play copy",
      count >= 2 and gx.sram(1, S.A("sGXExtPlay"), S.GX_EXT_SIZE) == OLD, count)

# deposit: the last mon leaves the party, the play copy gets the slot in use
gx.w8("wPartySpecies", 0xFF, count - 1)
gx.w8("wPartyCount", count - 1)
gx.set_sram(1, S.A("sGXExtPlay"), NEW)

cut = {}
for label in CUTS:
    bank, addr = gx.sym[label]
    gx.pb.hook_register(bank, addr, lambda lbl: cut.setdefault(lbl, dump(gx)), label)
check("START > SAVE", gx.save_game())
final, final_rtc = TMP / "final.sav", TMP / "final.rtc"
gx.stop_save(final, final_rtc)
gx.close()

for label in CUTS:
    d = cut.get(label)
    if d is None:
        check(f"cut at {label}: reached", False)
        continue
    check(f"cut at {label}: the main checksum is right (the file loads)", S.main_sum_ok(d))
    check(f"cut at {label}: the party in the file is the old one ({count} mons)", d[PARTY_COUNT] == count, d[PARTY_COUNT])
    check(f"cut at {label}: the saved block is the old one, checksum right (not the deposit)",
          S.ext_saved(d) == OLD and S.ext_sum_ok(d), S.ext_saved(d)[:4].hex())
    (TMP / f"cut_{label}.sav").write_bytes(d)

d = final.read_bytes()
check("complete save: main and block checksums right",  S.main_sum_ok(d) and S.ext_sum_ok(d))
check("complete save: the new party and the new block", d[PARTY_COUNT] == count - 1 and S.ext_saved(d) == NEW,
      (d[PARTY_COUNT], S.ext_saved(d)[:4].hex()))

# the cut file played: the mon is in the party and the slot is empty, not both
label = CUTS[-1]
if (TMP / f"cut_{label}.sav").exists():
    gx = GX("b63_power_cut_2", debug=False, sav=TMP / f"cut_{label}.sav", rtc=final_rtc)
    gx.encounters = False
    check(f"cut at {label}: CONTINUE", gx.continue_game() and gx.r8("wSaveFileStatus") == 2)
    gx.settle(stable=20)
    gx.snap("cut_loaded")
    play = gx.sram(1, S.A("sGXExtPlay"), S.GX_EXT_SIZE)
    check(f"cut at {label}: the old party and the old block (the mon is in one place only)",
          gx.r8("wPartyCount") == count and play == OLD, (gx.r8("wPartyCount"), play[:4].hex()))
    gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
