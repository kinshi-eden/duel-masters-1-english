"""decksub_gfx.py ROM.gba - Trump Card select, Rival Decks and the rival list of the deck menu's File tab (Duel
Masters 1); edits the sheets in place (titles: title_gfx.py).
- 0x2430B8 (きりふだセレクト): hints けってい Select (0x30-0x34 / 0x50-0x54), もどる Back (0x35-0x37 / 0x55-0x58),
  header デッキ Deck (0x10-0x12), list じゅもん Spell (0x7C-0x7F);
- 0x241BE8 (ライバルデッキ): hints カードをみる View card (0x6D-0x73 / 0x74-0x7A), メニューにもどる Back to menu (0x81-0x89 /
  0x8A-0x92), デッキをくむ Build deck (two copies: 0xA0-0xA6 / 0x93-0x99 all cards owned; 0xA7-0xAD / 0xAE-0xB4 cards
  missing: grey ink 12), デッキ Deck (0x6A-0x6C), じゅもん Spell (0x7B-0x7E);
- 0x23FD50 (rival list): デッキ Deck (0x120-0x122) after each deck name.
Hints: ink 15 with outline 1 on transparent 0, two tile rows, Arial Bold (as search_gfx.py); labels: thin font, ink 15
on colour 1."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from ttfmask import mask
from search_gfx import Sheet, thin_pts, outlined

def R(a, b): return list(range(a, b + 1))
SHEETS = [
    (0x2430B8, [(R(0x30, 0x34), R(0x50, 0x54), "Scegli"), ([0x35, 0x36, 0x37, None], R(0x55, 0x58), "Esci")],
     [(R(0x10, 0x12), "Carte"), (R(0x7C, 0x7F), "Magia")]),
    (0x241BE8, [(R(0x6D, 0x73), R(0x74, 0x7A), "Vedi carta"), (R(0x81, 0x89), R(0x8A, 0x92), "Torna al menu"),
                (R(0xA0, 0xA6), R(0x93, 0x99), "Crea mazzo"), (R(0xA7, 0xAD), R(0xAE, 0xB4), "Crea mazzo", 12)],
     [(R(0x6A, 0x6C), "Carte"), (R(0x7B, 0x7E), "Magia")]),
    (0x23FD50, [], [(R(0x120, 0x122), "Carte")]),
]

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    for sheet0, hints, labels in SHEETS:
        sheet = live_addr(rom, sheet0)
        sh = Sheet(bytearray(lz77(bytes(rom), sheet, 0x80000)[0]))
        for r1, r2, text, *ink in hints:
            W = 8 * len(r1)
            lim = 8 * len([t for t in r1 if t is not None])     # a missing top cell: the text must end before it
            for size in (11, 10, 9, 8):
                m = mask(text, size)
                rows = [y for y in range(len(m)) if any(m[y])]; m = m[rows[0]:rows[-1] + 1]
                if len(m[0]) + 2 <= lim: break
            else: raise SystemExit("decksub_gfx: %s too wide" % text)
            img = [[0] * W for _ in range(16)]
            y0 = (16 - len(m)) // 2
            pts = {(1 + x, y0 + y) for y in range(len(m)) for x in range(len(m[0])) if m[y][x]}
            outlined(img, pts, ink[0] if ink else 15, 1)
            sh.write([r1, r2], img)
        for tiles, text in labels:
            W = 8 * len(tiles); img = [[1] * W for _ in range(8)]
            pts, w = thin_pts(text, 0, 0)
            if w > W - 1: raise SystemExit("decksub_gfx: %s too wide" % text)
            x0 = max(1, (W - w) // 2)
            for (x, y) in pts: img[y][x0 + x] = 15
            sh.write([tiles], img)
        store_lz(rom, sheet, bytes(sh.d), "decksub_gfx")
    open(path, "wb").write(rom)
    print("decksub_gfx: %d sheets" % len(SHEETS))

if __name__ == "__main__":
    main()
