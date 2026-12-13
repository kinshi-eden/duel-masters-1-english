"""trade_gfx.py ROM.gba - the other screens of the deck select sheet LZ 0x236F20 (Duel Masters 1): raw 30x20 maps of
the records 0x2D3C2C-0x2D3CF8. None of them was reached in an emulator (link trade needs a second console).
- 0x239868, a ライバルデッキ screen (title: title_gfx.py): hints カードをみる View card (row 13, 7 cells), メニューにもどる
  Back to menu (row 15, 8 cells), デッキをくむ Build deck (row 17, 7 cells), each 2 rows high from column 5: ink 6 with
  outline 1 in new tiles (the Japanese ones share tiles between the hints).
- 0x23A686 / 0x23AB36, link trade: one kana per tile (0x10B-0x122, ink 15 on 1, used only here), reused for the
  English in the thin font: header あいてに わたすカード -> Give cards, hints Aボタンで カードをえらび -> A: choose
  cards, スタートボタンで けってい -> START: confirm, NAME の カード -> NAME 's cards (both halves)."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from ttfmask import mask
from search_gfx import Sheet, thin_pts, outlined

SHEET = 0x236F20
RIVAL, TRADE1, TRADE2 = 0x239868, 0x23A686, 0x23AB36
HINTS = [(13, 7, "View card"), (15, 8, "Back to menu"), (17, 7, "Build deck")]     # row, cells from column 5
POOL = list(range(0x10B, 0x123)); BLANK = 0x43

def cell(m, x, y): return m + 2 * (y * 30 + x)

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    sheet = live_addr(rom, SHEET)
    sh = Sheet(bytearray(lz77(bytes(rom), sheet, 0x80000)[0])); n0 = len(sh.d) // 32
    # ---- rival deck screen hints
    for row, n, text in HINTS:
        if struct.unpack_from("<H", rom, cell(RIVAL, 5, row))[0] in (0, BLANK) or \
                any(struct.unpack_from("<H", rom, cell(RIVAL, x, row))[0] >> 12 for x in range(5, 5 + n)):
            raise SystemExit("trade_gfx: hint row %d is not the original" % row)
        W = 8 * n
        for size in (11, 10, 9, 8):
            m = mask(text, size)
            rows = [y for y in range(len(m)) if any(m[y])]; m = m[rows[0]:rows[-1] + 1]
            if len(m[0]) + 2 <= W: break
        else: raise SystemExit("trade_gfx: %s too wide" % text)
        img = [[0] * W for _ in range(16)]; y0 = (16 - len(m)) // 2
        pts = {(1 + x, y0 + y) for y in range(len(m)) for x in range(len(m[0])) if m[y][x]}
        outlined(img, pts, 6, 1)
        base = len(sh.d) // 32; sh.d.extend(bytes(32 * 2 * n))
        grid = [[base + k for k in range(n)], [base + n + k for k in range(n)]]
        sh.write(grid, img)
        for r in range(2):
            for x in range(5, 15):
                struct.pack_into("<H", rom, cell(RIVAL, x, row + r), grid[r][x - 5] if x - 5 < n else 0)
    # ---- link trade: English strings in the kana tiles
    pool = list(POOL)
    def text_tiles(text, n, x0=1):
        tiles = [pool.pop(0) for _ in range(n)]
        img = [[1] * (8 * n) for _ in range(8)]
        pts = set(); x = x0                    # (thin_pts has no space: 3 px here)
        for word in text.split(" "):
            p, w = thin_pts(word, x, 0); pts |= p; x += w + 4
        w = x - 4 - x0
        if x0 + w > 8 * n: raise SystemExit("trade_gfx: %s too wide" % text)
        for (x, y) in pts: img[y][x] = 15
        sh.write([tiles], img)
        return tiles
    give = text_tiles("Give", 3); cards = text_tiles("cards", 3); poss = text_tiles("'s", 1, 0)
    choose = text_tiles("A: choose", 6); confirm = text_tiles("START: confirm", 9)
    for t in pool: sh.d[t * 32:t * 32 + 32] = sh.d[BLANK * 32:BLANK * 32 + 32]
    def put(m, x, y, tiles, n):
        for k in range(n):
            a = cell(m, x + k, y); old = struct.unpack_from("<H", rom, a)[0]
            if (old & 0x3FF) != BLANK and (old & 0x3FF) not in POOL: raise SystemExit("trade_gfx: cell %d,%d of 0x%X" % (x + k, y, m))
            struct.pack_into("<H", rom, a, tiles[k] if k < len(tiles) else BLANK)
    put(TRADE1, 17, 0, give + cards, 11)
    put(TRADE1, 16, 16, choose + cards, 13)
    put(TRADE1, 16, 18, confirm, 13)
    for x in (9, 24): put(TRADE2, x, 0, poss + cards, 5)
    for m in (TRADE1, TRADE2):                          # nothing else may show a pool tile now reused
        for i in range(600):
            y, x = divmod(i, 30); t = struct.unpack_from("<H", rom, m + 2 * i)[0] & 0x3FF
            if t in POOL and not ((m == TRADE1 and y in (0, 16, 18) and x >= 16) or (m == TRADE2 and y == 0)):
                raise SystemExit("trade_gfx: kana tile 0x%X left at %d,%d of 0x%X" % (t, x, y, m))
    if len(sh.d) // 32 > 512: raise SystemExit("trade_gfx: sheet too big")
    store_lz(rom, sheet, bytes(sh.d), "trade_gfx")
    open(path, "wb").write(rom)
    print("trade_gfx: rival deck hints, link trade labels; sheet %d -> %d tiles" % (n0, len(sh.d) // 32))

if __name__ == "__main__":
    main()
