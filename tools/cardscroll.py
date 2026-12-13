"""cardscroll.py ROM.gba - card detail screen: how far each card's text scrolls (Duel Masters 1).
Table 0x0806B470: 8 bytes per card id (pointer, s16 limit, 2 other bytes). The text box shows 2 lines; UP / DOWN move the
text's BG by 16 px a line between -96 and the limit (read as a signed byte by 0x0801BFBC, used by 0x0801C484) =
-96 + 16 * (lines - 2). The limits are the Japanese texts' line counts; the English texts have more lines, so their
last lines could not be reached. Recomputed here from script_en (bank 2E0D14 = ids 0-255, 2E1EAC = ids 256...)."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T)
TABLE = 0x6B470

def entries(bank):
    out = []; cur = None
    for l in open(os.path.join(B, "script_en", "bank_%s.txt" % bank), encoding="utf-8").read().split("\n"):
        if l.startswith("####"): cur = []; out.append(cur)
        elif cur is not None: cur.append(l)
    return out

def main():
    path = sys.argv[1]; rom = bytearray(open(path, "rb").read())
    texts = entries("2E0D14")[:256] + entries("2E1EAC"); n = 0
    for i, t in enumerate(texts):
        a = TABLE + 8 * i
        if rom[a + 3] != 0x08: raise SystemExit("cardscroll: no record for card %d" % i)
        while t and not t[-1].strip(): t = t[:-1]
        lim = -96 + 16 * max(0, len(t) - 2)
        if lim > 0x6C: raise SystemExit("cardscroll: card %d has %d lines" % (i, len(t)))
        if struct.unpack_from("<h", rom, a + 4)[0] != lim: n += 1
        struct.pack_into("<h", rom, a + 4, lim)
    open(path, "wb").write(rom)
    print("cardscroll: %d cards, %d limits changed" % (len(texts), n))

if __name__ == "__main__":
    main()
