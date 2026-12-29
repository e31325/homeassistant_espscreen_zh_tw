# 正體中文版 Guition ESP32-S3-4848S040 韌體

這個資料夾從本機 clone 編出「螢幕介面是正體中文、能顯示中文名稱」的 Guition 4848S040 韌體。原理和字集配置寫在
[docs/TRANSLATING.md「Chinese」](../docs/TRANSLATING.md#chinese)。

中文另外做成兩個 Noto Sans TC 字型，五個文字字型透過 LVGL fallback 共用：

- 18 px 放全部 7208 字，給 label、sublabel、sublabel_big 用
- 27 px 放常用 3552 字（含 HA 名稱），給 headline、watch_value 用

英數維持原本字級。韌體佔 app 分區 78.1%。要讓 27 px 也放全部字，把 `packages/core.yaml` 的
`HAN_LARGE` 改成 `"${HAN_GLYPHS}"` 即可，約會到 95%。

## 1. 準備（只做一次）

```bash
cd ~/Documents/Github_repos/homeassistant_espscreen
/opt/homebrew/bin/python3.12 -m venv .venv-esphome-2026.11.1
.venv-esphome-2026.11.1/bin/pip install "esphome==2026.11.1" fonttools
```

這個 venv 只給這個 repo 用（版本跟 add-on 的 Dockerfile 一樣是 2026.11.1），不會動到 ESPhome 工作區鎖定的 2025.11.5。

## 2. 填 secrets

```bash
cp zh-hant/secrets.yaml.example zh-hant/secrets.yaml
```

再填 7 個值。螢幕已經在用的話，`device_name`、`device_friendly_name`、`api_encryption_key`、`ota_password` 這四個值
要和現在一樣，到 Home Assistant 的 ESPHome Builder 找這台螢幕的 YAML 抄過來。值不一樣的話，HA 會連不上，OTA 也會被拒絕。
`zh-hant/secrets.yaml` 不會進 Git。

原本的 YAML 如果還有別的 substitutions（例如 `GRID_ROWS: "4"`、旋轉、校正），也要加到
`zh-hant/guition-zh-hant.yaml` 的 `substitutions:` 底下，不然會回到預設值。

## 3. 編譯

```bash
zh-hant/build.sh
```

編好的檔案放在 `zh-hant/firmware/`（不進 Git）：

| 檔案 | 用途 |
|---|---|
| `<device_name>-zh-hant-YYMMDD.factory.bin` | USB 首次燒錄，寫在位址 0x0 |
| `<device_name>-zh-hant-YYMMDD.ota.bin` | 經 Wi-Fi 的 OTA 更新 |

## 4. 燒錄

USB：

```bash
.venv-esphome-2026.11.1/bin/esptool --chip esp32s3 --port /dev/cu.usbmodemXXXX write-flash 0x0 zh-hant/firmware/<檔名>.factory.bin
```

不要用 web.esphome.io 的 INSTALL，也不要加 `--erase-all`：這兩種會清空整塊 flash，螢幕存的設定會不見。

OTA（螢幕要和這台 Mac 在同一個網段）：

```bash
.venv-esphome-2026.11.1/bin/esphome upload zh-hant/guition-zh-hant.yaml --device <螢幕 IP>
```

這個指令會用 `ota_password` 上傳 `.esphome` 裡剛編好的檔案，內容就是 `zh-hant/firmware/` 裡的 `.ota.bin`。

## 會不會清掉設定

- USB 寫 factory.bin：只會寫 0x0 到 app0 結尾。NVS 在 flash 最後面，不會被覆寫；只要 `device_name` 不變，亮度、
  待機時間這類設定都會留著。
- OTA：只寫入另一個 app 分區，設定也會留著。
- 磚塊和頁面平常就是 add-on 開機後重新送過來，不受影響。

## App 端（ESP Screen Manager add-on）

韌體只負責螢幕自己的文字（設定頁、狀態、天氣、HA 狀態詞），這些都是中文。磚塊名稱、房間名稱、行事曆標題、歌名是
add-on 送來的，而原版 add-on 會先濾掉它不認得的字（`screen_manager/app/drawn_text.py`），也沒有 zh-Hant 的翻譯。
所以 add-on 不換成這個 fork 的話，這些名稱的中文會被拿掉。

想測 App 端，有兩種方式：

- 不 push：把整個 `screen_manager/` 複製到 HA 的 `/addons/`（用 Samba 或 SSH add-on），在「附加元件商店 → 本機附加元件」
  安裝，然後停用原版 add-on，換這個。
- push 這個 fork 之後：在附加元件商店的「儲存庫」加入 fork 的網址。

另外，add-on 自己也會編譯、更新螢幕韌體。原版 add-on 推送韌體更新時，螢幕會變回沒有中文字型的版本，測試期間不要在
add-on 裡按「更新」。
