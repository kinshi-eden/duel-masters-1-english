"""status_gfx.py ROM.gba - English status screen (Duel Masters 1: house > Status), edits the ROM in place.
Sheet LZ 0x23F1F8 (129 tiles, BG2 charblock 0x4000; VRAM free after it); maps (one per tab) around 0x23F600-0x23FC00.
- Labels (kana tiles, ink 1 on 15, palette 3): their u16 runs are replaced by new tiles with the thin font (longest
  first: デュエルせんせき contains せん, しょうりつ contains しょう): なまえ Name, カード Cards, デュエルせんせき Duel Record,
  せん Pld and しょう Won (after the counters' digits, which the code writes), しょうりつ Win %; Total tab:
  トーナメント ゆうしょう Tournament Wins, かい (after the count) blank.
- Tabs (CPU / たいせん / そうごう: glyph colour 6 on 3, 8 px high, tiles 0x10-0x14 / 0x15-0x19): redrawn in place in 3x5
  capitals: LINK, TOTAL."""
import sys, os, struct, json
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from build_font_vwf8 import F as THIN

SHEET = 0x23F1F8
REGION = (0x23F600, 0x23FC00)
P = 0x3000
LABELS = [   # (u16 run, English) in this order
    ([0x3B, 0x38, 0x3C, 0x3D, 0x3E, 0x3B, 0x20, 0x3F, 0x2D, 0x2B, 0x2C, 0x2D], "Tornei vinti"),   # Total tab
    ([0x40, 0x35], ""),                                                               # かい after the count
    ([0x1A, 0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x1E, 0x3A], "Risultati"),
    ([0x2B, 0x2C, 0x2D, 0x2E, 0x2F], "Vitt. %"),
    ([0x25, 0x26, 0x27], "Nome"),
    ([0x37, 0x38, 0x39], "Carte"),
    ([0x1E, 0x1F], "Gio"),
    ([0x2B, 0x2C, 0x2D], "Vinti"),
]
TABS = [(list(range(0x10, 0x15)), "LINK"), (list(range(0x15, 0x1A)), "TOTALE")]
INK, BG = 1, 15
MICRO = {'A': [".#.", "#.#", "###", "#.#", "#.#"], 'I': ["###", ".#.", ".#.", ".#.", "###"], 'K': ["#.#", "##.", "#..", "##.", "#.#"],
         'L': ["#..", "#..", "#..", "#..", "###"], 'N': ["##.", "#.#", "#.#", "#.#", "#.#"], 'O': [".#.", "#.#", "#.#", "#.#", ".#."],
         'T': ["###", ".#.", ".#.", ".#.", ".#."]}

MICRO.update({'M': ["#.#", "###", "###", "#.#", "#.#"], 'A': [".#.", "#.#", "###", "#.#", "#.#"], 'Z': ["###", "..#", ".#.", "#..", "###"],
              'O': [".#.", "#.#", "#.#", "#.#", ".#."], 'R': ["##.", "#.#", "##.", "#.#", "#.#"], 'T': ["###", ".#.", ".#.", ".#.", ".#."],
              'E': ["###", "#..", "##.", "#..", "###"]})

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    sheet = live_addr(rom, SHEET)
    data = bytearray(lz77(bytes(rom), sheet, 0x80000)[0]); n0 = len(data) // 32
    def get(t, x, y): return (data[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15
    def put(t, x, y, v):
        o = t * 32 + y * 4 + x // 2
        data[o] = (data[o] & 0xF0) | v if x % 2 == 0 else (data[o] & 0x0F) | (v << 4)
    # ---- tabs, in place
    for tiles, text in TABS:
        W = 8 * len(tiles)
        img = [[get(tiles[x // 8], x % 8, y) for x in range(W)] for y in range(8)]
        for y in range(2, 8):
            for x in range(W - 4):
                img[y][x] = get(0x0B, x, y) if x < 8 else 4 if (x, y) == (8, 2) else 3
        w = sum(len(MICRO[c][0]) + 1 for c in text) - 1; x0 = (W - w) // 2
        for c in text:
            for y, row in enumerate(MICRO[c]):
                for xx, ch in enumerate(row):
                    if ch == "#": img[3 + y][x0 + xx] = 6
            x0 += len(MICRO[c][0]) + 1
        for x in range(W):
            for y in range(8): put(tiles[x // 8], x % 8, y, img[y][x])
    # ---- labels, new tiles
    blank = 0x20; index = {bytes(data[blank * 32:blank * 32 + 32]): blank}
    nrows = 0
    for run, text in LABELS:
        W = 8 * len(run); img = [[BG] * W for _ in range(8)]
        x = 0
        for c in text:
            g = THIN[c] if c != " " else ["..."] * 7
            for y, row in enumerate(g):
                for xx, ch in enumerate(row):
                    if ch == "#" and x + xx < W: img[y][x + xx] = INK
            x += len(g[0]) + 1
        if x - 1 > W: raise SystemExit("status_gfx: %r too wide" % text)
        new = []
        for cx in range(len(run)):
            tb = bytearray(32)
            for y in range(8):
                for xx in range(8): tb[y * 4 + xx // 2] |= img[y][cx * 8 + xx] << (4 * (xx & 1))
            tb = bytes(tb)
            if tb not in index:
                index[tb] = len(data) // 32; data += tb
            new.append(index[tb])
        old = struct.pack("<%dH" % len(run), *[P | t for t in run]); rep = struct.pack("<%dH" % len(run), *[P | t for t in new])
        i = rom.find(old, REGION[0]); n = 0
        while 0 <= i < REGION[1]:
            if i % 2 == 0: rom[i:i + len(old)] = rep; n += 1
            i = rom.find(old, i + 2)
        if not n: raise SystemExit("status_gfx: no row for %s" % text)
        nrows += n
    if len(data) // 32 > 512: raise SystemExit("status_gfx: sheet too big")
    store_lz(rom, sheet, bytes(data), "status_gfx")
    open(path, "wb").write(rom)
    print("status_gfx: %d label rows, 2 tabs, sheet %d -> %d tiles" % (nrows, n0, len(data) // 32))

if __name__ == "__main__":
    main()
