"""mapview.py ROM SHEET PAL MAP W H OUT.png [SCALE] - render a raw u16 tile map (W x H cells) of an LZ 4bpp sheet
(live address) with the 16-colour palettes at PAL (raw, 16 x 16 colours). Needs Pillow."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import live_addr
from PIL import Image
rom = open(sys.argv[1], "rb").read()
sheet, pal, mp = (int(x, 16) for x in sys.argv[2:5]); W, H = int(sys.argv[5]), int(sys.argv[6])
S = int(sys.argv[8]) if len(sys.argv) > 8 else 2
s = lz77(rom, live_addr(bytearray(rom), sheet), 0x80000)[0]
def rgb(i):
    c = struct.unpack_from("<H", rom, pal + 2 * i)[0]; return ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8)
im = Image.new("RGB", (W * 8, H * 8), (255, 0, 255))
for cy in range(H):
    for cx in range(W):
        e = struct.unpack_from("<H", rom, mp + 2 * (cy * W + cx))[0]
        t = e & 0x3FF; p = e >> 12
        if t * 32 + 32 > len(s): continue
        for y in range(8):
            for x in range(8):
                xx = 7 - x if e & 0x400 else x; yy = 7 - y if e & 0x800 else y
                v = (s[t * 32 + yy * 4 + xx // 2] >> (4 * (xx & 1))) & 15
                if v: im.putpixel((cx * 8 + x, cy * 8 + y), rgb(p * 16 + v))
im.resize((W * 8 * S, H * 8 * S), Image.NEAREST).save(sys.argv[7])
