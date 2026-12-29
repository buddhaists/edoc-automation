# 屏東縣學校公文自動填入小幫手（Chrome 擴充功能・屏東專用版）

> 本專案改裝自桃園市石門國小阿凱老師之開源專案 [cagoooo/tw-school-gongwen-autofill](https://github.com/cagoooo/tw-school-gongwen-autofill)（MIT License），並結合屏東縣政府電子公文系統（`https://ode2022.pthg.gov.tw/ms/eDocM.html`，帝緯 `theSSO`/`theAOL`/`WebFileIO` 架構）與屏東縣各校 **NSS（New SiteServer）校網（`*.ptc.edu.tw/nss/*`）** 深度對接完成。

---

## ✨ 核心功能

1. **一鍵簡易簽辦 ＋ 屏東分類號自動帶入**
   - 依主旨純本機關鍵字智慧推薦擬辦範本（`⭐ 推薦`），支援動態變數 `{活動}`、`{時間}`、`{今日}`、`{民國年}`。
   - 內建屏東縣 111～711 分類號與法定保存年限自動對應表（例如 `415`→5年、`611`→20年、`424`→10年、`113`→3年），透過屏東原生 `theCustom.setValue("分類號", ...)` 與文稿模型雙向寫入。
   - **既有便簽防呆**：若文稿已有不同內容，會先彈窗比對並詢問是否覆蓋，按取消完全不動。
2. **一鍵送 NSS 校網 WCAG 2.2 無障礙公告（免手動下載 PDF）**
   - 直接透過 `GetDocAttach` + `WebFileIO` 於瀏覽器記憶體抓取來文 `R.PDF` 與附件，自動解析主旨／說明／連結／附件真實標題，開啟貴校 `*.ptc.edu.tw/nss/*` 公告表單並填入符合 WCAG 2.2 AA/AAA 無障礙規範之 HTML（榮譽榜永不自動勾選、絕不自動按發布）。
   - 非 NSS／XOOPS 校網亦可直接點 `</> 複製無障礙 HTML` 貼至任意編輯器。
3. **純本機轉寄 Email ＋ 一鍵加入 Google 日曆（快捷鍵 `Alt+Shift+E`）**
   - 自動從 PDF 抽出活動日期時間產生「📅 加入 Google 日曆」連結、語意命名附件、支援常用轉寄群組、一鍵開 Gmail／mailto／下載附件。
4. **中文語意下載存檔（`📥 存檔`）**
   - 讀取公文內容與「附件：」欄，自動以中文檔名整理存至 `下載/公文/115年XX月/...`。
5. **處室主任快速會辦／核稿 ＋ 批次歸檔核對**
   - 設定頁內建 5 組長＋6 處室主任屏東範例，開啟「我的會辦／核稿意見」後清單顯示紫色 `💜 會辦` 選單。
   - 頂部 `🗄 批次歸檔核對` 視窗**開窗預設全部不勾選**，逐件開啟並等待使用者親自確認與完成自然人憑證簽章關閉後才續下一件。
6. **限辦日期急迫提醒 ＋ 純本機省時統計**
   - 未辦畢公文自動標記紅／橘／黃到期膠囊，並於本機統計本月省下分鐘數。

---

## 🔒 資安與隱私最高原則

- **100% 本機瀏覽器運行**：PDF 解析、無障礙轉檔、關鍵字推薦與個人設定全部在本機執行，**零外部 AI、零資料上傳**。
- **絕不碰自然人憑證 PIN 碼與登入密碼**：擴充功能永遠不讀取、不儲存、不代填 PIN 碼，所有送出與憑證簽章均由使用者親自確認執行。
- **絕不自動發布校網公告**、**絕不自動執行「退回」**。

---

## 🚀 Chrome 本機安裝步驟（30 秒完成）

1. 開啟 Google Chrome，於網址列輸入：`chrome://extensions`
2. 開啟右上角「**開發人員模式**」
3. 點擊左上角「**載入未封裝項目**」
4. 選擇本資料夾中的 `extension` 子目錄：
   ```text
   d:\115公文處理自動化\pingtung-gongwen-extension\extension
   ```
5. 安裝完成後會自動開啟「**⚙ 我的設定**」頁面：
   - 點選適合的組長或主任一鍵範例（例如「總務／資訊組長範例」已內建屏東 `415`、`611`、`612`、`113` 分類號）。
   - 若要使用「📤 送校網」，在「貴校校網網址」貼上貴處室看得到「新增公告」的 NSS 頁面整串網址（例如 `https://www.fsps.ptc.edu.tw/nss/s/main/p/...`）。
   - 點擊「**💾 儲存並套用**」，即可前往屏東縣電子公文系統（`https://ode2022.pthg.gov.tw/ms/SSO.html`）開工！

---

## 🛠️ 檔案架構說明

| 檔案 | 說明 |
| :--- | :--- |
| `extension/manifest.json` | Manifest V3 設定（`ode2022.pthg.gov.tw`、`*.pthg.gov.tw`、`*.ptc.edu.tw`） |
| `extension/edition.js` | 屏東縣通用版設定、111～711 法定保存年限對照表與預設範本 |
| `extension/pt-edoc-main.js` | 屏東公文系統 MAIN world 橋接層（`theSSO`、`theAOL`、`theCustom`、`WebFileIO`、`GetDocAttach`） |
| `extension/pt-edoc.js` | 屏東公文清單與編輯器 UI 注入、簽辦／會辦／批次歸檔／送校網／轉寄流程控制 |
| `extension/background.js` | 背景服務（IndexedDB 檔案交接、中文語意存檔、PDF 解析轉寄草稿、NSS 網址正規化） |
| `extension/parser.js` | 全台通用公文 PDF 解析、附件標題辨識、WCAG 2.2 無障礙 HTML 與 Google 日曆引擎（上游核心） |
| `extension/nss.js` / `panel.js` | NSS（New SiteServer）與 XOOPS 校網表單自動填入面板（上游核心） |
| `extension/options.html` / `options.js` | 個人化設定頁、屏東 11 組處室範例、設定匯出匯入與環境檢查 |

---

## 📜 授權與致謝

- 本專案依原開源專案採用 **MIT License**（詳見 `LICENSE`）。
- 特別致謝桃園市石門國小 **阿凱老師**（`cagoooo/tw-school-gongwen-autofill`）與 **桃園市立自強國中資訊組**（NSS 校網對接層）無私開源分享！
