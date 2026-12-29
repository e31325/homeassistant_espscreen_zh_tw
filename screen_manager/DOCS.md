# 安裝與日常使用

這是 Tessera（原名 ESP Screens）的正體中文 fork。原版手冊在 [Tessera 官網](https://tessera-maxgramser.on-forge.com/docs/)（英文），
支援的螢幕見 [這裡](https://tessera-maxgramser.on-forge.com/screens)。

## 最快的方式：Guition ESP32-S3-4848S040（4 吋 480×480）

這個型號有固定韌體，同型號每台都燒同一個檔案，不用事先編輯：

1. 到 [Releases → glass](https://github.com/xangin/homeassistant_espscreen/releases/tag/glass) 下載
   `tessera-zh-hant-guition-esp32-s3-4848s040-fixed.bin`。**只適用這個型號**，其他型號請看下一節。
2. 螢幕用 USB 接電腦，以 [ESPHome Web](https://web.esphome.io) 或 `esptool` 燒進去。
3. 螢幕開機後會列出附近的 Wi-Fi，點選並用螢幕鍵盤輸入密碼。
4. 在 Tessera 側邊欄按 **新增螢幕**，上方「網路上的螢幕」會自動找到它並帶出型號，按 **加入**。
5. 螢幕出現在側邊欄後，就可以開始拖拉磚塊。

**更新韌體**：有新版時，編輯器裡螢幕名稱旁會出現 **更新韌體**，按下去透過 Wi-Fi 更新，Wi-Fi、金鑰、版面全部保留。
只有加入這台螢幕的附加元件能更新它。

## 其他型號：新增螢幕精靈

在側邊欄打開 **新增螢幕**：用 USB 把螢幕接到 Home Assistant 主機，選擇板子、名稱與 USB 埠，按 **安裝**。
附加元件會把含專屬金鑰的設定檔放進 HA 設定裡的 ESPHome 資料夾，缺少的 Wi-Fi 寫進 `secrets.yaml`（既有的不會動），
並在同一個視窗編譯與燒錄。螢幕連上 Wi-Fi 後，Tessera 會自動把它加入 Home Assistant 並允許它執行動作。

- 在別處編譯、YAML 不在 HA ESPHome 資料夾的螢幕，請到 **設定 → 裝置與服務** 手動加入。
- HA 主機碰不到螢幕（伺服器或虛擬機）？把螢幕插在自己的電腦，**安裝方式** 選 **這台電腦**：Tessera 編譯韌體，
  網頁直接燒進螢幕（需要 Chrome 或 Edge，並以 https 開啟 Home Assistant）。或選 **下載**，再用 ESPHome Web 燒錄。
- 側邊欄的 **韌體與 USB** 管理既有設定檔：檢查、編譯、透過 USB／IP（OTA）／這台電腦／下載重新安裝。
  HA 設定資料夾裡既有的 ESPHome 設定檔會自動被找到。

**ESPHome 版本**：Tessera 用自帶的 ESPHome **2026.11.1** 編譯每台螢幕，更新 Home Assistant 或 ESPHome 附加元件都不影響它。
若要在 Tessera 以外（ESPHome Device Builder 或自己的 ESPHome）編譯，也請用 2026.11.1 或之後的 2026.11 版。

## 日常使用

- **警報**（側邊欄）：速查表與試發表單，可以發到單一螢幕或所有螢幕（`esp_screens_show_alert` 事件）。
- **設定**（側邊欄）：夜間自動更新韌體、Claude 技能、磚塊繪製方式等。建議在附加元件的「資訊」頁打開 **Watchdog**，
  Tessera 停止或沒回應時 Home Assistant 會自動重新啟動它。
- **頂端列**：點模擬畫面任一頁頂端的列來設定，左邊是名稱，右邊最多六個項目（時間、類比時鐘、日期、實體與圖示等）。
- **磚塊**：點一下磚塊，右側抽屜打開它的設定（點擊行為、較大的數值、迷你滑桿、加寬或整頁、背景）。
  模擬畫面顯示 Home Assistant 目前的狀態。
- **··· 選單**：**識別** 讓螢幕閃爍、複製其他螢幕的版面、匯出／匯入版面 JSON、讀取目前資料、**覆寫 YAML**
  （硬體專屬的 `<螢幕>.local.yaml`，在共用套件之後載入）。⌘K 可以搜尋螢幕、實體與動作。
- **螢幕設定**（「版面」旁的分頁）：亮度、深色模式、待機、夜間時段、時鐘、回到第 1 頁、滑動、頁面按鈕、旋轉。
  螢幕本身也能改：長按頂端列約 1.5 秒，或在頁面放內建的 **設定** 卡片，兩邊一秒內同步。
- **喚醒／睡眠／動作感應按鈕**：每台螢幕在 Home Assistant 都有 **Wake**、**Sleep**、**Motion** 按鈕，可在自動化用
  `button.press` 觸發。Motion 和 Wake 一樣會點亮螢幕，但有人剛手動讓它待機時，會等一分鐘沒操作才再點亮。

## 支持原作者

Tessera 的原作者 Max 是利用工作之餘開發這個專案。如果你喜歡它，歡迎
[每月贊助](https://buymeacoffee.com/f5j9jnkmhpv/membership) 或 [請他喝杯咖啡](https://buymeacoffee.com/f5j9jnkmhpv)。
