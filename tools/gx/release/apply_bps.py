#!/usr/bin/env python3
"""Applies a BPS patch (byuu / Near's format) to a ROM, checking every CRC32.

usage: apply_bps.py base.gbc patch.bps out.gbc

The patch ends with three CRC32 (source, target, patch). A wrong base ROM, a damaged patch
or a wrong result raises BpsError and nothing is written. Pure Python, no dependency.
"""
import sys
import zlib


class BpsError(Exception):
    pass


def crc32(data):
    return zlib.crc32(data) & 0xFFFFFFFF


def _read_varint(patch, pos):
    data, shift = 0, 1
    while True:
        if pos >= len(patch):
            raise BpsError("patch truncated (varint)")
        x = patch[pos]
        pos += 1
        data += (x & 0x7F) * shift
        if x & 0x80:
            return data, pos
        shift <<= 7
        data += shift


def apply_patch(source, patch):
    """Returns the patched bytes; raises BpsError on any mismatch."""
    source, patch = bytes(source), bytes(patch)
    if len(patch) < 4 + 3 + 12 or patch[:4] != b"BPS1":
        raise BpsError("not a BPS patch")
    if crc32(patch[:-4]) != int.from_bytes(patch[-4:], "little"):
        raise BpsError("the patch file is damaged (patch CRC32)")
    end = len(patch) - 12
    src_size, pos = _read_varint(patch, 4)
    tgt_size, pos = _read_varint(patch, pos)
    meta_size, pos = _read_varint(patch, pos)
    pos += meta_size
    if len(source) != src_size or crc32(source) != int.from_bytes(patch[-12:-8], "little"):
        raise BpsError("wrong base ROM (size or CRC32 differs from the one the patch was made for)")
    out = bytearray()
    src_off = tgt_off = 0
    while pos < end:
        v, pos = _read_varint(patch, pos)
        mode, length = v & 3, (v >> 2) + 1
        if len(out) + length > tgt_size:
            raise BpsError("action writes past the end of the target")
        if mode == 0:  # SourceRead: same offset in the source
            n = len(out)
            if n + length > len(source):
                raise BpsError("SourceRead past the end of the source")
            out += source[n:n + length]
        elif mode == 1:  # TargetRead: literal bytes
            if pos + length > end:
                raise BpsError("patch truncated (TargetRead)")
            out += patch[pos:pos + length]
            pos += length
        else:  # SourceCopy / TargetCopy: signed offset relative to the last one
            v, pos = _read_varint(patch, pos)
            delta = -(v >> 1) if v & 1 else v >> 1
            if mode == 2:
                src_off += delta
                if src_off < 0 or src_off + length > len(source):
                    raise BpsError("SourceCopy out of range")
                out += source[src_off:src_off + length]
                src_off += length
            else:
                tgt_off += delta
                if tgt_off < 0 or tgt_off >= len(out):
                    raise BpsError("TargetCopy out of range")
                for _ in range(length):  # may overlap the bytes being written (RLE)
                    out.append(out[tgt_off])
                    tgt_off += 1
    if len(out) != tgt_size:
        raise BpsError("result has the wrong size")
    if crc32(out) != int.from_bytes(patch[-8:-4], "little"):
        raise BpsError("the result does not match the expected CRC32")
    return bytes(out)


def main(argv):
    if len(argv) != 4:
        print(__doc__)
        return 2
    base, patch, out = argv[1:]
    try:
        with open(base, "rb") as f1, open(patch, "rb") as f2:
            result = apply_patch(f1.read(), f2.read())
    except BpsError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    with open(out, "wb") as f:
        f.write(result)
    print(f"{out}: {len(result)} bytes, CRC32 {crc32(result):08x}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
