# Character lists for a screen in Chinese

tools/han_glyphs.py reads these lists (docs/TRANSLATING.md, "Chinese"):

| File | What | Source |
|---|---|---|
| `jf7000.txt` | justfont's jf7000, about 7000 Traditional Chinese characters in daily use, with punctuation and full-width forms | justfont, github.com/justfont/jf7000 (its own licence applies to the list) |
| `jf3500.txt` | 3500 common characters in Traditional forms, in pinyin order | the owner's ESPHome workspace (shared/fonts/jf3500_char.yaml) |
| `names.txt` | the friendly names of Home Assistant's entities, one a line | `tools/han_glyphs.py --from-ha` (not in Git until written) |
| `extra.txt` | any character to add by hand | by hand (optional) |

The font is Noto Sans TC Medium (github.com/notofonts/noto-cjk, Sans/SubsetOTF/TC), SIL Open Font License 1.1
(fonts/NotoSansTC-OFL.txt), cut to the characters of these lists in fonts/NotoSansTC-Medium-han.otf.
