"""titlemenu_gfx.py ROM.gba - English title menu (Duel Masters 1), edits the ROM in place.
After PUSH START the title shows はじめから (and つづきから when a save exists) from the sheet LZ 0x2FC968 (96 tiles,
32 x 3, BG0 tile base 0x20; VRAM after it is empty): glowing words on a pill-shaped plate (rings 5 6 7, fill 8,
strokes 2 3 4 with outline 9). Two 30 x 3 maps hold sheet-relative tile numbers (the code 0x08036B0C adds base 0x20
and palette 5): 0x2FD234 (no save) and 0x2FD180 (save). はじめから is a 10-cell run starting at 0x10 + 0x20 * row;
つづきから starts at 0x1A + 0x20 * row and goes on with the から cells of はじめから (0x16-0x19), so both words get
new tiles: the はじめから plate with its strokes erased, NEW GAME / CONTINUE in Arial Bold capitals (core 2, outline 9),
appended to the sheet; every run in both maps is rewritten (high bits kept)."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from ttfmask import mask

SHEET = 0x2FC968
MAPS = [0x2FD234, 0x2FD180]
WORDS = {0x10: "NEW GAME", 0x1A: "CONTINUE"}       # first cell of the run (row 0) -> English
FILL, CORE, OUT = 8, 2, 9
STROKES = {2, 3, 4, 9}

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    sheet = live_addr(rom, SHEET)
    data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0]); n0 = len(data) // 32
    def px(t, x, y): return (data[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15
    W, H = 80, 24
    plate = [[px((y // 8) * 32 + 16 + x // 8, x % 8, y % 8) for x in range(W)] for y in range(H)]
    # erase the strokes inside the plate (pixels of the stroke colours with plate on both sides of the row)
    for y in range(H):
        xs = [x for x in range(W) if plate[y][x] in (7, 8)]
        if not xs: continue
        for x in range(min(xs), max(xs) + 1):
            if plate[y][x] in STROKES: plate[y][x] = FILL
    newtiles = {}
    for first, text in WORDS.items():
        img = [r[:] for r in plate]
        for size in (12, 11, 10, 9):
            m = mask(text, size)
            caps = [y for y in range(len(m)) if any(m[y])]
            m = m[:caps[-1] + 1]
            if len(m[0]) <= W - 16: break
        w, h = len(m[0]), len(m)
        x0 = (W - w) // 2; y0 = (H - h) // 2
        pts = {(x0 + x, y0 + y) for y in range(h) for x in range(w) if m[y][x]}
        for (x, y) in pts:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q not in pts and img[q[1]][q[0]] == FILL: img[q[1]][q[0]] = OUT
        for (x, y) in pts: img[y][x] = CORE
        ids = []
        for r in range(3):
            row = []
            for c in range(10):
                tb = bytearray(32)
                for y in range(8):
                    for x in range(8): tb[y * 4 + x // 2] |= img[r * 8 + y][c * 8 + x] << (4 * (x & 1))
                tb = bytes(tb)
                k = data.find(tb)
                t = k // 32 if k >= 0 and k % 32 == 0 else None
                if t is None:
                    t = len(data) // 32; data += tb
                row.append(t)
            ids.append(row)
        newtiles[first] = ids
    n = 0
    for mp in MAPS:
        for r in range(3):
            row = list(struct.unpack_from("<30H", rom, mp + 60 * r))
            c = 0
            while c < 30:
                v = row[c] & 0x3FF
                first = v - 0x20 * r
                if first in WORDS and c + 10 <= 30:
                    for k in range(10): row[c + k] = (row[c + k] & 0xFC00) | newtiles[first][r][k]
                    c += 10; n += 1
                else: c += 1
            struct.pack_into("<30H", rom, mp + 60 * r, *row)
    if len(data) // 32 + 0x20 > 512: raise SystemExit("titlemenu_gfx: sheet too big")
    store_lz(rom, sheet, bytes(data), "titlemenu_gfx")
    open(path, "wb").write(rom)
    print("titlemenu_gfx: %d map runs, sheet %d -> %d tiles" % (n, n0, len(data) // 32))

if __name__ == "__main__":
    main()
