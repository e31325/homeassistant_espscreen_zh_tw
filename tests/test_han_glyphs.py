"""Chinese on a screen built in zh-Hant (docs/TRANSLATING.md, "Chinese"; tools/han_glyphs.py).

- The full list in packages/core.yaml (SCRIPT_GLYPHS_HAN) is the app's drawn_text.SCRIPT_GLYPHS['han'], so the app
  sends a Chinese screen what its fonts carry; the interface list sits in the common one, the common one in the full one.
- No character of them is one of Roboto's (drawn_text.GLYPHS), which ESPHome would refuse as a glyph twice.
- Each of the five text fonts takes its HAN_<FONT> from the Noto Sans TC cut, and only a screen in Chinese gets any.
- Every character of the zh-Hant screen texts is in the interface list, and the cut font has every character of the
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
        ui, common, full = (set(core_list(n)) for n in ('SCRIPT_GLYPHS_HAN_UI', 'SCRIPT_GLYPHS_HAN_COMMON',
                                                        'SCRIPT_GLYPHS_HAN'))
        self.assertLessEqual(ui, common)
        self.assertLessEqual(common, full)

    def test_no_character_is_one_of_robotos(self):
        self.assertFalse(set(core_list('SCRIPT_GLYPHS_HAN')) & drawn_text.GLYPHS)

    def test_the_interface_is_in_the_interface_list(self):
        texts = json.loads((ROOT / 'screen_manager/translations/zh-Hant.json').read_text(encoding='utf-8'))['screen']
        flat = json.dumps(texts, ensure_ascii=False)
        wanted = {c for c in re.sub(r'\{[a-z_]+\}', '', flat) if ord(c) > 0x2000} - drawn_text.GLYPHS
        self.assertEqual(wanted - set(core_list('SCRIPT_GLYPHS_HAN_UI')), set())

    def test_every_text_font_takes_its_chinese_from_noto_sans_tc(self):
        for font in TEXT_FONTS:
            start = CORE.index('    id: ' + font + '\n')
            block = CORE[start:CORE.index('\n  - file:', start)]
            self.assertIn('      - file: "${FONT_DIR}/NotoSansTC-Medium-han.otf"\n        glyphs: ["${HAN_' + font.upper() + '}"]',
                          block, font)

    def test_only_a_screen_in_chinese_carries_them(self):
        expression = re.search(r"(?m)^  HAN_GLYPHS: '(.*)'$", CORE).group(1)
        for language, carried in (('en', ''), ('ru', ''), ('zh-Hant', 'X'), ('zh-Hans', 'X')):
            with self.subTest(language=language):
                self.assertEqual(profiles.resolve(expression, {'LANGUAGE': language, 'SCRIPT_GLYPHS_HAN': 'X'}),
                                 carried)

    def test_the_cut_font_has_every_character(self):
        try:
            from fontTools.ttLib import TTFont
        except ImportError:
            self.skipTest('fontTools is missing')
        have = set(chr(c) for c in TTFont(ROOT / 'fonts/NotoSansTC-Medium-han.otf', lazy=True).getBestCmap())
        self.assertEqual(set(core_list('SCRIPT_GLYPHS_HAN')) - have, set())


if __name__ == '__main__':
    unittest.main()
