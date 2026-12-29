#!/usr/bin/env python3
"""通用固定韌體（螢幕上選 Wi-Fi 的那一版）的發版工具。

一次做完：
1. 用 tools/prebuilt.py 編 Guition 4848S040 的通用韌體，帶入版號 TESSERA_BUILD（YYMMDD.N），螢幕會用
   「Screen build」感測器回報它；
2. 在 --out（預設 local-test/glass/）放三個檔：
   - tessera-zh-hant-guition-esp32-s3-4848s040-fixed.bin：整片映像，新螢幕用 USB 燒（README 第 2、3 步）；
   - tessera-zh-hant-guition-esp32-s3-4848s040-<版號>.ota.bin：Wi-Fi 更新用的映像；
   - guition.json：版本資訊，Tessera 附加元件讀它判斷有沒有新版（screen_manager/app/glass_screens.py）；
3. --local DIR：再把三個檔複製到 DIR（例如 HA 的 /config/www/tessera-prebuilt/glass），配合附加元件選項
   prebuilt_source 在區網先測；
4. --publish：上傳到 GitHub 固定的 release「glass」（沒有就建立，同名檔覆蓋），附加元件預設從這裡讀。

    python3 zh-hant/glass_release.py 261230.1 --notes "日期改台灣寫法"
    python3 zh-hant/glass_release.py 261230.1 --skip-build --publish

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
BOARD = 'guition'
REPO = 'xangin/homeassistant_espscreen'
TAG = 'glass'
# 檔名寫出完整型號：這個韌體只適用 Guition ESP32-S3-4848S040（4 吋 480×480）。
MODEL = 'guition-esp32-s3-4848s040'
FACTORY = f'tessera-zh-hant-{MODEL}-fixed.bin'
PASSPORT = (0xC000, 0xD000)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def build(build_id, work):
    esphome = Path(sys.executable).with_name('esphome')
    env = {**os.environ, 'TESSERA_BUILD': build_id, 'PATH': f'{esphome.parent}{os.pathsep}{os.environ.get("PATH", "")}'}
    subprocess.run([sys.executable, str(ROOT / 'tools' / 'prebuilt.py'), 'build', BOARD, str(work), '--esphome', str(esphome)],
                   check=True, cwd=ROOT, env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('build', help='版號 YYMMDD.N，例如 261230.1')
    parser.add_argument('--notes', default='', help='這版改了什麼（一句話，附加元件會顯示）')
    parser.add_argument('--out', type=Path, default=ROOT / 'local-test' / 'glass')
    parser.add_argument('--work', type=Path, default=ROOT / '.prebuilt' / 'glass')
    parser.add_argument('--skip-build', action='store_true', help='沿用 --work 裡上次編好的檔')
    parser.add_argument('--local', type=Path, help='另外複製到這個資料夾（區網測試）')
    parser.add_argument('--publish', action='store_true', help=f'上傳到 GitHub {REPO} 的 release「{TAG}」')
    args = parser.parse_args()
    if not re.fullmatch(r'[0-9]{6}\.[0-9]{1,3}', args.build):
        sys.exit('版號要像 261230.1')

    if not args.skip_build:
        build(args.build, args.work)
    made = json.loads((args.work / f'{BOARD}.json').read_text())
    if made.get('build') != args.build:
        sys.exit(f'{args.work} 裡是版號 {made.get("build")!r} 的韌體，不是 {args.build}')
    factory = gzip.decompress((args.work / f'{BOARD}.bin.gz').read_bytes())
    if factory[PASSPORT[0]:PASSPORT[1]] != b'\xff' * (PASSPORT[1] - PASSPORT[0]):
        sys.exit('整片映像的護照區不是空的，不能當通用韌體發佈')
    ota = (args.work / f'{BOARD}.ota.bin').read_bytes()

    args.out.mkdir(parents=True, exist_ok=True)
    ota_name = f'tessera-zh-hant-{MODEL}-{args.build}.ota.bin'
    (args.out / FACTORY).write_bytes(factory)
    (args.out / ota_name).write_bytes(ota)
    manifest = {
        'format': 1, 'board': BOARD, 'build': args.build, 'firmware': made.get('firmware'), 'esphome': made.get('esphome'),
        'notes': args.notes, 'released': datetime.date.today().isoformat(),
        'factory': {'file': FACTORY, 'size': len(factory), 'sha256': sha256(factory)},
        'ota': {'file': ota_name, 'size': len(ota), 'sha256': sha256(ota)},
    }
    (args.out / f'{BOARD}.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    files = [args.out / f'{BOARD}.json', args.out / FACTORY, args.out / ota_name]
    print(f'版號 {args.build}：整片 {len(factory):,} bytes、OTA {len(ota):,} bytes → {args.out}')

    if args.local:
        args.local.mkdir(parents=True, exist_ok=True)
        for file in files:
            shutil.copyfile(file, args.local / file.name)
        print(f'已複製到 {args.local}')

    if args.publish:
        if subprocess.run(['gh', 'release', 'view', TAG, '-R', REPO], capture_output=True).returncode != 0:
            subprocess.run(['gh', 'release', 'create', TAG, '-R', REPO, '--target', 'zh-hant', '--title', '通用韌體：Guition ESP32-S3-4848S040（4 吋 480×480）',
                            '--notes', '正體中文通用韌體的最新版，**只適用 Guition ESP32-S3-4848S040（4 吋 480×480）**。'
                                       f'新螢幕下載 {FACTORY} 用 USB 燒；已加入的螢幕由 Tessera 附加元件透過 Wi-Fi 更新。'], check=True)
        # The manifest last: a screen is told of a build only once its files are there.
        for file in files[1:] + files[:1]:
            subprocess.run(['gh', 'release', 'upload', TAG, str(file), '-R', REPO, '--clobber'], check=True)
        print(f'已上傳到 https://github.com/{REPO}/releases/tag/{TAG}')


if __name__ == '__main__':
    main()
