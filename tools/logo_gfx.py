"""logo_gfx.py ROM.gba - title logo: the small katakana デュエル・マスターズ above MASTERS removed (Duel Masters 1).
The logo is an 8bpp picture (BG1, tiles LZ 0x2F9CDC) on a dithered blue background. The katakana and its white glow
are in screen rows 33-43, columns 140-197 = map cells 17-24 of rows 4 / 5 = tiles 0x31-0x38 / 0x51-0x58 (title
screen RAM dump emu/gal/T3.bin). Its pixels are replaced by the background pattern of the same rows (tile 0x80 for
rows 32-39, tile 0xA0 for rows 40-47: plain background tiles of those map rows). In the columns where a letter of
MASTERS rises into rows 42-43 (its glow is strong in row 44) those two rows stay."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr

SHEET = 0x2F9CDC
ROWS = {4: (list(range(0x31, 0x39)), 0x80), 5: (list(range(0x51, 0x59)), 0xA0)}     # map row: tiles of cells 17-24, bg
X0, X1, Y0, Y1 = 140, 198, 33, 44

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    sheet = live_addr(rom, SHEET)
    data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0])
    def at(x, y):
        tiles, _ = ROWS[y // 8]; return tiles[x // 8 - 17] * 64 + (y % 8) * 8 + x % 8
    def bg(x, y): return data[ROWS[y // 8][1] * 64 + (y % 8) * 8 + x % 8]
    keep = {x for x in range(X0, X1) if data[at(x, 44)] >= 0x23}        # a MASTERS letter top below
    n = 0
    for y in range(Y0, Y1):
        for x in range(X0, X1):
            if y >= 42 and x in keep: continue
            if data[at(x, y)] != bg(x, y): data[at(x, y)] = bg(x, y); n += 1
    if not 300 < n < 700: raise SystemExit("logo_gfx: %d pixels changed (not the original logo?)" % n)
    store_lz(rom, sheet, bytes(data), "logo_gfx")
    open(path, "wb").write(rom)
    print("logo_gfx: katakana removed (%d pixels)" % n)

if __name__ == "__main__":
    main()
