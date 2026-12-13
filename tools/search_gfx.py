"""search_gfx.py ROM.gba - deck search (やまふだ) / grave (ぼち) screens and the duel's "あと N まい" (Duel Masters 1).
Sheet LZ 0x23B150 (BG2; raw 30x20 maps MAPS, from the screen records 0x2D3D04-0x2D3D40; titles: title_gfx.py):
- button hints, ink 15 with outline 1 on transparent 0, 2 tile rows: カードをえらぶ Choose (0xD8-0xDF / 0xE0-0xE7),
  けってい Done (0xE8-0xEC / 0xED-0xF1), カードをみる View card (0xCA-0xD0 / 0xD1-0xD7), もどる Back (0x5B-0x5E /
  0x7B-0x7E): redrawn in place, Arial Bold;
- じゅもん in the card list (0x11B-0x11E, ink 15 on 1) -> Spell;
- あと / まい around the cards-left counter (4x4 cells from tile 0x148): あと erased, まい removed from the counter's
  triangle (its rows rebuilt from the rows above) and "left" drawn in two new tiles mapped to the right of it.
Duel OBJ sheet LZ 0x44D60 (2D, 32 tiles per row): あと (16x16, tile 240) erased, まい (16x16, tile 242) -> left."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from ttfmask import mask
from build_font_vwf8 import F as THIN

SHEET, OBJSHEET = 0x23B150, 0x44D60
MAPS = [0x23CB60, 0x23D010, 0x23D4C0, 0x23D970, 0x23DE20, 0x23E3DC]   # records 0x2D3D04-0x2D3D40 (raw 30x20)
HINTS = [([0xD8, 0xD9, 0xDA, 0xDB, 0xDC, 0xDD, 0xDE, 0xDF], [0xE0, 0xE1, 0xE2, 0xE3, 0xE4, 0xE5, 0xE6, 0xE7], "Choose"),
         ([0xE8, 0xE9, 0xEA, 0xEB, 0xEC], [0xED, 0xEE, 0xEF, 0xF0, 0xF1], "Done"),
         ([0xCA, 0xCB, 0xCC, 0xCD, 0xCE, 0xCF, 0xD0], [0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7], "View card"),
         ([0x5B, 0x5C, 0x5D, 0x5E], [0x7B, 0x7C, 0x7D, 0x7E], "Back")]
SPELL = [0x11B, 0x11C, 0x11D, 0x11E]
ATO_GRID = [[0x148, 0x149, None, 0x14C], [0x14A, 0x14B, 0x14D, 0x14E], [None, 0x14F, 0x150, 0x151], [0x152, 0x153, 0x154, 0x155]]

def thin_pts(text, x0, y0):
    pts = set(); x = x0
    for c in text:
        for yy, r in enumerate(THIN[c]):
            for xx, ch in enumerate(r):
                if ch == "#": pts.add((x + xx, y0 + yy))
        x += len(THIN[c][0]) + 1
    return pts, x - 1 - x0

class Sheet:
    def __init__(self, data): self.d = data
    def get(self, t, x, y): return (self.d[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15
    def put(self, t, x, y, v):
        o = t * 32 + y * 4 + x // 2
        self.d[o] = (self.d[o] & 0xF0) | v if x % 2 == 0 else (self.d[o] & 0x0F) | (v << 4)
    def read(self, grid):
        return [[(self.get(grid[y // 8][x // 8], x % 8, y % 8) if grid[y // 8][x // 8] is not None else 0)
                 for x in range(8 * len(grid[0]))] for y in range(8 * len(grid))]
    def write(self, grid, img):
        for y in range(len(img)):
            for x in range(len(img[0])):
                t = grid[y // 8][x // 8]
                if t is not None: self.put(t, x % 8, y % 8, img[y][x])

def outlined(img, pts, ink, out):
    for (x, y) in pts:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q not in pts and 0 <= q[1] < len(img) and 0 <= q[0] < len(img[0]): img[q[1]][q[0]] = out
    for (x, y) in pts: img[y][x] = ink

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    # ---------------- deck search / grave sheet
    sheet = live_addr(rom, SHEET)
    sh = Sheet(bytearray(lz77(bytes(rom), sheet, 0x80000)[0])); n0 = len(sh.d) // 32
    for r1, r2, text in HINTS:
        W = 8 * len(r1)
        for size in (11, 10, 9):
            m = mask(text, size)
            rows = [y for y in range(len(m)) if any(m[y])]; m = m[rows[0]:rows[-1] + 1]
            if len(m[0]) + 2 <= W: break
        else: raise SystemExit("search_gfx: %s too wide" % text)
        img = [[0] * W for _ in range(16)]
        y0 = (16 - len(m)) // 2
        pts = {(1 + x, y0 + y) for y in range(len(m)) for x in range(len(m[0])) if m[y][x]}
        outlined(img, pts, 15, 1)
        sh.write([r1, r2], img)
    img = [[1] * 32 for _ in range(8)]
    pts, w = thin_pts("Spell", 1, 0)
    for (x, y) in pts: img[y][x] = 15
    sh.write([SPELL], img)
    # あと / まい: erase あと; rebuild the triangle's rows 22-27 from row 21 (each row one pixel further left, the
    # bottom rows as the original's: light edge, 9 band, shadow), clear rows 28-31
    img = sh.read(ATO_GRID)
    for y in range(16):
        for x in range(16): img[y][x] = 0
    r21 = img[21]
    left21 = min(x for x in range(32) if r21[x])
    for y in range(22, 32):
        for x in range(16, 32): img[y][x] = 0
    tri = r21[left21:28]                              # '1', 'E', 'C', 'B', 'A' ... 'B', '1', '1'
    for k, y in enumerate((22, 23)):
        L = left21 - 1 - k
        row = [tri[0], tri[1], tri[2], tri[3]] + [tri[4]] * (25 - (L + 4)) + [tri[-3], tri[-2], tri[-1]]
        for i, v in enumerate(row): img[y][L + i] = v
    L = left21 - 3                                    # row 24: 1 E C B A then B band; row 25: 1 E B then 9 band
    row24 = [1, 0xE, 0xC, 0xB, 0xA] + [0xB] * (26 - (L + 5)) + [1, 1]
    row25 = [1, 0xE, 0xB] + [9] * (26 - (L - 1 + 3)) + [1, 1]
    for i, v in enumerate(row24): img[24][L + i] = v
    for i, v in enumerate(row25): img[25][L - 1 + i] = v
    for x in range(left21 - 4, 28): img[26][x] = 1         # shadow rows, from the original's columns 6 / 7
    for x in range(left21 - 3, 28): img[27][x] = 1
    sh.write(ATO_GRID, img)
    # "left" in two new tiles, mapped at (row + 3, col + 4) of あと's first cell in each map that has it
    limg = [[0] * 16 for _ in range(8)]
    pts, w = thin_pts("left", 1, 0)
    outlined(limg, pts, 15, 1)
    new = [len(sh.d) // 32, len(sh.d) // 32 + 1]; sh.d.extend(bytes(64))
    sh.write([new], limg)
    nmaps = 0
    for m0 in MAPS:
        cells = struct.unpack_from("<600H", rom, m0)
        for k in range(600 - 3 * 30 - 6):
            if cells[k] == 0xA148 and cells[k + 1] == 0xA149 and cells[k + 3 * 30] == 0xA152:
                cell = m0 + 2 * (k + 3 * 30 + 4)
                if struct.unpack_from("<2H", rom, cell) != (0, 0): raise SystemExit("search_gfx: cells for 'left' not free")
                struct.pack_into("<2H", rom, cell, 0xA000 | new[0], 0xA000 | new[1]); nmaps += 1
    if not nmaps: raise SystemExit("search_gfx: cards-left counter not found in the maps")
    if len(sh.d) // 32 > 512: raise SystemExit("search_gfx: sheet too big")
    store_lz(rom, sheet, bytes(sh.d), "search_gfx")
    # ---------------- duel OBJ sheet
    osheet = live_addr(rom, OBJSHEET)
    ob = Sheet(bytearray(lz77(bytes(rom), osheet, 0x80000)[0]))
    ato = [[240, 241], [272, 273]]; mai = [[242, 243], [274, 275]]
    ob.write(ato, [[0] * 16 for _ in range(16)])
    img = ob.read(mai)
    for y in range(16):
        for x in range(16):
            if img[y][x] in (15, 8, 6, 2): img[y][x] = 0
    pts, w = thin_pts("left", 1, 1)
    outlined(img, pts, 15, 8)
    ob.write(mai, img)
    store_lz(rom, osheet, bytes(ob.d), "search_gfx")
    open(path, "wb").write(rom)
    print("search_gfx: hints, Spell, cards left (%d maps), sheet %d -> %d tiles" % (nmaps, n0, len(sh.d) // 32))

if __name__ == "__main__":
    main()
