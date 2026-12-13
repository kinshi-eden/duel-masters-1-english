"""tutcard_gfx.py ROM.gba - the rules lesson's three ready-made card pictures (Duel Masters 1), edits the ROM in place.
The lesson does not draw its big cards like the rest of the game (card frame + printed name): it shows 8bpp
pictures, 104 x 144 px, that have the Japanese name painted in (palette index 0x61, 1 px strokes, card rows 8-19):
  LZ 0x2F3360  フォレストホーネット  the summoned card (OBJ, tiles from slot 256, 16 tiles a row in the block)
  LZ 0x2F0034  バーニング・ヘアー    battle, left card (BG1; the block's tile numbers are the map's)
  LZ 0x2F5B54  エメラルド・グラス    battle, right card (OBJ, as the first)
For each: the name strip (the card's top three tile rows; tile numbers from the OAM / map of emulator dumps) has its
name pixels filled with the plate colour next to them, and the English short name (script_en, bank 2DCBB8) is drawn
in the thin text font in the same index."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T); B = os.path.dirname(T)
from lzscan import lz77
from gfxcore import store_lz, live_addr
from search_gfx import thin_pts

INK = 0x61
def obj_rows(last): return [list(range(16 * r, 16 * r + 12)) + [last + 16 * r] for r in range(3)]
CARDS = [   # LZ block, card id, tile rows 0-2 (13 tiles each)
    (0x2F3360, 108, obj_rows(137)),
    (0x2F0034, 118, [[234] + list(range(1, 13)), list(range(32, 45)), list(range(64, 77))]),
    (0x2F5B54, 20, obj_rows(108)),
]
X0, X1, Y0 = 17, 96, 9          # the name: from x 17, at most to x 96; glyph rows from y 9

def names():
    out = []; cur = None
    for l in open(os.path.join(B, "script_en", "bank_2DCBB8.txt"), encoding="utf-8").read().split("\n"):
        if l.startswith("####"): cur = []; out.append(cur)
        elif cur is not None and l.strip(): cur.append(l)
    return [e[0] if e else "" for e in out]

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read()); N = names(); done = []
    for addr, cid, rows in CARDS:
        a = live_addr(rom, addr); data = bytearray(lz77(bytes(rom), a, 0x80000)[0])
        flat = [t for r in rows for t in r]
        if len(set(flat)) != len(flat) or max(flat) * 64 >= len(data): raise SystemExit("tutcard_gfx: bad layout")
        def get(x, y): return data[rows[y // 8][x // 8] * 64 + (y % 8) * 8 + x % 8]
        def put(x, y, v): data[rows[y // 8][x // 8] * 64 + (y % 8) * 8 + x % 8] = v
        old = {(x, y) for y in range(24) for x in range(X0 - 2, 104) if get(x, y) == INK}
        if not 60 <= len(old) <= 400: raise SystemExit("tutcard_gfx: 0x%X has %d name pixels" % (addr, len(old)))
        left = set(old)
        while left:                             # fill from the plate around the strokes, outside in
            step = {}
            for (x, y) in left:
                for dx, dy in ((-1, 0), (0, -1), (1, 0), (0, 1)):
                    q = (x + dx, y + dy)
                    if q not in left and 0 <= q[0] < 104 and 0 <= q[1] < 24: step[(x, y)] = get(*q); break
            if not step: raise SystemExit("tutcard_gfx: cannot fill 0x%X" % addr)
            for (x, y), v in step.items(): put(x, y, v)
            left -= set(step)
        x = X0; pts = set()
        for word in N[cid].split(" "):
            p, w = thin_pts(word, x, Y0); pts |= p; x += w + 4
        if x - 4 > X1: raise SystemExit("tutcard_gfx: %r is too wide" % N[cid])
        for (px, py) in pts: put(px, py, INK)
        store_lz(rom, a, bytes(data), "tutcard_gfx"); done.append(N[cid])
    open(path, "wb").write(rom)
    print("tutcard_gfx: " + ", ".join(done))

if __name__ == "__main__":
    main()
