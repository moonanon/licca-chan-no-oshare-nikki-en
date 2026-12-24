# Licca-chan no Oshare Nikki, English Translation

*(Licca-chan no Oshare Nikki, roughly "Licca-chan's Fashion Diary")*

An English translation of *Licca-chan no Oshare Nikki*, a dress-up life sim released for the Game Boy Advance in Japan on
26 March 2004 by Marvelous Interactive (formerly Victor Interactive Software, the company behind the *Bokujou
Monogatari* games), made with Takara, the makers of the Licca-chan doll.

This repository holds the translation's source: the build tools, the patch code and the English script
(`src/text/en/`). It does not contain the game. A BPS patch is available in
[releases](https://github.com/moonanon/licca-chan-no-oshare-nikki-en/releases).

The localization is Persona-style: it's still set in Japan, names are in western order, and characters keep their -chan and
-kun. Jokes, riddles and puns are adapted so they work in English.

The whole game is in English: the script (10,964 lines), menus, Diary Mode, name entry, profile, timetable, signs and name
plates, with a variable-width font.

# About the Game

Licca-chan has been Takara's dress-up doll since 1967. In this game she spends her days in Heart Hills, meeting people,
running errands, raising her stats and trying on outfits.

It is not called a *Kisekae* game, but it is one in spirit, and it is the series' real, "secret" last game. It runs on the
same engine as [*Shin Kisekae Monogatari*](https://github.com/moonanon/shin-kisekae-monogatari-en), which came out half a
year earlier, right down to the hidden debug code. It looks a lot better than *Shin Kisekae*, and adds makeup and room
decoration.

## Notes

**The Kisekae series.** All by Victor Interactive Software, which Marvelous acquired in 2003, so the later games carry the
Marvelous name.
- *Majokko Mari-chan no Kisekae Monogatari* (GBC, 1999). The first game.
  [English translation](https://github.com/moonanon/majokko-mari-chan-no-kisekae-monogatari-en).
- *Kisekae Series 2: Oshare Nikki* ("Fashion Diary", GBC, March 2001). A new heroine, at school.
  [English translation](https://github.com/moonanon/kisekae-series-2-oshare-nikki-en).
- *Kisekae Series 3: Kisekae Hamster* (GBC, December 2001). A sequel starring a cast of hamsters.
- *Shin Kisekae Monogatari* ("New Kisekae Story", GBA, 5 September 2003). Mari's return, and the last game with the
  *Kisekae* name. [English translation](https://github.com/moonanon/shin-kisekae-monogatari-en).
- *Licca-chan no Oshare Nikki* (GBA, 26 March 2004, made with Takara). This game, built on Shin Kisekae's engine.

## Screenshots

| | | | |
| --- | --- | --- | --- |
| ![Title](docs/screenshots/title.png) | ![Licca introduces herself](docs/screenshots/intro.png) | ![Mama's boutique](docs/screenshots/boutique.png) | ![Outfit](docs/screenshots/outfit.png) |
| ![Wardrobe](docs/screenshots/wardrobe.png) | ![Mama](docs/screenshots/mama.png) | ![Izumi](docs/screenshots/izumi.png) | ![Shopping street](docs/screenshots/shopping-street.png) |
| ![Sweet Bambini](docs/screenshots/sweet-bambini.png) | ![The library](docs/screenshots/library.png) | ![Charles](docs/screenshots/charles.png) | ![Grandma](docs/screenshots/grandma.png) |

### A few lines

> **Licca:** Oh, and my Mama is a fashion designer♪ Isn't that wonderful?

> **Licca:** We plan to open the boutique in three weeks, so we're terribly busy right now! I should help out somehow, too.

> **Licca:** I wonder what's going to happen here in Heart Hills? I can hardly wait♪

> **Alice:** Mrs. Kayama, I've finished decorating outside.

## Applying the patch

You'll need your own dump of the game (a `.gba` of 8,388,608 bytes, md5 `3faf3e72406462a47821172f48f3dc0b`) and a BPS patcher
like [Flips](https://github.com/Alcaro/Flips). Grab the `.bps` file from the
[latest release](https://github.com/moonanon/licca-chan-no-oshare-nikki-en/releases/latest), open it in Flips, pick your dump, and it'll save a patched
copy that's ready to play. If Flips says the patch isn't intended for your file, you've got a different version of the game or a
bad dump.

## Building

Requirements:
- Python 3.10 or later; Pillow is installed below.
- clang and LLVM (`llvm-objcopy`) for the patch code.
- A dump of *Licca-chan no Oshare Nikki* (Japan, Game Boy Advance) as a `.gba` ROM, 8,388,608 bytes, md5
  `3faf3e72406462a47821172f48f3dc0b`.

Copy the ROM to `roms/1740 - Licca-Chan no Oshare Nikki (J)(Caravan).gba`, then run:

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python tools/build.py

The build inserts the English script and writes `build/1740 - Licca-Chan no Oshare Nikki (J)(Caravan) (en).gba`. It
stops with a message if the ROM is missing or is not the dump above.

*Licca-chan no Oshare Nikki* © 2004 Takara / Marvelous Interactive. This is an unofficial, non-commercial fan translation,
not affiliated with or endorsed by the rights holders. Never distribute the ROM, original or patched.
