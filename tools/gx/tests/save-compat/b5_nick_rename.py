"""Save version 2: the default English nicknames become French (release ROM, CONTINUE).

Three saves are derived from the old-save fixture (b54ff977.sav: version 0, the party and
box nicknames are all custom there), with default English nicknames written in the file:
  - version 0 (as written by the English-only build),
  - version 1 (a save written by a Batch 5 build before the French switch),
  - version 2 (already upgraded: nothing may change, even a default English nickname).
After CONTINUE: a nickname that is EXACTLY its own species' English name is the French name
(party, current box, day care mon), any other nickname is untouched (custom, another
species' name, a prefix of the name), the version is 2, and a START > SAVE then a reload
keeps it all. The SRAM boxes are covered by happiness/h6_save_migration.py."""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ROOT = pathlib.Path(__file__).resolve().parents[4]
FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
OLD = (FIX / "b54ff977.sav").read_bytes()
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# ---- symbols, charmap and the ROM, read here so the test does not trust the code under test
SYM = {}
for line in (ROOT / "pokered.sym").read_text().splitlines():
    m = re.match(r"([0-9a-f]{2}):([0-9a-f]{4}) (\S+)$", line)
    if m:
        SYM[m[3]] = (int(m[1], 16), int(m[2], 16))
CHARMAP = {}
for line in (ROOT / "constants/charmap.asm").read_text().splitlines():
    m = re.match(r'\s*charmap "(.+)",\s+\$([0-9a-f]{2})', line)
    if m:
        CHARMAP[m[1]] = int(m[2], 16)
ROM = (ROOT / "pokered.gbc").read_bytes()
NAME_LEN = 11


def enc(text):
    return [CHARMAP[c] for c in text] + [CHARMAP["@"]] * (NAME_LEN - len(text))


def french(species_id):
    bank, addr = SYM["MonsterNames"]
    start = bank * 0x4000 + addr - 0x4000 + (species_id - 1) * 10
    return list(ROM[start:start + 10]) + [CHARMAP["@"]]


def a(sym):
    return SYM[sym][1]


def fpos(addr):  # file offset of an address of SRAM bank 1
    return 0x2000 + addr - 0xA000


MAIN = a("sMainData")
off_main = lambda s: fpos(MAIN + a(s) - a("wMainDataStart"))
off_party = lambda s: fpos(a("sPartyData") + a(s) - a("wPartyDataStart"))
off_box = lambda s: fpos(a("sCurBoxData") + a(s) - a("wBoxDataStart"))

# slot -> (nickname written in the file or None to keep the fixture's custom one,
#          is it the species' own English name). Pikachu has the same name in French.
PARTY = {0: ("PIKACHU", True), 1: ("MUNCHLAX", True), 2: ("SNORLAX", False), 3: ("GYARADOS", True),
         4: ("ALAKAZA", False), 5: (None, False)}
BOX = {0: ("HAPPINY", True), 1: ("RHYPERIOR", True), 2: ("SNORLAX", True)}
DAYCARE = ("MUNCHLAX", True)  # the day care mon (species of the second party mon)


def craft(version, path):
    data = bytearray(OLD)
    party_species = [data[off_party("wPartySpecies") + i] for i in range(6)]
    box_species = [data[off_box("wBoxSpecies") + i] for i in range(3)]
    for slot, (nick, _) in PARTY.items():
        if nick:
            p = off_party("wPartyMonNicks") + slot * NAME_LEN
            data[p:p + NAME_LEN] = bytes(enc(nick))
    for slot, (nick, _) in BOX.items():
        if nick:
            p = off_box("wBoxMonNicks") + slot * NAME_LEN
            data[p:p + NAME_LEN] = bytes(enc(nick))
    data[off_main("wDayCareInUse")] = 1
    data[off_main("wDayCareMonName"):off_main("wDayCareMonName") + NAME_LEN] = bytes(enc(DAYCARE[0]))
    data[off_main("wDayCareMonSpecies")] = party_species[1]
    data[off_main("wGXSaveVersion")] = version
    if version >= 1:  # the happiness bytes of a Batch 5 save are 70, not a catch rate
        for i in range(6):
            data[off_party("wPartyMon1Happiness") + i * 44] = 70
        for i in range(3):
            data[off_box("wBoxMon1Happiness") + i * 33] = 70
    start, end = fpos(a("sGameData")), fpos(a("sGameDataEnd"))
    data[fpos(a("sMainDataCheckSum"))] = (~sum(data[start:end])) & 0xFF
    path.write_bytes(bytes(data))
    return party_species, box_species


def nicks(gx, base, n):
    return [[gx.mem(gx.addr(base) + i * NAME_LEN + k) for k in range(NAME_LEN)] for i in range(n)]


def verify(gx, tag, version, renamed, party_species, box_species, custom):
    """renamed: whether the default English nicknames must now be French."""
    got = gx.r8("wGXSaveVersion") & 0x7F
    check(f"{tag}: version {version}", got == version, got)
    for label, base, species, table, n in (("party", "wPartyMonNicks", party_species, PARTY, 6),
                                           ("box", "wBoxMonNicks", box_species, BOX, 3)):
        have = nicks(gx, base, n)
        for slot in range(n):
            nick, is_default = table[slot]
            if nick is None:  # a custom nickname of the fixture: never touched
                want = custom[label][slot]
            elif is_default and renamed:
                want = french(species[slot])
                if nick not in ("PIKACHU", "GYARADOS"):  # same name in French
                    check(f"{tag}: {label} {slot} French name differs from {nick}", want != enc(nick))
            else:
                want = enc(nick)
            check(f"{tag}: {label} {slot} ({nick or 'custom'})", have[slot] == want, bytes(have[slot]).hex())
    dc = [gx.mem(gx.addr("wDayCareMonName") + k) for k in range(NAME_LEN)]
    want = french(party_species[1]) if renamed else enc(DAYCARE[0])
    check(f"{tag}: day care mon", dc == want, bytes(dc).hex())


def variant(label, version, renamed):
    gx = GX(f"b5_nick_{label}", debug=False, sav=FIX / "b54ff977.sav")  # only to get a work dir
    sav = gx.work / f"{label}.sav"
    gx.close()
    party_species, box_species = craft(version, sav)
    custom = {"party": [list(OLD[off_party("wPartyMonNicks") + i * NAME_LEN:][:NAME_LEN]) for i in range(6)],
              "box": [list(OLD[off_box("wBoxMonNicks") + i * NAME_LEN:][:NAME_LEN]) for i in range(3)]}
    gx = GX(f"b5_nick_{label}", debug=False, sav=sav)
    gx.encounters = False
    check(f"{label}: CONTINUE reaches the overworld", gx.continue_game())
    gx.settle(stable=20)
    verify(gx, f"{label} loaded", max(version, 2), renamed, party_species, box_species, custom)
    gx.snap("1_loaded")
    check(f"{label}: saved", gx.save_game())
    out, rtc = gx.work / f"{label}_resaved.sav", gx.work / f"{label}_resaved.rtc"
    gx.stop_save(out, rtc)
    gx.close()
    gx = GX(f"b5_nick_{label}_2", debug=False, sav=out, rtc=rtc)
    gx.encounters = False
    check(f"{label}: reload reaches the overworld", gx.continue_game())
    gx.settle(stable=20)
    verify(gx, f"{label} reloaded", 2, renamed, party_species, box_species, custom)
    gx.close()


variant("v0", 0, True)
variant("v1", 1, True)
variant("v2", 2, False)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
