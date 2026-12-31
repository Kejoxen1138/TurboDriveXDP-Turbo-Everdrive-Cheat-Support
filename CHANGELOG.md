# Changelog

## EN v31 — the ship transforms into the robot, not yet tried on hardware
- The hero ship in the startup screen is about twice as long and unfolds into the robot. Both are drawn from the same model.
- The starfield no longer jumps when the warship appears.
- Sprites, background and colours of a frame now appear together. Sprites used to be one frame late.
- New sounds for the transformation.
- `SPLASH.DAT` has changed, so copy it together with `TOS.PCE`.

## EN v30 — enemy hits in the startup screen, not yet tried on hardware
- Enemy shots now hit the ship and the robot, with a flash, sparks, a small explosion and a recoil. The drones around the logo shoot at the robot too.
- The ship's shots explode on the warship's hull, no longer in front of it.
- The song's opening has the sounds of the hits.
- `SPLASH.DAT` has changed, so copy it together with `TOS.PCE`.

## EN v29 — animated startup screen and new music, not yet tried on hardware
- New animated startup screen: a space battle that ends with the logo and a giant robot. It runs for about 30 seconds and any button skips it at any moment, also while it is loading.
- The animation is read from `XDP/SPLASH.DAT`, which `make_card.py` now adds. If the file is missing, damaged or stored in pieces, the still startup screen appears instead.
- New menu music: *Horizon Overdrive*, an original tune that uses all six sound channels. Skipping the animation jumps to its main riff. With Music off, the animation is silent.
- `tools/splash/` draws and packs the animation. It is only needed to change it.
- The emulator starts the vertical blank after line 224, like the console, and applies scroll changes line by line.

## EN v28 — longer startup screen, reported working on hardware
- The README and `make_card.py` explain that the console must be reset after an update.
- The startup screen stays for about 30 seconds instead of two, and says "Press any button".
- New `tools/test_splash.py`: the time limit, and that the button press does nothing on the next screen.

## EN v27 — one-command setup, louder music and RAM codes, reported working on hardware
- New `tools/make_card.py` prepares the firmware, cheats and covers for your own ROMs. Cheats are matched by ROM contents.
- `cheats/xdp-cheats.json` replaces `cheats/import-04.json`: 201 games, 360 cheats.
- `tools/run_tests.py` runs the self-contained tests one at a time and skips those that need the undistributed card image.
- The About and splash screens show the project address.
- Menu music is 6 dB louder with the same mix.
- The English button line at the top is centred.
- New `tools/ramhook.py` converts RAM codes into ROM patches that run from the game's own per-frame interrupt. Firmware and `CHEATS.DAT` format are unchanged.

## EN v26-dev — SELECT menu
- SELECT opens the menu from any folder; I or SELECT closes it and returns to the same folder and game. The top line shows it. I at the root still opens the menu, and SELECT on a game's screen still opens Cheats.
- Back after a jump from Favorites, Recent or Search goes to the game's parent folder with the cursor on the folder just left. It used to go straight to the SD root.
- Pad turbo switches no longer cause repeated presses: a turbo I or II counts as held.
- The menu and game screens wait for the button to be released before closing, so a longer press no longer reopens the menu or climbs an extra folder.
- New menu music: *Neon Last Call*.
- Documentation, screenshots and music preview updated.

## EN v25-dev — start folder and tidy card, reported working on hardware
- The browser opens the `Roms` folder once at startup if the card has one. Back still returns to the SD root and stays there. Without a `Roms` folder it starts at the root as before.
- `CHEATS.DAT` and `RGPOA.DAT` are looked up in the `XDP` folder first, then in the SD root. `TOS.PCE` stays in the root.
- Fixed Favorites and Recent for a game that is alone in its folder: the wrong folder was saved, so choosing it went to the SD root. Entries saved wrongly by older versions must be added again.
- `tools/artlink.py` adds filenames to the cover index for artwork already in the pack; `artwork/links.json` lists the 64 names used on the test card.

## EN v21-dev — fork development, not a hardware-validated release
- Reject the reserved OS-update filename in the on-cartridge cheat chooser. Added stock/mod flash command trace tests, a standalone passive mapper diagnostic and a staged hardware validation/recovery guide.
- English is the default on fresh and legacy cards, while Portuguese remains selectable and persistent. `RGPOA.DAT` byte 24: 0 (legacy default) or 1 = English, 2 = explicitly selected Portuguese.
- Game actions now offer SELECT to open a themed cheat chooser. The game name, original font/banner, existing menu palettes, visible `>` cursor and button footer are retained. The chooser also has Portuguese interface strings.
- Checked ROM byte replacement during game loading, selectable fixed-size IPS groups, standalone read-only `CHEATS.DAT` and a compatible legacy DAT extension. Up to four groups per game, one enabled per launch, 16 changed bytes per group.
- Imported Kyle's 154 IPS groups (125 source ROM names) into an external, editable JSON catalog; local ROM matching and SHA-256 binding tools build the card database, without adding game-specific data to firmware code.
- English project documentation, cheat installation guide and current emulator screenshots. Self-contained emulator tests cover clean loading, cheat selection, source-byte rejection, FAT fragmentation, no settings file, and language/theme behavior. Real hardware timing remains unverified.

## PT-BR v20 (upstream)
- **Menu music** plays from startup on all OS screens and stops before game loading.
- Menu > Music: On / Off is saved in `RGPOA.DAT` byte 26. On by default.

## PT-BR v19
- **Browser theme panel**: a theme can include a 96×128 image in `RGPOA.DAT`, shown instead of a cover when the selected item has none (folders, root, games without artwork). Retrochimp Games shows the administrator's WhatsApp QR code and group text, in Portuguese or English.
- Changing the theme with SELECT reloads the cover or panel.

## PT-BR v18.1 (`RGPOA.DAT` only)
- Retrochimp Games splash: description of the group for importing inexpensive Japanese games, with the administrator's WhatsApp QR code (both languages).

## PT-BR v18
- **Portuguese and English in the same OS**: new Language option in the root Menu (I). RUN switches immediately; the choice is saved in `RGPOA.DAT` byte 24 and restored at startup.
- English updates all screens, including original OS text, menu, game actions, lists, search, About, loading, help line and standard/theme splashes. Theme splash data gained an English version.
- Tests approximately eight times faster: emulator skips the OS frame-wait loop; the upstream suite takes about 40 seconds.

## PT-BR v17.1 (`RGPOA.DAT` only)
- Retrochimp Games splash: group created by Arnaldo, low-priced Japanese items and WhatsApp information.

## PT-BR v17
- **Fixes game loading, which was broken in v15 and v16**. The loading screen malfunctioned and the game did not start. The original OS date-reading routine is also part of the launch sequence; both versions had modified it. It was restored.
- Build date and time now reside in the OS itself (bank 12); About reads them there.

## PT-BR v16
- **Build date/time** fixed again: v15 read flash bank `$00`, which is not the OS on the cartridge either (it displayed 09.12.2176 06:26:38). This version embedded the date/time directly in the code, without reading flash.

## PT-BR v15
- **Game actions: Left/Right** moves to the previous/next game in the folder, updating cover, favorite, Load and Back.
- **Build date/time** corrected on the console: the stock OS read bytes from the area containing the cartridge firmware, displaying 31.07.2012. This version read them from the OS.
- Two-second splash.

## PT-BR v14
- **Per-theme splash**: each theme can have its own 256×224 PNG startup screen in `RGPOA.DAT`. Splash assets were included for nine themes, including Retrochimp Games and Maddrugamers; Original retains the default splash.
- At boot, the mod reads `RGPOA.DAT` early so saved theme colors, banner and splash appear from startup.
- **Theme-colored progress bar**, with animation during flash erase (previously shown only during programming).
- Parallel tests and screenshots (`tools/run_tests.py`); suite takes about two minutes.

## PT-BR v13.1 (`RGPOA.DAT` only)
- Reordered themes: Original, Retrochimp Games, Maddrugamers, then Retrogamer POA variants.

## PT-BR v13
- About: build date/time show when the firmware was built (previously 31.15.2235 because the original OS does not fill these bytes).
- Removed the About line explaining SELECT changes themes.

## PT-BR v12
- **Loading progress bar** fills as each 8 KB game bank is programmed into flash.
- Same `RGPOA.DAT` as v10/v11.

## PT-BR v11
- **Global search** (Menu > Search): on-screen keyboard, read-only scan of all card folders, up to 64 results; selecting one jumps to the game.
- Removed letter jumping (SELECT + direction). SELECT changes themes only.
- Same `RGPOA.DAT` as v10.

## PT-BR v10
- **Themes and banners in `RGPOA.DAT`**: each theme has colors and optional custom 256×16 PNG banner, up to 15 colors. Edit themes through `themes/themes.json` without reflashing.
- Ten release themes, all with custom banners except Original, including Retrochimp Games and Maddrugamers.
- Compatible with v8/v9 DAT files in both directions; when no theme table exists, use eight built-in themes.

## PT-BR v9
- **II on a game** opens the game screen (previously only RUN).
- **Letter jump**: SELECT + Right/Down (next), SELECT + Left/Up (previous).
- Theme changes on SELECT release to avoid conflict with letter jumping.
- 1.5-second splash.
- Banner, icons and palettes moved from bank 13 to bank 15 to free space.
- `RGPOA.DAT` remains v3; favorites, recents and theme retained.

## PT-BR v8
- **Menu** using I at root: Favorites, Recent and About.
- **Favorites and recent lists** (newest recent first); selecting a game enters its folder, moves the cursor and opens its action screen.
- Favorites and recents also store file cluster; new DAT v3 format requires replacing the old file.

## PT-BR v7
- **Game screen** when pressing RUN on a file: name, cover, Load, Add to/Remove favorite, Back.
- Favorites (56) and recent games (14) stored in `RGPOA.DAT`.
- `RGPOA.DAT` v2 format adds list sectors and requires replacing the file.
- `artpack.py --keep` generates a new DAT preserving theme and lists.

## PT-BR v6
- Two-second splash (previously three).

## PT-BR v5
- Dark outlines on button-help icons so they are visible on the light Paper theme.

## PT-BR v4
- Three-second splash (previously four).
- `RGPOA.DAT` covers the `GAMES_PCENGINE` collection and SuperGrafx `.sgx` games: 2,372 filenames with artwork.
- Build automatically downloads Krikzz's stock OS.

## PT-BR v3
- Game cover: 96×128 sprite panel loaded from `RGPOA.DAT` at the SD root.
- SELECT theme saved to DAT and restored on boot.
- Help uses I Back rather than I Info.

## PT-BR v2
- Startup splash.
- Retrogamer POA banner at the top of every screen.
- Button-icon help line.

## PT-BR v1
- Portuguese translation with accented font.
- Eight color themes with SELECT.
- Mod credits and version on About screen.
