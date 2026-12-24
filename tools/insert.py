"""insert.py ROM SCRIPTDIR OUT.gba [OUT.bps]   (Duel Masters 1 version of the Duel Masters 2/3 tool)
Reads bank_*.txt script files (format written by extract.py), encodes every entry and, for each entry whose bytes
differ from the original, writes the new string into free space and repoints it:
 - the bank's pointer-table entry, and
 - every other 4-byte-aligned word in the code area before the text (0x2DAD3C), outside LZ blocks, equal to the
   old pointer (none found so far; DM2 had a few).
Identical new strings share space. The ROM keeps its 8 MB: the original data ends at 0x37507C, text goes to
0x400000-0x7DFFFF, 0x7E0000+ is for code and fonts (vwf.asm). Unused entries (pointing at their own table) and
entries whose bytes are unchanged are left alone. Writes OUT.gba and, if given, a BPS patch."""
import sys, os, re, struct, zlib, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T)
sys.path.insert(0, T)
from codec import encode
from strtables import raw_string
HDR = re.compile(r"^#### ([0-9A-F]{6}):(\d{3}) @([0-9A-F]{6}) term=([0-9A-F]{2})$", re.M)
TEXT_START, TEXT_END = 0x400000, 0x7E0000
TEXT_LO, TEXT_HI = 0x2DAD3C, 0x2E8920      # original text area (extract.py)
MAX_LINE = 224        # dialogue box: 28 cells of 8 px (the longest Japanese lines)
# card text (scrolling box, laid out by the DM2 translation) and one-line names are not checked for 2 lines/page
NO_PAGE_CHECK = {0x2E0D14, 0x2E1EAC, 0x2DBB7C, 0x2DC1C8, 0x2E8448}
# entries the game also reads at their original address (fixed-size records): the English is written there too
IN_PLACE = {(0x2E3DE4, i) for i in range(36, 46)}      # free duel rival names, 0x2E259E + 9 * i
IN_PLACE |= {(0x2E3DE4, 253), (0x2E3DE4, 254)}          # Options > L Button: the current setting (<CMD 0C>), 0x2E3DBF + 10 * k
# narrower fields: short card names (10 cells in the duel's hand bar and on the big card), rival deck names (9 cells)
FIELD_PX = {(b, i): 80 for b in (0x2DCBB8, 0x2DD194, 0x2E6DC4, 0x2E73CC) for i in range(256)}
FIELD_PX.update({k: 72 for i in range(40) for k in ((0x2E3DE4, 147 + i), (0x2E8448, 41 + i))})
NAME_PX = 80          # assumed width of <CMD 0A> / <CMD 0B>: a short card name (player names are narrower)
NUMBER_PX = 2 * 6     # assumed width of <CMD 07> / <CMD 08> (a number of up to two digits)
_W = os.path.join(B, "build", "en_widths8.json")
EN_W = {int(k, 16): v for k, v in json.load(open(_W)).items()} if os.path.exists(_W) else {}

def line_widths(text):
    """pixel width per line with the 8x8 VWF: ASCII from the thin font, other glyphs 8 px, tags 0, inserted names and
    numbers at their widest"""
    out = []
    for line in re.split(r"<wait>\n?|\n|<F7>|<nl2>", text):
        w = 0
        for m in re.finditer(r"<[^>]*>|\[[0-9A-F]{2}\]|\{F0[0-9A-F]{2}\}|\{K[0-9A-F]{3}\}|(.)", line):
            t = m.group(0)
            if t in ("<CMD 0A>", "<CMD 0B>"): w += NAME_PX
            elif t in ("<CMD 07>", "<CMD 08>"): w += NUMBER_PX
            elif m.group(1) is None: w += 0 if t.startswith("<") else 8
            else: w += EN_W.get(ord(t), 8) if ord(t) < 0x80 else 8
        out.append(w)
    return out

def parse(path):
    t = open(path, encoding="utf-8").read()
    ms = list(HDR.finditer(t)); out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(t)
        body = t[m.end() + 1:end]
        if body.endswith("\n"): body = body[:-1]
        out.append((int(m.group(1), 16), int(m.group(2)), int(m.group(3), 16), int(m.group(4), 16), body))
    return out

def bps(src, dst):
    def num(n):
        o = bytearray()
        while True:
            x = n & 0x7F; n >>= 7
            if n == 0: o.append(0x80 | x); return bytes(o)
            o.append(x); n -= 1
    out = bytearray(b"BPS1") + num(len(src)) + num(len(dst)) + num(0)
    i = 0; n = len(dst); trel = 0                  # trel: BPS targetRelativeOffset
    def same(k): return k < len(src) and src[k] == dst[k]
    def emit_literal(a, b):
        """dst[a:b] as TargetRead, with runs of one repeated byte (16+) as TargetCopy of the byte before"""
        nonlocal out, trel
        k = a
        while k < b:
            r = k
            while r < b and dst[r] == dst[k]: r += 1
            if r - k >= 16:
                out += num((0 << 2) | 1) + dst[k:k + 1]
                off = k - trel; trel = k + (r - k - 1)
                out += num(((r - k - 2) << 2) | 3) + num((abs(off) << 1) | (1 if off < 0 else 0))
                k = r
            else:
                e = k
                while e < b:
                    r2 = e
                    while r2 < b and dst[r2] == dst[e]: r2 += 1
                    if r2 - e >= 16: break
                    e = r2
                out += num(((e - k - 1) << 2) | 1) + dst[k:e]; k = e
    while i < n:
        j = i
        while j < n and same(j): j += 1
        if j > i:
            out += num(((j - i - 1) << 2) | 0); i = j; continue
        j = i
        while j < n and not (same(j) and j + 1 < n and same(j + 1)): j += 1
        emit_literal(i, j); i = j
    out += struct.pack("<III", zlib.crc32(src) & 0xffffffff, zlib.crc32(dst) & 0xffffffff, 0)
    out[-4:] = struct.pack("<I", zlib.crc32(bytes(out[:-4])) & 0xffffffff)
    return bytes(out)

def main():
    rom, sdir, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    src = open(rom, "rb").read(); d = bytearray(src)
    assert len(d) == 0x800000, "expects the 8 MB Japanese ROM"
    assert all(b == 0xFF for b in src[TEXT_START:]), "free space is not empty"
    inlz = bytearray(len(src) // 4 + 1)
    for a, _, c in json.load(open(os.path.join(T, "lzblocks.json"))):
        for k in range(a // 4, (a + c + 3) // 4): inlz[k] = 1
    words = {}
    for i in range(0, TEXT_LO - 3, 4):
        if inlz[i // 4]: continue
        w = struct.unpack_from("<I", src, i)[0]
        if 0x08000000 + TEXT_LO <= w < 0x08000000 + TEXT_HI: words.setdefault(w, []).append(i)
    cur = TEXT_START; placed = {}; moved = 0; extra_refs = 0; unchanged = 0; warn = 0
    for f in sorted(os.listdir(sdir)):
        if not (f.startswith("bank_") and f.endswith(".txt")): continue
        for table, idx, off, term, text in parse(os.path.join(sdir, f)):
            if off >= table - 2: continue                    # unused entry pointing at its own table
            new = encode(text) + bytes([term])
            old, oterm = raw_string(src, off)
            if new == old + bytes([oterm]): unchanged += 1; continue
            if table not in NO_PAGE_CHECK:
                for page in re.split(r"<wait>\n?|<F7>", text):      # F7 starts the second (help) box
                    if len([l for l in page.split("\n") if re.sub(r"<[^>]*>", "", l)]) > 2:
                        print("WARNING %06X:%03d has a page with more than 2 lines: %r" % (table, idx, page[:60])); warn += 1
            limit = FIELD_PX.get((table, idx), MAX_LINE)
            if max(line_widths(text)) > limit:
                print("WARNING %06X:%03d has a line wider than %d px: %d" % (table, idx, limit, max(line_widths(text)))); warn += 1
            if new not in placed:
                if cur + len(new) > TEXT_END: raise SystemExit("out of space")
                d[cur:cur + len(new)] = new; placed[new] = cur; cur += len(new)
            if (table, idx) in IN_PLACE:
                if len(new) > len(old) + 1: raise SystemExit("%06X:%03d: in-place text longer than the original" % (table, idx))
                d[off:off + len(new)] = new
            newptr = 0x08000000 + placed[new]; oldptr = 0x08000000 + off
            d[table + 4 * idx:table + 4 * idx + 4] = struct.pack("<I", newptr); moved += 1
            for i in words.get(oldptr, []):
                if struct.unpack_from("<I", d, i)[0] == oldptr:
                    d[i:i + 4] = struct.pack("<I", newptr); extra_refs += 1
    open(outp, "wb").write(d)
    print("unchanged %d, repointed %d table entries, %d extra direct references, %d warnings; text up to 0x%X"
          % (unchanged, moved, extra_refs, warn, cur))
    if len(sys.argv) > 4:
        open(sys.argv[4], "wb").write(bps(src, bytes(d))); print("BPS patch written:", sys.argv[4])

if __name__ == "__main__":
    main()
