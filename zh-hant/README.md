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

## Quick start（免編譯通用韌體）

分支 `zh-hant` 也有自己的 quick start 頻道，和上游的 `main`／`dev` 分開：

- App 端：`screen_manager/app/core/release.py` 的 `REPO` 指向 `xangin/homeassistant_espscreen`，`REF` 為 `zh-hant`，
  Supervisor 依倉庫網址算出的 slug 雜湊 `c5d72b79` 對應到 `zh-hant` 頻道。ESP-IDF 約束檔與編譯快取仍向上游 release 取。
- 韌體端：`tools/prebuilt.py` 允許 `han` 文字的語言，並在通用韌體加上 `HAN_ALWAYS: "1"`，所以一份韌體同時帶中文字型，
  任何語言的螢幕都能顯示中文的裝置名稱。
- GitHub：push 到 `zh-hant` 會觸發 `.github/workflows/prebuilt.yml`，在 release `prebuilt` 上傳每塊板子的
  `<board>.bin.gz` 與 `zh-hant.json` manifest。

### 直接用 USB 燒 quick start 的 .bin（不編譯、不經 add-on）

- 通用韌體：`local-test/firmware/guition-4848s040-zh-hant-quickstart-generic-0.83.0.bin`（由 release 用的 .bin.gz 解開，
  sha256 和 `zh-hant.json` 一致）。它沒有 passport：直接燒會用隨機金鑰、不連網、畫面要求重新用 USB 安裝。
- 填 passport（不編譯）：先把 `zh-hant/secrets.yaml.example` 複製成 `secrets.yaml` 填值（放 repo 根目錄用 `--secrets secrets.yaml`，
  或放 `zh-hant/`），每台螢幕名稱自動帶 6 碼尾綴：`device_name`（前綴，可不填，預設 `esp-screen`）-尾綴，
  HA 名稱 `device_friendly_name`（預設「觸控螢幕」）尾綴，熱點「Tessera 觸控螢幕 尾綴」；Wi-Fi、API 金鑰、OTA 密碼所有螢幕共用。
  - 一台接一台燒（推薦，同一行重複跑）：讀這台 MAC 後六碼當尾綴，產出後直接從 0x0 寫入，同一台重燒名稱不變：

        .venv-esphome-2026.11.1/bin/python zh-hant/fill_passport.py --secrets secrets.yaml --flash

    多個序列埠時指定：`--flash /dev/cu.usbmodemXXXX`。
  - 先做檔案再自己燒：`--count 5` 產出 5 個各帶隨機碼的 .bin 到 `local-test/firmware/screens/`（權限 600，只有 0xC000 的
    4 KB 和通用版不同），每個 .bin 只燒一台：

        .venv-esphome-2026.11.1/bin/esptool --chip esp32s3 write-flash 0x0 local-test/firmware/screens/<名稱>-zh-hant-quickstart.bin

  缺值時只列出缺哪幾項；畫面不印任何值。螢幕直立安裝加 `--upright`。
  映像只到 0x63D660，設定區 NVS 在 0xF90000，所以觸控校準、經熱點改過的 Wi-Fi 等設定會保留。
  不要用 ESPHome Web 的 INSTALL 或 `erase-flash`：會整片清除，設定就沒了。
- 和 add-on 的關係：add-on 認螢幕靠 /config/esphome 裡的 YAML。`device_name` 和 `api_encryption_key` 和現有螢幕一樣，
  HA 的 ESPHome 整合會直接接回去，add-on 也照那份 YAML 認得它；換新名字則 HA 會發現新裝置、要你輸入金鑰，
  add-on 不會自動有它的設定。⚠ 若那份 YAML 是上游版產生的，別按上游 add-on 的「更新」：它會照上游套件重編，
  蓋回沒有中文的韌體。

### 發佈前在區網測試（不 push、不建 release）

GitHub 上還沒有東西時，HA 加不了這個倉庫，所以先把 add-on 當「本機附加元件」裝，並讓 quick start 改讀區網上的檔案。
add-on 多了一個選填設定 `prebuilt_source`（留空照舊讀 GitHub；環境變數 `ESP_SCREENS_PREBUILT` 優先於它）。

1. 測試檔在 Mac 的 `local-test/tessera-prebuilt/`：`zh-hant.json`（manifest）和 `zh-hant-<commit>-guition.bin.gz`
   （只有 Guition 4848S040，其他板子標 failed）。重產方式：
   `tools/prebuilt.py manifest zh-hant "$(git rev-parse HEAD)" local-test/tessera-prebuilt/zh-hant.json --built .prebuilt/out`，
   再把 `.prebuilt/out/guition.bin.gz` 複製成 manifest 裡 `file` 寫的檔名。
2. 用 Samba（或 SSH）把整個 `local-test/tessera-prebuilt` 資料夾放到 HA 的 `config/www/tessera-prebuilt`。
   第一次建立 `www` 資料夾後要重新啟動 Home Assistant，`/local/` 才會生效。
   瀏覽器開 `http://<HA 的 IP>:8123/local/tessera-prebuilt/zh-hant.json` 看得到內容就對了。
3. 把 `screen_manager` 整個資料夾複製到 HA 的 `addons/tessera_zh_hant/`（Samba 的 addons 分享）。
4. 先「停止」原本上游的 Tessera Screen Manager：兩個都要用 8098 埠，同時開第二個會起不來。原本的螢幕不受影響。
5. 「設定 → 附加元件 → 附加元件商店」右上角選單「檢查更新」，「本機附加元件」出現 Tessera Screen Manager，安裝
   （在 HA 上建置映像，可能要十幾分鐘）。
6. 在它的「設定」分頁填 `prebuilt_source`：`http://homeassistant:8123/local/tessera-prebuilt`，儲存後啟動。
   （Mac 上用 `python3 -m http.server 8765 --directory local-test/tessera-prebuilt` 也行，網址填 `http://<Mac 的 IP>:8765`。）
7. 開 add-on 介面，語言選正體中文，新增螢幕選 Guition 4848S040，應該看到 quick start 可選。用 USB 燒錄時，瀏覽器要是
   https 開的 Home Assistant（例如 Nabu Casa 網址），或把螢幕插在 HA 主機上。
8. 測完：停止本機版、啟動原本的上游版即可回復。

不 push 時測不到：

- 之後任何「在家編譯」都會失敗：韌體更新、加外掛、加圖示、改格線後重編、分割區表更新，因為套件要從
  GitHub 上 fork 的 `zh-hant` 分支取，現在那裡沒有。quick start 本身不需要編譯，所以不受影響；測試期間 App 提示更新先別按。
- 用倉庫網址安裝時的頻道判斷（slug 雜湊 `c5d72b79` → zh-hant）；本機版沒有頻道，靠 `prebuilt_source` 開啟 quick start。
- GitHub Actions 自動建置與 release `prebuilt` 上傳；Guition 以外板子的通用韌體（本機只編了 Guition）。

推上去之後：

0. Home Assistant 只讀倉庫的預設分支：在 fork 的 GitHub「Settings → General → Default branch」改成 `zh-hant`
   （或把 `zh-hant` 合併進 fork 的 `main`）。
1. 在 fork 的 GitHub 頁面開啟 Actions，確認 Prebuilt workflow 跑完，release `prebuilt` 出現 `zh-hant.json`。
2. Home Assistant →「設定」→「附加元件」→「附加元件商店」→ 右上角「倉庫」，加入
   `https://github.com/xangin/homeassistant_espscreen`（照抄，不加 `#分支`、不加 `.git`，否則雜湊不同，App 會當作沒有頻道）。
3. 安裝「Tessera（正體中文 fork，xangin）」的 Tessera Screen Manager。原本裝上游版的螢幕不受影響。
4. 在 App 介面選正體中文，新增螢幕時選 quick start。

## 發佈通用固定韌體（螢幕上選 Wi-Fi 的那一版）

```bash
.venv-esphome-2026.11.1/bin/python zh-hant/glass_release.py 261230.1 --notes "這版改了什麼"
.venv-esphome-2026.11.1/bin/python zh-hant/glass_release.py 261230.1 --board jc8012p4a1 --notes "首版"
```

- 一個型號一個固定韌體，`--board` 選型號（預設 `guition`）。可選的型號是 `tools/prebuilt.py` 編得出來、而且只賣一種面板的：
  `guition`、`jc8012p4a1`、`jc8012p4a1v2`、`jc8012p4a1v3`、`reterminald1001`、`waveshare101`、`waveshare101v3`
  （`--help` 會列出目前的清單）。原作者只替「推薦」的螢幕系列做預編韌體；SenseCAP D1 有 GX／DX 兩種面板，螢幕只回報
  型號分不出面板，Wi-Fi 更新可能送錯，所以不列。
- 版號 `YYMMDD.N`，螢幕以「Screen build」感測器回報，附加元件依螢幕回報的型號（「Screen board」）讀 `<board>.json`，
  比版號判斷要不要更新。沒有 `<board>.json` 的型號不會出現更新按鈕。
- 產出在 `local-test/glass/`：整片 `tessera-zh-hant-<型號>-fixed.bin`、Wi-Fi 更新用 `tessera-zh-hant-<型號>-<版號>.ota.bin`、
  版本資訊 `<board>.json`。`<型號>` 取自 `boards.yaml` 的 name＋model，例如 `guition-esp32-s3-4848s040`。
- **新型號第一次發佈前要實機測**：用 USB 燒整片映像，確認螢幕上能選 Wi-Fi、鍵盤好按、附加元件掃描得到並能加入；
  再編一個較新的版號用 `--local` 放到區網，測一次 Wi-Fi 更新。Guition 4848S040 以外的型號都還沒實機測過。
- `--local /Volumes/config/www/tessera-prebuilt/glass`：先放到 HA 區網測（附加元件選項 `prebuilt_source` 指到
  `http://homeassistant:8123/local/tessera-prebuilt`）。
- `--publish`：上傳到 GitHub release `glass`（各型號檔名不同，共用這個 release；同名檔覆蓋，`<board>.json` 最後上傳），
  再依 release 裡有哪些 `<board>.json` 重寫 release 標題與說明的型號表。附加元件預設從這裡讀。

