#!/usr/bin/env python3
"""Creates a BPS patch (byuu / Near's format) turning a base ROM into a target ROM.

usage: make_bps.py base.gbc target.gbc out.bps [--verify]

Greedy encoder: a run of bytes equal to the source at the same offset is a SourceRead;
other bytes are looked up (8-byte hash) in the source (SourceCopy) and in the part of the
target already written (TargetCopy); what is left is a TargetRead. Not the smallest possible
patch (flips does better), always a correct one. Pure Python, no dependency.
"""
import sys
import zlib

K = 8              # bytes hashed to find a copy
MIN_MATCH = 8      # shortest copy worth its offset
MIN_READ = 3       # shortest SourceRead worth splitting a TargetRead for
MAX_CAND = 6       # candidates kept per hash


def crc32(data):
    return zlib.crc32(data) & 0xFFFFFFFF


def varint(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(x | 0x80)
            return bytes(out)
        out.append(x)
        n -= 1


def _common(a, ai, b, bi, limit):
    """Length of the common prefix of a[ai:] and b[bi:], at most `limit`."""
    n = 0
    while n + 64 <= limit and a[ai + n:ai + n + 64] == b[bi + n:bi + n + 64]:
        n += 64
    while n < limit and a[ai + n] == b[bi + n]:
        n += 1
    return n


def _index(data, step=1):
    idx = {}
    for i in range(0, len(data) - K + 1, step):
        key = data[i:i + K]
        lst = idx.get(key)
        if lst is None:
            idx[key] = [i]
        elif len(lst) < MAX_CAND:
            lst.append(i)
    return idx


def create_patch(source, target, metadata=b""):
    source, target = bytes(source), bytes(target)
    sidx = _index(source)
    tidx = {}
    out = bytearray(b"BPS1" + varint(len(source)) + varint(len(target)) + varint(len(metadata)) + metadata)
    lit = bytearray()
    src_off = tgt_off = 0
    pos, n = 0, len(target)

    def flush():
        if lit:
            out.extend(varint(((len(lit) - 1) << 2) | 1))
            out.extend(lit)
            lit.clear()

    def signed(delta):
        return varint((abs(delta) << 1) | (1 if delta < 0 else 0))

    while pos < n:
        # 1. equal to the source at the same offset
        if pos < len(source) and source[pos] == target[pos]:
            run = _common(source, pos, target, pos, min(len(source), n) - pos)
            if run >= MIN_READ:
                flush()
                out.extend(varint(((run - 1) << 2) | 0))
                pos += run
                continue
        # 2. best copy from the source or from the target already written
        best_len, best_mode, best_off = 0, 0, 0
        if pos + K <= n:
            key = target[pos:pos + K]
            for c in sidx.get(key, ()):
                ln = _common(source, c, target, pos, min(len(source) - c, n - pos))
                if ln > best_len:
                    best_len, best_mode, best_off = ln, 2, c
            for c in tidx.get(key, ()):
                ln = _common(target, c, target, pos, n - pos)  # may overlap: reads bytes still to come, equal by definition
                if ln > best_len:
                    best_len, best_mode, best_off = ln, 3, c
        if best_len >= MIN_MATCH:
            flush()
            if best_mode == 2:
                out.extend(varint(((best_len - 1) << 2) | 2))
                out.extend(signed(best_off - src_off))
                src_off = best_off + best_len
            else:
                out.extend(varint(((best_len - 1) << 2) | 3))
                out.extend(signed(best_off - tgt_off))
                tgt_off = best_off + best_len
            for i in range(pos, min(pos + best_len, n - K + 1)):
                lst = tidx.setdefault(target[i:i + K], [])
                if len(lst) < MAX_CAND:
                    lst.append(i)
            pos += best_len
            continue
        # 3. literal byte
        if pos + K <= n:
            lst = tidx.setdefault(target[pos:pos + K], [])
            if len(lst) < MAX_CAND:
                lst.append(pos)
        lit.append(target[pos])
        pos += 1
    flush()
    out += crc32(source).to_bytes(4, "little") + crc32(target).to_bytes(4, "little")
    out += crc32(out).to_bytes(4, "little")
    return bytes(out)


def main(argv):
    args = [a for a in argv[1:] if a != "--verify"]
    if len(args) != 3:
        print(__doc__)
        return 2
    base, target, out = args
    with open(base, "rb") as f1, open(target, "rb") as f2:
        src, tgt = f1.read(), f2.read()
    patch = create_patch(src, tgt)
    if "--verify" in argv:
        from apply_bps import apply_patch
        assert apply_patch(src, patch) == tgt, "round trip failed"
        print("round trip OK")
    with open(out, "wb") as f:
        f.write(patch)
    print(f"{out}: {len(patch)} bytes (base {len(src)}, target {len(tgt)})")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
    sys.exit(main(sys.argv))
