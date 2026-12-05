"""The BPS tools of the release pipeline (tools/gx/release/, docs/release.md).

Synthetic files: apply(make(a, b)) == b for equal, unrelated, shifted, repeated (SourceCopy /
TargetCopy / RLE overlap), shorter and longer targets, empty files; the patch has the BPS1 header and
three CRC32 at its end; a wrong base (one byte, wrong size), a damaged patch and a truncated patch are
refused with BpsError, nothing is returned.
Real ROMs, only when they are there: $GX_BASE_ROM (the original Pokemon Red, USA/Europe, SHA1 ea9bcae6...)
and the release ROM pokered.gbc of the repo (or $GX_TARGET_ROM): the round trip is byte for byte, and
the patch is refused on the release ROM itself used as a base.
make_release.py logic (no ROM): save_compat derived per source from the save versions, a wrong --save-compat
refused, the save texts of a version 4 release (converted at the first start, one-way, no NOUVEAU JEU on an older
version, the .sav / .rtc copy, up to 10 %) and the 6.x texts of a version 3 one unchanged, the French text names the
English Red ROM, and every README credit link is in the release credits."""
import hashlib
import os
import pathlib
import random
import re
import sys
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "release"))
from apply_bps import BpsError, apply_patch
from make_bps import create_patch
import make_release as MR

REPO = pathlib.Path(__file__).resolve().parents[4]
RED_SHA1 = "ea9bcae617fdf159b045185467ae58b2e4a48b9a"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def refused(src, patch):
    try:
        apply_patch(src, patch)
    except BpsError as e:
        return str(e)
    return None


rng = random.Random(1)
rand = lambda n: bytes(rng.randrange(256) for _ in range(n))
a = rand(5000)
cases = {
    "identical": (a, a),
    "one byte changed": (a, a[:2500] + b"\x00" + a[2501:]),
    "unrelated": (a, rand(4000)),
    "target longer": (a, a + rand(300)),
    "target shorter": (a, a[:1234]),
    "block moved (SourceCopy)": (a, a[3000:] + a[:3000]),
    "bytes inserted (shift)": (a, a[:100] + rand(50) + a[100:]),
    "repeated block (TargetCopy)": (a, rand(40) * 30),
    "run of one byte (overlapping TargetCopy)": (a, b"\xaa" * 3000),
    "zeros and ones": (bytes(4096), bytes(2048) + b"\xff" * 2048),
    "empty source": (b"", rand(100)),
    "empty target": (a, b""),
    "both empty": (b"", b""),
}
for name, (s, t) in cases.items():
    patch = create_patch(s, t)
    check(f"round trip: {name}", apply_patch(s, patch) == t, f"patch {len(patch)} bytes for {len(t)}")
    check(f"format: {name}", patch[:4] == b"BPS1" and int.from_bytes(patch[-4:], "little") == zlib.crc32(patch[:-4])
          and int.from_bytes(patch[-12:-8], "little") == zlib.crc32(s) and int.from_bytes(patch[-8:-4], "little") == zlib.crc32(t))

s, t = cases["one byte changed"]
patch = create_patch(s, t)
check("a patch of one changed byte is small", len(patch) < 40, len(patch))
patch = create_patch(*cases["repeated block (TargetCopy)"])
check("a repeated block is a copy, not 1200 literal bytes", len(patch) < 200, len(patch))

s, t = cases["bytes inserted (shift)"]
patch = create_patch(s, t)
check("wrong base, one byte differs: refused", "wrong base" in (refused(s[:7] + b"\x01" + s[8:], patch) or ""))
check("wrong base, other size: refused", "wrong base" in (refused(s + b"\x00", patch) or ""))
bad = bytearray(patch)
bad[len(bad) // 2] ^= 1
check("damaged patch: refused", "patch" in (refused(s, bytes(bad)) or ""))
check("truncated patch: refused", refused(s, patch[:-5]) is not None)
check("not a BPS file: refused", refused(s, b"IPS1" + patch[4:]) is not None)
# a patch with a good patch CRC but a result that does not match: the target CRC is the last guard
forged = bytearray(patch)
forged[-8:-4] = b"\0\0\0\0"
forged[-4:] = zlib.crc32(bytes(forged[:-4])).to_bytes(4, "little")
check("result CRC32 mismatch: refused", "expected CRC32" in (refused(s, bytes(forged)) or ""))

# ---------------------------------------------------------------- make_release.py, no ROM needed
def exits(fn, *a):
    try:
        fn(*a)
    except SystemExit as e:
        return str(e)
    return None


check("save_compat per source: rose = upgrade, same = ok", (MR.patch_compat("upgrade", 2, 3), MR.patch_compat("ok", 3, 3),
      MR.patch_compat("ok", 2, 3)) == ("upgrade", "ok", "upgrade"))
check("save_compat: a lower target version is refused", exits(MR.patch_compat, "ok", 4, 3) is not None)
prev = [{"version": "6.8", "save_version": 3}]
check("--save-compat ok while the version rose: refused", "wrong" in (exits(MR.check_declared, "ok", prev, 4) or ""))
check("--save-compat upgrade while the version did not rise: refused", "wrong" in (exits(MR.check_declared, "upgrade", prev, 3) or ""))
check("--save-compat matching the versions, or break: accepted", exits(MR.check_declared, "ok", prev, 3) is None
      and exits(MR.check_declared, "upgrade", prev, 4) is None and exits(MR.check_declared, "break", prev, 3) is None)
# the save texts of notes-fr.md (render_texts): a release of save version 4 has its own line for an older source and its own
# way-back paragraph (docs/release.md "Players"); a release of version 3 keeps the 6.x texts word for word
def notes(version, save_version, previous):
    import tempfile
    rel = {"version": version, "date": "2026-12-02", "sha1": "0" * 40, "crc32": "0" * 8, "rom_size": 1, "save_version": save_version,
           "save_compat": "upgrade", "notes": [], "patches": []}
    with tempfile.TemporaryDirectory() as d:
        MR.render_texts(pathlib.Path(d), rel, MR.with_compat(previous, save_version, "upgrade"))
        return (pathlib.Path(d) / "notes-fr.md").read_text()


history = [{"version": "6.9", "save_version": 3}, {"version": "6.8", "save_version": 3}, {"version": "5.11", "save_version": 2}]
t70 = notes("7.0", 4, history)
lines70 = [ln for ln in t70.splitlines() if ln.startswith("- Depuis")]
want = ("dès le premier lancement de la 7.0", "avant même que tu choisisses", "d'au plus 10 %", "La sauvegarde est détruite",
        "Copie tes fichiers .sav et .rtc")
check("notes 7.0: one line per earlier release, each with the version 4 warning", len(lines70) == 3
      and all(all(w in ln for w in want) for ln in lines70), lines70[:1])
back = next((ln for ln in t70.splitlines() if ln.startswith("Retour en arrière")), "")
check("notes 7.0: the way back: older versions call it destroyed, no NOUVEAU JEU there, the copy, and 5.11",
      all(w in back for w in ("antérieures à la 7.0 la disent détruite", "N'y choisis surtout pas NOUVEAU JEU",
                              "copie de tes fichiers .sav et .rtc", "5.11")), back)
t71 = notes("7.1", 4, [{"version": "7.0", "save_version": 4}] + history)
check("notes 7.1: 7.0 -> 7.1 is `ok`; 6.9 -> 7.1 is converted by the 7.1 (the build launched), 7.0 stays the first one-way version",
      "**7.0** : " + MR.COMPAT_FR["ok"] in t71 and "dès le premier lancement de la 7.1" in t71
      and "antérieure à la 7.0 (la 6.9 comprise)" in t71 and "antérieures à la 7.0 la disent détruite" in t71)
# save version 5 (B9.3 review I1): the texts are keyed on the highest crossing, the way back names the first release of the
# current save version (an 8.0 player must not read that 8.0 is still safe)
history9 = [{"version": "8.0", "save_version": 4}, {"version": "7.0", "save_version": 4}, {"version": "6.9", "save_version": 3},
            {"version": "5.11", "save_version": 2}]
t90 = notes("9.0", 5, history9)
lines90 = {ln.split("**")[1]: ln for ln in t90.splitlines() if ln.startswith("- Depuis")}
common = ("dès le premier lancement de la 9.0", "avant même que tu choisisses", "Tu ne perds rien", "antérieure à la 9.0",
          "La sauvegarde est détruite", "n'y choisis surtout pas NOUVEAU JEU", "Copie tes fichiers .sav et .rtc")
check("notes 9.0: one line per earlier release (8.0, 7.0, 6.9, 5.11)", list(lines90) == ["8.0", "7.0", "6.9", "5.11"], list(lines90))
check("notes 9.0: from 8.0 and 7.0, converted by the 9.0 at the menu, 'détruite' in that very release, no NOUVEAU JEU, the copy; "
      "no natures sentence, no old 'ignorerait'",
      all(all(w in lines90[v] for w in common) and f"(la {v} comprise)" in lines90[v] and "10 %" not in lines90[v]
          and "ignorerait" not in lines90[v] for v in ("8.0", "7.0")), lines90.get("8.0"))
check("notes 9.0: from 6.9 and 5.11, converted by the 9.0 (the build launched, not 7.0), the natures sentence",
      all(all(w in lines90[v] for w in common) and "d'au plus 10 %" in lines90[v] and "de la 7.0" not in lines90[v]
          for v in ("6.9", "5.11")), lines90.get("6.9"))
back90 = next((ln for ln in t90.splitlines() if ln.startswith("Retour en arrière")), "")
check("notes 9.0: the way back names 9.0, the first release of save version 5 (so 8.0 and 7.0 are not safe)",
      "antérieures à la 9.0 la disent détruite" in back90 and "7.0" not in back90 and "5.11" in back90, back90)
t91 = notes("9.1", 5, [{"version": "9.0", "save_version": 5}] + history9)
lines91 = {ln.split("**")[1]: ln for ln in t91.splitlines() if ln.startswith("- Depuis")}
check("notes 9.1: 9.0 -> 9.1 is `ok`; 8.0 -> 9.1 converted by the 9.1, refused by every version before 9.0",
      lines91["9.0"].endswith(MR.COMPAT_FR["ok"]) and "dès le premier lancement de la 9.1" in lines91["8.0"]
      and "antérieure à la 9.0 (la 8.0 comprise)" in lines91["8.0"] and "antérieures à la 9.0 la disent détruite" in t91)
print("  rendered save section of a 9.0 (save v5) release:")
print("\n".join("    " + ln for ln in t90.split("## Ta sauvegarde")[1].split("## Contrôle")[0].strip().splitlines() if ln))
t69 = notes("6.9", 3, history[1:])
check("notes of a version 3 release: the 6.x texts unchanged", "- Depuis la **5.11** : " + MR.COMPAT_FR["upgrade"] in t69
      and MR.OLD_BACK_FR in t69 and "NOUVEAU JEU" not in t69)
check("the base ROM is named as the English Red", "USA, Europe" in MR.RED["name"] and "Rouge" not in MR.RED["name"], MR.RED["name"])
readme = (REPO / "README.md").read_text()
links = set(re.findall(r"\(https://github.com/[^)]+\)", readme.split("## Credits")[1].split("## See also")[0]))
credits = "\n".join(MR.CREDITS_FR)
check("every README credit link is in the release credits", all(l.strip("()") in credits for l in links),
      [l for l in links if l.strip("()") not in credits])

from spoilers import SPOILER  # noqa: E402  (tools/gx/release/spoilers.py: the page and the notes keep the next region a secret)
check("the release credits hold no spoiler (spoilers.py; the precise credits live in README.md)", not SPOILER.search(credits),
      SPOILER.findall(credits))

base = os.environ.get("GX_BASE_ROM")
target = pathlib.Path(os.environ.get("GX_TARGET_ROM") or REPO / "pokered.gbc")
if base and pathlib.Path(base).exists() and target.exists():
    red, gx = pathlib.Path(base).read_bytes(), target.read_bytes()
    if hashlib.sha1(red).hexdigest() != RED_SHA1:
        print(f"SKIP real ROMs: $GX_BASE_ROM is not the original Pokemon Red (USA, Europe), SHA1 {RED_SHA1}")
    else:
        patch = create_patch(red, gx)
        check("real ROMs: Red -> GX round trip", apply_patch(red, patch) == gx, f"patch {len(patch)} bytes for {len(gx)}")
        check("real ROMs: the patch is refused on the GX ROM", "wrong base" in (refused(gx, patch) or ""))
else:
    print("SKIP real ROMs: set GX_BASE_ROM to the original Pokemon Red (USA, Europe) ROM to run them")
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
