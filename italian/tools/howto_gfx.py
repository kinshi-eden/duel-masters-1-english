"""howto_gfx.py ROM.gba - English How to Play menu (Duel Masters 1: DM Center > Options > How to Play), in place.
Sheet LZ 0x2EF5E0 (119 tiles, BG1 charblock 0; VRAM free after it), raw map 0x2EF130 (30 x 15, the code adds the
palette): one kana glyph tile per cell. Row 1 holds the two column headers (ink 1 on 5: columns 2-15 and 16-27),
rows 3-13 (odd) the items (ink 1 on 15: columns 3-13 and 17-27, after the bullets in columns 2 and 16). Every run is
drawn in the thin font into new tiles and its map cells rewritten."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from build_font_vwf8 import F as THIN

SHEET, MAP, MW = 0x2EF5E0, 0x2EF130, 30
RUNS = [  # (row, first column, cells, English, ink, background)
    (1, 2, 14, "Come si gioca", 1, 5), (1, 16, 12, "Abilit[ speciali", 1, 5),
    (3, 3, 11, "Il gioco", 1, 15), (3, 17, 11, "Rottura doppia", 1, 15),
    (5, 3, 11, "Comandi base", 1, 15), (5, 17, 11, "Bloccante", 1, 15),
    (7, 3, 11, "Stappa e pesca", 1, 15), (7, 17, 11, "Attacc. potente", 1, 15),
    (9, 3, 11, "Carica del mana", 1, 15), (9, 17, 11, "Innesco scudo", 1, 15),
    (11, 3, 11, "Creature e magie", 1, 15), (11, 17, 11, "Sterminatore", 1, 15),
    (13, 3, 11, "Attacco", 1, 15), (13, 17, 11, "Creat. evoluzione", 1, 15),
]

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    sheet = live_addr(rom, SHEET)
    data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0]); n0 = len(data) // 32
    index = {}
    for row, col, cells, text, ink, bg in RUNS:
        W = 8 * cells; img = [[bg] * W for _ in range(8)]
        gs = [THIN[c] if c != " " else ["..."] * 7 for c in text]
        w = sum(len(g[0]) + 1 for g in gs) - 1
        if w > W - 1: raise SystemExit("howto_gfx: %r too wide (%d > %d)" % (text, w, W - 1))
        x = 1
        for g in gs:
            for y, r in enumerate(g):
                for xx, c in enumerate(r):
                    if c == "#": img[y][x + xx] = ink
            x += len(g[0]) + 1
        a = MAP + 2 * (row * MW + col)
        old = struct.unpack_from("<%dH" % cells, rom, a); new = []
        for cx in range(cells):
            tb = bytearray(32)
            for y in range(8):
                for xx in range(8): tb[y * 4 + xx // 2] |= img[y][cx * 8 + xx] << (4 * (xx & 1))
            tb = bytes(tb)
            if tb not in index:
                index[tb] = len(data) // 32; data += tb
            new.append((old[cx] & 0xFC00) | index[tb])
        struct.pack_into("<%dH" % cells, rom, a, *new)
    if len(data) // 32 > 512: raise SystemExit("howto_gfx: sheet too big")
    store_lz(rom, sheet, bytes(data), "howto_gfx")
    open(path, "wb").write(rom)
    print("howto_gfx: %d runs, sheet %d -> %d tiles" % (len(RUNS), n0, len(data) // 32))

if __name__ == "__main__":
    main()
