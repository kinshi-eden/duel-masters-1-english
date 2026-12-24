"""deckselect_gfx.py ROM.gba - the free duel / tournament deck select screen (Duel Masters 1), in place.
Sheet LZ 0x236F20 (BG2): the small deck tabs デッキ1 / デッキ2 / デッキ3 share the デッキ tiles 0x96-0x98 (glyph colour 7 on
3; the digit tiles 0x99-0x9B are numerals already) -> DECK in 3x5 capitals before the digit; the card list's spell
label じゅもん (tiles 0xFB-0xFE, ink 15 on 1) -> Spell in the thin font."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from build_font_vwf8 import F as THIN

SHEET = 0x236F20
MICRO = {'D': ["##.", "#.#", "#.#", "#.#", "##."], 'E': ["###", "#..", "##.", "#..", "###"], 'C': [".##", "#..", "#..", "#..", ".##"],
         'K': ["#.#", "##.", "#..", "##.", "#.#"]}

MICRO.update({'M': ["#.#", "###", "###", "#.#", "#.#"], 'A': [".#.", "#.#", "###", "#.#", "#.#"], 'Z': ["###", "..#", ".#.", "#..", "###"],
              'O': [".#.", "#.#", "#.#", "#.#", ".#."], 'R': ["##.", "#.#", "##.", "#.#", "#.#"], 'T': ["###", ".#.", ".#.", ".#.", ".#."],
              'E': ["###", "#..", "##.", "#..", "###"]})

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    sheet = live_addr(rom, SHEET)
    data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0])
    def get(t, x, y): return (data[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15
    def put(t, x, y, v):
        o = t * 32 + y * 4 + x // 2
        data[o] = (data[o] & 0xF0) | v if x % 2 == 0 else (data[o] & 0x0F) | (v << 4)
    # ---- tabs: デッキ -> DECK
    tiles = [0x96, 0x97, 0x98]; W = 24
    img = [[get(tiles[x // 8], x % 8, y) for x in range(W)] for y in range(8)]
    img[1] = [int(c, 16) for c in "013FFF55"] + [5] * (W - 8)
    for y, row in enumerate(("13FF5554", "1FF55544", "1F555443", "1F554433", "15544333", "15443333"), 2):
        img[y] = [int(c, 16) for c in row] + [4 if y == 2 else 3] + [3] * (W - 9)
    x0 = W - 19
    for c in "MAZZO":
        for y, row in enumerate(MICRO[c]):
            for xx, ch in enumerate(row):
                if ch == "#": img[2 + y][x0 + xx] = 7
        x0 += 4
    for x in range(W):
        for y in range(8): put(tiles[x // 8], x % 8, y, img[y][x])
    # ---- じゅもん -> Spell
    tiles = [0xFB, 0xFC, 0xFD, 0xFE]; W = 32
    img = [[1] * W for _ in range(8)]
    x = 1
    for c in "Magia":
        for y, row in enumerate(THIN[c]):
            for xx, ch in enumerate(row):
                if ch == "#": img[y][x + xx] = 15
        x += len(THIN[c][0]) + 1
    for x in range(W):
        for y in range(8): put(tiles[x // 8], x % 8, y, img[y][x])
    store_lz(rom, sheet, bytes(data), "deckselect_gfx")
    open(path, "wb").write(rom)
    print("deckselect_gfx: tabs and Spell label")

if __name__ == "__main__":
    main()
