"""view8.py ROM ADDR OUT.png COLS [DUMP.bin [obj|bg]] [SCALE] - render an LZ 8bpp tile block COLS tiles wide, with the
palette of an emu_run 'ram' dump (OBJ or BG half) or in grey. Needs Pillow (run without -I)."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import live_addr
from PIL import Image
rom = open(sys.argv[1], "rb").read(); a = live_addr(bytearray(rom), int(sys.argv[2], 16))
W = int(sys.argv[4]); s = lz77(rom, a, 0x80000)[0]; n = len(s) // 64
pal = [(i, i, i) for i in range(256)]
if len(sys.argv) > 5:
    d = open(sys.argv[5], "rb").read(); o = 0x60000 + (0x200 if (sys.argv[6:7] or ["obj"])[0] == "obj" else 0)
    for i in range(256):
        c = struct.unpack_from("<H", d, o + 2 * i)[0]
        pal[i] = ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8)
S = int(sys.argv[7]) if len(sys.argv) > 7 else 2
im = Image.new("RGB", (W * 8, ((n + W - 1) // W) * 8))
for t in range(n):
    for y in range(8):
        for x in range(8): im.putpixel(((t % W) * 8 + x, (t // W) * 8 + y), pal[s[t * 64 + y * 8 + x]])
im.resize((im.width * S, im.height * S), Image.NEAREST).save(sys.argv[3]); print(n, "tiles")
