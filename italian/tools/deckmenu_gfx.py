"""deckmenu_gfx.py ROM.gba - English deck menu items (Duel Masters 1), edits the ROM in place.
The deck menu (house > Deck) and its File tab draw their items on BG2 from the sheet LZ 0x231AC4 (83 tiles,
charblock 0x4000; VRAM empty after it up to tile 511): white label boxes (fill tile 0x042, colour 15) with one kana per
tile in ink 1, from raw maps around 0x231C9C-0x232600. Each item's row entries in columns 3-13 (11 tiles) are replaced:
the English is drawn in the thin font (rows 0-7, ink 1 on 15) from x 2, cut into new tiles appended to the sheet
(deduplicated; the Japanese glyph tiles stay, the tabs share some of them), and every exact occurrence of the 11
Japanese entries in the ROM is rewritten."""
import sys, os, struct, json
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz
from build_font_vwf8 import F as THIN

SHEET = 0x231AC4
MAXTILE = 511
B = 0x042
ITEMS = [  # columns 3-13 of the item's row (emu/tour/M08.bin, M11.bin), English
    ([B, 0x013, 0x014, 0x015, 0x01A, 0x01B, 0x01C, 0x01D, 0x01E, B, B], "Modifica mazzo"),
    ([B, 0x013, 0x014, 0x015, 0x016, 0x017, 0x018, 0x019, B, B, B], "Nome mazzo"),
    ([B, 0x028, 0x029, 0x02A, 0x02B, 0x02C, 0x02D, 0x02E, B, B, B], "Carta asso"),
    ([B, 0x028, 0x029, 0x02A, 0x02B, 0x033, 0x014, 0x034, 0x02D, 0x035, B], "Frase dell'asso"),
    ([B, 0x03C, 0x03D, 0x016, 0x01E, 0x03E, B, B, B, B, B], "Colore"),
    ([B, 0x013, 0x014, 0x015, 0x036, 0x037, 0x038, 0x039, B, B, B], "Sciogli mazzo"),
    ([B, 0x02C, 0x02D, 0x02E, 0x02F, 0x030, 0x031, 0x032, B, B, B], "Archivio carte"),
    ([B, 0x03A, 0x031, 0x03B, 0x032, 0x013, 0x014, 0x015, B, B, B], "Mazzi rivali"),
    ([B, 0x013, 0x014, 0x015, 0x01F, 0x037, 0x029, 0x016, 0x03F, 0x048, 0x049], "Consigli mazzo"),
]
# tag colour names (Tag Color item): 5 records of 3 cells at 0x232674: しろ あお くろ あか みどり
COLOR_RECS = 0x232674
COLOR_OLD = [[0x4D, 0x3E, B], [0x4A, 0x4C, B], [0x37, 0x3E, B], [0x4A, 0x4B, B], [0x4E, 0x4F, 0x29]]
COLORS = ["Bia.", "Blu", "Nero", "Ros.", "Verde"]
INK, BG = 1, 15
REGION = (0x231AC4, 0x233000)      # the deck menu's raw maps (rows are searched only here)

# tabs (row 1 of the deck menu): デッキ1 / デッキ2 / デッキ3 share the デッキ tiles 0x05-0x07 (digits 0x08 0x0A 0x0C, right
# edges 0x09 0x0B 0x0D), ファイル 0x0E-0x12; glyph colour 6 on 3, redrawn in place in 3x5 capitals (DECK is placed alike
# in all three tabs, so the shared tiles agree)
TABS = [([0x05, 0x06, 0x07, 0x08, 0x09], "MAZZO 1"), ([0x05, 0x06, 0x07, 0x0A, 0x0B], "MAZZO 2"),
        ([0x05, 0x06, 0x07, 0x0C, 0x0D], "MAZZO 3"), ([0x0E, 0x0F, 0x10, 0x11, 0x12], "CARTE")]
MICRO = {'D': ["##.", "#.#", "#.#", "#.#", "##."], 'E': ["###", "#..", "##.", "#..", "###"], 'C': [".##", "#..", "#..", "#..", ".##"],
         'K': ["#.#", "##.", "#..", "##.", "#.#"], 'F': ["###", "#..", "##.", "#..", "#.."], 'I': ["###", ".#.", ".#.", ".#.", "###"],
         'L': ["#..", "#..", "#..", "#..", "###"], '1': [".#.", "##.", ".#.", ".#.", "###"], '2': ["##.", "..#", ".#.", "#..", "###"],
         '3': ["##.", "..#", ".#.", "..#", "##."], ' ': ["."] * 5}

MICRO.update({'M': ["#.#", "###", "###", "#.#", "#.#"], 'A': [".#.", "#.#", "###", "#.#", "#.#"], 'Z': ["###", "..#", ".#.", "#..", "###"],
              'O': [".#.", "#.#", "#.#", "#.#", ".#."], 'R': ["##.", "#.#", "##.", "#.#", "#.#"], 'T': ["###", ".#.", ".#.", ".#.", ".#."],
              'E': ["###", "#..", "##.", "#..", "###"]})

def tabs(data):
    def get(t, x, y): return (data[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15
    def put(t, x, y, v):
        o = t * 32 + y * 4 + x // 2
        data[o] = (data[o] & 0xF0) | v if x % 2 == 0 else (data[o] & 0x0F) | (v << 4)
    for y in range(6, 8):                     # デ's dakuten reaches into the tab tops' tile 0x02 (row 7)
        for x in range(8):
            if get(0x02, x, y) == 6: put(0x02, x, y, 3)
    W = 40
    w4 = sum(len(MICRO[c][0]) + 1 for c in "MAZZO 1") - 1; xs = (W - w4) // 2      # the same start for all deck tabs
    for tiles, text in TABS:
        img = [[get(tiles[x // 8], x % 8, y) for x in range(W)] for y in range(8)]
        for y in range(0, 8):                 # the tab's interior is plain colour 3 (its border is the map row above
            for x in range(4, W - 5):         # and the edge tiles' outer columns)
                if img[y][x] in (6, 2) or x >= 6: img[y][x] = 3
        w = sum(len(MICRO[c][0]) + 1 for c in text) - 1
        x0 = xs if text.startswith("MAZZO") else (W - w) // 2
        for c in text:
            for y, row in enumerate(MICRO[c]):
                for xx, ch in enumerate(row):
                    if ch == "#": img[2 + y][x0 + xx] = 6
            x0 += len(MICRO[c][0]) + 1
        for x in range(W):
            for y in range(8): put(tiles[x // 8], x % 8, y, img[y][x])

def render(text, width):
    img = [[BG] * width for _ in range(8)]
    gs = [THIN[c] if c != " " else ["..."] * 7 for c in text]
    w = sum(len(g[0]) + 1 for g in gs) - 1
    if w > width - 4: raise SystemExit("deckmenu_gfx: %r is %d px (max %d)" % (text, w, width - 4))
    x = 10                                  # the Japanese text starts at column 4 (x 8 of the row): a little in
    if x + w > width - 2: x = width - 2 - w
    for g in gs:
        for y, row in enumerate(g):
            for xx, c in enumerate(row):
                if c == "#": img[y][x + xx] = INK
        x += len(g[0]) + 1
    return img

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    data = bytearray(lz77(bytes(rom), SHEET, 0x80000)[0]); n0 = len(data) // 32
    inlz = bytearray(len(rom) // 4 + 1)
    for a, _, c in json.load(open(os.path.join(T, "lzblocks.json"))):
        for k in range(a // 4, (a + c + 3) // 4): inlz[k] = 1
    tabs(data)
    index = {bytes(data[B * 32:B * 32 + 32]): B}
    nrec = 0
    for ents, text in ITEMS:
        img = render(text, 8 * len(ents)); new = []
        for cx in range(len(ents)):
            tb = bytearray(32)
            for y in range(8):
                for x in range(8): tb[y * 4 + x // 2] |= img[y][cx * 8 + x] << (4 * (x & 1))
            tb = bytes(tb)
            if tb not in index:
                t = len(data) // 32
                if t > MAXTILE: raise SystemExit("deckmenu_gfx: no tile slots left")
                data += tb; index[tb] = t
            new.append(index[tb])
        found = 0
        for pal in range(16):               # any palette (all entries alike)
            old = struct.pack("<11H", *[(pal << 12) | e for e in ents])
            rep = struct.pack("<11H", *[(pal << 12) | e for e in new])
            i = rom.find(old)
            while i >= 0:
                if i % 2 == 0 and not inlz[i >> 2] and REGION[0] <= i < REGION[1]: rom[i:i + len(old)] = rep; found += 1
                i = rom.find(old, i + 2)
        if not found: raise SystemExit("deckmenu_gfx: no map row for %s" % text)
        nrec += found
    for k, text in enumerate(COLORS):       # tag colour names: 3 cells each, centred
        gs = [THIN[c] for c in text]; w = sum(len(g[0]) + 1 for g in gs) - 1
        if w > 24: raise SystemExit("deckmenu_gfx: %r is %d px (max 24)" % (text, w))
        img = [[BG] * 24 for _ in range(8)]; x = (24 - w) // 2
        for g in gs:
            for y, row in enumerate(g):
                for xx, c in enumerate(row):
                    if c == "#": img[y][x + xx] = INK
            x += len(g[0]) + 1
        new = []
        for cx in range(3):
            tb = bytearray(32)
            for y in range(8):
                for x in range(8): tb[y * 4 + x // 2] |= img[y][cx * 8 + x] << (4 * (x & 1))
            tb = bytes(tb)
            if tb not in index:
                if len(data) // 32 > MAXTILE: raise SystemExit("deckmenu_gfx: no tile slots left")
                index[tb] = len(data) // 32; data += tb
            new.append(index[tb])
        if list(struct.unpack_from("<3H", rom, COLOR_RECS + 6 * k)) != COLOR_OLD[k]:
            raise SystemExit("deckmenu_gfx: tag colour record %d is not the original" % k)
        struct.pack_into("<3H", rom, COLOR_RECS + 6 * k, *new)
    store_lz(rom, SHEET, bytes(data), "deckmenu_gfx")
    open(path, "wb").write(rom)
    print("deckmenu_gfx: %d items, %d rows, sheet %d -> %d tiles" % (len(ITEMS), nrec, n0, len(data) // 32))

if __name__ == "__main__":
    main()
