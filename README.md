# Duel Masters (GBA, Japan) – English translation

Fan translation of the first Japanese Game Boy Advance Duel Masters game (Takara, 2003; game code AA9J). This
repository holds the translated script and the tools that build the English ROM and the patch. It contains no ROM;
everything game-specific is read from your own copy of the Japanese ROM during the build.

Just want to play? **[Download the English patch](https://github.com/kinshi-eden/duel-masters-1-english/releases/latest/download/Duel.Masters.1.English.zip)** (zip), unpack it and apply
`Duel Masters 1 (English).bps` to your Japanese ROM (the README in the zip has the checksums and the details). If your ROM is trimmed to 4 MB (CRC32 `0D32851A`), use
`Duel Masters 1 (English) (4 MB ROM).bps` instead; it makes the same English ROM. Still in Japanese: the booster pack
pictures, the logo pattern in the backgrounds and the staff roll of the ending.

**Italiano:** there is also an Italian version: [download the Italian patch](https://github.com/kinshi-eden/duel-masters-1-english/releases/latest/download/Duel.Masters.1.Italian.zip)
(zip) and apply `Duel Masters 1 (Italian).bps` to the same Japanese ROM (instructions in Italian: `LEGGIMI.txt` in the zip).

All versions and what changed: [Releases](https://github.com/kinshi-eden/duel-masters-1-english/releases). The same files, with screenshots, are in [`release/`](release).

Related: [Duel Masters 2](https://github.com/kinshi-eden/duel-masters-2-english), [Duel Masters 3](https://github.com/kinshi-eden/duel-masters-3-english).

## Building

You need Python 3.10+ (no extra packages), armips in `tools/armips/armips.exe` (https://github.com/Kingcom/armips) and
the Japanese ROM in this folder as `dm1.gba` (8,388,608 bytes, CRC32 `0C548021`). Then, from this folder (the first
line is needed once: it dumps the 13 Japanese text banks from your ROM, which are not part of this repository):

```
python -I tools/extract.py dm1.gba script_jp
python -I tools/build.py
```

It writes `build/DM1_EN.gba` (the English ROM, 8 MB) and `build/DM1_EN.bps` (checked by applying it). The build runs
the fonts (`build_font8.py`, `build_font_vwf8.py`), `merge.py` (translation sources -> `script_en/`), `insert.py`
(text into free space) and armips with `tools/vwf.asm` (variable-width font).

`tools/import_dm2.py` made `translation/zz_dm2_import.txt` from the Duel Masters 2 translation (one-time).
`tools/emu_run.py` runs scripted, hidden mGBA tests.

| Folder | Contents |
|---|---|
| `script_jp/` | The Japanese text banks (made by `tools/extract.py` from your ROM, not in the repository) |
| `script_en/` | The English script that the build inserts (made by `tools/merge.py`) |
| `translation/` | Translation sources: `zz_dm2_import.txt` (text shared with the Duel Masters 2 translation), DM1 files |
| `tools/` | Codec, character table, extractor, analysis and emulator tools |
| `italian/` | The files of the Italian version and its build script (see below) |
| `release/` | The patch, its README and screenshots |

This is a non-commercial fan project, not affiliated with Takara Tomy, Shogakukan or Wizards of the Coast.
Please don't share ROMs or patched ROMs.

## Italian version

`italian/` holds only the files that differ from the English version: the Italian text
(`italian/translation/zzz_italian.txt`, applied after the English sources) and Italian copies of the tools that draw
words into the graphics. With everything from "Building" in place, run from the repository root:

```
python italian/build_italian.py
```

It copies the repository to `build/italian/`, puts the Italian files over it and builds there. The result is
`build/italian/build/DM1_IT.gba` (CRC32 `A4F8BDB4`) and `DM1_IT.bps`.

A change to an English tool that also exists in `italian/tools/` has to be made there too. Card, race, character, deck
and set names stay in English. The translation was only partly checked in an emulator and has not been
proofread by a native speaker yet, so corrections are welcome.

## Licence

The tools and the translation text in this repository are under the MIT licence (see `LICENSE`). That does not cover
the games themselves or anything derived from them.
