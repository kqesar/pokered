"""Shared by the Lot 11.1 save tests (docs/save-v6-plan.md): a Python model of the v5 -> v6 step, the fixture list, noise offsets.

The model is written from the plan, not from the ROM: given a v5 file (bytes), the v6 file is that file with
  - the PC block (play copy, saved copy, checksum of the saved copy) = the 102 bytes of the old list (wNumBoxItems and
    wBoxItems, WRAM $d546, SRAM $a7f2 in the Main Data image), its leading valid entries (`salvage`) if that one is not well formed;
  - the 102 bytes $d546-$d5ab and the byte $d736 (wJohtoBadges, once the Kanto badge copy) zeroed in the Main Data image;
  - the version byte 6 (the happiness phase bit kept), the keyed main checksum recomputed.
  - from 11.6, the Johto block (format byte 1, zeros; both copies and the checksum of the saved one).
Nothing else moves (the party the migration saves is the refreshed one: see party_region)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import save_tools as S  # noqa: E402

A = S.A
FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
PC_SIZE = 102
CAPACITY = 50


def main_off(wram_addr):
    """Offset in a .sav of a Main Data WRAM address (SRAM = WRAM - $2d54)."""
    return S.fpos(1, A("sMainData")) + wram_addr - A("wMainDataStart")


RANGE = main_off(A("wGXV6Transient"))          # the 102 bytes W1 freed
JOHTO = main_off(A("wJohtoBadges"))
PLAY = S.fpos(1, A("sGXPCItems"))
SAVED = S.fpos(1, A("sGXPCItemsSaved"))
SUM = S.fpos(1, A("sGXPCItemsChecksum"))
JOHTO_SIZE = 256
JPLAY = S.fpos(1, A("sGXJohto"))
JSAVED = S.fpos(1, A("sGXJohtoSaved"))
JSUM = S.fpos(1, A("sGXJohtoChecksum"))
JOHTO_NEW = bytes([1]) + bytes(JOHTO_SIZE - 1)  # a new block (11.6): the format byte, zeros
PARTY = S.fpos(1, A("sPartyData"))
PARTY_LEN = A("wPartyDataEnd") - A("wPartyDataStart")


def list_ok(raw):
    n = raw[0]
    return n <= CAPACITY and raw[1 + 2 * n] == 0xFF


def empty_list():
    raw = bytearray(PC_SIZE)
    raw[1] = 0xFF
    return bytes(raw)


def salvage(raw):
    """What the step does with a list that is not well formed (review M2): its leading valid entries (an item id that is not 0 or $ff, a
    quantity of 1 to 99, at most 50), the count, the terminator, zeros after."""
    out = bytearray(PC_SIZE)
    n = 0
    for i in range(CAPACITY):
        item, qty = raw[1 + 2 * i], raw[2 + 2 * i]
        if item in (0, 0xFF) or qty == 0 or qty >= 100:
            break
        out[1 + 2 * i], out[2 + 2 * i] = item, qty
        n += 1
    out[0] = n
    out[1 + 2 * n] = 0xFF
    return bytes(out)


def v6_model(v5, party=None):
    """The file that the v5 -> v6 step must write, from a v5 file. `party`: the party bytes the migration saves when they are
    not the file's (the load refreshes the party from the base data, B10.6c, and FinishMigration saves that one)."""
    out = bytearray(v5)
    if party is not None:
        out[PARTY:PARTY + PARTY_LEN] = party
    src = bytes(out[RANGE:RANGE + PC_SIZE])
    blk = src if list_ok(src) else salvage(src)
    out[PLAY:PLAY + PC_SIZE] = blk
    out[SAVED:SAVED + PC_SIZE] = blk
    out[SUM] = S.checksum(blk)
    out[RANGE:RANGE + PC_SIZE] = bytes(PC_SIZE)
    out[JOHTO] = 0
    # 11.6: the Johto block, built by the load (LoadGXJohto) when the file has none: both copies and the checksum of the saved one
    out[JPLAY:JPLAY + JOHTO_SIZE] = JOHTO_NEW
    out[JSAVED:JSAVED + JOHTO_SIZE] = JOHTO_NEW
    out[JSUM] = S.checksum(JOHTO_NEW)
    S.set_version(out, 7)  # Lot 15d: the load of a v5 file ends v7 (MigrateToV7 stamps it right after the v6 step; the bag and PC of these files hold no machine)
    S.fix_main_sum(out, keyed=True)
    return out


def pc_list(raw):
    """[(item, qty)] of a 102-byte list."""
    return [(raw[1 + 2 * i], raw[2 + 2 * i]) for i in range(raw[0])]


def noise():
    """File offsets that differ between two runs of the same load (the sound channels, play time, the tileset bit, and the
    main checksum that covers them): compared by value nowhere."""
    chan = [v[1] for n, v in S.SYM.items() if n.startswith("wChannel") and A("wMainDataStart") <= v[1] < A("wMainDataEnd")]
    off = {main_off(a) for a in list(range(min(chan), max(chan) + 0x30)) + list(range(A("wPlayTimeHours"), A("wPlayTimeFrames") + 1))}
    off |= {main_off(a) for a in range(A("wStartDay"), A("wStartSecond") + 1)}  # the clock a CONTINUE of a v0 file asks for
    off |= {main_off(A("wTimeOfDay")), main_off(A("wCurTimeOfDay"))}  # the period the real clock gives at the load (the fixtures were made by day): transient bytes in saved space
    off |= {main_off(A("wCurMapTileset")), S.fpos(1, A("sMainDataCheckSum")), S.fpos(1, A("sTileAnimations"))}
    return off


def fixtures():
    """Every .sav fixture with its clock file."""
    out = []
    for sav in sorted(FIX.glob("*.sav")):
        rtc = sav.with_suffix(".rtc")
        if not rtc.exists():
            rtc = FIX / "moved_maps.rtc"
        out.append((sav.stem, sav, rtc))
    return out


def dump(gx):
    """The cartridge RAM as the emulator holds it now (4 banks)."""
    return bytes(gx.pb.memory[bank, a] for bank in range(4) for a in range(0xA000, 0xC000))
