"""typeplate_gfx.py ROM.gba - new game deck select (Duel Masters 1): the deck type on the plate under the title.
Sheet LZ 0x2326D8 (after title_gfx); table 0x232F54: 5 entries x 8 map u16 (ビートダウン, デストラクション, トリッキー,
ディフェンシブ, ファッティ; glyphs ink 15 on 1, blank 0x34). Each name is drawn centred in 8 new tiles (thin font)
and its table entry rewritten."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from build_font_vwf8 import F as THIN

SHEET, TABLE = 0x2326D8, 0x232F54
NAMES = ["Attacco", "Distruz.", "Astuzia", "Difesa", "Pesante"]

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    sheet = live_addr(rom, SHEET)
    data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0]); n0 = len(data) // 32
    for k, name in enumerate(NAMES):
        w = sum(len(THIN[c][0]) + 1 for c in name) - 1
        img = [[1] * 64 for _ in range(8)]; x = (64 - w) // 2
        for c in name:
            for y, row in enumerate(THIN[c]):
                for xx, ch in enumerate(row):
                    if ch == "#": img[y][x + xx] = 15
            x += len(THIN[c][0]) + 1
        ids = []
        for cx in range(8):
            tb = bytearray(32)
            for y in range(8):
                for xx in range(8): tb[y * 4 + xx // 2] |= img[y][cx * 8 + xx] << (4 * (xx & 1))
            ids.append(len(data) // 32); data.extend(tb)
        struct.pack_into("<8H", rom, TABLE + 16 * k, *ids)
    store_lz(rom, sheet, bytes(data), "typeplate_gfx")
    open(path, "wb").write(rom)
    print("typeplate_gfx: %d types, sheet %d -> %d tiles" % (len(NAMES), n0, len(data) // 32))

if __name__ == "__main__":
    main()
