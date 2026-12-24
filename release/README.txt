Duel Masters (GBA, 2003) - English translation patch (fan translation)
=====================================================================

Build date: 25 December 2026

What you need
  Your own copy of the Japanese ROM:
      Duel Masters (Japan), game code AA9J
      8,388,608 bytes
      CRC32   0C548021
      MD5     8158ab44dd56ea9fe8f1f1a582467e74
      SHA-1   a0c274be856fadb3644fc65a85e4be813ba13313

  Some copies of this ROM are trimmed to 4 MB (the empty second half removed). The game is the same:
      4,194,304 bytes
      CRC32   0D32851A
      MD5     d0f57426579fa85c81c1a9ec9c549e4c
      SHA-1   eb187f4efef85c86dab136f9bfd064022bf26f27
  For that one, use "Duel Masters 1 (English) (4 MB ROM).bps" instead. Both patches make the same English ROM.

How to patch
  Apply "Duel Masters 1 (English).bps" to the Japanese ROM with any BPS patcher, for example
  Rom Patcher JS (in the browser) or Floating IPS (Flips). Save the result as
  "Duel Masters 1 (English).gba".

  The English ROM:
      8,388,608 bytes
      CRC32   7265C08A
      MD5     e0251d90295a704d99397000c7f9a8a8
      SHA-1   b9fce661bb0c4e2fa6bff0f552a05a016434f258

  A BPS patch checks the ROM you give it. If the patcher reports a wrong checksum, your ROM is not one
  of the two above (it must be unpatched and not headered), or you picked the patch for the other size.

What is translated
  Menus, dialogue, the rules lesson, the shop, deck screens, card lists, the duel interface and its
  messages, all card names and card texts, and the graphics with Japanese text (screen titles, menu
  buttons, tabs, banners, name plates, status screens, link menus). Card names and rules text follow
  the official English Duel Masters cards.

Good to know
  - Start a new game with the English ROM, and type your name on the ABC tab.
  - Long card texts scroll: press DOWN on the card detail screen.
  - This release has had little testing. Most of it was checked screen by screen in an emulator; only
    the start of the game was played on real hardware. Please report anything that looks wrong.
  - Still in Japanese: the booster pack pictures, the background pattern and the staff roll of the ending.
  - Not tested: link duel and link trade (they need a second GBA), later tournament rounds, the ending.

Changes since the first release (11 December 2026)
  Saves keep working.
  - Long card names no longer lose letters in the booster pack list, in the bar at the bottom of a duel and on the
    big card. Six names are shortened there. All names are centred on the big card.
  - Now in English: the START hint on Rival Decks, the title of the evolution cards screen and the title of the link
    error screen.
  - Leftover pieces of Japanese letters are gone from the Status and Deck Select tabs.
  - Corrected card texts (Stained Glass, Metalwing Skyterror and the grammar of five others) and names (Valborg,
    Jamira's decks). Saruyama's deck names fit their list.

This is a non-commercial fan project, not affiliated with Takara Tomy, Shogakukan or Wizards of the Coast.
Please don't share ROMs or patched ROMs.
