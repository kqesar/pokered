"""12.0 final review I1, on screen: the rival's three first texts in Cherrygrove (the lines that printed map tiles and ran over the box's
right border), printed by the script VM's own routine (GXScriptPrint, what writetext calls) in
the engine's text box. Every page: the interior holds letters, digits, punctuation or blanks only (tile ids >= $80 or $7F), the side
borders are intact, and the pause reads as dots. Debug ROM (the release runs the same code and text).
Shots: ~/Images/pokemon-gx-tests/johto/b17_rival_*.png"""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14v_session import Session  # noqa: E402

OUT = pathlib.Path(os.environ.get("GX_OUT", pathlib.Path.home() / "Images/pokemon-gx-tests")) / "johto"
OUT.mkdir(parents=True, exist_ok=True)
LABELS = [("CHERRYGROVE_CITY", "CherrygroveRivalText_Seen"), ("CHERRYGROVE_CITY", "CherrygroveRivalText_YouLost"),
          ("CHERRYGROVE_CITY", "CherrygroveRivalText_YouWon")]

s = Session("b17_rival_text")
gx = s.gx


def pages_of(label):
    """Print the label in the text box; the box's rows at every stable page."""
    bank, addr = gx.sym[label]
    done = gx.call_async("GXScriptPrint", regs={"A": bank, "D": addr >> 8, "E": addr & 255})
    gx.screen_text(0, 0, 1)
    pages, bad, border, last, stable = [], [], True, None, 0
    for i in range(1500):
        gx.tick(2)
        if gx.tile(0, 12) == 0x79:
            rows = tuple(gx.screen_text(1, r, 18) for r in (14, 15, 16))
            if rows == last:
                stable += 1
            else:
                last, stable = rows, 0
            if stable == 3:
                if not pages or pages[-1] != rows:
                    pages.append(rows)
                    for r in (13, 14, 15, 16):
                        for c in range(1, 19):
                            t = gx.tile(c, r)
                            if t < 0x80 and t != 0x7F:
                                bad.append((c, r, hex(t)))
                    border &= all(gx.tile(0, r) == 0x7C and gx.tile(19, r) == 0x7C for r in (14, 15, 16))
        if done():
            break
        if i % 12 == 11:
            gx.press("a", hold=3, after=0)
    return pages, bad, border, done()


for n, (const, label) in enumerate(LABELS):
    if label is None:
        continue
    s.warp(const, arrive=None)
    gx.tick(60)
    pages, bad, border, done = pages_of(label)
    s.check(f"{label}: printed to the end", done, pages[-1:] if pages else "no page")
    s.check(f"{label}: no raw tile in the box", not bad, bad[:6])
    s.check(f"{label}: the side borders hold", border)
    s.check(f"{label}: the pause reads as dots", any("..." in " ".join(p) for p in pages), pages[:2])
    gx.pb.screen.image.convert("RGB").resize((480, 432), 0).save(OUT / f"b17_rival_{label}.png")

s.done()
