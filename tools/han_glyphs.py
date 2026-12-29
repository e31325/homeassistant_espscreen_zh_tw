#!/usr/bin/env python3
"""The Chinese characters (Traditional) a screen built in zh-Hant carries, and the font they come from.

A screen's text fonts are Roboto, which has no Chinese. A screen whose LANGUAGE is zh-* draws its Chinese from
Noto Sans TC (OFL, fonts/NotoSansTC-OFL.txt), an `extras` entry of each text font in packages/core.yaml. Which
characters, in one place:

- the interface: every character of the `screen` and `addon.screen` texts in screen_manager/translations/zh-Hant.json;
- common punctuation of Chinese text;
- the common characters: fonts/han/jf3500.txt (3500 common characters) and fonts/han/jf7000.txt (justfont's jf7000,
  about 7000 characters in daily use; fonts/han/README.md);
- Home Assistant's names: fonts/han/names.txt, one text a line, filled by `--from-ha` from the friendly names of
  every entity (HA_URL and HA_TOKEN in the environment); and fonts/han/extra.txt, anything else by hand.

It writes, from those:

- in packages/core.yaml: SCRIPT_GLYPHS_HAN (all of them) and SCRIPT_GLYPHS_HAN_COMMON (the interface and punctuation,
  3500 common characters and the names);
- the same full set as SCRIPT_GLYPHS['han'] in screen_manager/app/drawn_text.py, so the app sends a zh-Hant screen
  the Chinese of names, titles and songs instead of leaving it out;
- fonts/NotoSansTC-Medium-han.otf: Noto Sans TC Medium cut to those characters (fontTools' pyftsubset), from the
  whole font given with --source (github.com/notofonts/noto-cjk, Sans/SubsetOTF/TC/NotoSansTC-Medium.otf).

A character that Roboto's lists already have (ASCII, the European letters, the hearts) is left out: ESPHome refuses a
glyph twice in one font. So is one that Noto Sans TC lacks.

    python3 tools/han_glyphs.py --source ~/Downloads/NotoSansTC-Medium.otf
    HA_URL=http://homeassistant.local:8123 HA_TOKEN=... python3 tools/han_glyphs.py --from-ha --source ...
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'packages' / 'core.yaml'
DRAWN = ROOT / 'screen_manager' / 'app' / 'drawn_text.py'
ZH = ROOT / 'screen_manager' / 'translations' / 'zh-Hant.json'
HAN = ROOT / 'fonts' / 'han'
FONT = ROOT / 'fonts' / 'NotoSansTC-Medium-han.otf'

PUNCTUATION = '，。、：；？！「」『』（）《》〈〉【】〔〕～．％＋－／＝＜＞＠＃＄＆＊｜０１２３４５６７８９℃'


def latin():
    """The characters Roboto's lists carry (drawn_text.GLYPHS)."""
    import ast
    for node in ast.parse(DRAWN.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == 'GLYPHS':
            return set(ast.literal_eval(node.value.args[0]))
    raise SystemExit('drawn_text.GLYPHS not found')


def strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, str):
        yield value


def interface():
    texts = json.loads(ZH.read_text(encoding='utf-8'))
    # The screen's own texts, and the app's that it sends to a screen (addon.screen: tile names, states, the saver).
    text = ''.join(strings(texts.get('screen', {}))) + ''.join(strings(texts.get('addon', {}).get('screen', {})))
    return set(re.sub(r'\{[a-z_]+\}', '', text))


def file_chars(path):
    return set(path.read_text(encoding='utf-8')) if path.exists() else set()


def from_ha():
    url, token = os.environ.get('HA_URL', '').rstrip('/'), os.environ.get('HA_TOKEN', '')
    if not url or not token:
        raise SystemExit('--from-ha needs HA_URL and HA_TOKEN')
    request = urllib.request.Request(url + '/api/states', headers={'Authorization': 'Bearer ' + token})
    with urllib.request.urlopen(request, timeout=30) as answer:
        states = json.load(answer)
    names = sorted({str(s.get('attributes', {}).get('friendly_name') or '') for s in states} - {''})
    (HAN / 'names.txt').write_text('\n'.join(names) + '\n', encoding='utf-8')
    print(f'names.txt: {len(names)} names from Home Assistant')


def cmap(source):
    from fontTools.ttLib import TTFont
    return set(chr(code) for code in TTFont(source, lazy=True).getBestCmap())


def keep(chars, drop, have):
    return ''.join(sorted(c for c in chars if c not in drop and c in have and c.isprintable() and not c.isspace()))


def replace_line(text, name, value):
    line = f'  {name}: "{value}"'
    pattern = re.compile(r'(?m)^  ' + name + r': "[^"]*"$')
    if pattern.search(text):
        return pattern.sub(lambda _: line, text, count=1)
    anchor = re.search(r'(?m)^  SCRIPT_GLYPHS_CYRILLIC: "[^"]*"$', text)
    return text[:anchor.end()] + '\n' + line + text[anchor.end():]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--source', required=True, help='the whole NotoSansTC-Medium.otf')
    parser.add_argument('--from-ha', action='store_true', help='collect the friendly names of Home Assistant first')
    args = parser.parse_args()
    if args.from_ha:
        from_ha()
    have = cmap(args.source)
    drop = latin() | set('♡♥❤')
    ui = keep(interface() | set(PUNCTUATION), drop, have)
    own = file_chars(HAN / 'names.txt') | file_chars(HAN / 'extra.txt')
    common = keep(set(ui) | file_chars(HAN / 'jf3500.txt') | own, drop, have)
    full = keep(set(common) | file_chars(HAN / 'jf7000.txt'), drop, have)
    lacking = (file_chars(HAN / 'names.txt') | file_chars(HAN / 'extra.txt') | interface()) - drop - have - set('\n')
    if lacking:
        print('Noto Sans TC lacks:', ''.join(sorted(lacking)))

    core = CORE.read_text(encoding='utf-8')
    core = re.sub(r'(?m)^  SCRIPT_GLYPHS_HAN_UI: "[^"]*"\n', '', core)  # an older list of this tool's
    core = replace_line(core, 'SCRIPT_GLYPHS_HAN_COMMON', common)
    core = replace_line(core, 'SCRIPT_GLYPHS_HAN', full)
    CORE.write_text(core, encoding='utf-8')

    drawn = DRAWN.read_text(encoding='utf-8')
    drawn = re.sub(r"(?ms)^SCRIPT_GLYPHS = \{.*?\)\}$", lambda _: (
        "SCRIPT_GLYPHS = {'cyrillic': frozenset('АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдежзийклмнопрстуфхцчшщъыьэюяЁё№'),\n"
        f"                 'han': frozenset('{full}')}}"), drawn, count=1)
    DRAWN.write_text(drawn, encoding='utf-8')

    from fontTools import subset
    options = subset.Options()
    options.layout_features = []
    options.name_IDs = ['*']
    options.notdef_outline = True
    font = subset.load_font(args.source, options)
    cutter = subset.Subsetter(options)
    cutter.populate(text=full + '\u3000')  # the one glyph of a Chinese font on a screen in another language
    cutter.subset(font)
    subset.save_font(font, str(FONT), options)
    print(f'{len(ui)} interface characters, {len(common)} common, {len(full)} in all; {FONT.name} {FONT.stat().st_size // 1024} KB')
    return 0


if __name__ == '__main__':
    sys.exit(main())
