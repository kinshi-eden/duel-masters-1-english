"""dstart_gfx.py ROM.gba - the duel's opening banner デュエル / スタート -> DUEL / START (Duel Masters 1).
OBJ sheet LZ 0x474C0 (192 tiles, loaded at OBJ tile 512, 2D mapping, 32 tiles per row). Each kana is a group of
sprite pieces that flies in on its own; the pieces' resting positions are from OAM dumps of a duel start
(emu/gal/J06.bin, J18.bin). The English letters are drawn at those resting positions and cut back into the pieces:
- DUEL: one letter per kana group (D U E L), 20-px capitals;
- START: 5 letters over 4 groups, 14-px capitals in the rows that all groups cover (the ー group is 16 px high there),
  spaced so that the two screen columns between the タ and ー groups stay empty; every piece of the word gets the
  part of the word under it.
Arial Black, filled with the original's gradient (colours F..7 from top to bottom), outline colour 1."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from ttfmask import mask

SHEET = 0x474C0
GRAD = [15, 14, 13, 12, 11, 10, 9, 8, 7]
# groups: pieces (tile, w, h, screen x, y) at rest
DUEL = {"D": [(1, 32, 32, 67, 40), (32, 8, 32, 99, 40), (88, 32, 16, 67, 72)],
        "U": [(30, 16, 16, 95, 63), (131, 8, 16, 111, 63), (135, 32, 8, 95, 79)],
        "E": [(9, 16, 32, 118, 53), (11, 8, 32, 134, 53), (160, 16, 8, 126, 85)],
        "L": [(5, 32, 32, 142, 42), (92, 32, 16, 142, 74), (12, 8, 32, 174, 58), (133, 8, 16, 182, 66)]}
START = [(13, 32, 32, 64, 40), (26, 32, 16, 64, 72), (17, 16, 32, 94, 53), (19, 8, 32, 110, 53),
         (132, 8, 16, 120, 58), (20, 16, 16, 128, 58), (129, 16, 8, 128, 74),
         (84, 16, 16, 143, 40), (22, 16, 16, 143, 56), (86, 16, 16, 159, 56), (24, 16, 16, 143, 72)]

def letter(ch, cap):
    """mask of one capital with a cap height of cap px"""
    for size in range(cap, cap * 2 + 4):
        m = mask(ch, size, "ariblk.ttf")
        rows = [y for y in range(len(m)) if any(m[y])]
        m = m[rows[0]:rows[-1] + 1]
        if len(m) >= cap: return m
    raise SystemExit("dstart_gfx: no size for %s" % ch)

def art(ch, cap, x0, y0):
    """{(x, y): colour} of an outlined gradient letter with its ink at x0, y0"""
    m = letter(ch, cap); h = len(m)
    pts = {(x0 + x, y0 + y) for y in range(h) for x in range(len(m[0])) if m[y][x]}
    out = {}
    for (x, y) in pts:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1): out.setdefault((x + dx, y + dy), 1)
    for (x, y) in pts: out[(x, y)] = GRAD[min(len(GRAD) - 1, (y - y0) * len(GRAD) // h)]
    return out, len(m[0])

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    sheet = live_addr(rom, SHEET)
    data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0])
    used = {}
    def paint(pieces, pix, name):
        """clear the pieces and put the picture's pixels under them; every pixel must be under a piece"""
        seen = set()
        for (t, w, h, sx, sy) in pieces:
            for ty in range(h // 8):
                for tx in range(w // 8):
                    tile = t + ty * 32 + tx
                    if used.setdefault(tile, name) != name: raise SystemExit("dstart_gfx: tile %d used twice" % tile)
                    tb = bytearray(32)
                    for y in range(8):
                        for x in range(8):
                            p = (sx + tx * 8 + x, sy + ty * 8 + y)
                            if p in pix:
                                tb[y * 4 + x // 2] |= pix[p] << (4 * (x & 1)); seen.add(p)
                    data[tile * 32:tile * 32 + 32] = tb
        if seen != set(pix): raise SystemExit("dstart_gfx: %s: %d pixels outside its pieces" % (name, len(set(pix) - seen)))
    # DUEL: 20-px capitals, ink rows 64-83, one letter centred in each group's slot
    for ch, cx in (("D", 83), ("U", 107), ("E", 130), ("L", 156)):
        w = len(letter(ch, 20)[0])
        pix, _ = art(ch, 20, cx - w // 2, 64)
        paint(DUEL[ch], pix, ch)
    # START: 14-px capitals, ink rows 59-72; S T A end before column 117, R T start at 121; 4 px between letters
    ws = [len(letter(c, 14)[0]) for c in "START"]
    x = 116 + 1 - (ws[0] + ws[1] + ws[2] + 8); pix = {}
    for i, c in enumerate("START"):
        if i == 3: x = 121
        p, w = art(c, 14, x, 59); pix.update(p); x += w + 4
    paint(START, pix, "START")
    store_lz(rom, sheet, bytes(data), "dstart_gfx")
    open(path, "wb").write(rom)
    print("dstart_gfx: DUEL / START")

if __name__ == "__main__":
    main()
