"""build.py [NAME]     Duel Masters (AA9J) English build (default NAME = DM1_EN)
Japanese ROM + translation -> build/NAME.gba (8 MB) + build/NAME.bps
 1. build_font8.py, build_font_vwf8.py   English 8x8 fonts -> build/en_font8.bin, en_vwf8.bin, en_widths8.bin/.json
 2. merge.py           translation/*.txt (zz_dm2_import.txt first) + script_jp/ -> script_en/
 3. insert.py          text into 0x400000-0x7DFFFF
 4. armips vwf.asm     VWF code and fonts at 0x087E0000, printer hooks, list strings, name buffers, small patches
 5. graphics steps     STEPS (each edits the ROM in place; moved graphics go to 0x500000-0x7DFFFF, gfxcore.find_free);
                       build/NAME.nogfx.gba = the ROM before them
 6. NAME.bps           patch from the Japanese ROM (checked by applying it)
Input: the Japanese ROM in the project folder as dm1.gba or "Duel Master 1.gba" (8,388,608 bytes, CRC32 0C548021).
All steps run isolated (python -I, no extra packages)."""
import sys, os, subprocess, re, zlib
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); OUT = os.path.join(B, "build")
sys.path.insert(0, T)
name = sys.argv[1] if len(sys.argv) > 1 else "DM1_EN"
if not re.fullmatch(r"[A-Za-z0-9_]+", name): raise SystemExit("build name: letters, digits and _ only")
CRC = 0x0C548021
ROM = None
for cand in ("dm1.gba", "Duel Master 1.gba"):
    p = os.path.join(B, cand)
    if os.path.exists(p) and os.path.getsize(p) == 8388608 and zlib.crc32(open(p, "rb").read()) & 0xffffffff == CRC:
        ROM = p; break
if not ROM: raise SystemExit("no Japanese ROM (8,388,608 bytes, CRC32 0C548021) in %s" % B)
os.makedirs(OUT, exist_ok=True)
final = os.path.join(OUT, name + ".gba"); patch = os.path.join(OUT, name + ".bps"); text_rom = os.path.join(OUT, name + ".text.gba")
for f in (final, patch, text_rom):
    if os.path.exists(f): os.remove(f)
def run(*args, **kw):
    subprocess.run([sys.executable, "-I"] + list(args), check=True, **kw)
run(os.path.join(T, "build_font8.py"), ROM, OUT, stdout=subprocess.DEVNULL)
run(os.path.join(T, "build_font_vwf8.py"), OUT, stdout=subprocess.DEVNULL)
run(os.path.join(T, "merge.py"), stdout=subprocess.DEVNULL)
run(os.path.join(T, "insert.py"), ROM, os.path.join(B, "script_en"), text_rom)
r = subprocess.run([os.path.join(T, "armips", "armips.exe"), "vwf.asm", "-strequ", "IN", text_rom, "-strequ", "OUT", final],
                   cwd=T, capture_output=True, text=True)
print(r.stdout, r.stderr)
if r.returncode: raise SystemExit("armips failed")
os.remove(text_rom)
import shutil
shutil.copyfile(final, os.path.join(OUT, name + ".nogfx.gba"))
STEPS = ["banner_gfx.py", "menu_gfx.py", "deckmenu_gfx.py", "plates_gfx.py", "title_gfx.py", "titlemenu_gfx.py", "status_gfx.py", "nameentry_gfx.py", "pack_gfx.py", "howto_gfx.py", "deckselect_gfx.py", "duelstatus_gfx.py", "typeplate_gfx.py", "cardpanel_gfx.py", "search_gfx.py", "decksub_gfx.py", "dstart_gfx.py", "trade_gfx.py", "logo_gfx.py", "tutcard_gfx.py", "cardscroll.py"]
for st in STEPS: run(os.path.join(T, st), final)
import insert, bps_any
src = open(ROM, "rb").read(); dst = open(final, "rb").read()
assert len(dst) == len(src), "ROM size changed"
p = insert.bps(src, dst)
assert bps_any.apply(src, p) == dst, "patch check failed"
open(patch, "wb").write(p)
print("built %s (CRC32 %08X) and %s (%d bytes)" % (final, zlib.crc32(dst) & 0xffffffff, patch, len(p)))
