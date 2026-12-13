"""sheetview.py ROM ADDR OUT.png [COLS] [SCALE] - grey render of an LZ 4bpp sheet (live address), tile numbers at rows.
Needs Pillow (run without -I)."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import live_addr
from PIL import Image, ImageDraw
rom = open(sys.argv[1], "rb").read(); a = live_addr(bytearray(rom), int(sys.argv[2], 16))
W = int(sys.argv[4]) if len(sys.argv) > 4 else 32; S = int(sys.argv[5]) if len(sys.argv) > 5 else 3
s = lz77(rom, a, 0x80000)[0]; n = len(s) // 32
im = Image.new("L", (W * 8, ((n + W - 1) // W) * 8), 0)
for t in range(n):
    for y in range(8):
        for x in range(8):
            v = (s[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15
            im.putpixel(((t % W) * 8 + x, (t // W) * 8 + y), 30 + v * 15 if v else 0)
im = im.resize((im.width * S, im.height * S), Image.NEAREST).convert("RGB")
d = ImageDraw.Draw(im)
for r in range((n + W - 1) // W): d.text((0, r * 8 * S), str(r * W), fill=(255, 0, 0))
im.save(sys.argv[3]); print(n, "tiles")
