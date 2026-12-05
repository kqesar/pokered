"""12.0 final review I1: no converted Johto text holds a `<...>` token that constants/charmap.asm does not know.

Crystal FR writes its six-dot pause as `<……>`; the converter rewrote the "…" inside it ("<......>"), a token pokered's charmap does not
have, so RGBASM printed `<` and `>` as raw tile ids (map tiles in the box; the rival's first lines of Cherrygrove ran over the border).
The Makefile now builds with -Werror=unmapped-char; this test keeps the class out earlier, with a message that names the line.

  charmap    the converter's text_line() turns `<……>` into "..." and keeps `<PLAYER>`
  tokens     every string of data/maps/johto/r1, data/johto/story and data/text/johto_*.asm uses only charmap tokens
  width      check_text sees a rival's line "... ... ..." as 11 tiles (an unknown token counted as one character hid the overrun)
No emulator."""
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools/gx"))
from check_text import width  # noqa: E402
from crystal_import.r1_script import ScriptRules  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail != '' else ''}")


tokens = set(re.findall(r'charmap "(<[^"]+>)"', (REPO / "constants/charmap.asm").read_text(encoding="utf-8")))
tokens |= {"<PLAYER>", "<RIVAL>", "<PKMN>", "<USER>", "<TARGET>", "<PK>", "<MN>", "<LV>", "<ID>", "<to>", "<DOT>", "<M>", "<K>", "<G>"}
check("the charmap has tokens", len(tokens) > 20, len(tokens))

check("converter: Crystal FR's <……> becomes '...'", ScriptRules.text_line('\ttext "<……> <……>"') == '\ttext "... ..."',
      ScriptRules.text_line('\ttext "<……> <……>"'))
check("converter: <PLAY_G> becomes <PLAYER>", "<PLAYER>" in ScriptRules.text_line('\ttext "<PLAY_G> !"'))
check("converter: a bare … stays an ordinary '...'", "…" not in ScriptRules.text_line('\ttext "Euh…"'))

STRING = re.compile(r'"((?:[^"\\]|\\.)*)"')
files = sorted((REPO / "data/maps/johto/r1").glob("*.asm")) + sorted((REPO / "data/johto/story").glob("*.asm")) + \
    sorted((REPO / "data/text").glob("johto_*.asm"))
bad, n = [], 0
for f in files:
    for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        code = line.split(";")[0]
        if not re.match(r"\s*(text|line|cont|para|next|db|dialog|text_far)\b", code):
            continue
        for s in STRING.findall(code):
            n += 1
            for t in re.findall(r"<[^<>]*>", s):
                if t not in tokens:
                    bad.append(f"{f.relative_to(REPO)}:{i}: {t}")
check(f"no unknown <...> token in {n} strings of {len(files)} files", not bad, bad[:10])

check("check_text: the rival's line is 11 tiles", width("... ... ...") == 11, width("... ... ..."))
print("PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
