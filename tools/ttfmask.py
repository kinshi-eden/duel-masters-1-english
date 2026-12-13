"""ttfmask.py - 1-bit text masks rendered from a Windows TrueType font (no anti-aliasing), cached in
tools/ttf_masks.json so the build (python -I, no Pillow) can use them.
    mask(text, size, font="arialbd.ttf") -> list of rows of 0/1: cropped to the ink horizontally; vertically to the
    rows of "Hgy" at that size (cap top .. descender bottom), so all masks of one size share the baseline
A mask missing from the cache is rendered by running this file with the normal Python (which has Pillow):
    python tools/ttfmask.py FONT SIZE TEXT       (adds one mask to the cache)
mask() does that itself when Pillow is not importable (python -I)."""
import sys, os, json, subprocess
T = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(T, "ttf_masks.json")

def _load():
    return json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}

def _key(text, size, font): return "%s|%d|%s" % (font, size, text)

def _render(text, size, font):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", font), size)
    im = Image.new("1", (size * len(text) + 16, size * 2), 0)
    dr = ImageDraw.Draw(im); dr.fontmode = "1"
    dr.text((4, 2), text, font=f, fill=1)
    ref = Image.new("1", (size * 4 + 16, size * 2), 0)
    dr2 = ImageDraw.Draw(ref); dr2.fontmode = "1"; dr2.text((4, 2), "Hgy", font=f, fill=1)
    w, h = im.size; px = im.load(); pr = ref.load()
    ys = [y for y in range(h) if any(pr[x, y] for x in range(ref.size[0]))]
    rows = [[1 if px[x, y] else 0 for x in range(w)] for y in range(ys[0], ys[-1] + 1)]
    xs = [x for x in range(w) if any(r[x] for r in rows)]
    if not xs: return [[0] * 1 for _ in rows]
    return [r[xs[0]:xs[-1] + 1] for r in rows]

def mask(text, size, font="arialbd.ttf"):
    c = _load(); k = _key(text, size, font)
    if k not in c:
        try:
            m = _render(text, size, font)
        except ImportError:
            # python -I has no Pillow: render with the user's Python (same interpreter, user site enabled)
            subprocess.run([sys.executable, os.path.abspath(__file__), font, str(size), text], check=True,
                           stdout=subprocess.DEVNULL)
            c = _load()
            if k not in c: raise SystemExit("ttfmask: could not render %r" % k)
            return [[int(ch) for ch in r] for r in c[k]]
        c[k] = ["".join(str(v) for v in r) for r in m]
        json.dump(c, open(CACHE, "w", encoding="utf-8"), indent=0, sort_keys=True, ensure_ascii=False)
    return [[int(ch) for ch in r] for r in c[k]]

if __name__ == "__main__":
    font, size, text = sys.argv[1], int(sys.argv[2]), " ".join(sys.argv[3:])
    m = mask(text, size, font)
    for r in m: print("".join("#" if v else "." for v in r))
