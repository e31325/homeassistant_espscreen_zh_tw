#!/usr/bin/env bash
# Build the 正體中文 firmware of one Guition 4848S040 from this checkout and keep its two images under zh-hant/firmware/
# (zh-hant/README.md). Needs zh-hant/secrets.yaml filled in; uses its own ESPHome (ESPHOME, by default
# .venv-esphome-2026.11.1/bin/esphome, the version the add-on's Dockerfile pins), never another one on this computer.
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
ESPHOME=${ESPHOME:-$ROOT/.venv-esphome-2026.11.1/bin/esphome}
ENTRY=$ROOT/zh-hant/guition-zh-hant.yaml
SECRETS=$ROOT/zh-hant/secrets.yaml

[ -f "$SECRETS" ] || { echo "缺少 zh-hant/secrets.yaml：請從 secrets.yaml.example 複製後填值"; exit 1; }
missing=()
for key in device_name device_friendly_name api_encryption_key ota_password wifi_ssid wifi_password ap_password; do
  value=$(sed -n "s/^${key}:[[:space:]]*//p" "$SECRETS" | sed 's/[[:space:]]*#.*$//; s/^"\(.*\)"$/\1/; s/^'"'"'\(.*\)'"'"'$/\1/')
  if [ -z "$value" ] || [ "$value" = "guition-xxxxxx" ]; then missing+=("$key"); fi
done
if ((${#missing[@]})); then echo "secrets.yaml 還沒填：${missing[*]}"; exit 1; fi
"$ESPHOME" version | grep -q '2026.11.1' || { echo "ESPHome 不是 2026.11.1：$("$ESPHOME" version)"; exit 1; }

"$ESPHOME" compile "$ENTRY"

name=$(sed -n 's/^device_name:[[:space:]]*//p' "$SECRETS" | sed 's/[[:space:]]*#.*$//; s/"//g; s/'"'"'//g')
build=$ROOT/zh-hant/.esphome/build/$name/build
day=$(date +%y%m%d)
mkdir -p "$ROOT/zh-hant/firmware"
cp "$build/firmware.factory.bin" "$ROOT/zh-hant/firmware/$name-zh-hant-$day.factory.bin"
cp "$build/firmware.ota.bin" "$ROOT/zh-hant/firmware/$name-zh-hant-$day.ota.bin"
cmp "$build/firmware.factory.bin" "$ROOT/zh-hant/firmware/$name-zh-hant-$day.factory.bin"
cmp "$build/firmware.ota.bin" "$ROOT/zh-hant/firmware/$name-zh-hant-$day.ota.bin"
ota=$(stat -f %z "$build/firmware.ota.bin" 2>/dev/null || stat -c %s "$build/firmware.ota.bin")
echo
echo "USB 首次燒錄（0x0）：$ROOT/zh-hant/firmware/$name-zh-hant-$day.factory.bin"
echo "OTA 更新         ：$ROOT/zh-hant/firmware/$name-zh-hant-$day.ota.bin"
awk -v n="$ota" 'BEGIN { printf "韌體 %d bytes，佔 app 分區 0x7C0000 的 %.1f%%\n", n, n * 100 / 8126464 }'
