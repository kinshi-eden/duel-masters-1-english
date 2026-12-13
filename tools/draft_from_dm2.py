"""draft_from_dm2.py -> analysis/draft_2E5F60.txt  (aid for translating, not part of the build)
For every DM1 entry still listed as NEW in analysis/import_report.txt: the DM1 Japanese, then the most similar
DM2 Japanese entry (difflib ratio, kana/kanji spelling differs) with its English from DM2's script_en."""
import os, re, sys, difflib
sys.stdout.reconfigure(encoding="utf-8")
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); D2 = os.path.join(os.path.dirname(B), "Duel Masters 2")
HDR = re.compile(r"^#### ([0-9A-F]{6}):(\d{3})(?: .*)?$", re.M)
def banks(d):
    r = {}
    for f in os.listdir(d):
        if f.startswith("bank_") and f.endswith(".txt"):
            t = open(os.path.join(d, f), encoding="utf-8").read(); ms = list(HDR.finditer(t))
            for i, m in enumerate(ms):
                end = ms[i + 1].start() if i + 1 < len(ms) else len(t)
                r[(m.group(1), int(m.group(2)))] = t[m.end() + 1:end].rstrip("\n")
    return r
j1 = banks(os.path.join(B, "script_jp")); j2 = banks(os.path.join(D2, "script_jp")); e2 = banks(os.path.join(D2, "script_en"))
new = [(m.group(1), int(m.group(2))) for m in re.finditer(r"^NEW ([0-9A-F]{6}):(\d{3})", open(os.path.join(B, "analysis", "import_report.txt"), encoding="utf-8").read(), re.M)]
cands = [(k, v) for k, v in j2.items() if k[0] in ("144F7C", "134680", "127C5C", "12FCBC", "14290C", "1339DC", "14B858") and v.strip()]
out = []
for k in new:
    jp = j1[k]
    best = max(cands, key=lambda c: difflib.SequenceMatcher(None, jp, c[1]).ratio())
    r = difflib.SequenceMatcher(None, jp, best[1]).ratio()
    out.append("#### %s:%03d\n%s\n---- DM2 %s:%03d (%.2f)\n%s\n---- EN\n%s\n" % (k[0], k[1], jp, best[0][0], best[0][1], r, best[1], e2.get(best[0], "?")))
open(os.path.join(B, "analysis", "draft_new.txt"), "w", encoding="utf-8").write("\n".join(out))
print(len(out))
