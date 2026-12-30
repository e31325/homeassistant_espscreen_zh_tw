#!/usr/bin/env python3
"""通用固定韌體（螢幕上選 Wi-Fi 的那一版）的發版工具，一個型號一個韌體。

一次做完：
1. 用 tools/prebuilt.py 編 --board 這個型號（預設 guition，即 Guition ESP32-S3-4848S040）的通用韌體，帶入版號
   TESSERA_BUILD（YYMMDD.N），螢幕會用「Screen build」感測器回報它；
2. 在 --out（預設 local-test/glass/）放三個檔，<型號> 取自 boards.yaml 的 name＋model，例如
   guition-esp32-s3-4848s040：
   - tessera-zh-hant-<型號>-fixed.bin：整片映像，新螢幕用 USB 燒（README 第 2、3 步）；
   - tessera-zh-hant-<型號>-<版號>.ota.bin：Wi-Fi 更新用的映像；
   - <board>.json（例如 guition.json）：版本資訊，Tessera 附加元件依每台螢幕回報的型號讀它，判斷有沒有新版
     （screen_manager/app/glass_screens.py）；
3. --local DIR：再把三個檔複製到 DIR（例如 HA 的 /config/www/tessera-prebuilt/glass），配合附加元件選項
   prebuilt_source 在區網先測；
4. --publish：上傳到 GitHub 固定的 release「glass」（沒有就建立，同名檔覆蓋；各型號的檔名不同，共用這個 release），
   再依 release 裡有哪些 <board>.json 重寫 release 說明的型號清單。附加元件預設從這裡讀。

    python3 zh-hant/glass_release.py 261230.1 --notes "日期改台灣寫法"
    python3 zh-hant/glass_release.py 261230.1 --skip-build --publish
    python3 zh-hant/glass_release.py 261230.1 --board waveshare7 --notes "首版"

其他型號第一次發佈前，先用 USB 燒整片映像實測：螢幕上選 Wi-Fi、附加元件掃描加入，再發一個新版號測 Wi-Fi 更新。

用 quick start 的 venv（.venv-esphome-2026.11.1）執行，它有 ESPHome 2026.11.1。
"""
import argparse
import datetime
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'screen_manager' / 'app'))
import passport  # noqa: E402  護照區的位置與檢查，和附加元件、tools/prebuilt.py 共用
import prebuilt_variants  # noqa: E402  tools/prebuilt.py 能編哪些型號

REPO = 'xangin/homeassistant_espscreen'
TAG = 'glass'
TITLE = '正體中文通用韌體（螢幕上選 Wi-Fi）'


def boards():
    """{board: 它的 boards.json 資料}：能做固定韌體的型號。

    - tools/prebuilt.py 編得出來的（原作者只替「推薦」的螢幕系列做預編韌體，screen_manager/app/prebuilt_variants.py）；
    - 而且同一個型號只賣一種面板（boards.yaml 沒有 choices）：螢幕只回報型號，分不出面板，Wi-Fi 更新會送錯韌體。
    """
    shapes = json.loads((ROOT / 'screen_manager' / 'app' / 'boards.json').read_text(encoding='utf-8'))
    own = {shape['board']: shape for shape in shapes.values() if isinstance(shape, dict) and shape.get('catalog')}
    return {board: own[board] for board in prebuilt_variants.boards(own) if not own[board]['catalog'].get('choices')}


def name_of(shape):
    """廠牌＋型號，例如「Guition ESP32-S3-4848S040」；型號已含廠牌時不重複（reTerminal D1001）。"""
    name, model = shape['catalog'].get('name', ''), shape['catalog'].get('model', '')
    return model if model.lower().startswith(name.lower()) else f'{name} {model}'.strip()


def model_of(shape):
    """檔名用的完整型號，例如 guition-esp32-s3-4848s040：一看就知道這個韌體只適用哪一款螢幕。"""
    return re.sub(r'[^a-z0-9]+', '-', name_of(shape).lower()).strip('-')


def label_of(shape):
    """給人看的型號，例如「Guition ESP32-S3-4848S040（4 吋 480×480）」。"""
    inch = shape['catalog'].get('inch')
    return f"{name_of(shape)}（{f'{inch:g} 吋 ' if inch else ''}{shape.get('width')}×{shape.get('height')}）"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def build(board, build_id, work):
    esphome = Path(sys.executable).with_name('esphome')
    env = {**os.environ, 'TESSERA_BUILD': build_id, 'PATH': f'{esphome.parent}{os.pathsep}{os.environ.get("PATH", "")}'}
    subprocess.run([sys.executable, str(ROOT / 'tools' / 'prebuilt.py'), 'build', board, str(work), '--esphome', str(esphome)],
                   check=True, cwd=ROOT, env=env)


def release_notes(known, released):
    """release「glass」的說明：裡面有哪些型號、各自的整片映像檔名。"""
    lines = ['正體中文通用韌體的最新版，**一個型號一個韌體，請下載跟你螢幕型號相同的檔案**。', '',
             '| 螢幕型號 | 新螢幕用 USB 燒錄的檔案 |', '|---|---|']
    for board in released:
        shape = known.get(board)
        if shape:
            lines.append(f'| {label_of(shape)} | `tessera-zh-hant-{model_of(shape)}-fixed.bin` |')
    lines += ['', '已加入的螢幕由 Tessera 附加元件透過 Wi-Fi 更新，不用再接 USB。',
              '`<型號>.json` 是給附加元件看的版本資訊，`*.ota.bin` 是 Wi-Fi 更新用的映像，都不用下載。']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    known = boards()
    parser.add_argument('build', help='版號 YYMMDD.N，例如 261230.1')
    parser.add_argument('--board', default='guition', choices=sorted(known), metavar='BOARD',
                        help='型號代碼（boards.yaml），預設 guition（Guition ESP32-S3-4848S040）；可選：' + '、'.join(sorted(known)))
    parser.add_argument('--notes', default='', help='這版改了什麼（一句話，附加元件會顯示）')
    parser.add_argument('--out', type=Path, default=ROOT / 'local-test' / 'glass')
    parser.add_argument('--work', type=Path, default=ROOT / '.prebuilt' / 'glass')
    parser.add_argument('--skip-build', action='store_true', help='沿用 --work 裡上次編好的檔')
    parser.add_argument('--local', type=Path, help='另外複製到這個資料夾（區網測試）')
    parser.add_argument('--publish', action='store_true', help=f'上傳到 GitHub {REPO} 的 release「{TAG}」')
    args = parser.parse_args()
    if not re.fullmatch(r'[0-9]{6}\.[0-9]{1,3}', args.build):
        sys.exit('版號要像 261230.1')
    board, shape = args.board, known[args.board]
    model = model_of(shape)
    factory_name = f'tessera-zh-hant-{model}-fixed.bin'

    if not args.skip_build:
        build(board, args.build, args.work)
    made = json.loads((args.work / f'{board}.json').read_text())
    if made.get('build') != args.build:
        sys.exit(f'{args.work} 裡是版號 {made.get("build")!r} 的 {board} 韌體，不是 {args.build}')
    factory = gzip.decompress((args.work / f'{board}.bin.gz').read_bytes())
    try:
        passport.room(factory)
    except ValueError as error:
        sys.exit(f'整片映像不能當通用韌體發佈（護照區要空著）：{error}')
    ota = (args.work / f'{board}.ota.bin').read_bytes()

    args.out.mkdir(parents=True, exist_ok=True)
    ota_name = f'tessera-zh-hant-{model}-{args.build}.ota.bin'
    (args.out / factory_name).write_bytes(factory)
    (args.out / ota_name).write_bytes(ota)
    manifest = {
        'format': 1, 'board': board, 'model': label_of(shape), 'build': args.build, 'firmware': made.get('firmware'),
        'esphome': made.get('esphome'), 'notes': args.notes, 'released': datetime.date.today().isoformat(),
        'factory': {'file': factory_name, 'size': len(factory), 'sha256': sha256(factory)},
        'ota': {'file': ota_name, 'size': len(ota), 'sha256': sha256(ota)},
    }
    (args.out / f'{board}.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    files = [args.out / f'{board}.json', args.out / factory_name, args.out / ota_name]
    print(f'{label_of(shape)} 版號 {args.build}：整片 {len(factory):,} bytes、OTA {len(ota):,} bytes → {args.out}')

    if args.local:
        args.local.mkdir(parents=True, exist_ok=True)
        for file in files:
            shutil.copyfile(file, args.local / file.name)
        print(f'已複製到 {args.local}')

    if args.publish:
        if subprocess.run(['gh', 'release', 'view', TAG, '-R', REPO], capture_output=True).returncode != 0:
            subprocess.run(['gh', 'release', 'create', TAG, '-R', REPO, '--target', 'zh-hant', '--title', TITLE,
                            '--notes', release_notes(known, [board])], check=True)
        # The manifest last: a screen is told of a build only once its files are there.
        for file in files[1:] + files[:1]:
            subprocess.run(['gh', 'release', 'upload', TAG, str(file), '-R', REPO, '--clobber'], check=True)
        # 說明裡的型號清單跟著 release 裡實際有的 <board>.json 走。
        names = subprocess.run(['gh', 'release', 'view', TAG, '-R', REPO, '--json', 'assets', '-q', '.assets[].name'],
                               check=True, capture_output=True, text=True).stdout.split()
        released = sorted({name[:-5] for name in names if name.endswith('.json') and name[:-5] in known},
                          key=lambda key: (known[key]['catalog'].get('order', 999), key))
        subprocess.run(['gh', 'release', 'edit', TAG, '-R', REPO, '--title', TITLE, '--notes', release_notes(known, released)],
                       check=True)
        print(f'已上傳到 https://github.com/{REPO}/releases/tag/{TAG}（型號：{"、".join(released)}）')


if __name__ == '__main__':
    main()
