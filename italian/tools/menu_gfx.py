"""menu_gfx.py ROM.gba [--png DIR] - English menu buttons (Duel Masters 1), edits the ROM in place.
The menu screens (main menu, house, card shop, coliseum, DM Center) draw their buttons from the sheet LZ 0x21B034
(307 tiles, BG1 charblock 0x8000; VRAM is free up to tile 511 there) as 9x2 tile labels. Each label appears in the
screens' full-screen raw maps (30 entries per row: the second row 60 bytes on) and in a highlight table 0x21E488+
(rows of 9: the second row 18 bytes on), with palette 0 or 1 (orange = selected / green). Some text tiles are shared
between labels (0x13 / 0x33: the シ of コロシアム and カードショップ), so every English label gets its own tiles:
the button is rendered (frame and fill rows taken from the original label, the text erased), English in Arial Bold
10 px, 9 when too wide, capitals in rows 4-10 (tools/ttfmask.py, cached masks) in ink 9 with outline 2, cut into tiles, deduplicated into the tiles that only
the Japanese labels used plus new tiles at the end of the sheet, and every occurrence of the label's two rows in the
ROM is rewritten (tile numbers only; palettes kept)."""
import sys, os, struct, json
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz
from ttfmask import mask

SHEET = 0x21B034
MAXTILE = 511
# the menus' maps and highlight table: label rows are searched only here (several labels are plain runs of tile
# numbers, e.g. My House 0x006-0x00E over 0x026-0x02E, and match other screens' maps elsewhere: a first version
# rewrote 70 such rows, the title logo among them, and the game hung at boot)
REGION = (0x21A000, 0x21F000)
INK, OUT = 9, 2
INK_COLS = {9, 4, 2, 3}                    # the Japanese text's colours (ink, anti-alias, outline, shadow)
LABELS = [  # (row 1 tiles, row 2 tiles, English) - from the BG1 maps of emu/tour/*.bin
    ([0x006, 0x007, 0x008, 0x009, 0x00A, 0x00B, 0x00C, 0x00D, 0x00E], [0x026, 0x027, 0x028, 0x029, 0x02A, 0x02B, 0x02C, 0x02D, 0x02E], "Casa mia"),
    ([0x018, 0x019, 0x01A, 0x01B, 0x013, 0x01C, 0x01D, 0x01E, 0x00E], [0x038, 0x039, 0x03A, 0x03B, 0x033, 0x03C, 0x03D, 0x03E, 0x037], "Colosseo"),
    ([0x00F, 0x010, 0x011, 0x012, 0x013, 0x014, 0x015, 0x016, 0x017], [0x02F, 0x030, 0x031, 0x032, 0x033, 0x034, 0x035, 0x036, 0x037], "Negozio"),
    ([0x040, 0x041, 0x042, 0x043, 0x044, 0x045, 0x046, 0x047, 0x048], [0x060, 0x061, 0x062, 0x063, 0x064, 0x065, 0x066, 0x067, 0x068], "Centro DM"),
    ([0x05B, 0x05C, 0x05D, 0x05E, 0x05F, 0x080, 0x081, 0x082, 0x083], [0x07B, 0x07C, 0x07D, 0x07E, 0x07F, 0x0A0, 0x0A1, 0x0A2, 0x0A3], "Torneo"),
    ([0x018, 0x01F, 0x04E, 0x04F, 0x050, 0x051, 0x052, 0x01F, 0x00E], [0x038, 0x03F, 0x06E, 0x06F, 0x070, 0x071, 0x072, 0x03F, 0x037], "Indietro"),
    ([0x095, 0x096, 0x097, 0x098, 0x099, 0x09A, 0x09B, 0x09C, 0x09D], [0x0B5, 0x0B6, 0x0B7, 0x0B8, 0x0B9, 0x0BA, 0x0BB, 0x0BC, 0x0BD], "Duello link"),
    ([0x095, 0x09E, 0x09F, 0x0C0, 0x0C1, 0x0C2, 0x0C3, 0x0C4, 0x0C5], [0x0B5, 0x0BE, 0x0BF, 0x0E0, 0x0E1, 0x0E2, 0x0E3, 0x0E4, 0x0E5], "Scambio link"),
    ([0x018, 0x0C6, 0x0C7, 0x0C8, 0x0C9, 0x0CA, 0x0CB, 0x0CC, 0x00E], [0x038, 0x0E6, 0x0E7, 0x0E8, 0x0E9, 0x0EA, 0x0EB, 0x0EC, 0x037], "Opzioni"),
    ([0x018, 0x01F, 0x049, 0x04A, 0x04B, 0x04C, 0x04D, 0x01F, 0x00E], [0x038, 0x03F, 0x069, 0x06A, 0x035, 0x06C, 0x06D, 0x03F, 0x037], "Mazzo"),
    ([0x018, 0x019, 0x053, 0x054, 0x055, 0x046, 0x056, 0x057, 0x00E], [0x038, 0x074, 0x073, 0x06A, 0x075, 0x066, 0x076, 0x077, 0x037], "Stato"),
    ([0x018, 0x01F, 0x058, 0x059, 0x055, 0x05A, 0x06B, 0x01F, 0x00E], [0x038, 0x03F, 0x078, 0x079, 0x075, 0x07A, 0x03F, 0x03F, 0x037], "Salva"),
    ([0x018, 0x085, 0x086, 0x087, 0x088, 0x089, 0x08A, 0x08B, 0x00E], [0x0A4, 0x0A5, 0x0A6, 0x0A7, 0x0A8, 0x0A9, 0x0AA, 0x0AB, 0x037], "Compra buste"),
    ([0x08C, 0x08D, 0x08E, 0x08F, 0x090, 0x091, 0x092, 0x093, 0x094], [0x0AC, 0x0AD, 0x0AE, 0x0AF, 0x0B0, 0x0B1, 0x0B2, 0x0B3, 0x0B4], "Duello libero"),
    # DM Center > Options (emu/t2/O1.bin): Lボタンせってい, あそびかたをみる
    ([0x0CD, 0x0CE, 0x0CF, 0x0D0, 0x0D1, 0x0D2, 0x0D3, 0x0D4, 0x0D5], [0x0ED, 0x0EE, 0x0EF, 0x0F0, 0x0F1, 0x0F2, 0x0F3, 0x0F4, 0x0F5], "Tasto L"),
    ([0x0D6, 0x0D7, 0x0D8, 0x0D9, 0x0DA, 0x0DB, 0x0DC, 0x0DD, 0x0DE], [0x0F6, 0x0F7, 0x0F8, 0x0F9, 0x0FA, 0x0FB, 0x0FC, 0x0FD, 0x0FE], "Istruzioni"),
]

# title bars: the 14 inner entries (columns 2-15) of BG1 row 13, glyph tiles 0x117-0x131 (ink 15 on 1); 0x117 /
# 0x119 (D, P) and 0x10D / 0x10E belong to the DP box. English: the thin font, rows 0-7 (descenders in row 7)
TITLES = [
    ([0x0022, 0x0022, 0x0022, 0x011A, 0x011B, 0x011C, 0x011A, 0x011D, 0x011E, 0x011F, 0x0022, 0x0022, 0x0022, 0x0022], "Menu principale"),
    ([0x0022, 0x0022, 0x0022, 0x0022, 0x012C, 0x012D, 0x0128, 0x012E, 0x012F, 0x0022, 0x0022, 0x0022, 0x0022, 0x0022], "Colosseo"),
    ([0x0022, 0x0022, 0x0022, 0x0022, 0x0117, 0x0118, 0x0130, 0x011C, 0x0131, 0x011F, 0x0022, 0x0022, 0x0022, 0x0022], "Centro DM"),
    ([0x0022, 0x0022, 0x0022, 0x0126, 0x011F, 0x0127, 0x0128, 0x0129, 0x012A, 0x012B, 0x0022, 0x0022, 0x0022, 0x0022], "Negozio"),
    ([0x0022, 0x0022, 0x0022, 0x0022, 0x0120, 0x0121, 0x0122, 0x0123, 0x0124, 0x0125, 0x0022, 0x0022, 0x0022, 0x0022], "Casa mia"),
    ([0x0022, 0x0022, 0x0022, 0x0022, 0x0132, 0x012B, 0x0128, 0x0129, 0x011C, 0x0022, 0x0022, 0x0022, 0x0022, 0x0022], "Opzioni"),
]
TITLE_GLYPHS = set(range(0x117, 0x132)) - {0x117, 0x119}      # 0x117 D / 0x119 P: the DP box

def occurrences(rom, row1, row2, inlz):
    """addresses of row 1 (9 u16, one palette) whose row 2 follows at +18 (tables), +60 (30-wide screen maps) or +64"""
    import re
    out = []
    rx = re.compile(b"".join(re.escape(bytes([t & 0xFF])) + b"." for t in row1), re.S)
    for m in rx.finditer(bytes(rom)):
        a = m.start()
        if a % 2 or inlz[a >> 2] or not REGION[0] <= a < REGION[1]: continue
        r1 = struct.unpack_from("<9H", rom, a)
        if [x & 0x3FF for x in r1] != row1 or len({x & 0xF000 for x in r1}) != 1: continue
        for step in (18, 60, 64):
            r2 = struct.unpack_from("<9H", rom, a + step)
            if [x & 0x3FF for x in r2] == row2:
                out.append((a, step)); break
    return out

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    png = sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None
    data = bytearray(lz77(bytes(rom), SHEET, 0x80000)[0]); n0 = len(data) // 32
    def tile(t): return [[(data[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15 for x in range(8)] for y in range(8)]
    inlz = bytearray(len(rom) // 4 + 1)
    for a, _, c in json.load(open(os.path.join(T, "lzblocks.json"))):
        for k in range(a // 4, (a + c + 3) // 4): inlz[k] = 1
    # tiles that only the labels use may be reused (the frame / edge tiles are kept: other screens' boxes use them)
    label_tiles = set(); keep = {0x018, 0x00E, 0x038, 0x037, 0x01F, 0x03F}
    for r1, r2, _ in LABELS: label_tiles |= set(r1) | set(r2)
    free = sorted(label_tiles - keep)
    index = {}; plans = []
    for r1, r2, text in LABELS:
        img = []
        for row in (r1, r2):
            ts = [tile(t) for t in row]
            for y in range(8): img.append([ts[i][y][x] for i in range(9) for x in range(8)])
        # erase: rows 3-12, x 3-68 -> the row's fill colour (most common non-text colour in x 5-66)
        for y in range(3, 13):
            vals = [img[y][x] for x in range(5, 67) if img[y][x] not in INK_COLS]
            fill = max(set(vals), key=vals.count) if vals else 6
            for x in range(3, 69):
                if 5 <= x <= 66 or img[y][x] in INK_COLS: img[y][x] = fill
        # 10 px (capitals 7 rows): capitals in rows 4-10 with their outline in rows 3 / 11 inside the text area 3-12
        # (11 px filled the whole area: the outline and the descenders were cut off at the button's edge)
        for size in (10, 9):
            m = mask(text, size)
            if len(m[0]) <= 62: break
        else: raise SystemExit("menu label too wide: %s" % text)
        w = len(m[0]); x0 = 3 + (66 - w) // 2; y0 = 4
        pts = {(x0 + x, y0 + y) for y in range(len(m)) for x in range(w) if m[y][x] and y0 + y <= 12}
        for (px, py) in pts:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (px + dx, py + dy)
                    if q not in pts and 3 <= q[0] <= 68 and 3 <= q[1] <= 12: img[q[1]][q[0]] = OUT
        for (px, py) in pts: img[py][px] = INK
        ents = [[], []]
        for cy in range(2):
            for cx in range(9):
                tb = bytearray(32)
                for y in range(8):
                    for x in range(8): tb[y * 4 + x // 2] |= img[cy * 8 + y][cx * 8 + x] << (4 * (x & 1))
                tb = bytes(tb)
                orig = (r1, r2)[cy][cx]
                if tb == bytes(data[orig * 32:orig * 32 + 32]) and orig in keep:
                    ents[cy].append(orig); continue
                if tb not in index:
                    if free: t = free.pop(0)
                    else:
                        t = len(data) // 32
                        if t > MAXTILE: raise SystemExit("menu_gfx: no tile slots left")
                        data += bytes(32)
                    index[tb] = t
                ents[cy].append(index[tb])
        plans.append((r1, r2, text, ents, img))
    for tb, t in index.items(): data[t * 32:t * 32 + 32] = tb
    nrec = 0
    for r1, r2, text, ents, img in plans:
        occ = occurrences(rom, r1, r2, inlz)
        if not occ: raise SystemExit("menu_gfx: no record of %s" % text)
        for a, step in occ:
            for k, (addr, new) in enumerate(((a, ents[0]), (a + step, ents[1]))):
                old = struct.unpack_from("<9H", rom, addr)
                struct.pack_into("<9H", rom, addr, *[(o & 0xFC00) | n for o, n in zip(old, new)])
        nrec += len(occ)
        if png:
            from montage import write_rgb
            from gfxinspect import PAL
            write_rgb(os.path.join(png, "menu_%s.png" % text.replace(" ", "_")), 72 * 3, 48,
                      [[PAL[img[y // 3][x // 3]] for x in range(72 * 3)] for y in range(48)])
    # ---- title bars
    from build_font_vwf8 import F as THIN
    tfree = sorted(TITLE_GLYPHS)
    tindex = {bytes(data[0x22 * 32:0x22 * 32 + 32]): 0x22}
    ntit = 0
    for ents, text in TITLES:
        W = 8 * len(ents); img = [[1] * W for _ in range(8)]
        gs = [THIN[c] if c != " " else ["..."] * 7 for c in text]
        w = sum(len(g[0]) + 1 for g in gs) - 1; x = (W - w) // 2
        for g in gs:
            for y, row in enumerate(g):
                for xx, c in enumerate(row):
                    if c == "#": img[y][x + xx] = 15
            x += len(g[0]) + 1
        new = []
        for cx in range(len(ents)):
            tb = bytearray(32)
            for y in range(8):
                for xx in range(8): tb[y * 4 + xx // 2] |= img[y][cx * 8 + xx] << (4 * (xx & 1))
            tb = bytes(tb)
            if tb not in tindex:
                if tfree: t = tfree.pop(0)
                else:
                    t = len(data) // 32
                    if t > MAXTILE: raise SystemExit("menu_gfx: no tile slots left for titles")
                    data += bytes(32)
                data[t * 32:t * 32 + 32] = tb; tindex[tb] = t
            new.append(tindex[tb])
        old = struct.pack("<%dH" % len(ents), *ents); rep = struct.pack("<%dH" % len(ents), *new)
        i = rom.find(old); n = 0
        while i >= 0:
            if i % 2 == 0 and not inlz[i >> 2] and REGION[0] <= i < REGION[1]: rom[i:i + len(old)] = rep; n += 1
            i = rom.find(old, i + 2)
        if not n: raise SystemExit("menu_gfx: no title bar for %s" % text)
        ntit += n
    print("menu_gfx: %d title bars (%d rows)" % (len(TITLES), ntit))
    store_lz(rom, SHEET, bytes(data), "menu_gfx")
    open(path, "wb").write(rom)
    print("menu_gfx: %d labels, %d records, %d tiles (sheet %d -> %d tiles)" % (len(LABELS), nrec, len(index), n0, len(data) // 32))

if __name__ == "__main__":
    main()
