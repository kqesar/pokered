"""B6.5: a power cut during the save that follows a real deposit / withdrawal at the old woman
(release ROM, v2 fixture). Unlike save-compat/b63_power_cut.py, which fakes the deposit, the mon goes
through her script.

SaveGameData writes the main data, the current box, the party, then the extension block (her slot).
The cartridge RAM is captured at the entry of SaveCurrentBoxData and of SavePartyAndDexData:
  deposit:    the file still has the OLD party (BULBASAUR in it) and the OLD block (slot empty): loaded,
              BULBASAUR is in the party and her slot is empty, never both and never neither;
  withdrawal: the OLD party (without it) and the OLD block (slot in use): loaded, the mon is in her slot
              and not in the party.
The complete saves have the new party and the new block, checksums right."""
import os
import sys
import pathlib
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import daycare_tools as D
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parents[1] / "save-compat" / "fixtures"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b65_cut_", dir=os.environ.get("GX_WORKDIR")))
CUTS = ("SaveCurrentBoxData", "SavePartyAndDexData")
PARTY_COUNT = S.fpos(1, S.A("sPartyData"))   # wPartyCount is the first byte of the party data
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def dump(gx):
    return bytes(gx.pb.memory[bank, a] for bank in range(4) for a in range(0xA000, 0xC000))


def load(name, sav, rtc):
    gx = GX(name, debug=False, sav=sav, rtc=rtc, feature="breeding")
    gx.encounters = False
    assert gx.continue_game()
    gx.settle(stable=20)
    D.watch(gx)
    return gx


def into_room(gx):
    x, y = gx.warp_door(0, "DAYCARE", 1)
    gx.walk_to(x, y)
    gx.wait_ready(extra=30)


def run(tag, sav, rtc, answers, want_party, old_in_use):
    """Talk to the old woman with `answers`, save with the cuts; returns the complete save and the cut files."""
    gx = load(f"b65_power_cut_{tag}", sav, rtc)
    into_room(gx)
    old_party = gx.r8("wPartyCount")
    old_block = gx.sram(1, S.A("sGXExtSaved"), S.GX_EXT_SIZE)
    D.converse(gx, "granny", answers(gx))
    new_party = gx.r8("wPartyCount")
    check(f"{tag}: the mon moved ({old_party} -> {new_party} mons, slot {'in use' if not old_in_use else 'empty'})",
          new_party == want_party and D.slot2(gx)["in_use"] == (0 if old_in_use else 1), (new_party, D.slot2(gx)["in_use"]))
    cut = {}
    for label in CUTS:
        bank, addr = gx.sym[label]
        gx.pb.hook_register(bank, addr, lambda lbl: cut.setdefault(lbl, dump(gx)), label)
    check(f"{tag}: START > SAVE", gx.save_game())
    final, final_rtc = TMP / f"{tag}_final.sav", TMP / f"{tag}_final.rtc"
    new_block = gx.sram(1, S.A("sGXExtPlay"), S.GX_EXT_SIZE)
    gx.stop_save(final, final_rtc)
    gx.close()
    for label in CUTS:
        d = cut.get(label)
        if d is None:
            check(f"{tag} cut at {label}: reached", False)
            continue
        check(f"{tag} cut at {label}: main checksum right, the OLD party ({old_party} mons) and the OLD block, checksum right",
              S.main_sum_ok(d) and d[PARTY_COUNT] == old_party and S.ext_saved(d) == old_block and S.ext_sum_ok(d),
              (d[PARTY_COUNT], S.ext_saved(d)[:2].hex()))
        (TMP / f"{tag}_cut_{label}.sav").write_bytes(d)
    d = final.read_bytes()
    check(f"{tag}: complete save: the new party, the new block, both checksums right",
          S.main_sum_ok(d) and S.ext_sum_ok(d) and d[PARTY_COUNT] == new_party and S.ext_saved(d) == new_block,
          (d[PARTY_COUNT], S.ext_saved(d)[:2].hex()))
    return final, final_rtc, old_party, old_in_use


def check_cut_file(tag, rtc, old_party, old_in_use):
    for label in CUTS:
        gx = load(f"b65_power_cut_{tag}_{label}", TMP / f"{tag}_cut_{label}.sav", rtc)
        party = D.party_names(gx)
        slot_in_use = D.slot2(gx)["in_use"]
        in_party = bool({"BULBASAUR", "IVYSAUR"} & set(party))
        check(f"{tag} cut at {label}, CONTINUE: the mon is in ONE place ({'her slot' if old_in_use else 'the party'})",
              gx.r8("wPartyCount") == old_party and slot_in_use == old_in_use and in_party == (not old_in_use), (party, slot_in_use))
        gx.close()


# ---------------------------------------------------------------- deposit, from the v2 save
final, final_rtc, old_party, old_in = run("deposit", FIX / "v2_205ed4d4.sav", FIX / "v2_205ed4d4.rtc",
                                     lambda gx: ["yes", D.party_names(gx).index("BULBASAUR")], 3, 0)
check_cut_file("deposit", final_rtc, old_party, old_in)

# ---------------------------------------------------------------- withdrawal, from the save that deposited
final2, rtc2, old_party, old_in = run("withdraw", final, final_rtc, lambda gx: ["yes"], 4, 1)
check_cut_file("withdraw", rtc2, old_party, old_in)
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
