"""svs2ss.py IN.svs OUT.ss ROM.gba : UO gpSP kai savestate (PSP) -> mGBA state for ROM.gba (Duel Masters 1).
Uses the Duel Masters 3 project's tools/svs2slot.py and its templates (sibling folder; not shipped), then patches the
state header's ROM CRC32 (+0x08) and title/code (+0x10..0x1F) to ROM.gba's."""
import sys, os, struct, zlib, subprocess
T = os.path.dirname(os.path.abspath(__file__))
DM3 = os.path.join(T, "..", "..", "Duel Masters 3", "tools", "svs2slot.py")
src, out, rom = sys.argv[1:4]
subprocess.run([sys.executable, DM3, src, out], check=True)
r = open(rom, "rb").read()
d = open(out, "rb").read()
def chunks(d):
    p = 8
    while p < len(d):
        n, t = struct.unpack(">I4s", d[p:p + 8]); yield t, d[p + 8:p + 8 + n]; p += 12 + n
def chunk(t, c): return struct.pack(">I", len(c)) + t + c + struct.pack(">I", zlib.crc32(t + c) & 0xffffffff)
o = d[:8]
for t, c in chunks(d):
    if t == b"gbAs":
        st = bytearray(zlib.decompress(c))
        struct.pack_into("<I", st, 0x08, zlib.crc32(r) & 0xffffffff)
        st[0x10:0x20] = r[0xA0:0xB0]
        c = zlib.compress(bytes(st))
    o += chunk(t, c)
open(out, "wb").write(o)
