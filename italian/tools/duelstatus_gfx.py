"""duelstatus_gfx.py ROM.gba - the duel status screen (SELECT in a duel; Duel Masters 1), edits the ROM in place.
Sheet LZ 0x233044 (81 tiles, BG1 charblock 0x8000; VRAM free after it), raw maps in 0x233044-0x233C00:
- four buttons, 6 x 2 tiles of text between their edge tiles (vertical gradient 5..D, text F with outline 4):
  もどる Back, じぶんのぼち My Grave, あいてのぼち Opp. Grave, こうさんする Concede (the two ぼち buttons share tiles);
- the count labels デッキ Deck and ぼち Grave (3 tiles each, ink F on 1), on both sides.
Each is rendered into new tiles (buttons: the original's gradient rows, Arial Bold 10 px or smaller with outline 4; labels: thin font)
and every exact occurrence of its tile runs in the map area is rewritten (palettes kept)."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from ttfmask import mask
from build_font_vwf8 import F as THIN

THIN = dict(THIN, z=["...", "...", "###", "..#", ".#.", "#..", "###"])      # a narrow z for "Mazzo"

SHEET = 0x233044
REGION = (0x233044, 0x233C00)
BUTTONS = [
    ([0x013, 0x014, 0x015, 0x016, 0x017, 0x013], [0x019, 0x01A, 0x01B, 0x01C, 0x01D, 0x019], "Indietro"),
    ([0x020, 0x021, 0x022, 0x023, 0x024, 0x025], [0x026, 0x027, 0x028, 0x029, 0x02A, 0x02B], "Mio cim."),
    ([0x02C, 0x02D, 0x02E, 0x023, 0x024, 0x02F], [0x031, 0x032, 0x033, 0x034, 0x035, 0x02B], "Cim. avv."),
    ([0x037, 0x038, 0x039, 0x03A, 0x03B, 0x03C], [0x041, 0x042, 0x043, 0x044, 0x045, 0x046], "Arrenditi"),
]
LABELS = [([0x04E, 0x04F, 0x050], "Mazzo"), ([0x03D, 0x03E, 0x03F], "Cim.")]
# the row above ぼち holds its dakuten in tile 0x01E: blank (0x001) instead
# left end caps that hold a piece of the Japanese text (あいてのぼち bottom, こうさんする top / bottom): the plain caps
# 0x012 / 0x018 instead (the cell after each is the button's first text cell)
CAPS = [([0x030, 0x031], [0x018, 0x031]), ([0x036, 0x037], [0x012, 0x037]), ([0x040, 0x041], [0x018, 0x041])]
FIXES = [([0x01F, 0x001, 0x01E, 0x001], [0x01F, 0x001, 0x001, 0x001])]

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    sheet = live_addr(rom, SHEET)
    data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0]); n0 = len(data) // 32
    def px(t, x, y): return (data[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15
    index = {}
    def tiles_of(img, cols, rows):
        out = []
        for cy in range(rows):
            for cx in range(cols):
                tb = bytearray(32)
                for y in range(8):
                    for x in range(8): tb[y * 4 + x // 2] |= img[cy * 8 + y][cx * 8 + x] << (4 * (x & 1))
                tb = bytes(tb)
                if tb not in index:
                    index[tb] = len(data) // 32; data.extend(tb)
                out.append(index[tb])
        return out
    def rewrite(runs_old, runs_new):
        n = 0
        for old, new in zip(runs_old, runs_new):
            for pal in range(16):
                o = struct.pack("<%dH" % len(old), *[(pal << 12) | t for t in old])
                r = struct.pack("<%dH" % len(new), *[(pal << 12) | t for t in new])
                i = rom.find(o, REGION[0])
                while 0 <= i < REGION[1]:
                    if i % 2 == 0: rom[i:i + len(o)] = r; n += 1
                    i = rom.find(o, i + 2)
        return n
    nrec = 0
    for old, new in CAPS: nrec += rewrite([old], [new])
    # one font size for all four buttons: the largest whose texts fit with 2 px to spare on each side
    for size in (10, 9, 8):
        if all(len(mask(t, size)[0]) <= 44 for _, _, t in BUTTONS): break
    hm = mask("H", size); cap = len([y for y in range(len(hm)) if any(hm[y])])
    for r1, r2, text in BUTTONS:
        img = [[px((r1, r2)[y // 8][x // 8], x % 8, y % 8) for x in range(48)] for y in range(16)]
        # the gradient per row, from もどる's end tiles 0x013 / 0x019 (no text in them)
        rowbg = {y: px((0x013, 0x019)[y // 8], 0, y % 8) for y in range(16)}
        for y in range(16):
            for x in range(48): img[y][x] = rowbg[y]
        m = mask(text, size)
        caps = [y for y in range(len(m)) if any(m[y])]; m = m[:caps[-1] + 1]
        w, h = len(m[0]), len(m); x0 = (48 - w) // 2; y0 = (16 - cap) // 2     # the capitals centred
        pts = {(x0 + x, y0 + y) for y in range(h) for x in range(w) if m[y][x]}
        for (x, y) in pts:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q not in pts and 0 <= q[0] < 48 and 1 <= q[1] < 15: img[q[1]][q[0]] = 4
        for (x, y) in pts: img[y][x] = 15
        new = tiles_of(img, 6, 2)
        nrec += rewrite([r1, r2], [new[:6], new[6:]])
    for run, text in LABELS:
        W = 8 * len(run); img = [[1] * W for _ in range(8)]
        x = 0
        for c in text:
            for y, row in enumerate(THIN[c]):
                for xx, ch in enumerate(row):
                    if ch == "#": img[y][x + xx] = 15
            x += len(THIN[c][0]) + 1
        new = tiles_of(img, len(run), 1)
        nrec += rewrite([run], [new])
    for old, new in FIXES: nrec += rewrite([old], [new])
    if len(data) // 32 > 512: raise SystemExit("duelstatus_gfx: sheet too big")
    store_lz(rom, sheet, bytes(data), "duelstatus_gfx")
    open(path, "wb").write(rom)
    print("duelstatus_gfx: %d map runs, sheet %d -> %d tiles" % (nrec, n0, len(data) // 32))

if __name__ == "__main__":
    main()
