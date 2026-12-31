"""The startup screens, still and animated: about 30 seconds, and any button ends them without acting on the next screen."""
import unittest
from test_cheats import ROOT, Machine, base_dat, fixture_card, inject, make_rom
from test_folders import nest


def boot():
    sd = fixture_card()
    inject(sd, b'GAME    PCE', make_rom()); nest(sd, b'GAMES      ', [b'GAME    PCE'])
    m = Machine((ROOT / 'out/TOS.PCE').read_bytes(), sd); m.skip_splash = False
    while not m.splash_visible(): m.run_frames(1)
    return m


class Splash(unittest.TestCase):
    def test_times_out_after_30_seconds(self):
        m = boot(); start = m.frame
        while m.splash_visible() and m.frame < start + 2000: m.run_frames(1)
        self.assertAlmostEqual(m.frame - start, 1800, delta=30)
        m.run_frames(200); self.assertIn('GAMES', m.text(rows=28))

    def test_button_ends_it_and_does_nothing_else(self):
        m = boot(); m.run_frames(300); self.assertTrue(m.splash_visible())
        snap = m.snapshot()
        quiet = None
        for button in ('UP', 'I', 'II', 'SEL', 'RUN'):
            for how in ('tap', 'hold', 'turbo'):
                with self.subTest(button=button, how=how):
                    m = Machine.restore(snap)
                    if how == 'turbo':
                        for _ in range(8): m.press(button, 2, 2)
                    else: m.press(button, 3 if how == 'tap' else 40, 5)
                    self.assertFalse(m.splash_visible())
                    m.run_frames(150)
                    text = m.text(rows=28)
                    if quiet is None: quiet = text; self.assertIn('GAMES', text)
                    self.assertEqual(text, quiet)


SPLASH = (ROOT / 'themes/splash/SPLASH.DAT').read_bytes()
SHOWN = 0x181c                 # frames shown so far (RAM $381c, see splash_asm.py)
shown = lambda m: m.ram[SHOWN] | m.ram[SHOWN + 1] << 8


def animated(data=SPLASH, music=False, spoil=None):
    sd = fixture_card()
    inject(sd, b'GAME    PCE', make_rom()); nest(sd, b'GAMES      ', [b'GAME    PCE'])
    dat = bytearray(base_dat()); dat[26] = 0 if music else 1
    inject(sd, b'RGPOA   DAT', bytes(dat)); lba = inject(sd, b'SPLASH  DAT', data)
    if spoil: spoil(sd, lba)
    m = Machine((ROOT / 'out/TOS.PCE').read_bytes(), sd); m.skip_splash = False; m.psg_log = []
    return m


def until(m, frames, limit=2200):
    while shown(m) < frames and m.frame < limit: m.run_frames(1)


class Animated(unittest.TestCase):
    def after(self, m):
        m.run_frames(150); return m.text(rows=28)

    def reference(self):
        m = animated(b'damaged' * 100)
        while not m.splash_visible(): m.run_frames(1)
        m.run_frames(20); m.press('I'); return self.after(m), m

    def test_any_button_at_any_moment(self):
        text, ref = self.reference(); self.assertIn('GAMES', text)
        for at, button, frames in ((0, 'I', 4), (1, 'RUN', 4), (40, 'SEL', 40), (120, 'LEFT', 3), (300, 'II', 4)):
            with self.subTest(at=at, button=button):
                m = animated()
                if at: until(m, at)
                else: m.run_frames(15)              # the first screen is still loading
                m.press(button, frames, 6)
                self.assertEqual(self.after(m), text)          # and the press does nothing else
                self.assertEqual(m.ram[0x1100:0x1900], ref.ram[0x1100:0x1900])   # RAM handed back
                self.assertEqual(m.vram[0x800:0x1000], ref.vram[0x800:0x1000])   # font
                self.assertEqual((m.ram[0xf3], m.ram[0xf5]), (ref.ram[0xf3], ref.ram[0xf5]))

    def test_keeps_time_and_ends_by_itself(self):
        """A shortened file: every frame on time through the busiest part, then on to the browser."""
        text, _ = self.reference()
        m = animated(SPLASH[:10] + (600).to_bytes(2, 'little') + SPLASH[12:])
        until(m, 1); start = m.frame
        while shown(m):
            self.assertLessEqual(m.frame - start - shown(m), 0); m.run_frames(1)
        self.assertAlmostEqual(m.frame - start, 600, delta=2)
        self.assertEqual(self.after(m), text)

    def test_skipping_the_opening_jumps_to_the_riff(self):
        import music
        m = animated(music=True); until(m, 60); m.press('I')
        self.assertTrue(m.ram[0xf5] & 0x10)
        m.run_frames(5); m.psg_log.clear(); m.run_frames(60)
        self.assertGreater(sum(r == 4 and v & 0x80 and v & 31 > 20 for _, r, v in m.psg_log), 100)

    def test_found_in_the_xdp_folder(self):
        m = animated(spoil=lambda sd, lba: nest(sd, b'XDP        ', [b'SPLASH  DAT', b'RGPOA   DAT']))
        until(m, 30, 200); self.assertEqual(shown(m), 30)

    def test_music_off_is_silent(self):
        m = animated(); until(m, 200)
        self.assertFalse([v for _, r, v in m.psg_log if r == 4 and v & 0x80 and v & 31])

    def test_still_screen_when_the_file_is_in_pieces(self):
        def spoil(sd, lba):                         # its 41st cluster continues somewhere else
            first = (lba - (1 + 32 + 2 * 600)) // 8 + 2; sector, entry = divmod(first + 40, 128)
            for fat in (33, 633):
                b = bytearray(sd.block(fat + sector)); b[entry*4:entry*4+4] = (first + 60).to_bytes(4, 'little')
                sd.overlay[fat + sector] = bytes(b)
        m = animated(spoil=spoil); m.run_frames(60)
        self.assertTrue(m.splash_visible()); self.assertEqual(shown(m), 0)


if __name__ == '__main__':
    unittest.main()
