"""v26: SELECT opens the menu from any folder, Back after a jump climbs the real folder path, menu music."""
import struct
import unittest
import music
from machine import Machine
from test_cheats import fixture_card, inject, make_rom
from build import VERSION_STR_EN
from test_folders import ROOT_LBA, art_dat, boot, cheats, folder, nest

SATB = 0x7f00


def entry(sd, lba, name83):
    for s in range(8):
        sec = sd.block(lba + s)
        for i in range(0, 512, 32):
            if sec[i:i+11] == name83:
                return struct.unpack_from('<H', sec, i + 26)[0] | struct.unpack_from('<H', sec, i + 20)[0] << 16
    raise KeyError(name83)


def lba_of(cluster):
    return ROOT_LBA + (cluster - 2) * 8


def link_parent(sd, parent, child):
    """Point child's '..' at its parent folder, as every real card does (0 = the root)."""
    lba = lba_of(child)
    sec = bytearray(sd.block(lba))
    assert sec[32:34] == b'..'
    struct.pack_into('<H', sec, 32 + 20, parent >> 16)
    struct.pack_into('<H', sec, 32 + 26, parent & 0xffff)
    sd.overlay[lba] = bytes(sec)


def name(text):
    return text.encode().ljust(11)


def card(games=3, music_on=False, deep=False):
    """TOS.PCE, XDP and Roms/{A,B,C,D}; C has `games` games. deep: Roms/HACKS/C instead of Roms/C."""
    sd = fixture_card()
    rom = make_rom()
    folder(sd, name('A'), [(b'ALPHA   PCE', rom)])
    folder(sd, name('B'), [(b'BETA    PCE', rom)])
    folder(sd, name('C'), [(b'GAME%04dPCE' % i, rom) for i in range(games)])
    folder(sd, name('D'), [(b'DELTA   PCE', rom)])
    if deep:
        nest(sd, name('HACKS'), [name('C')])
        nest(sd, name('ROMS'), [name('A'), name('B'), name('D'), name('HACKS')], 'Roms')
    else:
        nest(sd, name('ROMS'), [name(x) for x in 'ABCD'], 'Roms')
    roms = entry(sd, ROOT_LBA, name('ROMS'))
    for x in ('A', 'B', 'D', 'HACKS' if deep else 'C'):
        link_parent(sd, roms, entry(sd, lba_of(roms), name(x)))
    if deep:
        hacks = entry(sd, lba_of(roms), name('HACKS'))
        link_parent(sd, hacks, entry(sd, lba_of(hacks), name('C')))
    dat = bytearray(art_dat())
    dat[26] = 0 if music_on else 1
    inject(sd, b'CHEATS  DAT', cheats())
    inject(sd, b'RGPOA   DAT', bytes(dat))
    nest(sd, name('XDP'), [b'CHEATS  DAT', b'RGPOA   DAT'])
    inject(sd, b'TOS     PCE', rom)
    return sd


def selected(m):
    """Name in the bottom bar: the entry under the cursor."""
    return m.text(rows=28).splitlines()[26].split('|')[1].strip()


def titles(m):
    return [t for t in (l.split('|')[1].strip() for l in m.text(rows=28).splitlines()[3:25]) if t]


class Menu(unittest.TestCase):
    def key(self, m, *keys):
        for k in keys:
            m.press(k, 3, 70)

    def assertMenu(self, m):
        t = m.text(rows=28)
        self.assertIn('Favorites', t)
        self.assertIn('Language', t)

    def assertBrowser(self, m, sel):
        t = m.text(rows=28)
        self.assertNotIn('Language', t)
        self.assertIn('Page:', t)
        self.assertEqual(selected(m), sel)

    def open_c(self, m, downs=0):
        self.key(m, 'DOWN', 'DOWN', 'II', *['DOWN'] * downs)

    def test_help_line(self):
        for lang, words in ((1, ('Open', 'Play', 'Back', 'Menu')), (2, ('Abrir', 'Jogar', 'Voltar', 'Menu'))):
            sd = fixture_card()
            dat = bytearray(art_dat()); dat[24] = lang
            inject(sd, b'RGPOA   DAT', bytes(dat))
            row = boot(sd).text(rows=28).splitlines()[0]
            for w in words:
                self.assertIn(w, row)
            if lang == 1:                           # English is centred: equal margins, give or take one cell
                m = boot(sd); st = [m.vram[30 * 64 + x] & 0x7ff for x in range(32)]
                used = [x for x, t in enumerate(st) if t != 0x80]
                self.assertLessEqual(abs(used[0] - (31 - used[-1])), 1, st)

    def test_select_in_folder(self):
        m = boot(card())
        self.assertBrowser(m, 'A')                  # started in Roms
        self.open_c(m, 2)
        self.assertBrowser(m, 'GAME0002PCE')
        before = titles(m)
        for close in ('I', 'SEL', 'I'):             # I or SELECT closes it, again and again
            self.key(m, 'SEL')
            self.assertMenu(m)
            self.key(m, close)
            self.assertBrowser(m, 'GAME0002PCE')
            self.assertEqual(titles(m), before)
        self.key(m, 'UP')
        self.assertBrowser(m, 'GAME0001PCE')
        self.key(m, 'I')                            # the path is intact: Roms, cursor on C, then the root
        self.assertBrowser(m, 'C')
        self.key(m, 'I')
        self.assertIn('XDP', m.text(rows=28))
        self.assertIn('Roms', selected(m))

    def test_select_at_root_and_held(self):
        m = boot(card())
        self.key(m, 'I')
        root = titles(m)
        self.key(m, 'SEL')
        self.assertMenu(m)
        self.key(m, 'SEL')
        self.assertEqual(titles(m), root)
        m.press('SEL', 200, 40)                     # held: opens once, does not flicker
        self.assertMenu(m)
        self.key(m, 'I')
        self.assertEqual(titles(m), root)
        self.key(m, 'I')                            # I at the root still opens it
        self.assertMenu(m)

    def test_select_with_other_buttons(self):
        m = boot(card())
        m.press('SEL+DOWN', 10, 60)                 # only SELECT on its own opens the menu
        self.assertNotIn('Language', m.text(rows=28))
        m.press('SEL', 1, 60)
        self.assertMenu(m)

    def test_select_second_page_and_cover(self):
        sd = card(games=47)
        m = boot(sd)
        self.open_c(m)
        self.key(m, 'RIGHT', 'DOWN')
        self.assertBrowser(m, 'GAME0023PCE')
        before = titles(m)
        self.key(m, 'SEL', 'I')
        self.assertBrowser(m, 'GAME0023PCE')
        self.assertEqual(titles(m), before)

    def test_cover_and_badge_return(self):
        sd = fixture_card()
        folder(sd, name('ROMS'), [(b'TEST    PCE', make_rom())])
        inject(sd, b'CHEATS  DAT', cheats())
        inject(sd, b'RGPOA   DAT', art_dat())
        m = boot(sd, 600)
        for _ in range(2):
            slot = m.vram[SATB + 3] & 15
            self.assertEqual(set(m.vram[0x4000+slot*4096:0x4c00+slot*4096]), {7*257})
            self.assertIn('CHEATS', m.text(rows=2))
            self.key(m, 'SEL')
            self.assertMenu(m)
            self.assertEqual(list(m.vram[SATB:SATB+24]), [0]*24)
            m.press('I', 3, 120)
        self.key(m, 'RUN', 'SEL')                   # on the game screen SELECT is still Cheats
        self.assertIn('Single byte', m.text(rows=28))

    def test_about_and_language_from_folder(self):
        m = boot(card())
        self.open_c(m, 1)
        self.key(m, 'SEL', 'DOWN', 'DOWN', 'DOWN', 'RUN')
        self.assertIn(VERSION_STR_EN, m.text(rows=28))
        self.key(m, 'I')
        self.assertMenu(m)
        self.key(m, 'DOWN', 'RUN', 'I')             # Language: Portuguese
        self.assertEqual(selected(m), 'GAME0001PCE')
        self.assertIn('Voltar', m.text(rows=1))

    def favourite(self, m, downs):
        """From Roms: add game `downs` of C as a favourite, end in B with the cursor on BETA."""
        self.open_c(m, downs)
        self.key(m, 'RUN', 'DOWN', 'RUN', 'I', 'I')
        self.assertBrowser(m, 'C')
        self.key(m, 'UP', 'II')
        self.assertBrowser(m, 'BETA    PCE')

    def test_favourite_then_back(self):
        m = boot(card(games=30))
        self.favourite(m, 5)
        for _ in range(2):                          # the second time from the game's own folder path
            self.key(m, 'SEL', 'RUN')
            m.press('RUN', 3, 300)
            t = m.text(rows=28)
            self.assertIn('Load', t)
            self.assertIn('GAME0005', t)
            self.key(m, 'I')
            self.assertBrowser(m, 'GAME0005PCE')
        m.press('I', 3, 200)
        self.assertBrowser(m, 'C')                  # parent folder, cursor on the folder just left
        self.assertEqual(titles(m), ['A', 'B', 'C', 'D'])
        self.key(m, 'DOWN', 'II')                   # ordinary navigation goes on from here
        self.assertBrowser(m, 'DELTA   PCE')
        m.press('I', 3, 200)
        self.assertBrowser(m, 'D')
        m.press('I', 3, 200)
        self.assertIn('Roms', selected(m))
        self.assertIn('XDP', m.text(rows=28))
        self.key(m, 'I')
        self.assertMenu(m)

    def test_search_deep_then_back(self):
        m = boot(card(games=4, deep=True))
        self.key(m, 'SEL', 'DOWN', 'DOWN', 'RUN')
        self.key(m, 'RIGHT', 'RIGHT', 'RIGHT', 'RIGHT', 'RIGHT', 'RIGHT', 'II')   # G
        m.press('RUN', 3, 300)
        self.assertIn('GAME0003', m.text(rows=28).replace('.PCE', ''))
        self.key(m, 'DOWN', 'DOWN')
        m.press('RUN', 3, 300)
        self.assertIn('Load', m.text(rows=28))
        self.key(m, 'I')
        self.assertBrowser(m, 'GAME0002PCE')
        for want in ('C', 'HACKS', 'Roms'):         # three levels up, each on the right folder
            m.press('I', 3, 200)
            self.assertIn(want, selected(m))

    def test_held_back_after_jump(self):
        m = boot(card(games=30))
        self.favourite(m, 5)
        self.key(m, 'SEL', 'RUN')
        m.press('RUN', 3, 300)
        self.key(m, 'I')
        snap = m.snapshot()
        for frames in (1, 12, 20):                  # taps of any normal length: one folder up
            m = Machine.restore(snap)
            m.press('I', frames, 150)
            self.assertBrowser(m, 'C')
        m.press('I', 90, 60)                        # held: repeats up to the root and opens the menu, as in v25
        self.assertMenu(m)
        snap = m.snapshot()
        for frames in (1, 3, 12, 25):               # one press closes it, and it stays closed
            m = Machine.restore(snap)
            m.press('I', frames, 90)
            self.assertIn('Roms', selected(m))

    def test_game_screen_back_any_length(self):
        m = boot(card())
        self.open_c(m, 1)
        self.key(m, 'RUN')
        by_i = m.snapshot()
        self.key(m, 'DOWN', 'DOWN')                 # the Back line
        by_line = m.snapshot()
        for snap, button in ((by_i, 'I'), (by_line, 'II'), (by_line, 'RUN')):
            for frames in (1, 12, 40):
                m = Machine.restore(snap)
                m.press(button, frames, 60)
                self.assertBrowser(m, 'GAME0001PCE')

    def test_game_in_root(self):
        """A jump to a game in the card root: Back leads to the root listing, then the menu."""
        sd = fixture_card()
        inject(sd, b'RGPOA   DAT', art_dat())
        inject(sd, b'TEST    PCE', make_rom())
        m = boot(sd)
        self.key(m, 'DOWN', 'RUN', 'DOWN', 'RUN', 'I', 'SEL', 'RUN')
        m.press('RUN', 3, 300)
        self.assertIn('Load', m.text(rows=28))
        self.key(m, 'I')
        self.assertBrowser(m, 'TEST    PCE')
        m.press('I', 3, 200)
        m.press('I', 3, 200)
        self.assertMenu(m)


class Turbo(unittest.TestCase):
    """The pad's turbo switches make I / II flicker; a held turbo button must act like a held button."""

    def turbo(self, m, bit, on, off, frames, then=100):
        if on == 'scan':                            # the pad: a counter clocked by each scan (CLR), two per frame
            count, real = [0], m.io_write
            def io_write(a, v):
                if 0x1000 <= a < 0x1400 and v == 3:
                    count[0] += 1
                    m.pad = bit if count[0] // off & 1 else 0
                real(a, v)
            m.io_write = io_write
            m.run_frames(frames)
            m.io_write = real
        else:                                       # a pad with its own clock: on / off frames
            for f in range(frames):
                m.pad = bit if f % (on + off) < on else 0
                m.run_frames(1)
        m.pad = 0
        m.run_frames(then)

    RATES = (('scan', 2), ('scan', 4), ('scan', 8), (1, 1), (2, 2), (1, 2), (4, 4))

    def state(self, m):
        t = m.text(rows=28)
        return 'menu' if 'Language' in t else 'game' if 'Load' in t else selected(m)

    def test_folders(self):
        m = boot(card(games=3))
        Menu().open_c(m, 1)
        folder_c = m.snapshot()
        m.press('I', 3, 100)
        roms = m.snapshot()
        for on, off in self.RATES:
            for snap, bit, want in ((folder_c, 1, 'C'), (roms, 2, 'GAME0000PCE')):
                for frames in (4, 12, 18):          # one tap = one folder, whatever the switch says
                    m = Machine.restore(snap)
                    self.turbo(m, bit, on, off, frames)
                    self.assertEqual(self.state(m), want, (on, off, frames))

    def test_game_screen_and_menu(self):
        m = boot(card(games=3))
        Menu().open_c(m, 1)
        folder_c = m.snapshot()
        m.press('SEL', 3, 70)
        menu = m.snapshot()
        for on, off in self.RATES:
            m = Machine.restore(folder_c)
            self.turbo(m, 2, on, off, 60)           # opens the game screen, must not go on to Load
            self.assertEqual(self.state(m), 'game', (on, off))
            self.turbo(m, 1, on, off, 12)           # and closes it once
            self.assertEqual(self.state(m), 'GAME0001PCE', (on, off))
            m = Machine.restore(menu)
            self.turbo(m, 1, on, off, 12)
            self.assertEqual(self.state(m), 'GAME0001PCE', (on, off))

    def test_press_is_immediate_and_other_buttons_untouched(self):
        m = boot(card(games=9))
        Menu().open_c(m)
        for want in (1, 2, 3):                      # quick D-pad taps all count
            m.press('DOWN', 2, 2)
        m.run_frames(40)
        self.assertEqual(selected(m), 'GAME0003PCE')
        m.pad = 2
        seen = 0
        for seen in range(1, 6):
            m.run_frames(1)
            if m.ram[0x22d] & 2: break
        self.assertLessEqual(seen, 2)
        m.pad = 0
        for gone in range(1, 12):
            m.run_frames(1)
            if not m.ram[0x228] & 2: break
        self.assertLessEqual(gone, 6)

    def test_repeated_taps(self):
        """Tapping II / I about five times a second still counts every tap."""
        m = boot(card(games=3))
        for _ in range(3):
            m.press('II', 6, 60)
            self.assertEqual(self.state(m), 'ALPHA   PCE')
            m.press('I', 6, 60)
            self.assertEqual(self.state(m), 'A')
        m.press('SEL', 3, 60)
        for _ in range(5):                          # Menu > Music, toggled five times
            m.press('DOWN', 3, 10)
        for _ in range(5):
            m.press('II', 6, 6)
        m.run_frames(60)
        self.assertIn('Music: On', m.text(rows=28))


class Music(unittest.TestCase):
    def test_player_follows_the_song(self):
        """The assembled player gives every note its volume and pitch on its frame: opening, loop and loop again."""
        m = boot(card(), 60); m.mpr[4] = music.BANK; m.cpu.irq_pending = None; cpu = m.cpu
        def call(address):
            cpu.push(0x7f); cpu.push(0xef); cpu.pc = address
            for _ in range(20000):
                if cpu.pc == 0x7ff0: return
                cpu.step()
            self.fail('player did not return')
        want = []                                   # per channel and frame: (volume, period or None)
        for ch in music.channels():
            line = []
            for n, note, inst in ch:
                for f in range(n):
                    if inst is None: line.append((0, None)); continue
                    _, env, shift, vib, bend, noise, gate = inst
                    vol = 0 if gate and f == n - 1 else env[min(f, len(env) - 1)]
                    plain = not noise and (f == 0 and not bend or not (shift or vib or bend))
                    line.append((vol, music.period(note) if plain else None))
            want.append(line)
        cpu.y = 2; call(music.ORG + 3)              # from the first bar
        m.psg_log = []; sel, ctl, per = 0, [0] * 8, [0] * 8
        for f in range(music.END + 400):
            m.psg_log.clear(); call(music.ORG)
            for _, r, v in m.psg_log:
                if r == 0: sel = v & 7
                elif r == 2: per[sel] = per[sel] & 0xf00 | v
                elif r == 3: per[sel] = per[sel] & 0xff | (v & 15) << 8
                elif r == 4: ctl[sel] = v
            at = f if f < music.END else music.LOOP + f - music.END
            for c in range(6):
                vol, period = want[c][at]
                self.assertEqual(ctl[c] & 31 if ctl[c] & 128 else 0, vol, (f, c))
                if vol and period: self.assertEqual(per[c], period, (f, c))

    def test_plays_everywhere(self):
        m = boot(card(music_on=True))
        def sounding():
            m.psg_log = []
            m.run_frames(120)
            return sum(1 for _, r, v in m.psg_log if r == 4 and v & 0x80 and v & 31)
        self.assertGreater(sounding(), 100)
        for k in ('SEL', 'I', 'II', 'RUN'):
            m.press(k, 3, 70)
            self.assertGreater(sounding(), 100, k)


if __name__ == '__main__':
    unittest.main()
