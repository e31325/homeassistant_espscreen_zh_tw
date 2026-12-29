#!/usr/bin/env python3
"""把 zh-hant/secrets.yaml 填進 quick start 通用韌體的 passport，產出 USB 從 0x0 燒錄的完整 .bin，不用編譯。

    .venv-esphome-2026.11.1/bin/python zh-hant/fill_passport.py

- 通用韌體：local-test/firmware/guition-4848s040-zh-hant-quickstart-generic-*.bin（先核對 sha256 和
  local-test/tessera-prebuilt/zh-hant.json 一致）。
- passport 由 screen_manager/app/passport.py 寫在 0xC000，和 add-on 的 quick start 寫法相同（prebuilt.passport_of）。
- 輸出：local-test/firmware/<device_name>-zh-hant-quickstart.bin，權限 600；local-test/ 和 secrets.yaml 不進 git。
- 只印欄位名稱，不印任何值。缺值時列出缺哪幾項，不猜。
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'screen_manager/app'))
import passport  # noqa: E402
from core import hotspot_name  # noqa: E402

FIRMWARE = ROOT / 'local-test/firmware'
MANIFEST = ROOT / 'local-test/tessera-prebuilt/zh-hant.json'
KEYS = ('device_name', 'device_friendly_name', 'api_encryption_key', 'ota_password', 'wifi_ssid', 'wifi_password',
        'ap_password')


def default_secrets():
    """這裡的 zh-hant/secrets.yaml；沒有的話用主 checkout（~/Documents/Github_repos/homeassistant_espscreen）那份，
    和 zh-hant/build.sh 共用同一份。"""
    here = ROOT / 'zh-hant/secrets.yaml'
    main = ROOT.parent / 'homeassistant_espscreen/zh-hant/secrets.yaml'
    return main if not here.is_file() and main.is_file() else here


def read_secrets(path):
    import yaml
    data = yaml.safe_load(path.read_text(encoding='utf-8')) or {}
    if not isinstance(data, dict):
        raise SystemExit(f'{path} 不是 key: value 格式')
    return {key: '' if data.get(key) is None else str(data.get(key)) for key in KEYS}


def problems(secrets):
    """欄位名稱與原因，不含值。"""
    out = [f'{key}：沒有填' for key in KEYS if key != 'wifi_password' and not secrets[key].strip()]
    name = secrets['device_name']
    if name and not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,29}[a-z0-9])?', name):
        out.append('device_name：只能小寫英數與 -，1–31 字，頭尾不能是 -')
    if name.startswith('guition-xxxxxx'):
        out.append('device_name：還是範本的 guition-xxxxxx')
    if secrets['ap_password'] and not 8 <= len(secrets['ap_password'].encode()) <= 63:
        out.append('ap_password：要 8–63 個字元')
    return out


def generic(path):
    data = path.read_bytes()
    if MANIFEST.is_file():
        want = json.loads(MANIFEST.read_text())['boards']['guition']['sha256']
        if hashlib.sha256(data).hexdigest() != want:
            raise SystemExit(f'{path.name} 的 sha256 和 zh-hant.json 不一致，不填。')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--secrets', type=Path, default=default_secrets())
    parser.add_argument('--firmware', type=Path,
                        default=next(iter(sorted(FIRMWARE.glob('guition-4848s040-zh-hant-quickstart-generic-*.bin'))), None))
    parser.add_argument('--out', type=Path)
    parser.add_argument('--language', default='zh-Hant')
    parser.add_argument('--upright', action='store_true', help='螢幕直立（轉了 90 度）時加這個')
    args = parser.parse_args()
    if not args.secrets.is_file():
        raise SystemExit(f'找不到 {args.secrets}：複製 zh-hant/secrets.yaml.example 成 secrets.yaml 後填值。')
    if not args.firmware or not args.firmware.is_file():
        raise SystemExit('找不到通用韌體 .bin（local-test/firmware/）。')
    secrets = read_secrets(args.secrets)
    found = problems(secrets)
    if found:
        raise SystemExit('secrets.yaml 還要補：\n  ' + '\n  '.join(found))
    try:
        block = passport.block(
            name=secrets['device_name'], friendly_name=secrets['device_friendly_name'], language=args.language,
            wifi_ssid=secrets['wifi_ssid'], wifi_password=secrets['wifi_password'],
            api_key=secrets['api_encryption_key'], ota_password=secrets['ota_password'],
            hotspot_ssid=hotspot_name(secrets['device_friendly_name']), hotspot_password=secrets['ap_password'],
            upright=args.upright)
    except ValueError as error:
        # 'passport: <欄位> takes ...'，或 base64 解不開：都不含值
        raise SystemExit(f'有值不合格式（api_encryption_key 要是 32 bytes 的 base64）：{error}') from None
    except Exception as error:   # binascii.Error 等
        raise SystemExit(f'api_encryption_key 不是有效的 base64：{type(error).__name__}') from None
    image = passport.fill(generic(args.firmware), block)
    out = args.out or FIRMWARE / f'{secrets["device_name"]}-zh-hant-quickstart.bin'
    out.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'wb') as file:
        file.write(image)
    os.chmod(out, 0o600)
    print(f'完成：{out}')
    print(f'大小 {len(image):,} bytes，USB 從 0x0 燒錄；只有 0xC000–0xCFFF 的 passport 和通用韌體不同。')
    print('這個檔案含 Wi-Fi 密碼與金鑰，只留在這台 Mac，不要上傳或分享。')


if __name__ == '__main__':
    main()
