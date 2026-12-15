"""pack_gfx.py ROM.gba - English pack names in the card shop (Duel Masters 1), edits the ROM in place.
The pack-buying screen (sheet LZ 0x233C8C, 94 tiles, BG2 charblock 0x4000; VRAM free after it) shows the pack's name
in a bar composed from kana glyph tiles (0x40-0x5D, ink 15 on 1): a table 0x234BA4 of 4 records of 18 u16 (blank
cell 0x0008), one per pack (デュエル・マスターズ, マスター・オブ・エヴォリューション, マスター・オブ・デストラクション,
チャレンジ・オブ・ブラックシャドウ). Each English name (the DM2 translation's pack names) is drawn centred in the thin
font into new tiles and the record rewritten. The sheet's じゅもん label (tiles 0x35-0x38) is redrawn in place as
Spell."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from build_font_vwf8 import F as THIN

SHEET = 0x233C8C
TABLE, NREC, CELLS = 0x234BA4, 4, 18
NAMES = ["Duel Masters", "Master of Evolution", "Master of Destruction", "Challenge of Black Shadow"]
INK, BG = 15, 1
SPELL = [0x35, 0x36, 0x37, 0x38]

def strip(text, W):
    img = [[BG] * W for _ in range(8)]
    gs = [THIN[c] if c != " " else ["..."] * 7 for c in text]
    w = sum(len(g[0]) + 1 for g in gs) - 1
    if w > W: raise SystemExit("pack_gfx: %r too wide" % text)
    x = (W - w) // 2
    for g in gs:
        for y, row in enumerate(g):
            for xx, c in enumerate(row):
                if c == "#": img[y][x + xx] = INK
        x += len(g[0]) + 1
    return img

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    sheet = live_addr(rom, SHEET)
    data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0]); n0 = len(data) // 32
    def tb_of(img, cx):
        tb = bytearray(32)
        for y in range(8):
            for x in range(8): tb[y * 4 + x // 2] |= img[y][cx * 8 + x] << (4 * (x & 1))
        return bytes(tb)
    # じゅもん -> Spell, in place
    img = strip("Magia", 32)
    for k, t in enumerate(SPELL): data[t * 32:t * 32 + 32] = tb_of(img, k)
    index = {bytes(data[8 * 32:9 * 32]): 8}
    for k, name in enumerate(NAMES):
        a = TABLE + 2 * CELLS * k
        rec = struct.unpack_from("<%dH" % CELLS, rom, a)
        img = strip(name, 8 * CELLS); ents = []
        for cx in range(CELLS):
            tb = tb_of(img, cx)
            if tb not in index:
                index[tb] = len(data) // 32; data += tb
            ents.append((rec[cx] & 0xF000) | index[tb])
        struct.pack_into("<%dH" % CELLS, rom, a, *ents)
    if len(data) // 32 > 512: raise SystemExit("pack_gfx: sheet too big")
    store_lz(rom, sheet, bytes(data), "pack_gfx")
    open(path, "wb").write(rom)
    print("pack_gfx: %d pack names, sheet %d -> %d tiles" % (NREC, n0, len(data) // 32))

if __name__ == "__main__":
    main()
