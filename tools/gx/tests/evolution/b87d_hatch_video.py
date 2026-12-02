"""B8.7: two hatchings recorded with sound (MP4 in ~/Images/pokemon-gx-tests/evolution/): a normal Eevee egg, then a shiny Pidgey one, each
from the step that ends the last cycle to the nickname question (answered NON). GX_VIDEO=0 turns the recording off."""
import subprocess, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import hatch_tools as HT

gx = GX("b87d_hatch_video", video=True)
gx.boot_debug()
gx.encounters = False
hatcher = HT.Hatch(gx)
W = HT.Walker(gx)
ok = True
t0 = t1 = None
for label, species, dvs in (("an Eevee egg", "EEVEE", (0x88, 0x88)), ("a shiny Pidgey egg", "PIDGEY", (0xEA, 0xAA))):
    B.set_party_size(gx, 3)
    slot = HT.add_egg(gx, species, cycles=1, dvs=(0x88, 0x88))
    HT.set_dvs(gx, slot, dvs)
    W.hop()
    gx.w8("wHappinessStepCount", 0x7F)
    hatcher.scenes = gx.hits["HatchOne"]
    gx.caption = label
    if t0 is None:
        t0 = max(0, gx._frame / 60 - 0.5)
    W.hop(settle=1)
    good = hatcher.run(["no"])
    gx.hold_still(1.2)
    ok &= bool(good) and gx.r8("wPartySpecies", slot) == gx.const(species)
    print(f"{'OK  ' if good else 'FAIL'} {label} hatched: {gx.species.get(gx.r8('wPartySpecies', slot))}")
t1 = gx._frame / 60
gx.close()
if gx.video_path:                                   # cut the boot off the front
    cut = gx.video_path.with_suffix(".cut.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t0:.2f}", "-to", f"{t1:.2f}", "-i", str(gx.video_path), "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "20", "-c:a", "aac", "-b:a", "128k", str(cut)], check=True)
    cut.replace(gx.video_path)
sys.exit(0 if ok else 1)
