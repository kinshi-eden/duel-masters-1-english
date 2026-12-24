"""gfxcore.py - helpers shared by the Duel Masters 1 graphics steps (from the Duel Masters 2/3 projects:
compress() and find_free() from panel_gfx.py, the 3x7 capitals G from cardlist_gfx.py; store_lz() for DM1).
Free space for moved graphics: 0x500000-0x7DFFFF of the 8 MB ROM (text is at 0x400000+, the VWF code and fonts at
0x7E0000)."""
def compress(data):
    """GBA LZ77 (type 0x10), greedy, displacement >= 2 so it is safe for VRAM decompression. Takes the longest match
    in the last 4096 bytes, the nearest one if several are equally long (rfind, so that the search runs in C)."""
    data = bytes(data); n = len(data); i = 0
    out = bytearray([0x10, n & 255, n >> 8 & 255, n >> 16 & 255])
    while i < n:
        flagpos = len(out); out.append(0); flags = 0
        for k in range(8):
            if i >= n: break
            best = 0; j = i - 1; lo = max(0, i - 4096); top = min(18, n - i)
            while best < top:                       # the nearest longer match lies at or before the current one
                want = max(3, best + 1)
                if want > top: break
                p = data.rfind(data[i:i + want], lo, j - (best == 0) + want)
                if p < 0: break
                j = p; best = want
                while best < top and data[p + best] == data[i + best]: best += 1
            if best:
                flags |= 0x80 >> k
                v = (best - 3) << 12 | (i - j - 1)
                out += bytes([v >> 8, v & 255]); i += best
            else:
                out.append(data[i]); i += 1
        out[flagpos] = flags
    while len(out) % 4: out.append(0)
    return bytes(out)

FREE_END = 0x7E0000
def find_free(d, n, start=0x500000, end=FREE_END, quiet=False):
    """first run of n free (0xFF) bytes in [start, end), 4-aligned, with 16 bytes of margin. The fixed areas above
    FREE_END belong to other build steps and are never handed out. No room: SystemExit (None with quiet=True)."""
    # (the search for the run itself is one find() over the file, so that it runs in C)
    i = d.find(b"\xFF" * (n + 32), start, min(len(d), end))
    if i >= 0: return (i + 16 + 3) & ~3
    if quiet: return None
    raise SystemExit("no free space for %d bytes between 0x%X and 0x%X" % (n, start, end))


G = {
 'A': [".#.", "#.#", "#.#", "###", "#.#", "#.#", "#.#"], 'B': ["##.", "#.#", "#.#", "##.", "#.#", "#.#", "##."],
 'C': [".##", "#..", "#..", "#..", "#..", "#..", ".##"], 'D': ["##.", "#.#", "#.#", "#.#", "#.#", "#.#", "##."],
 'E': ["###", "#..", "#..", "##.", "#..", "#..", "###"], 'F': ["###", "#..", "#..", "##.", "#..", "#..", "#.."],
 'G': [".##", "#..", "#..", "#.#", "#.#", "#.#", ".##"], 'H': ["#.#", "#.#", "#.#", "###", "#.#", "#.#", "#.#"],
 'I': ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"], 'J': ["..#", "..#", "..#", "..#", "..#", "#.#", ".#."],
 'K': ["#.#", "#.#", "##.", "#..", "##.", "#.#", "#.#"], 'L': ["#..", "#..", "#..", "#..", "#..", "#..", "###"],
 'M': ["#.#", "###", "###", "#.#", "#.#", "#.#", "#.#"], 'N': ["##.", "#.#", "#.#", "#.#", "#.#", "#.#", "#.#"],
 'O': [".#.", "#.#", "#.#", "#.#", "#.#", "#.#", ".#."], 'P': ["##.", "#.#", "#.#", "##.", "#..", "#..", "#.."],
 'Q': [".#.", "#.#", "#.#", "#.#", "#.#", "##.", ".##"], 'R': ["##.", "#.#", "#.#", "##.", "#.#", "#.#", "#.#"],
 'S': [".##", "#..", "#..", ".#.", "..#", "..#", "##."], 'T': ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#."],
 'U': ["#.#", "#.#", "#.#", "#.#", "#.#", "#.#", "###"], 'V': ["#.#", "#.#", "#.#", "#.#", "#.#", ".#.", ".#."],
 'W': ["#.#", "#.#", "#.#", "#.#", "###", "###", "#.#"], 'X': ["#.#", "#.#", ".#.", ".#.", ".#.", "#.#", "#.#"],
 'Y': ["#.#", "#.#", "#.#", ".#.", ".#.", ".#.", ".#."], 'Z': ["###", "..#", "..#", ".#.", "#..", "#..", "###"],
 "'": [".#.", ".#.", "...", "...", "...", "...", "..."], '-': ["...", "...", "...", "###", "...", "...", "..."],
 '.': ["...", "...", "...", "...", "...", "...", ".#."], ' ': ["..."] * 7,
 '0': ["###", "#.#", "#.#", "#.#", "#.#", "#.#", "###"], '1': [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###"],
 '2': ["##.", "..#", "..#", ".#.", "#..", "#..", "###"], '3': ["##.", "..#", "..#", ".#.", "..#", "..#", "##."],
 '4': ["#.#", "#.#", "#.#", "###", "..#", "..#", "..#"], '5': ["###", "#..", "#..", "##.", "..#", "..#", "##."],
 '6': [".##", "#..", "#..", "##.", "#.#", "#.#", ".#."], '7': ["###", "..#", "..#", ".#.", ".#.", ".#.", ".#."],
 '8': [".#.", "#.#", "#.#", ".#.", "#.#", "#.#", ".#."], '9': [".#.", "#.#", "#.#", ".##", "..#", "..#", "##."],
 '!': [".#.", ".#.", ".#.", ".#.", ".#.", "...", ".#."], '?': ["##.", "..#", "..#", ".#.", ".#.", "...", ".#."],
 ':': ["...", ".#.", "...", "...", "...", ".#.", "..."], '/': ["..#", "..#", ".#.", ".#.", ".#.", "#..", "#.."],
}


import struct as _struct
def store_lz(d, addr, data, label=""):
    """recompress data for the LZ block at addr: in place if it fits in the old block, else into free space with every
    aligned pointer to the old block (0x08000000 + addr, outside the block itself) repointed. Returns the address."""
    from lzscan import lz77
    old = lz77(bytes(d[addr:addr + 0x40000]), 0, 0x80000)
    oldlen = old[1] if old else 0
    c = compress(data)
    if len(c) <= oldlen:
        d[addr:addr + len(c)] = c
        return addr
    new = find_free(d, len(c))
    d[new:new + len(c)] = c
    n = 0
    for i in range(0, len(d) - 3, 4):
        if _struct.unpack_from("<I", d, i)[0] == 0x08000000 + addr and not (new <= i < new + len(c)):
            _struct.pack_into("<I", d, i, 0x08000000 + new); n += 1
    if n == 0: raise SystemExit("%s: no pointer to 0x%X found" % (label, addr))
    # the old block is left as it was (a later step may still look it up through the original pointer slots)
    print("%s: moved 0x%X -> 0x%X (%d pointers)" % (label, addr, new, n))
    return new

def live_addr(d, addr):
    """where an LZ block is now: an earlier step may have moved it (store_lz repoints every pointer). The pointer slots
    are looked up in the Japanese ROM (dm1.gba / "Duel Master 1.gba" next to tools/)."""
    import os, zlib
    old = _struct.pack("<I", 0x08000000 + addr)
    i = bytes(d).find(old)
    while i >= 0 and i % 4: i = bytes(d).find(old, i + 1)
    if i >= 0: return addr
    B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name in ("dm1.gba", "Duel Master 1.gba"):
        p = os.path.join(B, name)
        if os.path.exists(p) and os.path.getsize(p) == 8388608:
            orig = open(p, "rb").read()
            if zlib.crc32(orig) & 0xFFFFFFFF != 0x0C548021: continue
            i = orig.find(old)
            while i >= 0 and i % 4: i = orig.find(old, i + 1)
            if i >= 0: return _struct.unpack_from("<I", d, i)[0] - 0x08000000
    raise SystemExit("LZ block 0x%X: no pointer to it" % addr)
