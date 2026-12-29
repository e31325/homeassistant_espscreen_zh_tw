"""Chinese on a screen built in zh-Hant (docs/TRANSLATING.md, "Chinese"; tools/han_glyphs.py).

- The full list in packages/core.yaml (SCRIPT_GLYPHS_HAN) is the app's drawn_text.SCRIPT_GLYPHS['han'], so the app
  sends a Chinese screen what its fonts carry; the common list sits in the full one.
- No character of them is one of Roboto's (drawn_text.GLYPHS), which ESPHome would refuse as a glyph twice.
- Two Chinese fonts of the Noto Sans TC cut (han_small, han_large) hold HAN_SMALL and HAN_LARGE, which only a screen in
  Chinese fills; the five text fonts stay Roboto and reach them as their fallback at boot (text_icons::bind_through).
- The app keeps the Chinese of a name for a screen in zh-Hant (clean_text, drawn_text.words) and drops it for any other.
- Every character of the zh-Hant screen texts is in the common list (both Chinese fonts), and the cut font has every character of the
  full list.
"""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'screen_manager/app'))
import profiles  # noqa: E402
import drawn_text  # noqa: E402

CORE = (ROOT / 'packages/core.yaml').read_text(encoding='utf-8')
TEXT_FONTS = ('headline', 'watch_value', 'label', 'sublabel', 'sublabel_big')


def core_list(name):
    return re.search(r'(?m)^  ' + name + r': "([^"]*)"', CORE).group(1)


class HanLetters(unittest.TestCase):
    def test_the_app_and_the_firmware_name_the_same_characters(self):
        full = core_list('SCRIPT_GLYPHS_HAN')
        self.assertEqual(set(full), set(drawn_text.SCRIPT_GLYPHS['han']))
        self.assertEqual(len(full), len(set(full)), 'a character twice')

    def test_each_list_holds_the_smaller_one(self):
        self.assertLessEqual(set(core_list('SCRIPT_GLYPHS_HAN_COMMON')), set(core_list('SCRIPT_GLYPHS_HAN')))

    def test_no_character_is_one_of_robotos(self):
        self.assertFalse(set(core_list('SCRIPT_GLYPHS_HAN')) & drawn_text.GLYPHS)

    def test_the_interface_is_in_the_interface_list(self):
        texts = json.loads((ROOT / 'screen_manager/translations/zh-Hant.json').read_text(encoding='utf-8'))['screen']
        flat = json.dumps(texts, ensure_ascii=False)
        wanted = {c for c in re.sub(r'\{[a-z_]+\}', '', flat) if ord(c) > 0x2000} - drawn_text.GLYPHS
        self.assertEqual(wanted - set(core_list('SCRIPT_GLYPHS_HAN_COMMON')), set())

    def test_two_chinese_fonts_and_the_text_fonts_fall_back_to_them(self):
        for font, glyphs in (('han_small', 'HAN_SMALL'), ('han_large', 'HAN_LARGE')):
            start = CORE.index('    id: ' + font + '\n')
            self.assertEqual(CORE[CORE.rindex('  - file:', 0, start):start], '  - file: "${FONT_DIR}/NotoSansTC-Medium-han.otf"\n')
            self.assertIn('glyphs: ["\\u3000", "${' + glyphs + '}"]', CORE[start:start + 200], font)
        small = re.search(r'text_icons::bind_through\(id\(han_small\)[^;]+;', CORE)[0]
        large = re.search(r'text_icons::bind_through\(id\(han_large\)[^;]+;', CORE)[0]
        for font in ('label', 'sublabel', 'sublabel_big'):
            self.assertIn('id(' + font + ')', small)
        for font in ('headline', 'watch_value'):
            self.assertIn('id(' + font + ')', large)
        # After bind(), which hangs the icons: bind_through puts the Chinese in front of them.
        self.assertLess(CORE.index('text_icons::bind('), CORE.index('text_icons::bind_through('))
        for font in TEXT_FONTS:
            start = CORE.index('    id: ' + font + '\n')
            self.assertNotIn('NotoSansTC', CORE[start:CORE.index('\n  - file:', start)], font)

    def test_only_a_screen_in_chinese_carries_them(self):
        expression = re.search(r"(?m)^  HAN_GLYPHS: '(.*)'$", CORE).group(1)
        for language, carried in (('en', ''), ('ru', ''), ('zh-Hant', 'X'), ('zh-Hans', 'X')):
            with self.subTest(language=language):
                self.assertEqual(profiles.resolve(expression, {'LANGUAGE': language, 'SCRIPT_GLYPHS_HAN': 'X',
                                                               'HAN_ALWAYS': '0'}), carried)

    def test_the_prebuilt_firmware_carries_them_for_every_language(self):
        # One quick-start firmware serves every language (tools/prebuilt.py sets HAN_ALWAYS), so a screen in
        # English still draws the Chinese of a device's name.
        expression = re.search(r"(?m)^  HAN_GLYPHS: '(.*)'$", CORE).group(1)
        self.assertEqual(profiles.resolve(expression, {'LANGUAGE': 'en', 'SCRIPT_GLYPHS_HAN': 'X',
                                                       'HAN_ALWAYS': '1'}), 'X')
        self.assertIn('  HAN_ALWAYS: "0"\n', CORE)
        self.assertIn('HAN_ALWAYS: "1"', (ROOT / 'tools/prebuilt.py').read_text(encoding='utf-8'))

    def test_a_chinese_screen_keeps_the_chinese_of_a_name(self):
        import header_bar
        import i18n
        try:
            i18n.SCREEN.set({'language': 'zh-Hant', 'legacy': False})
            self.assertEqual(i18n.screen_script(), 'han')
            self.assertEqual(header_bar.clean_text('客廳 吊燈 2'), '客廳 吊燈 2')
            i18n.SCREEN.set({'language': 'en', 'legacy': False})
            self.assertEqual(header_bar.clean_text('客廳 Lamp'), 'Lamp')
        finally:
            i18n.SCREEN.set(None)

    def test_the_cut_font_has_every_character(self):
        try:
            from fontTools.ttLib import TTFont
        except ImportError:
            self.skipTest('fontTools is missing')
        have = set(chr(c) for c in TTFont(ROOT / 'fonts/NotoSansTC-Medium-han.otf', lazy=True).getBestCmap())
        self.assertEqual(set(core_list('SCRIPT_GLYPHS_HAN')) - have, set())


if __name__ == '__main__':
    unittest.main()
