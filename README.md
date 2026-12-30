<p align="center">
  <a href="https://tessera-maxgramser.on-forge.com"><img src="docs/images/show-hero.jpg" width="100%" alt="Tessera 在 10 吋與 4 吋螢幕上：控制台圓環控制暖氣、燈、音樂與掃地機器人，加上花園攝影機、窗簾、情境，以及填滿整格的專輯封面"></a>
</p>

<h1 align="center">Tessera 正體中文版</h1>

<p align="center"><b>給 Home Assistant 用的漂亮觸控螢幕。不用寫程式，平價硬體就能用。</b></p>

<p align="center">
  <a href="#幾分鐘就能上牆"><b>快速開始</b></a> ·
  <a href="#這個-fork-改了什麼">這個 fork 改了什麼</a> ·
  <a href="https://tessera-maxgramser.on-forge.com/screens">支援的螢幕</a> ·
  <a href="https://tessera-maxgramser.on-forge.com/docs/">原版說明書（英文）</a>
</p>

這是 [MaxGramser/homeassistant_espscreen](https://github.com/MaxGramser/homeassistant_espscreen)（Tessera）的正體中文
fork，由 xangin 維護，不是原作者的官方版本。原專案由一個人在正職之外打造，免費而且會一直免費；如果你喜歡，請
[支持原作者](#支持-tessera)。

## 這個 fork 改了什麼

### 1. 完全中文化

- **螢幕介面**：全部正體中文，使用 Noto Sans TC 字型，內建三千五百多個常用字，Home Assistant 裡的中文名稱也能正常顯示。
- **Home Assistant 附加元件（Tessera Screen Manager）**：設定頁、編輯器、所有提示與錯誤訊息都翻成正體中文
  （約 5000 條），跟著 Home Assistant 的語言自動切換。
- **編輯器預覽**：預覽畫面也帶中文字型，實體名稱、標題、歌名都看得到中文。
- **台灣的日期習慣**：日期寫成「12/29 週二」，一週從**週日**開始（行事曆的月檢視、「從週日開始」的週檢視、能源歷史的週）。

### 2. 配對步驟大幅簡化：燒一個 bin 檔就好

原版要先在附加元件裡選板子、填名稱和 Wi-Fi、編譯或下載專屬韌體，再插線燒錄。這個 fork 改成**同型號的螢幕共用同一個韌體檔**（目前只有 Guition ESP32-S3-4848S040）：

- **不用預先寫入 Wi-Fi**：螢幕開機後自己列出附近的網路，點選後用螢幕上的鍵盤輸入密碼。
- **不開熱點**，不用拿手機去連熱點設定。
- **名稱自動產生**：每台螢幕依晶片 MAC 位址取名，例如「觸控螢幕 83E850」，同一個 bin 可以燒很多台。
- **附加元件自動掃描**：「新增螢幕」第一頁會列出網路上已連線的螢幕，型號也是螢幕自己回報的，按「加入」就完成配對。
  附加元件會自動產生加密金鑰給螢幕、加進 Home Assistant，並允許它執行動作。
- **預設亮度 80%**，不會太刺眼。
- 已存的 Wi-Fi 如果連續斷線 45 秒（例如換了路由器或改了密碼），螢幕會再次出現選網路的畫面。

### 3. 透過 Wi-Fi 一鍵更新

- 螢幕加入附加元件後，有新版韌體時，編輯器裡螢幕名稱旁會出現「更新韌體」按鈕，按一下就透過 Wi-Fi 更新。
- Wi-Fi、金鑰、版面全部保留，不用接線、不用重新設定。
- 只有加入它的附加元件能更新這台螢幕（用加入時給的金鑰），別人拿到 bin 檔也無法更新你的螢幕。

> 目前通用韌體只提供 **Guition ESP32-S3-4848S040（4 吋，480×480）**。其他螢幕仍可用附加元件裡原本的精靈安裝。
> 發佈工具與附加元件已支援一個型號一個固定韌體（Guition 10.1 吋 JC8012P4A1、Waveshare 10.1 吋 P4、reTerminal D1001
> 等原作者有預編韌體的型號），實機測過再發佈，做法見 [zh-hant/README.md](zh-hant/README.md#發佈通用固定韌體螢幕上選-wi-fi-的那一版)。

## 幾分鐘就能上牆

### 第 1 步：在 Home Assistant 安裝附加元件

按下面的按鈕把這個倉庫加進 Home Assistant，然後安裝 **Tessera Screen Manager** 並啟動。

[![把 Tessera 正體中文倉庫加入 Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fxangin%2Fhomeassistant_espscreen)

或手動：**設定 → 附加元件 → 附加元件商店 → 右上角 ⋮ → 倉庫**，貼上 `https://github.com/xangin/homeassistant_espscreen`。

### 第 2 步：下載韌體

到 [Releases → glass](https://github.com/xangin/homeassistant_espscreen/releases/tag/glass) 下載最新的
`tessera-zh-hant-guition-esp32-s3-4848s040-fixed.bin`。這個檔案只適用 **Guition ESP32-S3-4848S040（4 吋 480×480）**；
同型號的每台螢幕都用同一個檔案，不需要任何編輯。其他型號請用附加元件的「新增螢幕」照原版流程燒錄。

### 第 3 步：燒錄到螢幕

用 USB **資料線**把螢幕接到電腦，擇一方式燒錄：

- **用瀏覽器（最簡單）**：以 Chrome 或 Edge 開啟 [ESPHome Web](https://web.esphome.io)，按「CONNECT」選螢幕的序列埠，
  再按「INSTALL」，選剛下載的 `.bin` 檔，等它寫完。
- **用指令**：`esptool --chip esp32s3 write-flash 0x0 tessera-zh-hant-guition-esp32-s3-4848s040-fixed.bin`

### 第 4 步：在螢幕上選 Wi-Fi

螢幕重開後會出現「連接 Wi-Fi」與附近網路的清單：

1. 點你家的網路。
2. 用螢幕鍵盤輸入密碼，按右下角的勾勾。
3. 螢幕顯示「正在連線到…」後會自己重開，接著連上網路。

### 第 5 步：在附加元件加入螢幕

1. 在 Home Assistant 側邊欄打開 **Tessera**，按「新增螢幕」。
2. 最上面「網路上的螢幕」會列出你的螢幕，例如「觸控螢幕 83E850 · Guition ESP32-S3-4848S040 (4")」。
3. 按「加入」。

完成後螢幕就出現在螢幕清單裡。

### 第 6 步：把家拖到螢幕上

燈、音樂、暖氣：把磚塊拖到頁面上，就會出現在螢幕上。不用 YAML、不用 MQTT、不用權杖。

### 日後更新

- **已加入的螢幕**：在編輯器打開螢幕，名稱旁出現「更新韌體」時按下去，透過 Wi-Fi 更新，設定全部保留。
- **要用 USB 重燒時**：用 `esptool` 燒會保留 Wi-Fi 與配對；用 ESPHome Web 的「INSTALL」會先清空整片記憶體，
  之後要重新選 Wi-Fi、重新加入。
- 2026-12-29 以前燒的第一版還沒有 Wi-Fi 更新功能，需要再用 USB（esptool）燒一次新版，之後就都能從 Wi-Fi 更新。

<p align="center">
  <img src="docs/images/show-editor.jpg" width="100%" alt="Home Assistant 裡的 Tessera 編輯器：家庭螢幕的各頁並排，第一頁是五個圓環的控制台，下面是家中所有東西的資料庫">
</p>

## 家裡每個人都會用

燈看起來就是燈。點一下開關、滑動調亮度、長按看更多。不用解釋，客人和長輩都會用。每塊磚的大小、顏色和圖示都能選，
有淺色和深色模式。

<p align="center">
  <img src="docs/images/show-tiles.webp" width="100%" alt="一頁大磚塊：有亮度和四種顏色預設的燈、百葉窗、恆溫器、廚房調光器、窗簾，以及早安、出門、電影之夜、晚安四個彩色按鈕">
</p>
<p align="center">
  <img src="docs/images/show-small-music.webp" width="32%" alt="4 吋螢幕：填滿整格的專輯封面、整格就是滑桿的燈，以及晚餐按鈕">
  <img src="docs/images/show-small-simple.webp" width="32%" alt="4 吋螢幕上的六塊磚：兩盞整格就是滑桿的燈、咖啡機、家人位置地圖，以及電影之夜和晚安按鈕">
  <img src="docs/images/show-small-console.webp" width="32%" alt="深色模式的 4 吋螢幕：暖氣和音樂兩個圓環的控制台，下面是四個彩色按鈕">
</p>

## 還能做更多

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/show-doorbell.webp" alt="螢幕上的門鈴來電：拿著包裹的快遞員抬頭看著門上的攝影機，旁邊有開門、通話和聲音按鍵"><br><b><a href="https://tessera-maxgramser.on-forge.com/docs/doorbell">門鈴</a></b><br>看是誰在門口、回話、開門。</td>
    <td width="50%" valign="top"><img src="docs/images/show-intercom.webp" alt="從廚房螢幕打視訊電話到客廳螢幕"><br><b><a href="https://tessera-maxgramser.on-forge.com/docs/calls">對講機</a></b><br>房間之間互相通話，可視訊或只用聲音。</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/show-music.webp" alt="音樂頁：三個房間的大專輯封面，旁邊是燈、窗簾和暖氣"><br><b><a href="https://tessera-maxgramser.on-forge.com/docs/tiles/media">音樂</a></b><br>封面想多大就多大，每個房間都能控制。</td>
    <td valign="top"><img src="docs/images/show-energy.webp" alt="能源卡：太陽能、電網、電池和住家之間的即時電力流動，旁邊是電表"><br><b><a href="https://tessera-maxgramser.on-forge.com/docs/tiles/energy">能源</a></b><br>太陽能、電池、電網和最耗電的設備，即時顯示。</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/show-climate.webp" alt="深色模式的空調頁：三個恆溫器、當日溫度曲線、濕度、吊扇、百葉窗和天氣"><br><b><a href="https://tessera-maxgramser.on-forge.com/docs/tiles/climate">空調</a></b><br>冷氣有的模式、風速、擺風全都能控制。</td>
    <td valign="top"><img src="docs/images/show-weather.webp" alt="全螢幕天氣：七天的溫度曲線與下方的降雨量"><br><b><a href="https://tessera-maxgramser.on-forge.com/docs/tiles/weather">天氣</a></b><br>逐時或一週預報，也可以把天空本身當成一塊磚。</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/show-calendar.webp" alt="行事曆的一整週，約會以各自行事曆的顏色標示"><br><b><a href="https://tessera-maxgramser.on-forge.com/docs/tiles/calendar">行事曆</a></b><br>全家人這週的行程一眼看完。</td>
    <td valign="top"><img src="docs/images/show-screensaver.webp" alt="螢幕保護程式：一張山中湖泊的照片填滿整個螢幕"><br><b><a href="https://tessera-maxgramser.on-forge.com/docs/screensaver">螢幕保護程式</a></b><br>你的照片、漂亮的時鐘，或正在播放的音樂。</td>
  </tr>
</table>

**另外還有：**[即時攝影機](https://tessera-maxgramser.on-forge.com/docs/cameras)、
[自動化發出的警示](https://tessera-maxgramser.on-forge.com/docs/alerts)、
[保全鍵盤](https://tessera-maxgramser.on-forge.com/docs/home-alarm)、
[像真的一樣移動的窗簾與百葉窗](https://tessera-maxgramser.on-forge.com/docs/tiles/covers)、
[在自己地圖上的掃地機器人](https://tessera-maxgramser.on-forge.com/docs/tiles/vacuum)，以及語音助理、大眾運輸、
飛機雷達、電影院等[外掛](https://tessera-maxgramser.on-forge.com/plugins)。你也可以[自己寫外掛](https://github.com/MaxGramser/tessera-plugins)。

**新功能：控制台與側邊欄。**用手指轉動的大圓環；7 吋以上的螢幕還有一欄安靜的側邊欄，顯示時間、天氣和行程，
就像最上面那張圖。

<sub>螢幕能做什麼取決於硬體：即時影像、聲音和通話需要有麥克風、喇叭或攝影機的 ESP32-P4 螢幕。每款螢幕的頁面都會寫它有什麼。</sub>

## 每個房間都有適合的螢幕

從 2.8 吋到 10.1 吋，CYD、Guition、Waveshare、Seeed、M5Stack、Sunton 等**超過 30 種板子**，彩色與電子紙都有。
下面是原作者推薦的幾款：

| 螢幕 | 尺寸 | 適合 |
| --- | --- | --- |
| [Seeed reTerminal D1001](https://tessera-maxgramser.on-forge.com/screens/reterminald1001) | 8 吋 | 全部功能：即時攝影機、對講與語音，內建電池 |
| [Guition JC8012P4A1 V3](https://tessera-maxgramser.on-forge.com/screens/jc8012p4a1v3) | 10.1 吋 | 一頁就放下整個家 |
| [Seeed SenseCAP Indicator](https://tessera-maxgramser.on-forge.com/screens/sensecapd1) | 4 吋 | 自帶底座的完整小螢幕 |
| [Guition 4848S040](https://tessera-maxgramser.on-forge.com/screens/guition) | 4 吋 | 嵌牆或放在列印的支架上（**本 fork 的通用韌體支援這款**） |

[查看所有螢幕與測試程度](https://tessera-maxgramser.on-forge.com/screens)。名稱相近的螢幕硬體可能不同，訂購前請確認型號。

## 支持 Tessera

以下是原作者 MaxGramser 的支持管道：

- **[在 GitHub 贊助](https://github.com/sponsors/MaxGramser)**，可以[每月贊助](https://buymeacoffee.com/f5j9jnkmhpv/membership)或
  [請一杯咖啡](https://buymeacoffee.com/f5j9jnkmhpv)，讓作者有時間開發和測試。
- **透過以下連結購買螢幕。**[reTerminal D1001](https://www.seeedstudio.com/reTerminal-D1001-p-6729.html?sensecap_affiliate=pxaEhRk&referring_service=link)
  與 [SenseCAP Indicator](https://www.seeedstudio.com/SenseCAP-Indicator-D1-p-5643.html?sensecap_affiliate=pxaEhRk&referring_service=link)
  使用代碼 `S3WYRVA0` 打 95 折。這些是聯盟連結，Tessera 會分到一小部分。
- **列印支架。**支架在 MakerWorld 免費下載，按讚或 Boost 也有幫助。

<p align="center">
  <a href="https://makerworld.com/en/@maxgramser/upload"><img src="docs/images/stand-guition-10.jpg" width="24%" alt="10.1 吋 Guition 放在黑色圓形列印底座上"></a>
  <a href="https://makerworld.com/en/models/3485702"><img src="docs/images/stand-d1001.jpg" width="24%" alt="reTerminal D1001 放在白色圓形列印底座上"></a>
  <a href="https://makerworld.com/en/models/3410079"><img src="docs/images/stand-guition-v2.jpg" width="24%" alt="4 吋 Guition 放在黑色楔形列印支架上"></a>
  <a href="https://makerworld.com/en/models/3389654"><img src="docs/images/stand-guition.jpg" width="24%" alt="4 吋 Guition 放在直立的黑色列印支架上"></a>
</p>

## 問題、想法與錯誤回報

- **中文版或簡化配對的問題**：請在[這個 fork 開 issue](https://github.com/xangin/homeassistant_espscreen/issues)。
- **原版功能的錯誤**：請到[原專案的 GitHub issue](https://github.com/MaxGramser/homeassistant_espscreen/issues)。
- **想法或新板子**：加到原作者的[願望清單](https://tessera-maxgramser.on-forge.com/wishlist)或投票。
- **問問題**：原作者的[社群](https://tessera-maxgramser.on-forge.com/community)或 [Discord](https://discord.gg/AqvWBtKGYp)。
- **自己開發**：[完整參考](README_EXTENDED.md)、[開發文件](docs/README.md)、[版本紀錄](screen_manager/CHANGELOG.md)（英文），
  以及中文版自己編譯的說明 [zh-hant/README.md](zh-hant/README.md)。Tessera 使用自己的 **ESPHome 2026.11.1** 編譯；
  也能在你自己的 ESPHome Device Builder 以 ESPHome 2026.11（2026.11.1 或之後的 2026.11 版）編譯。

## 使用授權

| | |
| --- | --- |
| **在家或公司使用** | 可以，免費，螢幕數量不限。 |
| **幫客戶安裝，當成服務** | 可以，你也可以收工錢。 |
| **修改並分享** | 可以，但要用同一個授權，並公開你的原始碼。 |
| **寫文章或拍影片介紹** | 可以。媒體、部落客與影片創作者可以不經詢問使用這裡的圖片、標誌與文字。 |
| **當成產品販售** | 請不要。未經[原作者同意](mailto:maxgramser@gmail.com?subject=Tessera%20in%20a%20product)，請勿販售內含 Tessera 的螢幕或以它為基礎的產品。 |

程式碼採用 [GNU AGPL v3](LICENSE)，法律上以這份授權為準。它允許別人轉發 Tessera（也可以收費），前提是以同一授權公開全部原始碼。
「不要當成產品販售」是原作者在授權之外的請求。Tessera 名稱與標誌不屬於授權範圍：產品不得自稱為 Tessera。
0.4.38（含）以前的版本採 MIT 授權，維持不變。

## 致謝

- Tessera 起源於 Adrian Kuehlewind 的 [ESPHome-touch-display-mount](https://github.com/akuehlewind/ESPHome-touch-display-mount)，
  那裡仍有很棒的 CYD 列印支架。
- 建立在 [Home Assistant](https://www.home-assistant.io)、[ESPHome](https://esphome.io) 和 [LVGL](https://lvgl.io) 之上，
  使用 [Material Design Icons](https://pictogrammers.com/library/mdi/) 與 Roboto、Montserrat 字型；
  中文版另外使用 [Noto Sans TC](https://github.com/notofonts/noto-cjk)（SIL OFL，見 [fonts/NotoSansTC-OFL.txt](fonts/NotoSansTC-OFL.txt)）
  與 justfont 的常用字表（[fonts/han/](fonts/han/README.md)）。
- 感謝[所有貢獻程式碼的人](https://github.com/MaxGramser/homeassistant_espscreen/graphs/contributors)，
  以及測試板子、翻譯文字、回報錯誤的人。[版本紀錄](screen_manager/CHANGELOG.md)列出了他們的貢獻。
- 這裡的螢幕畫面都是由真正的韌體繪製，家是虛構的。專輯封面是 [THNDR](https://open.spotify.com/artist/5DGDPkRwSU0zbAOlfRZnCs)
  自己的作品。門口的快遞員不是真人，那張圖是用 ElevenLabs 製作的。其他照片來自 Unsplash，作者為
  [silverkblack](https://unsplash.com/photos/6FKJpFpLGs0)、[frontrowsociety_net](https://unsplash.com/photos/kPb3Q0BZUtQ)
  與 [bobvanaubel](https://unsplash.com/photos/3ERr2ip5T9k)。
- 第三方程式碼與其授權列在 [NOTICE](NOTICE)。

<sub>Tessera 以前叫 ESP Screens。它是獨立專案，與 Home Assistant 無關；本 fork 也不是原作者的官方版本。在找
[Tesserae](https://tesserae.ink)？那是另一個電子紙儀表板專案。</sub>
