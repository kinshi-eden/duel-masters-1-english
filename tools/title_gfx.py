"""title_gfx.py ROM.gba - English big screen titles (Duel Masters 1), edits the ROM in place.
The orange titles at the top of some screens are 16-px-high pictures on a transparent background (colour 0): a
yellow-red gradient fill with a black outline and shadow, in tiles of a screen sheet that only the title uses (one tile
per map cell, laid out row by row). Each title is redrawn in place: the old picture erased, the English in Arial Black
15 px (tools/ttfmask.py) filled with the original's colour per row, outlined and shadowed (+1,+1) in its outline
colour, centred.
  フリーデュエル   rival select           sheet LZ 0x23E678  tiles 0x0A-0x17 / 0x18-0x25
  デッキセレクト   free duel deck select  sheet LZ 0x236F20  tiles 0x68-0x75 / 0x88-0x95
  デッキセレクト   new game deck select   sheet LZ 0x2326D8  tiles 0x01-0x0F / 0x10-0x1F / 0x20-0x2F (24 px high;
                                          row 0's last cell is tile 0x111 of another sheet: left alone)
The font size is the largest (up to 15 px for 16-px titles, 21 px for 24-px ones) that fits the width."""
import sys, os, collections, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from ttfmask import mask

# the raw 30x20 maps of the deck search / grave screens (records 0x2D3D04-0x2D3D40: sheet, palette, map)
SEARCH_MAPS = [0x23CB60, 0x23D010, 0x23D4C0, 0x23D970, 0x23DE20, 0x23E3DC]
MAP_BYTES = 30 * 20 * 2

TITLES = [
    (0x23E678, [list(range(0x0A, 0x18)), list(range(0x18, 0x26))], "Free Duel"),
    (0x236F20, [list(range(0x68, 0x76)), list(range(0x88, 0x96))], "Deck Select"),
    (0x2326D8, [list(range(0x01, 0x10)) + [None], list(range(0x10, 0x20)), list(range(0x20, 0x30))], "Deck Select"),
    # deck search やまふだ / grave ぼち (sheet 0x23B150, 24 px): outline 14, a light inner rim 15 (dark 13 below),
    # gradient fill; ring = the rim colour drawn on the letters' edge pixels, skip = colours not used for the fill
    (0x23B150, [list(range(0x80, 0x8B)), list(range(0x8B, 0x96)), [None] + list(range(0x96, 0xA0))], "Deck",
     dict(ring=15, skip={13, 14, 15}, outline=14)),
    (0x23B150, [list(range(0x107, 0x10D)), list(range(0x10D, 0x113)), list(range(0x113, 0x119))], "Grave",
     dict(ring=15, skip={13, 14, 15}, outline=14, widen=(2, SEARCH_MAPS))),
    # the cards under an evolution creature (duel: L on it) しんかクリーチャー, map 0x23DE20 rows 4-6: holes = the
    # empty cells of the grid (map address of its first cell) get new tiles
    (0x23B150, [[0xA0, None] + list(range(0xA2, 0xAE)) + [None], list(range(0xAF, 0xBE)),
                list(range(0xC0, 0xC9)) + [0xBE, 0xBF, None, 0xC9, None, None]], "Evolution",
     dict(ring=15, skip={13, 14, 15}, outline=14, holes=0x23DE20 + 2 * 4 * 30)),
    # deck menu > Trump Card きりふだセレクト and File > Rival Decks ライバルデッキ (24 px + a 4th map row with the old
    # picture's bottom edge: blank = those tiles, cleared): white rim 15, dark outline 13
    (0x2430B8, [list(range(0x01, 0x10)), list(range(0x21, 0x30)), list(range(0x41, 0x50))], "Trump Card",
     dict(ring=15, skip={13, 14, 15}, outline=13, blank=range(0x61, 0x6D))),
    (0x241BE8, [list(range(0x01, 0x10)), list(range(0x21, 0x30)), list(range(0x41, 0x50))], "Rival Decks",
     dict(ring=15, skip={13, 14, 15}, outline=13, blank=range(0xB9, 0xBE))),
    # a ライバルデッキ screen of the deck select sheet (map 0x239868, not reached): ライバル in its own tiles, then the
    # first 6 cells of デッキセレクト; tail = those 6 cells get new tiles
    (0x236F20, [list(range(0x60, 0x68)), list(range(0x80, 0x88))], "Rival Decks", dict(tail=(6, [0x239868 + 2 * 9]))),
    # DM Center > Link Duel / Link Trade: つうしん on the connection screen (BG1, 11 x 3 cells)
    (0x2E9DA4, [list(range(0x01, 0x0C)), list(range(0x21, 0x2C)), list(range(0x41, 0x4C))], "Link",
     dict(ring=15, skip={13, 14, 15}, outline=13)),
    # its error screen (map 0x2E98F4): エラー right of つうしん, 8 x 3 cells + 2 empty columns;
    # like_last = in the row colours of the title before it, which stands next to it
    (0x2E9DA4, [[0x68, 0x69, 0x6A, 0x6B, 0x7E, 0x7F] + [None] * 4, list(range(0xA0, 0xA8)) + [None] * 2,
                list(range(0xA8, 0xAE)) + [0x20, 0x40] + [None] * 2], "Error",
     dict(ring=15, skip={13, 14, 15}, outline=13, holes=0x2E98F4 + 2 * 11, like_last=True)),
]

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    for entry in TITLES:
        sheet0, grid, text = entry[:3]; opt = entry[3] if len(entry) > 3 else {}
        skip = opt.get("skip", set())
        sheet = live_addr(rom, sheet0)
        data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0])
        def get(t, x, y): return (data[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15
        def put(t, x, y, v):
            o = t * 32 + y * 4 + x // 2
            data[o] = (data[o] & 0xF0) | v if x % 2 == 0 else (data[o] & 0x0F) | (v << 4)
        # widen: n new tiles on each side (appended to the sheet), mapped into the empty cells around the title in
        # every raw 30-wide map of the region that shows it
        tail = opt.get("tail")
        if tail:                              # n more cells after each row of the title: new tiles, mapped there
            n, cells = tail
            base = len(data) // 32; data.extend(bytes(32 * n * len(grid)))
            old = [list(struct.unpack_from("<%dH" % (len(grid[0]) + n), rom, cells[0] - 2 * len(grid[0]) + r * 60))
                   for r in range(len(grid))]
            if any(old[r][:len(grid[r])] != grid[r] for r in range(len(grid))):
                raise SystemExit("title_gfx: %s is not at its map cells" % text)
            for a in cells:
                for r in range(len(grid)):
                    struct.pack_into("<%dH" % n, rom, a + r * 60, *[base + r * n + k for k in range(n)])
            grid = [row + [base + r * n + k for k in range(n)] for r, row in enumerate(grid)]
        if "holes" in opt:
            grid = [list(row) for row in grid]; pal = struct.unpack_from("<H", rom, opt["holes"])[0] & 0xF000
            for r, row in enumerate(grid):
                for c, t in enumerate(row):
                    a = opt["holes"] + r * 60 + 2 * c; cell = struct.unpack_from("<H", rom, a)[0]
                    if cell & 0x3FF != (t or 0): raise SystemExit("title_gfx: %s is not at its map cells" % text)
                    if t is None:
                        row[c] = len(data) // 32; data.extend(bytes(32)); struct.pack_into("<H", rom, a, pal | row[c])
        widen = opt.get("widen")
        if widen:
            n, maps = widen
            hits = []
            for m0 in maps:
                cells = struct.unpack_from("<%dH" % (MAP_BYTES // 2), rom, m0)
                for i in range(len(cells)):
                    col, w = i % 30, len(grid[0])
                    if col < n or col + w + n > 30 or i + (len(grid) - 1) * 30 + w > len(cells): continue
                    pal = cells[i] >> 12
                    if all(cells[i + r * 30 + k] == (pal << 12) | grid[r][k]
                           for r in range(len(grid)) for k in range(w) if grid[r][k] is not None):
                        hits.append((m0 + 2 * i, pal))
            if not hits: raise SystemExit("title_gfx: %s not found in its maps" % text)
            base = len(data) // 32; data.extend(bytes(32 * 2 * n * len(grid)))
            grid = [[base + r * 2 * n + k for k in range(n)] + row + [base + r * 2 * n + n + k for k in range(n)]
                    for r, row in enumerate(grid)]
            for i, pal in hits:
                for r in range(len(grid)):
                    a = i + r * 60 - 2 * n
                    cells = list(struct.unpack_from("<%dH" % len(grid[r]), rom, a))
                    if any(cells[:n]) or any(cells[-n:]): raise SystemExit("title_gfx: no room to widen %s" % text)
                    for k in list(range(n)) + list(range(len(grid[r]) - n, len(grid[r]))):
                        cells[k] = (pal << 12) | grid[r][k]
                    struct.pack_into("<%dH" % len(cells), rom, a, *cells)
            print("title_gfx: %s widened by %d tiles a side in %d maps" % (text, n, len(hits)))
        W = 8 * len(grid[0]); H = 8 * len(grid)
        img = [[0] * W for _ in range(H)]
        for r, row in enumerate(grid):
            for c, t in enumerate(row):
                if t is None: continue
                for y in range(8):
                    for x in range(8): img[r * 8 + y][c * 8 + x] = get(t, x, y)
        # outline colour: non-transparent pixels next to transparent ones; fill: the rest, per row (never the outline
        # colour: where two strokes of the original touch, a row can hold more outline than fill)
        def near0(x, y): return any(0 <= y + dy < H and 0 <= x + dx < W and img[y + dy][x + dx] == 0
                                    for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        edge = collections.Counter(img[y][x] for y in range(H) for x in range(W) if img[y][x] and near0(x, y))
        out = opt.get("outline") or edge.most_common(1)[0][0]
        fill = {}
        for y in range(H):
            row = collections.Counter(img[y][x] for x in range(W)
                                      if img[y][x] and img[y][x] != out and img[y][x] not in skip and not near0(x, y))
            if row: fill[y] = row.most_common(1)[0][0]
        if "like_last" in opt: fill = last
        last = fill
        for size in range(15 if H == 16 else 21, 8, -1):
            m = mask(text, size, "ariblk.ttf")
            if len(m[0]) <= W - 6: break
        th = len(m); tw = len(m[0])
        rows_used = [y for y in range(th) if any(m[y])]
        m = m[:rows_used[-1] + 1]; th = len(m)
        x0 = (W - tw) // 2; y0 = max(1, (H - th - 1) // 2)
        new = [[0] * W for _ in range(H)]
        pts = {(x0 + x, y0 + y) for y in range(th) for x in range(tw) if m[y][x]}
        for (px, py) in pts:
            for dx in (-1, 0, 1, 2):
                for dy in (-1, 0, 1, 2):
                    if (dx == 2 or dy == 2) and not (dx >= 0 and dy >= 0): continue
                    q = (px + dx, py + dy)
                    if 0 <= q[0] < W and 0 <= q[1] < H and q not in pts: new[q[1]][q[0]] = out
        fy = sorted(fill)
        for (px, py) in pts:
            k = min(fy, key=lambda yy: abs(yy - py)); new[py][px] = fill[k]
            if "ring" in opt and any((px + dx, py + dy) not in pts for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                new[py][px] = opt["ring"]
        for r, row in enumerate(grid):
            for c, t in enumerate(row):
                if t is None: continue
                for y in range(8):
                    for x in range(8): put(t, x, y, new[r * 8 + y][c * 8 + x])
        for t in opt.get("blank", ()): data[t * 32:t * 32 + 32] = bytes(32)
        store_lz(rom, sheet, bytes(data), "title_gfx")
        print("title_gfx: %s in sheet 0x%X" % (text, sheet0))
    open(path, "wb").write(rom)

if __name__ == "__main__":
    main()
