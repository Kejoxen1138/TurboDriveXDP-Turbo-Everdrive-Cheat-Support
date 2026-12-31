# TurboEverdriveXDP

Replacement menu firmware for the **Turbo EverDrive v1** and compatible cartridges (Turbo ED, FlashMaster and Turbo FlashMaster v1) on the PC Engine / TurboGrafx-16. It adds selectable cheats, cover artwork, search, favorites, menu music and an animated startup screen, in English.

By **Matt Pearson**. It is a fork of **Retrogamer POA** by **Antonio & The Nobre**, which is built on **Krikzz's** Turbo EverDrive OS v4. This is an unofficial project, not affiliated with Krikzz.

| | |
|---|---|
| ![Startup screen](docs/screenshots/splash_animated.png) | ![Browser](docs/screenshots/browser_en_current.png) |
| ![The ship fights a warship](docs/screenshots/splash_battle.png) | ![The ship transforms into the robot](docs/screenshots/splash_transform.png) |
| ![Cheats](docs/screenshots/cheats_en.png) | ![Game screen with cover](docs/screenshots/capa.png) |

> **Status: v31.** All included emulator tests pass. v31 is reported working on one console with one v1 cartridge. Other consoles and clones are untested. Installing it rewrites the cartridge's OS, so **back up your SD card and keep a copy of your working `TOS.PCE` first**. You use it at your own risk.

## Quick start

You need a computer with [Python 3.10 or later](https://www.python.org/downloads/), an internet connection and your own ROM files. On Windows, type `py` instead of `python` if `python` is not found.

1. Download this project with **Code > Download ZIP**, extract it, and open a terminal in the extracted folder.
2. Install the one extra package it needs:

   ```sh
   python -m pip install -r requirements.txt
   ```

3. Point it at the folder with your ROMs:

   ```sh
   python tools/make_card.py "path/to/your/ROMs"
   ```

   This makes a folder called `card` containing the firmware, cheats for the games you have, cover artwork and a `report.txt`. Your ROMs are only read, and nothing is written to your SD card.

4. Back up your SD card. Then copy `TOS.PCE` and the `XDP` folder from `card` to the root of the SD card, and put your ROMs in a folder called `Roms`:

   ```text
   SD card/
     TOS.PCE          the firmware
     XDP/
       CHEATS.DAT     cheats
       SPLASH.DAT     animated startup screen
       RGPOA.DAT      covers, settings, favorites and recent games
     Roms/            your games, in subfolders if you like
   ```

5. On the console, select `TOS.PCE` and press RUN. **Do not switch off until the update has finished.**

6. **Reset after the update:** once it has finished, switch the console off and on again. Until you do, it is normal to see an error message such as `ERROR: 62` or `ERROR:110`. After the reset, Menu > About should show **EN v31**. If an error is still there, see [Error messages](#error-messages).

**Updating or adding games later:** run step 3 again with a new folder name, and pass your current data file to keep your settings, favorites and recent games: `--out card2 --keep path/to/SD/XDP/RGPOA.DAT`. Do the same after renaming ROMs, because the cartridge finds cheats and covers by file name.

**Startup screen:** the animation is in `XDP/SPLASH.DAT`. If you see a plain startup screen without the space battle, the cartridge could not use that file: delete it from the card and copy it again. With Music off in the menu, the animation is silent.

**Going back:** copy Krikzz's original [`tos.pce`](https://krikzz.com/pub/support/turbo-everdrive/v1/os/v4/) to the card as `TOS.PCE`, select it and press RUN. That is the normal update route, not a guaranteed recovery from every failed update.

## Controls

| Where | Button | Action |
|---|---|---|
| Startup screen | Any button | Skip it at any moment. It also closes by itself after about 30 seconds |
| Game list | **II** or **RUN** | Open a folder (II) or a game's screen (either) |
| Game list | **I** | Go up a folder; at the top, open the menu |
| Game list | **SELECT** | Open or close the menu from any folder |
| Game list | **D-pad** | Move; left and right change page |
| Game screen | **RUN** or **II** | Choose the highlighted action. Load starts the game without cheats |
| Game screen | **SELECT** | Open the cheats |
| Game screen | **Left / Right** | Previous or next game |
| Cheats | **SELECT** | Mark or unmark a cheat |
| Cheats | **RUN** or **II** | Start with the marked cheats, or the highlighted one if none are marked |
| Cheats | **I** | Go back |

The menu has Favorites, Recent, Search, About, Language (English or Portuguese) and Music. Turbo switches on the pad are filtered in the menus, so they do not cause repeated presses.

## Cheats

The included list, [`cheats/xdp-cheats.json`](cheats/xdp-cheats.json), has **360 cheats for 201 games**. `make_card.py` picks the ones for your ROMs by comparing the file contents, so the names of your files do not matter.

- **Most cheats have not been tried in play.** If one misbehaves, use Load to start the game without cheats.
- The game file on the SD card is never changed. The cartridge checks the original bytes and applies the cheat while it loads the game.
- Your ROM must be the same version the cheat was made for. `report.txt` lists the games without cheats.
- ROMs must have no 512-byte copier header, be 1 MB or smaller, and have a plain ASCII name of up to 51 characters. Street Fighter II' is too large.
- Up to four cheats per game. Cheats that change the same bytes cannot be combined, and that includes any two that were converted from RAM codes.

To add your own, see [cheat formats and tools](docs/ROM_CHEATS.md) and the [catalog guide](cheats/README.md).

## Limits

- The original OS shows at most 224 entries per folder. Split large collections into subfolders.
- Up to 56 favorites and 14 recent games. Search shows up to 64 results and takes about 10 seconds on a card with 6,000 files.
- The firmware only writes to its own settings area in `RGPOA.DAT`. Without that file it still works, but has no covers, favorites or saved settings.

## Error messages

These numbers come from Krikzz's original OS and are about the SD card, not your games or cheats.

| Message | Meaning |
|---|---|
| `ERROR: 62` | The card accepted a read request, but the data did not arrive in time. |
| `ERROR: 63` | The card refused a read request. |
| `ERROR:110` | The card was read, but no file system the OS recognizes was found on it. |

Straight after an update, switch the console off and on again first. If the message comes back every time, reseat the SD card, check it for errors on a computer, make sure it is formatted as FAT32 (formatting erases it, so back it up first), or try another card.

## For developers

```sh
python tools/build.py               # firmware only: out/TOS.PCE
python tools/run_tests.py           # all self-contained tests, one at a time (about 15 minutes)
python tools/run_tests.py --jobs 3  # faster, but keeps the processor busy
python tools/cheat_screenshots.py   # refresh the English screenshots
```

`build.py` downloads Krikzz's OS and checks it before changing anything. The tests use a built-in emulator with made-up ROMs. They do not model real flash timing or power loss. The older upstream tests need a card image that is not distributed, and are skipped.

- [Technical documentation](docs/TECNICO.md)
- [Cheat formats, RAM codes and import tools](docs/ROM_CHEATS.md)
- [Personal boot artwork](docs/V22.md#personal-artwork)
- [Hardware testing plan](docs/HARDWARE_TESTING.md)
- [Changelog](CHANGELOG.md)

## Credits

- **Retrogamer POA**, the original mod: Antonio & The Nobre ([project site](https://pcengine.antonioscartezzini.com.br/))
- **Turbo EverDrive** hardware and original OS: [Krikzz](https://krikzz.com)
- **Cheats:** Kyle's [PC Engine Cheat Codes](https://www.pcengine-fx.com/forums/index.php?topic=15701.0), Mezmorize, and conversions from the [Libretro database](https://github.com/libretro/libretro-database) and GameHacking.org. Each entry in the list names its source. The Libretro entries were converted from RAM codes to ROM patches and stay under Libretro's [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) license.
- **Covers:** [libretro-thumbnails](https://github.com/libretro-thumbnails); the artwork belongs to its owners.
- **Menu music:** *Horizon Overdrive* ([preview](docs/musica.wav))

The code in `tools/` is under the [MIT license](LICENSE). That does not cover Krikzz's OS, the cover artwork or third-party cheat collections. No games and no copy of the original OS are included.