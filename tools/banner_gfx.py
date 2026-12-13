"""banner_gfx.py ROM.gba - duel step banners (Duel Masters 1), edits the ROM in place.
The words are 8-px-high strips (white ink 15 on grey 1) in the duel OBJ sheet LZ 0x044D60 (512 tiles, 1D mapping),
shown as a 32x8 sprite at tile T and a 16x8 sprite at tile U (spans read from OAM in duel RAM dumps, emu/s4/o*.bin):
メイン 12+17, ドロー 76+81, マナチャージ 83+87, アンタップ 89+93, マナコスト 320+324, アタック 326+334,
ターゲット 336+340. アタック and ブロック (330) share the "ク" tail 334-335: ATTACK and BLOCK share "CK" there (the
word is placed so that its anchor letter starts at the tail). Inferred from the sheet (same layout, not seen in OAM yet): バトル 44+49, セレクト 313+317,
しんか 342 (4 tiles), かくにん 412+444. English in the thin 5x7 capitals of build_font_vwf8.py, narrower letters
where a word is tight, centred.
The tutorial's OBJ sheet LZ 0x2F26D0 has copies of some of these strips (ターゲット, ブロック, アンタップ, ...) at other
tiles: each word's runs (the 32x8 and the 16x8 part) are looked up there by their original pixels and drawn the same."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from build_font_vwf8 import F
SHEET = 0x044D60
LESSON = 0x2F26D0
LESSON_EXTRA = [  # tutorial strips drawn a little differently from the duel's (not found by their pixels)
    ([172, 173, 174, 175, 176, 177], "ATTACK", [], 4),
    ([112, 113, 114, 115, 176, 177], "BLOCK", [], 3),
]
BG, INK = 1, 15
NARROW = {'T': ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#."],
          'E': ["####", "#...", "#...", "###.", "#...", "#...", "####"],
          'L': ["#...", "#...", "#...", "#...", "#...", "#...", "####"]}
WORDS = [  # (tiles in screen order, English, blank tiles)
    ([12, 13, 14, 15, 17, 18], "MAIN", []),
    ([44, 45, 46, 47, 49, 50], "BATTLE", []),
    ([76, 77, 78, 79, 81, 82], "DRAW", []),
    ([83, 84, 85, 86, 87, 88], "CHARGE", []),
    ([89, 90, 91, 92, 93, 94], "UNTAP", []),
    ([313, 314, 315, 316, 317, 318], "SELECT", []),
    ([320, 321, 322, 323, 324, 325], "COST", []),
    ([326, 327, 328, 329, 334, 335], "ATTACK", [], 4),
    ([330, 331, 332, 333, 334, 335], "BLOCK", [], 3),
    ([336, 337, 338, 339, 340, 341], "TARGET", []),
    ([342, 343, 344, 345], "EVOLVE", []),
    ([412, 413, 414, 415, 444, 445], "CHECK", []),
]

def glyphs(text, width):
    """list of glyph row lists; narrow letters if the normal ones do not fit"""
    for narrow in ("", "T", "TE", "TEL"):
        gs = [NARROW[c] if c in narrow else F[c] for c in text]
        w = sum(len(g[0]) for g in gs) + len(gs) - 1
        if w <= width: return gs, w
    raise SystemExit("banner word too wide: %s" % text)

def draw(data, words):
    def px(t, x, y, v):
        o = t * 32 + y * 4 + x // 2
        data[o] = (data[o] & 0xF0) | v if x % 2 == 0 else (data[o] & 0x0F) | (v << 4)
    for word in words:
        tiles, text, blank = word[:3]; anchor = word[3] if len(word) > 3 else None
        for t in tiles + blank:
            for y in range(8):
                for x in range(8): px(t, x, y, BG)
        W = 8 * len(tiles); gs, w = glyphs(text, W)
        x0 = (W - w) // 2
        if anchor is not None:          # letter `anchor` starts at the first tail tile (x 32)
            x0 = 32 - sum(len(g[0]) + 1 for g in gs[:anchor])
        for g in gs:
            for y, row in enumerate(g):
                for xx, c in enumerate(row):
                    if c == '#':
                        X = x0 + xx; px(tiles[X // 8], X % 8, y, INK)   # rows 0-6 as the Japanese ink
            x0 += len(g[0]) + 1

def main():
    rom = sys.argv[1]; d = bytearray(open(rom, "rb").read())
    sheet, lesson = live_addr(d, SHEET), live_addr(d, LESSON)   # (in case a step before this one moved them)
    data = bytearray(lz77(bytes(d), sheet, 0x80000)[0])
    orig = bytes(data)
    # the tutorial sheet: find each word's runs by their original pixels
    les = bytearray(lz77(bytes(d), lesson, 0x80000)[0]); n = len(les) // 32
    def find(run):
        pat = b"".join(orig[t * 32:t * 32 + 32] for t in run)
        return [p for p in range(n - len(run) + 1) if les[p * 32:(p + len(run)) * 32] == pat]
    lwords = []
    for word in WORDS:
        tiles = word[0]; runs = [tiles[:4], tiles[4:]] if len(tiles) > 4 else [tiles]
        hits = [find(r) for r in runs]
        if all(len(h) == 1 for h in hits):
            new = []
            for r, h in zip(runs, hits): new += list(range(h[0], h[0] + len(r)))
            lwords.append((new,) + tuple(word[1:]))
    lwords += LESSON_EXTRA
    draw(data, WORDS)
    store_lz(d, sheet, bytes(data), "banner_gfx")
    draw(les, lwords)
    store_lz(d, lesson, bytes(les), "banner_gfx")
    open(rom, "wb").write(d)
    print("banner_gfx: %d words, tutorial sheet %d (%s)" % (len(WORDS), len(lwords), " ".join(w[1] for w in lwords)))

if __name__ == "__main__":
    main()
