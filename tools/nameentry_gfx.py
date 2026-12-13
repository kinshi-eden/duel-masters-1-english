"""nameentry_gfx.py ROM.gba - English name-entry tabs (Duel Masters 1), edits the ROM in place.
The keyboard screen's tabs ひらがな / カタカナ (ＡＢＣ is Latin already) are 6 x 2 tiles of BG2 (selected / not
selected by palette): tiles 0x0A-0x0F over 0x2A-0x2F and 0x10-0x15 over 0x30-0x35, in each of the 8 keyboard sheets
(LZ 0x20B22C ... 0x210A78, one per keyboard mode; the tab tiles are the same in all). Redrawn in place: the glyph
colours (ink 0xC, right shadow 0xA) replaced by each row's gradient colour, then "Hira" / "Kata" in the thin font,
ink 0xC with the shadow 0xA to its right, centred on the Japanese text's rows."""
import sys, os, collections
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from build_font_vwf8 import F as THIN

SHEETS = [0x20B22C, 0x20C578, 0x20D1C8, 0x20DE18, 0x20EA68, 0x20F518, 0x20FFC8, 0x210A78]
TABS = [([list(range(0x0A, 0x10)), list(range(0x2A, 0x30))], "Hira"),
        ([list(range(0x10, 0x16)), list(range(0x30, 0x36))], "Kata")]
INK, SHADOW = 0xC, 0xA

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    for sheet0 in SHEETS:
        sheet = live_addr(rom, sheet0)
        data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0])
        def get(t, x, y): return (data[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15
        def put(t, x, y, v):
            o = t * 32 + y * 4 + x // 2
            data[o] = (data[o] & 0xF0) | v if x % 2 == 0 else (data[o] & 0x0F) | (v << 4)
        for grid, text in TABS:
            W, H = 48, 16
            img = [[get(grid[y // 8][x // 8], x % 8, y % 8) for x in range(W)] for y in range(H)]
            rows = [y for y in range(H) if any(img[y][x] in (INK, SHADOW) for x in range(2, W - 2))]
            for y in range(H):
                c = collections.Counter(img[y][x] for x in range(2, W - 2) if img[y][x] not in (INK, SHADOW))
                if not c: continue
                bg = c.most_common(1)[0][0]
                for x in range(2, W - 2):
                    if img[y][x] in (INK, SHADOW): img[y][x] = bg
            gs = [THIN[ch] for ch in text]
            w = sum(len(g[0]) + 1 for g in gs) - 1; x0 = (W - w) // 2
            y0 = (rows[0] + rows[-1]) // 2 - 3
            pts = set()
            for g in gs:
                for y, row in enumerate(g):
                    for xx, ch in enumerate(row):
                        if ch == "#": pts.add((x0 + xx, y0 + y))
                x0 += len(g[0]) + 1
            for (x, y) in pts:
                if (x + 1, y) not in pts: img[y][x + 1] = SHADOW
            for (x, y) in pts: img[y][x] = INK
            for y in range(H):
                for x in range(W): put(grid[y // 8][x // 8], x % 8, y % 8, img[y][x])
        store_lz(rom, sheet, bytes(data), "nameentry_gfx")
    open(path, "wb").write(rom)
    print("nameentry_gfx: %d sheets" % len(SHEETS))

if __name__ == "__main__":
    main()
