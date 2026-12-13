"""plates_gfx.py ROM.gba - English rival name plates (Duel Masters 1), edits the ROM in place.
The free duel's rival select and VS screens show the rival's name in a plate built from kana glyph tiles (ink 15 on
colour 1): a table of 11 records of 8 u16 map entries per screen (one record per rival, the order of the duelist
names 0x070D50):
  VS screen        sheet LZ 0x22713C (124 tiles, BG1 charblock 0x8000), table 0x2280A0 (palette 4)
  rival select     sheet LZ 0x23E678 (81 tiles, BG2 charblock 0x4000), table 0x23EFF8 (palette 0)
VRAM after both sheets is empty on their screens (emu/tour/FD3.bin, FD4.bin). Each English name is drawn centred in
the 64 px of the record in the thin font, cut into new tiles appended to the sheet, and the record is rewritten."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from build_font_vwf8 import F as THIN

NAMES = ["Shobu", "Hakuoh", "Kokujo", "Mimi", "Saionji", "Saruyama", "Toru", "Jamira", "Rekuta", "Knight", "Shori"]
PLATES = [(0x22713C, 0x2280A0), (0x23E678, 0x23EFF8)]
INK, BG = 15, 1

def render(text):
    img = [[BG] * 64 for _ in range(8)]
    gs = [THIN[c] for c in text]
    w = sum(len(g[0]) + 1 for g in gs) - 1; x = (64 - w) // 2
    for g in gs:
        for y, row in enumerate(g):
            for xx, c in enumerate(row):
                if c == "#": img[y][x + xx] = INK
        x += len(g[0]) + 1
    return img

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    for sheet0, table in PLATES:
        sheet = live_addr(rom, sheet0)
        data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0]); n0 = len(data) // 32
        blank = struct.unpack_from("<H", rom, table)[0] & 0x3FF          # the plate's blank tile (record 0, cell 0)
        index = {bytes(data[blank * 32:blank * 32 + 32]): blank}
        for k, name in enumerate(NAMES):
            rec = struct.unpack_from("<8H", rom, table + 16 * k)
            pal = rec[0] & 0xF000
            img = render(name); ents = []
            for cx in range(8):
                tb = bytearray(32)
                for y in range(8):
                    for x in range(8): tb[y * 4 + x // 2] |= img[y][cx * 8 + x] << (4 * (x & 1))
                tb = bytes(tb)
                if tb not in index:
                    index[tb] = len(data) // 32; data += tb
                ents.append(pal | index[tb])
            struct.pack_into("<8H", rom, table + 16 * k, *ents)
        if len(data) // 32 > 512: raise SystemExit("plates_gfx: sheet 0x%X too big" % sheet)
        store_lz(rom, sheet, bytes(data), "plates_gfx")
        print("plates_gfx: sheet 0x%X %d -> %d tiles" % (sheet0, n0, len(data) // 32))
    open(path, "wb").write(rom)

if __name__ == "__main__":
    main()
