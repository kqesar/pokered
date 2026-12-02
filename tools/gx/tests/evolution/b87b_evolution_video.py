"""B8.7: a full evolution recorded with sound (MP4 in ~/Images/pokemon-gx-tests/evolution/): a shiny Charmander
levelled up by a Rare Candy through the real menus, from the party menu to the text "en CHARMELEON!". GX_VIDEO=0 turns the
recording off (the checks still run). GX_MEDIA_CLEAN=1 drops the caption bar and nicknames it SALAMECHE."""
import os, subprocess, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "happiness"))
from harness import GX, PROMPT
import happiness_tools as H
import evolution_tools as E
import hatch_tools as HT

gx = GX("b87b_evolution_video", video=True)
gx.boot_debug()
gx.encounters = False
H.set_all_happy(gx, 33)
E.at_time(gx, 12)
E.make_mon(gx, 1, "CHARMANDER", 15, 0)
HT.set_dvs(gx, 1, (0xEA, 0xAA))                    # shiny
if os.environ.get("GX_MEDIA_CLEAN") == "1":         # showcase clip: the French species name as nickname
    for i, b in enumerate(E._name_bytes("SALAMECHE")):
        gx.w8("wPartyMonNicks", b, 11 + i)
gx.watch("EvolveMon")
gx.caption = "Rare Candy on a shiny Charmander"
t0 = t1 = None
E._open_party_menu_with(gx, "RARE_CANDY", 1)
gx.hold_still(0.5)
seen_text = False
prompts = gx._prompts_done
for n in range(4000):
    if gx.hits["EvolveMon"]:
        gx.caption = "Evolution"
        if t0 is None:
            t0 = max(0, gx._frame / 60 - 2)             # the clip starts 2 s before: the level-up text
    if gx.hits["EvolveMon"] and gx.screen_text(1, 16, 18).startswith("en "):
        seen_text = True
        gx.hold_still(1.5)
        t1 = gx._frame / 60
        gx.settle(stable=30, button="b")
        break
    if gx.hits[PROMPT] > prompts:
        prompts = gx.hits[PROMPT]
        gx.pb.button_press("a")
        gx.tick(4)
        gx.pb.button_release("a")
    gx.tick()
good = seen_text and E.species_of(gx, 1) == "CHARMELEON"
print(f"{'OK  ' if good else 'FAIL'} the evolution ran to its text: {E.species_of(gx, 1)}")
gx.close()
if gx.video_path:                                   # cut the boot off the front
    cut = gx.video_path.with_suffix(".cut.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t0:.2f}", "-to", f"{t1:.2f}", "-i", str(gx.video_path), "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "20", "-c:a", "aac", "-b:a", "128k", str(cut)], check=True)
    cut.replace(gx.video_path)
sys.exit(0 if good else 1)
