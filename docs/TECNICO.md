# Technical documentation

English translation of the reverse-engineering notes for Turbo EverDrive v1 OS v4 (`tos.pce`, 128 KB, MD5 `38241a96caa1573f9caf20a2b52dd3e8`) and the Retrogamer POA mod, updated for the English-first cheat-enabled development fork. Original technical observations and historical version labels are retained. The filename remains unchanged so existing links continue to work.

## Stock OS overview

- ROM: sixteen 8 KB banks. Reset vector at `$E100` (bank 0).
- Written in C with **HuC**: C stack at `$00/$01`, argument stack at `$3F24+` indexed by `$02`, HuC library in bank 0.
- Mapping during the stock menu (MPR0..7): `FF F8 03 00 0C 0A 00 00`.
  - Bank 3 (strings) at `$4000`.
  - Bank 12 (trampolines) at `$8000`.
  - C code uses banks 5–12 at `$A000`.
- Strings are in a table in bank 3 (`$4000–$4109`). `put_string(str, x, y)` is at `$EFD8`.
- 1bpp font in ROM (bank 1, offset 0, 96 glyphs). Loaded by `$E495`/`$A92E`, called at `$E1AE` (boot) and `$EE5C` (`load_default_font`).
  - Tile = character − `$20` + `$80`.
  - Color 1 = glyph, color 2 = cell background.
- Text palettes, defined in `main` (bank 11, `$AB8F`):
  - palette 0: cursor and text screens (its color 2 is the screen background);
  - palette 1: files;
  - palette 2: folders;
  - palette 3: top/bottom bars. Color `$32` (bar background) is green if `regs[7]&15 == 0`, otherwise grey.
- Browser wait loop: bank 10, `$A4D1`; reads `joy(0)` (`$F8E9`) each frame.
  - `$222D` = newly pressed buttons (joytrg).
  - `$2228` = held buttons.
- Stock controls: II opens folders, RUN launches games, I goes back to root (at root opens About). SELECT alone did nothing; stock OS reads it as a launch modifier.

### Cartridge registers

The first sixteen bytes of bank 0 (`$E000–$E00F` when MPR7 = 0). C code uses a pointer at `$2983` with value `$E000`.

| Register | Use |
|---|---|
| 0 (and mirror 1) | SPI data: writing transfers a byte; reading returns the last byte. Auto-read mode also triggers the next transfer (stock reads sectors with `TAI $E000`). |
| 4 | Status: bit 0 = SPI ready, bit 1 = flash ready, bit 3 = SD→flash data. |
| 7 | Firmware information (low nibble). |
| 8 | Control: bit 0 = CS (1 = deselect), bit 2 = auto-read. |
| 3, 5, 6, 10 | SD→flash DMA and mapping, used for game loading and OS updates. |

Banks `$40+` are cartridge flash, with AMD commands (`$6AAA`/`$6555`). The OS rewrites itself only when it runs a file named `TOS.PCE` (comparison with `TOS     PCE`).

### SD card

Pure SPI. To read a sector, the stock OS sends CMD12 (close previous stream), CMD18 for the sector, reads **one** block, and leaves the stream open. Card-type flag: `$2985` bit 0 (1 = SDHC, block addressing).

Stable FAT globals:

| Address | Contents |
|---|---|
| `$30A3` | Partition LBA |
| `$30A7` | Sectors per FAT |
| `$30B1` | FAT LBA |
| `$30B5` | Cluster 2 LBA (data base) |
| `$30B9` | Bytes per cluster |
| `$30BD` | Table, 224 x u32: cluster of the folder that contains each listed entry. Entry 0 is the current folder; 0 before the first listing |
| `$30C1` | Entry 1 of that table: stale in a folder with a single item (used by mistake up to v24) |

Long filenames (LFN): the stock OS displays the **low byte** of each UTF-16 unit (时 U+65F6 → `$F6`). The bottom bar shows up to 60 characters (two lines of 30, BAT rows 24–25).

### RAM, VRAM and VCE

- RAM (`$2000–$3FFF`) is almost entirely occupied in large folders because of the file list.
- `$2020–$203F` is otherwise used only by flash-programming routines ending in reset. The mod uses this range as state in the menu.

| VRAM range | Use |
|---|---|
| `$0000–$07FF` | 64×32 BAT |
| `$0800–$0FFF` | Font |
| `$7F00` | SATB, automatic DMA each frame (DCR = `$10`) |

The rest of VRAM is available. The OS keeps a selected-VDC-register shadow at `$F7`, restored by the vsync IRQ. Out-of-OS VDC access must leave that consistent. The stock vsync IRQ (`$E27B`) copies `$2210/$2211` (HuC scroll regions) to BYR each frame.

## Mod changes

| Change | Location |
|---|---|
| 128-glyph font (96 original + 32 accented), loaded as 128 characters | Bank 13 `$0000`; font loader bytes at `$E1AE` and `$EE5C` |
| Relocated/recentered translated strings | Bank 3 `$4110+`; English counterparts at same addresses in bank 14 |
| Browser-loop hook (`jsr joy` → `joyhook`): help, cover art, SELECT | Bank 0 `$FF63` area; call at bank 10 `$A567` |
| `cls()` hook (`$EDA9` → `cls_new`): redraw banner and hide cover | Bank 0 |
| Background scroll shifted 16 px: IRQ writes constant BYR = 240 (`$E27D`); banner in BAT rows 30–31 | Bank 0 |
| Splash hook at `set_font_pal(0)` in `main` (`$AD54`) | Bank 11 `$B6xx` → bank 13 |
| About uses text version in place of `put_number(4)`, with credits | Bank 11 `$B600` |
| Game action hook at game-load entry (`$A96A`, RUN on a file) becomes `jmp $BF63` | Bank 10 `$BF63` → bank 0 `act_far` → bank 13 `action` |
| Themes, banner, help, splash, SD driver, covers | Bank 13 `$C400+` (`tools/cart_asm.py`), via MPR6 |
| Splash tiles and map | Banks 14/15 and bank 12 |
| Cheat chooser, FAT lookup, preflight and overlay preparation | Previously unused bank 4, `$6100+` via MPR3 (`tools/cheat_asm.py`) |
| Pad turbo filter for I / II | Bank 1 `$B400`, called from `$B06C` |
| Default English string-bank mapping | Stock boot `lda #3 / tam #$04` at `$E1F1`, checked and changed to bank 14 |

Bank 13 code disables interrupts while manipulating VDC or SD, then restores the VDC register shadow `$F7` before returning.

### Themes

- The theme index is stored in **CRAM `$1FF`** (sprite palette 15, color 15): bits 0–3 = theme, bit 8 = initialized.
- **CRAM `$1FE`** stores the bar color chosen by the stock OS at boot, so Original matches the stock appearance.
- Each theme supplies nine palette slots: backdrop, screen background, cursor, file and folder text, and bar foreground/background (background entries repeated per palette).

### Cover art

1. On the first idle frame, the mod reads the root (first cluster) through the OS FAT structure, looking for the 8.3 entry `RGPOA   DAT`.
2. Verifies the sector 0 signature and applies the saved theme.
3. Each frame hashes the name shown in the bottom bar by reading tiles directly from the BAT. Only printable ASCII is considered; periods, spaces and case are ignored: `A += c; B += A`, both 16-bit.
4. After 12 stable frames, it reads index bucket `(A ^ B) & mask`, finds the cover sector, loads the palette into CRAM `$100` and twelve sectors of patterns into VRAM `$4000`.
5. Enables six 32×64 sprites (96×128 panel at x=152, y=40) by writing the SATB.

### Game screen, favorites and recents

- At `$A932`, the stock OS tests RUN. If the item is not a folder it goes to `$A96A`, opens the file (name at `$3A64`) and decides whether to update the OS (`TOS.PCE`) or load a game.
- The hook at `$A96A` calls the game screen, which returns:
  - **Load:** record in recents, execute the two replaced instructions (`lda <$00 / sec`) and continue at `$A96D`.
  - **Back:** writes `$FFFF` at `$3B8E–$3B91` (as the OS does before About to force a complete redraw) and jumps to `$B2BF`, end of key handling. C stack remains at the same position (`$3FE8`, checked in emulator).
  - **Cheats (SELECT):** far call to bank 4, select and validate a patch group, then follow Load; cancellation or rejection returns to the game actions. Normal Load clears the transient cheat arm marker.
- Game-screen state at `$2040–$2056`. This range is otherwise overwritten by the game-loading routine, which runs later and ends in reset.
- Each favorite/recent stores directory cluster (`$30BD`), sequence number and filename bytes; a file-cluster field in v3 allows the later navigation path to find the game. The serialized name field is 54 bytes.
- When the recent list is full, the oldest (lowest sequence) is replaced. `TOS.PCE` is not recorded.

### Menu, lists and go-to-game navigation

- About call (`$B0E9`, I at root) becomes `jsr hub10b` (bank 10) → `hub_far` (bank 0) → `hub` (bank 13). About in Menu calls the original screen (`jsr $8144`).
- Stock file open: `open(index, $3A64 name, $3B64, $3B68)` via `$810E` (bank 9 at `$A000`; arguments on C stack, last in X:A, function pops them). Fills name, starting cluster (`$3B64`) and size (`$3B68`). Cursor index is browser local `sp+$0E`.
- Game actions call `open` to obtain the selected file cluster. Favorites/recents retain directory and file clusters.
- Display order: stock creates a byte array at `$397D` mapping list position to directory-entry ordinal. Ordinal counts entries, skipping deleted (`$E5`), `.`/`..`, long-filename parts (attr `$0F`) and volume labels. **Maximum 224 entries per directory.**
- Go to game:
  1. `go_path` (bank 12) follows the `..` entries up from the game's folder and rebuilds the OS path: folder clusters at `$3B92` (u32, entry 0 = root), saved cursors at `$3C92` (u16, all 0), depth at `$3D12`. At most 15 levels; if a sector cannot be read, only the game's folder is used and I leads to the root, as before v26.
  2. Key local (`sp+$0D`) becomes II, and byte `sp+$08` becomes depth x 4 (OS passes `$3B92 + byte` to `enterdir`, `$80EA`).
  3. Jump to `$AF69`: stock OS enters folder and redraws.
  4. On first idle frame, scan directory following FAT, match file cluster and ordinal, locate in `$397D`, and confirm via `open(i)`.
  5. The `joy(0)` hook returns RIGHT × (i/20), DOWN × (i%20), then RUN to open game actions.

### Back after a jump (v26)

The saved cursors are unknown after a jump. When I is pressed at a depth covered by the jump (`BACKN`), `back_arm` remembers the current folder; once the OS has listed the parent, `goto_tick` finds that folder in the list and moves the cursor to it with the same seek used for games.

### Pad turbo filter (v26)

- The pad's turbo switches flicker I and II with a counter clocked by the scans. The OS scans twice per frame, so a turbo button alternates every 1–2 frames and each flicker was a new press: Back climbed several folders and II went through the game screen into Load.
- `turbo` (bank 1 `$B400`, called in place of `lda $2228,y` at `$B06C`) passes presses on at once and reports I / II as released only after 5 frames without them (`TURBO_FRAMES`, about 83 ms). A turbo button therefore behaves like a held one. RUN, SELECT and the D-pad are not filtered, nor are games.
- The filter counts pad scans. A pad with its own turbo clock can still slip through while the firmware is busy changing screens.

### II on a game and historical letter jumping

- The `joy(0)` hook returns the mod's chosen value: 0 = genuine keys, `$FF` = nothing (SELECT is not passed to stock), other value = injected key.
- II alone: call `open(index)`. File size (`$3B68`) non-zero means a file; inject RUN, opening game actions. Directory size 0 follows normal II.
- SELECT (v26): opens the menu. `input_tick` injects I; the test for the root at `$B0BF` (bank 10) goes to `hub10c`, which opens the menu when `INJ` = 1 (a key made by the mod) in any folder. The menu returns through the stock redraw, so folder, page and cursor are kept. Up to v20 SELECT changed the theme. The v9 historical letter-jump behavior used SELECT + direction; it was removed in v11 in favor of global search.
- The former letter-jump algorithm used the stock case-insensitive ordering (folders first, then files; total `$3A62`): binary search via `open()` for folder/file boundary, then boundary of next/previous letter in that group. The same seek routine as favorites compared current page/index (`sp+$10` inside `joy`) to the target, injecting directional keys.
- Banner, icon, help-line and palette data sit in bank 15 (`$1000+`), accessed through MPR3 (`$7000+`).

### Themes and banners in `RGPOA.DAT`

- Header byte 19 = number of themes, bytes 20–23 = theme-table sector relative to file start. Older firmware ignores these bytes.
- Historical table (v10): 32 bytes per theme = nine u16 colors (`SLOTS` order), banner sector (u32, 0 = default), ten-byte name. Later versions reuse the former name field for splash and panel sectors (below).
- Banner: five sectors containing palette (16 colors, palette 6 / CRAM `$60`) and 64 sequential tiles, loaded into VRAM `$1400` (tiles `$140–$17F`). Map need not be stored: BAT row 30 receives `$6140+i`, row 31 `$6160+i`.
- Button-help icons remain in palette 4 / tiles `$100+`; custom banners leave these untouched.
- `theme_set` reads DAT colors and banner (up to six sectors) and redraws banner rows. Each `cls()` calls `banner_rows` to write the current banner.

### Global search

- Bank 15 (`$1800` file offset, mapped at `$6000` through MPR3), called by Menu (`hub_search`).
- On-screen keyboard: 40 keys (A–Z, 0–9, `-'&.`) plus Space / Delete / Search. Up to 16 uppercase characters.
- Breadth-first scan: queue of folder clusters in VRAM `$6000` (up to 1,024 folders), following each directory's FAT chain.
- Long names reconstructed from LFN entries (attr `$0F`, low UTF-16 bytes at positions 1,3,5,7,9,14,…,30); otherwise 8.3.
- Only `.PCE`/`.SGX`; case-insensitive substring comparison.
- Results in VRAM `$6800` (20 words each: directory cluster, file cluster and 32 filename characters), up to 64.
- Selecting a result fills `GDIR`/`GFILE` and follows the favorites navigation path. No SD writes.

### Loading progress bar

- Stock programs game flash using a routine first copied to RAM (`$2B8E`, 256 bytes including ID), because flash cannot be read during programming. Called once per game (`$FD54`), number of 8 KB banks in X:A.
- The mod replaces `$FD54` with `ld_hook` (bank 0), calling `prog_setup` (bank 13): copies a reconstructed routine derived from the stock code (`tools/loader_asm.py`), removes redundant instructions (`tax/cla/txa`, `cla`, `cmp #$00/#$01` after `and`, `clc/adc #1` → `inc a`) and adds progress per bank. Calculates banks per bar block (up to 26 blocks), draws empty frame (tiles `$1C0/$1C1`, active palette 7) at BAT row 18, leaves VDC on the starting address with register 2 selected.
- Each full block is just `st1`/`st2` (direct VDC writes advancing automatically). No flash reads during programming.
- The upstream `test_v12.py` compares flash writes against the previous OS without the bar. The new synthetic tests also compare normal and selectively modified payloads.

### ROM cheats (development fork)

- The runtime ROM-cheat menu is in bank 4, mapped in MPR3 at `$6100` only during browsing/preparation. It reuses the active themed banner, existing `prt` renderer, file/folder/cursor palettes, `>` marker and the same game-name layout/footer as other menus. The cover panel is hidden to keep the 32-column list unobstructed. System text follows the English/Portuguese selector; group names come from external data.
- Standalone root `CHEATS.DAT` is optional and separately replaceable. The reader follows FAT chains for both root and the data file, verifies `CHD2`, game count and exact file length, and scans `CHT1` records by case-normalized filename and size. Legacy `CHDB` extension in `RGPOA.DAT` is a fallback if the independent file is absent. No database or game-specific patch table is compiled into the OS.
- Record limit: 1,023 games, four selectable groups per game, up to 16 byte changes per group, one active group per launch. Group records contain sorted flash bank/address, expected and replacement byte. Only unheadered, 8 KiB-aligned ROMs up to 1 MiB are supported by the host packer.
- `verify_all` traverses the selected ROM's FAT chain and verifies all affected original bytes before arming the patch. It saves the selected records at VRAM `$7401` and a transient count/magic at `$7400`. Normal loading clears that marker; rejection returns to the game screen before any game flash writes.
- After `bar_frame` prepares progress (it temporarily uses `$2046`), `cheat_prepare` copies a 60-byte payload helper to `$2040` and up to 80 bytes of patch-table data to `$2080`. It changes only four payload `LDA $E000` reads in the RAM loader to `JSR $2040` on a selected launch. The helper substitutes a replacement only when current flash bank/address and expected byte match; token/CRC reads and flash command sequence are unchanged. The marker is cleared after preparation; the VDC bar pointer is restored. The original 255-byte loading routine remains unchanged in ROM.
- `tools/cheatcatalog.py` imports the external Kyle IPS data and produces a reviewable manifest for local ROMs; `tools/cheatpack.py` compiles direct offsets and fixed-size IPS files into the database and verifies local SHA-256. IPS contains no hash of the patch author's intended original ROM, so reviewing ROM revision is required. The cartridge validates touched bytes, not the entire ROM hash.
- Flash/SPI timing is not proven on real cartridges. The helper introduces extra CPU cycles while a cheat is active. Self-contained emulator tests exercise both formats, fragmented DAT, exact replacement payloads, rejection, cancellation, subsequent clean loads and the normal directory/theme UI. No development firmware release binary is distributed.

See [ROM_CHEATS.md](ROM_CHEATS.md) for the full input format and host build procedure and [catalog guide](../cheats/README.md) for source provenance.

### Build date/time

- At boot, stock OS (`$FF29`) reads four bytes from flash bank `$40`, offset `$F4`, into `$2B8A–$2B8D`. Only About uses the values. On real hardware this bank is cartridge firmware (e.g. 31.07.2012 16:42:54), not OS. **Do not change this routine:** the OS also calls it (bank 5, `$B8A3`) after setting cartridge registers to boot the game, and the flash read is part of the launch sequence. v15 (bank `$00`) and v16 (no read) broke game launching. Since v17 the routine is stock: build date is written to four bytes at bank 12 `$9FF0` (always mapped at `$8000`), and the 22 About reads of `$2B8A–$2B8D` (bank 11) point there. Build verifies `$FF29` matches stock.
- Big-endian format: FAT date (day bits 0–4, month 5–8, year −1980 bits 9–15); time = seconds since midnight / 2. Stock leaves `FF FF FF FF`, displaying 31.15.2235. `build.py` stores the actual build time.

### Per-theme splash

- Theme table: bytes 22–25 = splash sector (u32, 0 = default ROM splash); historical name shortened to six bytes at 26–31, later reused for English splash and theme panel.
- Splash block: sector 0 = 16-color palette (palette 5) and tile-sector count (u16 at byte 32), eight sectors containing full BAT (32×64 words in 16px scroll order), then tiles (up to 512, VRAM `$2000`).
- At startup `splash` immediately calls `dat_init`: partition already mounted, but stock root cluster `$30BD` not yet populated; read it from partition boot sector (`$30A3`, offset `$2C`). Apply saved theme and load its splash if present (roughly 22 sectors).

### Theme-colored loading and erase animation

- Bar tiles use palette 7, filled by `bar_frame` with active theme colors: bar background (CRAM `$32`), screen background (`$02`), folder (`$21`) and cursor (`$01`).
- Before programming, stock erases flash with another RAM routine (`$FB0D`, ID `$04`): issue erase for each bank and poll until chip finishes. Since real progress cannot be measured, mod replaces it (`er_hook` → `prog_erase`) with an animated copy: every 65,536 status polls (approximately 0.15 s), advance one block along the empty bar. VDC writes only, no flash reads.

### Previous/next game

- Bank 12 (`$8200`, `tools/extra_asm.py`), always mapped at `$8000` (MPR4), called directly.
- `game_nav` uses browser locals index (`sp+$0E`), row (`sp+$09`) and page start (`sp+$0B`), plus total items (`$3A62`, max 224).
- Open neighboring item via OS `open()`: if directory (size zero), stay and reopen current item. Otherwise update three locals, file cluster, cover (name hash from `$3A64`), favorite state and screen. Load/Back now refer to new game.

### Languages (upstream v18 and fork v21-dev)

- All stock/mod printed text is in a **string bank** mapped at `$4000` (MPR2): bank 3 Portuguese, bank 14 English, **at identical addresses**. The language is the mapped bank; `lang_cur` uses `tma #$04`, no standalone language RAM variable. Cheat-screen strings in bank 4 select the same language explicitly via `lang_cur`.
- Stock sets MPR2 once during boot (`lda #3` at `$E1F1`, `tam` at `$E1F3`). The fork changes it to bank 14 with a checked patch so English boots with no DAT. Bank 1 functions that change MPR2 restore the saved value.
- Both banks: `$4000–$410F` original English strings; `$4110+` common-address slots sized to the larger translation: stock/mod UI strings, button help (64 bytes) and default splash text rows. Centered strings use common x, with leading spaces in the shorter string.
- Default splash shares tiles across languages (bank 14 after strings and bank 12 `$9000`); bank 15 map is Portuguese, with changed rows copied from active string bank over it.
- `RGPOA.DAT` sector 0 byte 24: upstream 0 Portuguese / 1 English. **Fork migration:** legacy 0 or unknown defaults to English; 1 remains English; 2 means explicitly selected Portuguese. The upstream bit-0 reader also interprets 2 as Portuguese. `dat_init` selects language before applying theme; `dat_save_lang` checks header and updates only the selected low byte. Packer emits 1 by default, preserves explicit 2 with `--keep`.
- Theme table bytes 26–29 = English splash sector (0 = use same splash). File sectors below 65536; old DATs contain name letters in these bytes, so the OS accepts only when both high bytes are zero.

### Theme panel (v19)

- Theme table bytes 30–31 = sector (u16) of a cover-format block (13 sectors: `RGA1` + palette + six 32×64 sprites). English block follows at +13.
- In `art_tick`, if `art_load` fails with C=1, `theme_panel` loads the block through cover routine `al_found`. Values ≥8192 ignored (old DAT names have two letters there, at least `$2020`; file is much smaller than 8192 sectors).
- Sector stored at `PANSEC` (`$205D`), read by `theme_dat`. `theme_next` hides panel and forgets selection to trigger refresh.

### Menu music (upstream v20)

- HuC vsync IRQ provides an unused user hook: bit 4 of `$F5` triggers `jmp [$2208]` each frame on every screen. Mod points `$2208` to `mus_irq` (bank 0 `$FF63`); bit 4 itself is the music-on state.
- Since v29 the tune is *Horizon Overdrive* (`tools/music.py`): six channels, 60 ticks a second, 4400 frames with the loop at 528. Player and data are in bank 3 at `$8A20`, the drum streams in bank 9 at `$7000`. `ORG` = tick, `ORG+3` = Y: 0 main riff, 1 stop, 2 first bar. `mus_irq` maps the banks itself, so the tune also plays while the browser works. Player RAM is `$2CA0-$2D03`.
- `prog_setup` and `prog_erase` call `music_stop` (clears bit 4 and silences all channels) before copying the flash routines. `RGPOA.DAT` byte 26: 1 = disabled, 0 (old DAT default) = enabled. Read at startup and saved by Menu.
- `tools/machine.py` logs PSG writes (`psg_log`); `test_menu.py` checks each frame of the player's output against the song.

### Animated startup screen (v29)

- Player: `tools/splash_asm.py`, bank 2 `$6D00`, called at the start of the still splash. C=1 on return means the still splash is shown. File format: `tools/splash/encode.py`.
- `SPLASH.DAT` holds the first screen, then one packet per frame (tiles, sprites, colours, up to 96 line-by-line scroll changes). It is read as one continuous multi-block transfer, so the file must be in one piece; the FAT chain is checked first. A file copied to the card in one go normally is.
- Bit 1 of `$F5` sends VDC interrupts to the player through `$2202`; it passes the vertical blank on to the OS at `$E222`.
- The vertical blank starts after 224 visible lines. Scroll changes are prepared before it and switched in it.
- Pictures that are only shown briefly (the ship's roll and transformation) are sent to VRAM a few frames before they are needed.
- The VDC shows a new sprite table one frame after it is written, so each packet carries the next frame's sprites.
- RAM `$3100-$38FF` (the still empty file list) is used while it runs and zeroed afterwards.
- To redraw it: `python -m pip install numpy scipy pillow`, then `python tools/splash/encode.py themes/splash/SPLASH.DAT`.

### Saving settings

- All SD writes go through `write_scr` (CMD24). Only `RGPOA.DAT` sectors 0–10 are accepted, and the file is refused if before `$30B5`.
- Caller rereads and verifies sector signature before each write.
- Theme changes only header byte 16; language byte 24; music byte 26.
- Rereads afterwards so the read stream is left open as expected by stock OS.

## `RGPOA.DAT` format

512-byte sectors relative to file start. The standalone cheat database is separate (below).

| Sector | Contents |
|---|---|
| 0 | `RGPOA-DAT-v3` + four zero bytes (16 bytes), theme (byte 16), number of buckets (byte 17, power of 2), version (byte 18), theme count (19), theme table sector (20–23), language (24), music (26), optional legacy cheat extension (32–41) |
| 1–8 / 9–10 | Favorites / recents: `RGPOA-SLOT`, type (`F`/`R`), sector number, four zero bytes; seven 64-byte entries: directory cluster u32 (0 = empty), sequence u16, file cluster u32, name[54] |
| 11–10+nb | Buckets: 64 entries of eight bytes `hashA u16, hashB u16, sector u32` (sector 0 = end) |
| Remaining | Cover artwork, themes/banners/splashes/panels; each cover 13 sectors: `RGA1`, four reserved bytes, sixteen u16 VCE colors (`GGGRRRBBB`), 6,144 bytes of sprite patterns (six 32×64 sprites, 16×16 cells with four planes) |

## Standalone `CHEATS.DAT` format

512-byte sectors. Header sector: bytes 0–3 `CHD2`, bytes 4–5 little-endian u16 number of game records (1–1023), remainder reserved. Exact file length = `(count + 1) * 512`. Game records start at sector 1. Legacy extension: RGPOA sector 0 byte 32 `CHDB`, followed by start-sector u32 and count u16; same records appended to DAT.

| Game record offset | Contents |
|---|---|
| 0–3 | `CHT1` |
| 4–7 | ROM byte size, u32 little-endian |
| 8 | Number of groups (1–4) |
| 9–11 | Reserved |
| 12–63 | Canonical uppercase ASCII filename, NUL-padded (52 bytes) |
| 64–511 | Four 112-byte group slots |

Group: 24-byte NUL-padded label; count byte (1–16); seven reserved bytes; sixteen five-byte records sorted by file offset: u8 flash bank (`$40+offset/8192`), u16 CPU address (`$6000+offset%8192`), expected byte, replacement byte. No scores, ROM images, author code or cheat data embedded in firmware. File is read-only at runtime, even when fragmented.

## Tools

| File | Purpose |
|---|---|
| `tools/build.py` | Produces `out/TOS.PCE` from stock (download and MD5 check); patches verify original bytes |
| `tools/asm.py`, `tools/huc6280.py` | Custom HuC6280 assembler and disassembler |
| `tools/cart_asm.py` | Bank 13 code |
| `tools/art.py` | Banner, button icons, help, splash (original art) |
| `tools/splash_asm.py`, `tools/splash/` | Animated startup screen: player, and the scripts that draw and pack it |
| `tools/scrape.py`, `tools/artconv.py`, `tools/artpack.py` | Cover scraper, 96×128/15-color conversion, RGPOA.DAT generator |
| `tools/machine.py`, `tools/cpu.py` | Headless emulator (HuC6280, VDC/VCE, sprites, joypad, SD/SPI over card image; writes go to in-memory overlay). When OS waits in vsync loop (`$FAA5`, A equals counter `$2241`), emulator advances to end of scanline and accumulates iterations in `$2743`; same display, ~8× faster tests. `fast_idle = False` disables. |
| `tools/fatinject.py` | Inject files into emulated SD root (memory only) |
| `tools/test_mod.py`, `tools/test_v*.py`, `tools/screenshots.py` | Historical tests/captures, require local SD-card fixture |
| `tools/cheat_asm.py` | Bank 4 cheat file lookup, menu, validation and RAM overlay helper |
| `tools/cheatcatalog.py`, `tools/cheatpack.py` | External catalog import, local ROM binding and binary database builder |
| `tools/test_cheats.py`, `tools/cheat_screenshots.py` | Self-contained synthetic regression tests and English themed UI screenshots |
