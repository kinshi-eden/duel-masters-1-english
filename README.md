# Duel Masters (GBA, Japan) – English translation

Fan translation of the first Japanese Game Boy Advance Duel Masters game (Takara, 2003; game code AA9J). This
repository holds the translated script and the tools that build the English ROM and the patch. It contains no ROM;
everything game-specific is read from your own copy of the Japanese ROM during the build.

Just want to play? Use [`release/`](release): apply `Duel Masters 1 (English).bps` to your Japanese ROM
(`release/README.txt` has the checksums and the details).

Related: [Duel Masters 2](https://github.com/kinshi-eden/duel-masters-2-english), [Duel Masters 3](https://github.com/kinshi-eden/duel-masters-3-english).

## Building

You need Python 3.10+ (no extra packages), armips in `tools/armips/armips.exe` (https://github.com/Kingcom/armips) and
the Japanese ROM in this folder as `dm1.gba` (8,388,608 bytes, CRC32 `0C548021`). Then, from this folder:

```
python -I tools/build.py
```

It writes `build/DM1_EN.gba` (the English ROM, 8 MB) and `build/DM1_EN.bps` (checked by applying it). The build runs
the fonts (`build_font8.py`, `build_font_vwf8.py`), `merge.py` (translation sources -> `script_en/`), `insert.py`
(text into free space) and armips with `tools/vwf.asm` (variable-width font).

Run `python -I tools/extract.py dm1.gba script_jp` once before the first build: it dumps the 13 Japanese text banks
from your ROM (they are not part of this repository); `tools/import_dm2.py` made
`translation/zz_dm2_import.txt` from the Duel Masters 2 translation (one-time). `tools/emu_run.py` runs scripted,
hidden mGBA tests.

| Folder | Contents |
|---|---|
| `script_jp/` | The Japanese text banks (made by `tools/extract.py` from your ROM, not in the repository) |
| `script_en/` | The English script that the build inserts (made by `tools/merge.py`) |
| `translation/` | Translation sources: `zz_dm2_import.txt` (text shared with the Duel Masters 2 translation), DM1 files |
| `tools/` | Codec, character table, extractor, analysis and emulator tools |
| `release/` | The patch, its README and screenshots |

This is a non-commercial fan project, not affiliated with Takara Tomy, Shogakukan or Wizards of the Coast.
Please don't share ROMs or patched ROMs.

## Licence

The tools and the translation text in this repository are under the MIT licence (see `LICENSE`). That does not cover
the games themselves or anything derived from them.
