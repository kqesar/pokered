"""Cycle-accurate VBlank budget meter for the PyBoy harness (Lot 10.5e T1 spike, docs/t1-spike.md).

PyBoy counts CPU cycles (pb._cycles()); hooks fire at instruction boundaries. The meter hooks:
  - VBlank (entry of the interrupt handler) and the instruction after its `rst $10` (GbcVBlankHook, the last
    VRAM/palette write of the frame): the VRAM-sensitive part;
  - the calls inside it (AutoBgMapTransfer, VBlankCopyBgMap, RedrawRowOrColumn, VBlankCopy, GbcVBlankHook) for a
    breakdown;
  - _GbcPrepareVBlank (the LY=$6e STAT handler that prepares the palettes) and its `reti`.
The frame length F is measured (consecutive VBlank entries), the start of VBlank is the earliest entry phase of the
segment (an entry is late only when another handler ran), and every event becomes an offset from that start. The
VBlank lasts 10 of the 154 lines: F * 10 / 154. Turning the LCD off moves the phase: reset() after each map load.
"""
from collections import defaultdict

PARTS = ("AutoBgMapTransfer", "VBlankCopyBgMap", "RedrawRowOrColumn", "VBlankCopy", "GbcVBlankHook")


class VBlankMeter:
    def __init__(self, gx, rom):
        self.gx = gx
        pb = gx.pb
        vb = gx.sym["VBlank"][1]
        rst = rom.index(0xD7, vb)  # rst $10: GbcVBlankHook
        assert rst - vb < 80, hex(rst)
        self.end_addr = rst + 1
        pre = gx.sym["_GbcPrepareVBlank"][1]
        self.pre_end = rom.index(0xD9, pre)  # its reti
        self.on = False
        self.reset()
        pb.hook_register(0, vb, self._ev, "entry")
        pb.hook_register(0, self.end_addr, self._ev, "end")
        pb.hook_register(0, pre, self._ev, "pre")
        pb.hook_register(0, self.pre_end, self._ev, "pre_end")
        for name in PARTS:
            bank, addr = gx.sym[name]
            pb.hook_register(bank if addr >= 0x4000 else 0, addr, self._ev, name)

    def reset(self):
        self.events = []
        self.scroll = []

    def _ev(self, kind):
        if self.on:
            m = self.gx.pb.memory
            self.events.append((kind, self.gx.pb._cycles(), m[0xFF44]))
            if kind == "entry":
                self.scroll.append((m[0xFF43], m[0xFF42]))

    def stalls(self):
        """Frames where the scrolling stopped for one frame in the middle of a movement (a lag frame of the 60 fps
        mode, which scrolls 1 px every frame): SCX/SCY read at each VBlank entry."""
        d = [((b[0] - a[0] + 128) % 256 - 128, (b[1] - a[1] + 128) % 256 - 128) for a, b in zip(self.scroll, self.scroll[1:])]
        return sum(1 for i in range(1, len(d) - 1) if d[i] == (0, 0) and d[i - 1] != (0, 0) and d[i - 1] == d[i + 1])

    def start(self):
        self.reset()
        self.on = True

    def stop(self):
        self.on = False

    def frames(self):
        """Per frame: dict with the offsets (cycles from the start of VBlank) of each event."""
        entries = [c for k, c, _ in self.events if k == "entry"]
        if len(entries) < 4:
            return [], 0, 0
        diffs = sorted(b - a for a, b in zip(entries, entries[1:]))
        frame = diffs[len(diffs) // 4]  # the shortest quarter: frames without a skipped VBlank
        e0 = entries[0]
        phases = [((c - e0 + frame // 2) % frame) - frame // 2 for c in entries]
        origin = e0 + min(phases)
        out = defaultdict(dict)
        for kind, c, ly in self.events:
            k, off = divmod(c - origin, frame)
            if kind in ("pre", "pre_end") and off > frame // 2:  # the STAT handler runs before its VBlank
                k, off = k + 1, off - frame
            out[k].setdefault(kind, off)
            if kind in PARTS:
                out[k].setdefault("_parts", []).append((kind, off))
        return [out[k] for k in sorted(out)], frame, frame * 10 // 154

    def summary(self):
        frames, frame, vblank = self.frames()
        ends = [f["end"] - 0 for f in frames if "end" in f]
        entries = [f["entry"] for f in frames if "entry" in f]
        pre_ends = [f["pre_end"] for f in frames if "pre_end" in f]
        pre_len = [f["pre_end"] - f["pre"] for f in frames if "pre" in f and "pre_end" in f]
        parts = defaultdict(int)
        for f in frames:
            seq = f.get("_parts", []) + ([("end", f["end"])] if "end" in f else [])
            for (a, ca), (_, cb) in zip(seq, seq[1:]):
                parts[a] = max(parts[a], cb - ca)
        return {
            "frames": len(frames), "frame_cycles": frame, "vblank_cycles": vblank,
            "end_max": max(ends) if ends else None, "end_avg": sum(ends) // len(ends) if ends else None,
            "headroom_min": vblank - max(ends) if ends else None,
            "entry_late_max": max(entries) if entries else None,
            "pre_end_max": max(pre_ends) if pre_ends else None,
            "pre_len_max": max(pre_len) if pre_len else None,
            "parts_max": dict(parts),
            "overruns": sum(1 for e in ends if e > vblank),
            "scroll_stalls": self.stalls(),
        }
