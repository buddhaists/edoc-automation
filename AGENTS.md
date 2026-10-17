# AGENTS.md — Antigravity Agent 公文處理自動化專案指南

> 本文件專為 **Antigravity (AGY)** 及自主 AI 代理人設計。當使用者在對話中提供本 GitHub 專案連結、或在 Antigravity 中開啟本工作區時，Agent 應主動參照本指南執行環境安裝、初次設定、日常公文處理及功能維護。

---

## 🎯 專案任務與核心能力

本專案為**屏東縣政府電子公文系統跨處室線上簽辦與備份自動化工具**。
支援全校各處室行政人員（教務、學務、總務、輔導、人事、主計、資訊組）：
1. **安全認證**：採用 Windows DPAPI 本機金鑰加密保護公文帳密與自然人憑證 PIN 碼，零明文洩漏。
2. **免二次登入極速架構**：使用 Chrome DevTools Protocol (CDP Port 9222) 常駐連線，掃描後接續簽辦免重複登入。
3. **智慧分類與擬辦推薦**：掃描公文時，自動依處室範本預判分類號（111~711）、保存年限與推薦擬辦詞。
4. **快捷簽辦片語**：支援 `@1`~`@7` 或單字代號（`存`/`轉`/`參`/`辦`/`填`/`公`/`核`）及自訂擬辦。
5. **完整備份與清單**：自動備份本文 PDF 與附件（解壓 ZIP），並累加產出當日 Excel/CSV/Markdown 存查清單。

---

## 🚀 Agent 任務執行標準作業程序 (SOP)

### 任務一：使用者要求「安裝系統」或「初次使用設定」
當使用者要求安裝、設定新公務電腦或剛從 GitHub clone 下來時：
1. **檢查環境**：
   - 檢查 Python 3.8+ 與 pip。
   - 執行 `pip install -r requirements.txt`。
   - 執行 `playwright install chromium`（若需要獨立 browser binary）。
2. **檢查設定檔與安全防護**：
   - 檢查專案目錄下是否有 `config.json`。
   - 若不存在或未齊全，切勿要求使用者在對話視窗貼出明文密碼，應執行：
     ```powershell
     python manage_config.py --init
     ```
     或指導使用者雙擊執行 `一鍵安裝環境與初次設定.bat`，透過終端機隱碼輸入完成 DPAPI 加密。
3. **驗證狀態**：
   - 執行 `python manage_config.py --status` 確認帳號遮罩、處室範本與備份資料夾皆已就緒。

---

### 任務二：使用者要求「處理公文」或「線上公文簽辦」
當使用者說「處理公文」、「簽辦公文」、「線上簽辦」、「研習公文」時：
1. **第一步：掃描待辦清單並保持常駐連線**：
   - 執行指令：
     ```powershell
     python run.py --list
     ```
   - 系統將登入公文系統並以 CDP 常駐連線。
   - 終端將印出格式化待辦清單，包含：序號、文號、來文機關、期限、預判分類（年限）、建議擬辦與主旨。
2. **第二步：呈現清單給使用者確認**：
   - 列出待辦清單供使用者挑選。
3. **第三步：接續執行簽辦**：
   - 取得使用者挑選指示（如 `all`、`1 2`、`1.存查 2.@2`、`1，@2，415` 等）。
   - 執行指令：
     ```powershell
     python run.py --process "使用者的挑選參數"
     ```
   - 系統將接續常駐 Chrome 視窗完成備份、掛稿、分類、呈核與加簽。

---

### 任務三：使用者要求「修改設定」或「變更處室/主管/路徑/密碼」
當使用者要求修改任何設定時，Agent 可直接調用 `manage_config.py` CLI 參數快速完成：
* **變更備份路徑**：`python manage_config.py --folder "指定路徑"`
* **變更所屬處室與主管**：`python manage_config.py --dept <處室代碼> --approver "主管姓名"`
  *(處室代碼：`general_it`, `academic`, `student_affairs`, `general_affairs`, `counseling`, `personnel`, `accounting`, `information`)*
* **變更密碼或 PIN 碼**：指導使用者執行 `python manage_config.py --login` 或 `python manage_config.py --pin`。
* **查看目前狀態**：`python manage_config.py --status`

---

### 任務四：日後維護與功能修改指引
當使用者要求 Agent 修改或擴充系統程式碼時，請遵循以下模組職責：
* **`manage_config.py`**：管理 DPAPI 本機加密/解密、處室範本定義 (`DEPARTMENT_PRESETS`)、常用片語 (`DEFAULT_OPINION_SHORTCUTS`)、設定檔讀寫與互動精靈。
* **`run.py`**：CLI 進入點，解析 `--list`、`--process`、`--folder`、`--keyword` 等參數，維持 CDP 常駐狀態並分派任務。
* **`study_doc_automator.py`**：公文自動化主核心（Playwright 瀏覽器控制、驗證碼辨識、DOM 元素點擊、檔案備份、加簽與清單產出）。
* **`ocr_helper.py`**：驗證碼影像前處理與辨識支援。
* **`.agents/skills/online-edoc-processing/SKILL.md`**：Antigravity 技能定義檔，若有新指令或參數需同步更新。

---

## 🔒 資訊安全最高準則 (CRITICAL)
1. **嚴禁將 `config.json` 上傳或推送到任何 Git 遠端儲存庫**。
2. **嚴禁將真實公文 PDF、附件 ZIP、簽辦結果 Excel/CSV 推送到 Git**。
3. **終端與日誌一律遮罩敏感資訊**（密碼與 PIN 碼絕不以明文印出）。
