# Tessera 螢幕管理（正體中文版）

**Home Assistant 的觸控螢幕：每個房間一台，一個編輯器全部搞定。**

這是 [MaxGramser/homeassistant_espscreen](https://github.com/MaxGramser/homeassistant_espscreen)（Tessera）的
正體中文 fork，由 [xangin](https://github.com/xangin/homeassistant_espscreen) 維護：

- **完全中文化**：附加元件、編輯器、螢幕畫面、日期（12/29 週二，一週從週日開始）都是正體中文，字型含常用 3500 字以上。
- **簡化配對**：Guition ESP32-S3-4848S040（4 吋 480×480）只要燒同一個固定韌體，在螢幕上選 Wi-Fi，
  再到附加元件按「新增螢幕 → 加入」就好，不用先編輯、不用填 Wi-Fi。
- **Wi-Fi 一鍵更新**：有新版時，編輯器的螢幕名稱旁會出現「更新韌體」，設定全部保留。

<p align="center">
  <img src="https://raw.githubusercontent.com/MaxGramser/homeassistant_espscreen/main/docs/images/show-hero.jpg" width="100%" alt="Tessera 在 10 吋與 4 吋螢幕上">
</p>

用平價硬體做出漂亮的家用觸控螢幕，不用寫程式。接上螢幕、照著精靈操作，把燈、音樂、空調拖到畫面上就完成。
支援 30 種以上的板子，從 2.8 吋到 10.1 吋。

- **全家人都看得懂**：燈光、窗簾、空調、情境、音樂都是大磚塊。
- **想要更多也有**：門鈴與對講、即時攝影機、能源、天氣、家庭行事曆、警報、相片螢幕保護程式，以及外掛。
- **好維護**：一個編輯器管所有螢幕，韌體透過 Wi-Fi 更新。

安裝後從側邊欄打開 **Tessera**，第一次安裝請看「說明文件」分頁。
附加元件透過 Home Assistant Ingress 開啟，不需要另外登入或權杖。

## 支持原作者

Tessera 的原作者 Max 是利用工作之餘開發這個專案。如果你喜歡它，歡迎
[每月贊助](https://buymeacoffee.com/f5j9jnkmhpv/membership) 或 [請他喝杯咖啡](https://buymeacoffee.com/f5j9jnkmhpv)。

- [Tessera 官網](https://tessera-maxgramser.on-forge.com)（英文）：介紹、截圖、支援的螢幕。
- [正體中文 fork 原始碼](https://github.com/xangin/homeassistant_espscreen)：開放原始碼（AGPL-3.0），不用訂閱。
- [原版原始碼](https://github.com/MaxGramser/homeassistant_espscreen)
