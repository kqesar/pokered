"""Lot 10.0: tools/gx/unreferenced_labels.py (docs/tooling.md). No emulator.

  synthetic  a small tree with its own .sym / .map / allowlist: a referenced label, a dead one, a label named only
             under the dead one (closure) and one named only by itself, a label a macro builds (`\\1_Blocks` around a
             named argument), an interpolated prefix (`Data_{...}`), a name only a test uses, an allowlisted one,
             a 0-byte alias, a label named in a comment only (dead), a RAM label, a label reached by fallthrough
             only, a label named only by code the debug ROM alone links, two dead labels that name each other, an
             audio stream (crysaudio/ only) that runs into its loop label but not past `sound_loop 0`, a label
             named only by an `assert`; a stale allowlist line
  build      the repository's release build: the report runs in two lines, no allowlist line is stale, every
             candidate has a definition, and labels that only macros or tables name are never reported"""
import contextlib
import io
import sys
import tempfile
from pathlib import Path

GX = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GX))
import unreferenced_labels as ul  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


FILES = {
    "main.asm": """SECTION "Code", ROM0
Used::
	call Helper
	ret
Dead::
	call OnlyFromDead
	ret
OnlyFromDead:
	ret
SelfOnly:
	jr SelfOnly
Helper:
	ret ; CommentOnly is named in a comment only
CommentOnly:
	ret
Alias::
AliasTarget::
	ret
TestEntry::
	ret
Allowed1::
	db 1
MACRO header
	dw \\1_Blocks
	dw Data_{\\1}
ENDM
	header PalletTown
PalletTown_Blocks:
	db 0
Data_PalletTown:
	db 0
""",
    "ram.asm": """SECTION "WRAM", WRAM0
wUsed:: db
wDeadVar:: db
""",
    "more.asm": """SECTION "Use", ROM0
	ld a, [wUsed]
	call Used
	call AliasTarget
	call Entry2
""",
    "fall.asm": """SECTION "Fall", ROM0
Entry2::
	ld a, 1
FallInto:
	ret
DebugMenu::
	call ForDebug
	ret
ForDebug:
	ret
CycleA:
	call CycleB
	ret
CycleB:
	jp CycleA
""",
    "song.asm": """SECTION "Song", ROM0
Music_Live::
	channel 1, Music_Live_Ch1
Music_Live_Ch1:
	note C_, 4
Music_Live_loop:
	note D_, 4
	sound_loop 0, Music_Live_loop
""",
    "crysaudio/song.asm": """Music_Stream::
	note C_, 4
Music_Stream_loop:
	note D_, 4
	sound_loop 0, Music_Stream_loop
Music_AfterLoop:
	note E_, 4
	sound_ret
""",
    "checks.asm": """	assert BANK(Music_AfterLoop) == 0
	dw Music_Live, Music_Stream
""",
    "tools/gx/some_test.py": 'gx.call("TestEntry")\n',
}
SYM = """; sym
00:0000 Used
00:0004 Dead
00:0009 OnlyFromDead
00:000a SelfOnly
00:000c Helper
00:000d CommentOnly
00:000e Alias
00:000e AliasTarget
00:000f TestEntry
00:0010 Allowed1
00:0015 PalletTown_Blocks
00:0016 Data_PalletTown
00:0017 Entry2
00:0019 FallInto
00:001a ForDebug
00:001b CycleA
00:001f CycleB
00:0022 Music_Live
00:0025 Music_Live_Ch1
00:0027 Music_Live_loop
00:002b Music_Stream
00:002d Music_Stream_loop
00:0031 Music_AfterLoop
00:c000 wUsed
00:c001 wDeadVar
"""
MAP = """ROM0 bank #0:
\tSECTION: $0000-$0034 ($0035 bytes) ["Code"]
\tTOTAL EMPTY: $3fe9 bytes

WRAM0 bank #0:
\tSECTION: $c000-$c001 ($0002 bytes) ["WRAM"]
"""
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name, text in FILES.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    (root / "x.sym").write_text(SYM)
    (root / "x.map").write_text(MAP)
    (root / "x_debug.sym").write_text(SYM + "00:0030 DebugMenu\n")
    (root / "allow.txt").write_text("Allowed\\d  # a table entry\nGone\\w+  # stale\n")
    out, stale = ul.classify(root, root / "x.sym", root / "x.map", root / "allow.txt")
kind = {r["name"]: k for k, rs in out.items() for r in rs}
size = {r["name"]: r["size"] for rs in out.values() for r in rs}
expect = {"Used": "referenced", "Helper": "referenced", "Dead": "candidate", "OnlyFromDead": "reached",
          "SelfOnly": "reached", "CommentOnly": "candidate", "Alias": "alias", "AliasTarget": "referenced",
          "TestEntry": "tests only", "Allowed1": "allowed", "PalletTown_Blocks": "built",
          "Data_PalletTown": "built", "wUsed": "referenced", "wDeadVar": "candidate", "FallInto": "referenced",
          "ForDebug": "debug only", "CycleA": "reached", "CycleB": "reached",
          "Music_Live_loop": "reached", "Music_Stream_loop": "referenced", "Music_AfterLoop": "candidate"}
for name, k in expect.items():
    check(f"synthetic: {name} is {k}", kind.get(name) == k, kind.get(name))
check("synthetic: sizes run to the next label (Dead 5 bytes, the alias 0)", size["Dead"] == 5 and size["Alias"] == 0,
      (size["Dead"], size["Alias"]))
check("synthetic: the allowlist line that matches nothing is stale", stale == [r"Gone\w+"], stale)

# ---------------------------------------------------------------- the real build
REPO = GX.parents[1]
out, stale = ul.classify(REPO)
kind = {r["name"]: k for k, rs in out.items() for r in rs}
check("build: no stale allowlist line", not stale, stale)
check("build: every candidate has a definition line", all(r["where"] != "?" for r in out["candidate"]),
      [r["name"] for r in out["candidate"] if r["where"] == "?"][:5])
# the names are glued here so that this file does not name them (a test that names a label makes it "tests only")
for name in ("V" + "Blank", "PalletTown" + "_Blocks", "ToggleData_" + "PALLET_TOWN", "PalletTown" + "_h",
             "GXHook" + "Dispatch", "_Daycare" + "GentlemanIntroText", "Fade" + "Pal2"):
    if name in kind:
        check(f"build: {name} (named by code, a macro or a table) is not reported",
              kind[name] not in ("candidate", "reached"), kind[name])
with contextlib.redirect_stdout(io.StringIO()) as text:
    rc = ul.main([])
lines = text.getvalue().splitlines()
check("build: the report is two lines and never fails", rc == 0 and len(lines) == 2, lines)

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
