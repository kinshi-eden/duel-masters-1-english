"""import_dm2.py [DM2DIR]  -> translation/zz_dm2_import.txt (+ analysis/import_report.txt)
One-time import of the Duel Masters 2 English translation (default DM2DIR = ../Duel Masters 2).
DM2's patch sources (DM2DIR/translation/*.txt, with their {@}/{^N} layout tags) are collected exactly as DM2's
merge.py collects them: zz_dm3_import.txt first, the other files after it (later entries win), then DM2's translation
memory (an untranslated entry takes the English of an identical Japanese string). Every DM1 entry whose Japanese is
identical to a DM2 entry with English takes that English; DM1 card ids 1-301 are DM2's, so this also covers all card
names and texts. The output is an ordinary patch file: merge.py reads it FIRST and the DM1 files after it, so a DM1
patch for the same bank:idx always wins. DM2's Japanese is re-decoded with DM1's table first; layout tags are
rescaled from DM2's 12-px cells to DM1's 8-px cells. Entries without a match are listed as NEW in the report."""
import sys, os, re
sys.stdout.reconfigure(encoding="utf-8")
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T)
D2 = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(B), "Duel Masters 2")
HDR = re.compile(r"^#### ([0-9A-F]{6}):(\d{3})(?: .*)?$", re.M)
def entries(text):
    ms = list(HDR.finditer(text)); out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        out.append((m.group(1), int(m.group(2)), text[m.end() + 1:end].rstrip("\n")))
    return out
def banks(d):
    r = {}
    for f in os.listdir(d):
        if f.startswith("bank_") and f.endswith(".txt"):
            r[f[5:11]] = {i: b for _, i, b in entries(open(os.path.join(d, f), encoding="utf-8").read())}
    return r
sys.path.insert(0, T)
from codec import encode, decode
def norm(t):
    """DM2's dump shows kanji its table lacked as {Kxxx}; DM1's table has them (same codes): re-decode with DM1's"""
    try: return decode(encode(t.replace("単", "弾")))      # code 0x12B: DM3/DM2 table 単, DM1 font 弾
    except ValueError: return t
jp2 = {b: {i: norm(t) for i, t in d.items()} for b, d in banks(os.path.join(D2, "script_jp")).items()}; jp1 = banks(os.path.join(B, "script_jp"))
offs1 = {}
for f in os.listdir(os.path.join(B, "script_jp")):
    if f.startswith("bank_") and f.endswith(".txt"):
        for m in re.finditer(r"^#### ([0-9A-F]{6}):(\d{3}) @([0-9A-F]{6})", open(os.path.join(B, "script_jp", f), encoding="utf-8").read(), re.M):
            offs1.setdefault(m.group(1), {})[int(m.group(2))] = int(m.group(3), 16)
TR = os.path.join(D2, "translation"); pat = {}
for f in sorted((f for f in os.listdir(TR) if f.endswith(".txt")), key=lambda f: (f != "zz_dm3_import.txt", f)):
    for b, i, body in entries(open(os.path.join(TR, f), encoding="utf-8").read()):
        pat.setdefault(b, {})[i] = body
# Japanese -> English: explicit DM2 patches first (as DM2's memory), then every DM2 entry with English
memory = {}
for b, items in sorted(pat.items()):
    for i, en in sorted(items.items()):
        jp = jp2.get(b, {}).get(i)
        if jp is not None: memory.setdefault(jp, []).append(en)
def pick(jp, cands):
    """DM2 has padded ({^N}) and plain English for the same name: take the kind that matches DM1's Japanese"""
    padded = jp.startswith("　")
    for en in cands:
        if ("{^" in en) == padded: return en
    return cands[0]
def rescale(en):
    """DM2 layout tags count pixels of 12-px Japanese cells; DM1's cells are 8 px: {@N} / {^N} -> N * 2 / 3"""
    return re.sub(r"\{([@^])(\d+)\}", lambda m: "{%s%d}" % (m.group(1), int(m.group(2)) * 2 // 3), en)
PADDED = {"2E6DC4", "2E73CC"}   # short names centred in 10 cells (80 px) with full-width spaces (the Japanese names of
                                # 9 and 10 characters have none: their English is centred as well)
DECKS = {("2E3DE4", i) for i in range(147, 187)}    # rival deck names (list, "Built the ... deck"): no padding
out = {}; report = []; hit = 0; miss = 0
DATA_ENTRY = lambda b, i: offs1[b][i] >= int(b, 16) - 2      # unused entry pointing at (just before) its own table
for b, items in sorted(jp1.items()):
    for i, t in sorted(items.items()):
        if not re.sub(r"<[^>]*>|\s|　", "", t) or DATA_ENTRY(b, i): continue
        m = memory.get(t)
        if m is None:
            miss += 1; report.append("NEW %s:%03d %s" % (b, i, t.replace("\n", "⏎")[:100])); continue
        en = rescale(pick(t, m))
        if b in PADDED: en = "{^80}" + re.sub(r"\{\^\d+\}", "", en)
        if (b, i) in DECKS: en = re.sub(r"\{\^\d+\}", "", en)
        out.setdefault(b, {})[i] = en; hit += 1
print("%d entries from DM2, %d need a new translation" % (hit, miss))
with open(os.path.join(B, "translation", "zz_dm2_import.txt"), "w", encoding="utf-8") as f:
    f.write("# Imported from the Duel Masters 2 translation by tools/import_dm2.py (do not edit; override in other files)\n")
    for b in sorted(out):
        for i in sorted(out[b]): f.write("#### %s:%03d\n%s\n" % (b, i, out[b][i]))
os.makedirs(os.path.join(B, "analysis"), exist_ok=True)
open(os.path.join(B, "analysis", "import_report.txt"), "w", encoding="utf-8").write("\n".join(report) + "\n")
