"""Prepare everything the SD card needs, from your own ROMs, in one go.

usage: python tools/make_card.py ROM_FOLDER [--out card] [--no-covers] [--keep OLD_RGPOA.DAT]

Makes a new folder with
  TOS.PCE           the firmware (built from Krikzz's OS, which is downloaded and checked)
  XDP/CHEATS.DAT    cheats for the ROMs you have
  XDP/SPLASH.DAT    the animated startup screen
  XDP/RGPOA.DAT     cover artwork, settings and favourites
  report.txt        what was matched and what was not
Your ROMs are only read. Nothing is written to an SD card: you copy the result yourself.
Cheats are matched by the ROM's contents (SHA-256), so the file names do not matter, but build
again after renaming a ROM: the cartridge finds cheats and covers by file name.
"""
import argparse, hashlib, json, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from cheatpack import compile_database, compile_game

DATABASE = ROOT / 'cheats' / 'xdp-cheats.json'


def find_roms(folder):
    return sorted(p for p in folder.rglob('*') if p.is_file() and p.suffix.lower() in ('.pce', '.sgx')
                  and p.name.upper() != 'TOS.PCE')


def match_cheats(folder, roms, database):
    """-> (manifest for the ROMs found, [reason a ROM has no cheats])"""
    known = {g['sha256'].lower(): g for g in database['games']}
    games, notes, seen = [], [], {}
    for p in roms:
        rel, data = str(p.relative_to(folder)), p.read_bytes()
        if len(data) % 8192 == 512:
            old = hashlib.sha256(data[512:]).hexdigest() in known
            notes.append('%s: has a 512-byte copier header%s' % (rel, '; remove it to use the cheats' if old else ''))
            continue
        game = known.get(hashlib.sha256(data).hexdigest())
        if not game:
            notes.append('%s: no cheats for this exact ROM' % rel); continue
        key = (p.name.upper(), len(data))
        if key in seen:
            if seen[key] != game['sha256']: notes.append('%s: another ROM has the same name and size' % rel)
            continue
        game = dict(game, rom=rel)
        try: compile_game(game, folder, folder, allow_unverified=True)
        except ValueError as e: notes.append('%s: %s' % (rel, e)); continue
        seen[key] = game['sha256']; games.append(game)
    return {'games': games}, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('roms', type=Path, help='folder with your .pce / .sgx files (subfolders are included)')
    ap.add_argument('--out', type=Path, default=Path('card'), help='new folder for the result (default: card)')
    ap.add_argument('--no-covers', action='store_true', help='skip the cover artwork (no downloads except the stock OS)')
    ap.add_argument('--keep', type=Path, help='your current RGPOA.DAT: keeps settings, favourites and recent games')
    a = ap.parse_args(argv)
    if not a.roms.is_dir(): ap.error('no such folder: %s' % a.roms)
    if a.out.exists() and any(a.out.iterdir()): ap.error('%s is not empty; choose a new folder with --out' % a.out)
    if a.keep and not a.keep.is_file(): ap.error('no such file: %s' % a.keep)
    if a.keep and a.no_covers: ap.error('--keep needs the covers; leave out --no-covers')
    if not a.no_covers:
        try: import PIL  # noqa: F401
        except ImportError: ap.error('covers need Pillow: python -m pip install pillow (or use --no-covers)')
    folder = a.roms.resolve(); roms = find_roms(folder)
    if not roms: ap.error('no .pce or .sgx files in %s' % a.roms)
    out = a.out.resolve(); xdp = out / 'XDP'; xdp.mkdir(parents=True, exist_ok=True)

    print('1/3 firmware')
    import build
    with tempfile.TemporaryDirectory() as tmp:       # the build also leaves preview images beside its output
        build.build(str(ROOT / 'stock' / 'tos.pce'), str(Path(tmp) / 'TOS.PCE'))
        (out / 'TOS.PCE').write_bytes((Path(tmp) / 'TOS.PCE').read_bytes())

    (xdp / 'SPLASH.DAT').write_bytes((ROOT / 'themes' / 'splash' / 'SPLASH.DAT').read_bytes())

    print('2/3 cheats: checking %d ROMs' % len(roms))
    manifest, notes = match_cheats(folder, roms, json.loads(DATABASE.read_text(encoding='utf-8')))
    report = ['%s, %d ROMs' % (build.VERSION_STR_EN, len(roms)), '']
    if manifest['games']:
        (xdp / 'CHEATS.DAT').write_bytes(compile_database(manifest, folder, folder, allow_unverified=True))
    cheats = sum(len(g['cheats']) for g in manifest['games'])
    report += ['Cheats: %d games, %d cheats' % (len(manifest['games']), cheats)]
    report += ['  %s: %s' % (g['rom'], ', '.join(c['name'] for c in g['cheats'])) for g in manifest['games']]
    report += ['', 'No cheats: %d' % len(notes)] + ['  ' + n for n in notes]
    print('    %d games, %d cheats' % (len(manifest['games']), cheats))

    print('3/3 covers' + (' skipped' if a.no_covers else ''))
    if not a.no_covers:
        import artpack, scrape
        found = scrape.main([str(folder)]); scrape.download(found)
        artpack.build(None, str(xdp / 'RGPOA.DAT'), keep=str(a.keep) if a.keep else None)
        report += ['', 'No cover: ' + (', '.join(sorted({p.name for p in roms} - set(found))) or 'none')]
    (out / 'report.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')
    print("""
Done: %s
1. Back up your SD card, including its TOS.PCE.
2. Copy TOS.PCE and the XDP folder to the root of the card.
3. Put your ROMs in a folder called Roms on the card, with the same file names as here.
4. On the console, select TOS.PCE and press RUN. Do not switch off during the update.
5. When it has finished, switch the console off and on again. An error message before that is normal.""" % out)


if __name__ == '__main__':
    main()