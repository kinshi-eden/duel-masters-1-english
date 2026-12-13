"""cardpanel_gfx.py ROM.gba - card detail panel labels (Duel Masters 1), edits the ROM in place.
Records 0x2D3854..0x2D38C0 (12 bytes: sheet LZ, palette, raw 30-wide map): 10 panel variants (civilisations). The labels
タイプ / パワー / マナコスト sit at map rows 6 / 8 / 10 from column 11 on the panel's red texture (ink 15, outline 12-14),
the value box border in the last 3 px. The text pixels (12-15) are removed (filled from the nearest texture pixel on
the row; glyph pixels reaching into the rows above / below too) into new tiles, and Race / Power / Cost drawn with the thin font, ink 15, outline 13 (No. is English already)."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from build_font_vwf8 import F as THIN

RECORDS = range(0x2D3854, 0x2D38C1, 12)
LABELS = [(6, 11, 5, "Race"), (8, 11, 5, "Power"), (10, 11, 7, "Cost")]
INK, OUTLINE = 15, 13

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    done = 0
    for rec in RECORDS:
        sheet0, _, mapp = struct.unpack_from("<3I", rom, rec)
        sheet = live_addr(rom, sheet0 - 0x08000000); mapp -= 0x08000000
        data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0])
        mp = list(struct.unpack_from("<%dH" % (30 * 20), rom, mapp))
        def get(t, x, y): return (data[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15
        def put(t, x, y, v):
            o = t * 32 + y * 4 + x // 2
            data[o] = (data[o] & 0xF0) | v if x % 2 == 0 else (data[o] & 0x0F) | (v << 4)
        for row, col, n, text in LABELS:
            # rows row-1 .. row+1 (the Japanese glyphs reach 1 px into the rows above and below)
            cells = [[mp[(row + r) * 30 + col + k] & 0x3FF for k in range(n)] for r in (-1, 0, 1)]
            W = 8 * n; x0, x1 = 2, W - 3
            img = [[get(cells[y // 8][x // 8], x % 8, y % 8) for x in range(W)] for y in range(24)]
            if not any(img[y][x] == 15 for y in range(8, 16) for x in range(x0, x1)):
                raise SystemExit("cardpanel_gfx: no label at %X row %d" % (rec, row))
            # text pixels: 12-15 in the label row's x range, and those 8-connected to them in the rows around
            mark = {(x, y) for y in range(8, 16) for x in range(x0, x1) if img[y][x] >= 12}
            todo = list(mark)
            while todo:
                x, y = todo.pop()
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        q = (x + dx, y + dy)
                        if q not in mark and x0 <= q[0] < x1 and 0 <= q[1] < 24 and img[q[1]][q[0]] >= 12:
                            mark.add(q); todo.append(q)
            for (x, y) in mark: img[y][x] = None
            for y in range(24):
                for x in range(x0, x1):
                    if img[y][x] is None:
                        for dx in range(1, W):
                            for xx in (x - dx, x + dx):
                                if x0 <= xx < x1 and img[y][xx] is not None and img[y][xx] < 12:
                                    img[y][x] = img[y][xx]; break
                            if img[y][x] is not None: break
                        if img[y][x] is None: img[y][x] = img[y][x0 - 1]
            pts = set(); x = x0 + 1
            for c in text:
                for yy, r in enumerate(THIN[c]):
                    for xx, ch in enumerate(r):
                        if ch == "#": pts.add((x + xx, 8 + yy))
                x += len(THIN[c][0]) + 1
            if x > x1: raise SystemExit("cardpanel_gfx: %s too wide" % text)
            for (px, py) in pts:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        q = (px + dx, py + dy)
                        if q not in pts and x0 <= q[0] < x1 and 0 <= q[1] < 24: img[q[1]][q[0]] = OUTLINE
            for (px, py) in pts: img[py][px] = INK
            # new tiles for the changed cells (some are shared with other cells), map cells repointed
            for r in range(3):
                for k in range(n):
                    old = [get(cells[r][k], x, y) for y in range(8) for x in range(8)]
                    now = [img[r * 8 + y][k * 8 + x] for y in range(8) for x in range(8)]
                    if old == now: continue
                    new = len(data) // 32; data.extend(bytes(32))
                    for y in range(8):
                        for x in range(8): put(new, x, y, now[y * 8 + x])
                    i = (row - 1 + r) * 30 + col + k; mp[i] = (mp[i] & 0xFC00) | new
        if len(data) // 32 > 512: raise SystemExit("cardpanel_gfx: sheet too big")
        struct.pack_into("<%dH" % len(mp), rom, mapp, *mp)
        store_lz(rom, sheet, bytes(data), "cardpanel_gfx")
        done += 1
    open(path, "wb").write(rom)
    print("cardpanel_gfx: %d panels" % done)

if __name__ == "__main__":
    main()
