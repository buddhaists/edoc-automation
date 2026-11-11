import os
import re
import sys
import json
import time
import socket
import zipfile
import shutil
import subprocess
import ctypes
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright
import pandas as pd

import ocr_helper
import manage_config

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

def sanitize_filename(name: str) -> str:
    """去除 Windows 檔名不合法字元"""
    return re.sub(r'[\\/*?:"<>|]', '_', name).strip()

# 屏東縣政府學校公文檔案分類代碼表 (現行代碼版本: 11207 / 111)
ALL_CLASSIFICATIONS = {
    "111": ("3", "研考業務 (111 / 3年)"),
    "112": ("5", "研究發展業務 (112 / 5年)"),
    "113": ("5", "研習業務 (113 / 5年)"),
    "119": ("3", "研究發展綱其他 (119 / 3年)"),
    "121": ("30", "法規及解釋 (121 / 30年)"),
    "122": ("5", "會議或活動 (122 / 5年)"),
    "123": ("1", "政令政策宣導 (123 / 1年)"),
    "124": ("3", "統計及報表 (124 / 3年)"),
    "125": ("5", "視導業務 (125 / 5年)"),
    "129": ("3", "行政類管理綱其他 (129 / 3年)"),
    "211": ("5", "綜合業務 (211 / 5年)"),
    "212": ("3", "兼代課案件 (212 / 3年)"),
    "213": ("5", "教學觀摩 (213 / 5年)"),
    "214": ("5", "幼稚園業務 (214 / 5年)"),
    "215": ("5", "課務或課程 (215 / 5年)"),
    "216": ("5", "訪視及評鑑 (216 / 5年)"),
    "217": ("1", "競賽 (217 / 1年)"),
    "219": ("3", "教學綱其他 (219 / 3年)"),
    "221": ("30", "異動案件 (221 / 30年)"),
    "222": ("10", "成績管理 (222 / 10年)"),
    "223": ("永久", "學籍管理 (223 / 永久)"),
    "224": ("5", "獎助學金 (224 / 5年)"),
    "225": ("30", "證明文件核發 (225 / 30年)"),
    "226": ("5", "教具管理 (226 / 5年)"),
    "229": ("3", "教務類管理綱其他 (229 / 3年)"),
    "311": ("5", "社教活動 (311 / 5年)"),
    "312": ("10", "校園安全 (312 / 10年)"),
    "313": ("3", "童軍活動 (313 / 3年)"),
    "319": ("3", "訓育綱其他 (319 / 3年)"),
    "321": ("5", "輔導業務 (321 / 5年)"),
    "322": ("10", "學生獎懲 (322 / 10年)"),
    "323": ("5", "學生平安保險 (323 / 5年)"),
    "329": ("3", "訓導類管理綱其他 (329 / 3年)"),
    "331": ("5", "衛生保健 (331 / 5年)"),
    "332": ("5", "營養午餐 (332 / 5年)"),
    "333": ("5", "防護團業務 (333 / 5年)"),
    "339": ("3", "體育保健綱其他 (339 / 3年)"),
    "411": ("永久", "營繕建築工程 (411 / 永久)"),
    "412": ("30", "重要採購案 (412 / 30年)"),
    "413": ("10", "一般採購案 (413 / 10年)"),
    "414": ("3", "小額採購案 (414 / 3年)"),
    "415": ("5", "總務經常性業務 (415 / 5年)"),
    "416": ("5", "公務請款補助 (416 / 5年)"),
    "419": ("3", "庶務綱其他 (419 / 3年)"),
    "421": ("永久", "僱免退撫考績重大獎懲 (421 / 永久)"),
    "422": ("5", "平時考核及一般獎懲 (422 / 5年)"),
    "423": ("永久", "重要財產處理案件 (423 / 永久)"),
    "424": ("20", "一般財產管理案件 (424 / 20年)"),
    "425": ("永久", "印信管理 (425 / 永久)"),
    "426": ("3", "用印申請 (426 / 3年)"),
    "427": ("永久", "校史 (427 / 永久)"),
    "428": ("5", "替代役管理 (428 / 5年)"),
    "429": ("3", "總務類管理綱其他 (429 / 3年)"),
    "431": ("5", "文書管理 (431 / 5年)"),
    "432": ("永久", "案件移轉銷毀 (432 / 永久)"),
    "433": ("20", "案件立案編目及管理 (433 / 20年)"),
    "434": ("3", "案件稽催及檢調應用 (434 / 3年)"),
    "435": ("30", "機密檔案等級變更 (435 / 30年)"),
    "439": ("3", "文書綱其他 (439 / 3年)"),
    "441": ("20", "預決算事項 (441 / 20年)"),
    "442": ("5", "主計經常性業務 (442 / 5年)"),
    "443": ("20", "帳簿及付款憑單 (443 / 20年)"),
    "449": ("3", "主計綱其他 (449 / 3年)"),
    "451": ("5", "員工薪津 (451 / 5年)"),
    "452": ("1", "合作社業務 (452 / 1年)"),
    "453": ("永久", "公保 (453 / 永久)"),
    "454": ("30", "勞健保 (454 / 30年)"),
    "455": ("15", "收入收據存根 (455 / 15年)"),
    "459": ("3", "出納綱其他 (459 / 3年)"),
    "511": ("永久", "組織編制及任免遷調銓審 (511 / 永久)"),
    "512": ("永久", "約聘僱及留職停薪 (512 / 永久)"),
    "513": ("10", "應徵入伍及職務代理 (513 / 10年)"),
    "514": ("1", "一般人事案件 (514 / 1年)"),
    "515": ("10", "職章管理 (515 / 10年)"),
    "519": ("3", "人事類任免綱其他 (519 / 3年)"),
    "521": ("永久", "年度考核及重大獎懲 (521 / 永久)"),
    "522": ("5", "平時考核与一般獎懲 (522 / 5年)"),
    "523": ("3", "差假及勤惰管理 (523 / 3年)"),
    "529": ("3", "人事類考訓綱其他 (529 / 3年)"),
    "531": ("永久", "退休資遣撫恤 (531 / 永久)"),
    "532": ("5", "福利業務 (532 / 5年)"),
    "533": ("30", "證明書事項 (533 / 30年)"),
    "534": ("3", "文康活動 (534 / 3年)"),
    "535": ("5", "社團管理 (535 / 5年)"),
    "539": ("3", "人事類福利綱其他 (539 / 3年)"),
    "611": ("20", "資訊業務 (611 / 20年)"),
    "612": ("5", "資訊經常性業務 (612 / 5年)"),
    "619": ("3", "資訊類其他綱 (619 / 3年)"),
    "711": ("永久", "莫拉克颱風 (711 / 永久)")
}

# 各處室關鍵字智慧分類對應表 (依優先序比對)
DEPT_CLASSIFICATION_RULES = {
    "academic": [
        (["學籍", "轉學", "新生", "編班", "畢業生", "中輟學籍"], "223"),
        (["成績", "評量", "定期考查", "學力測驗", "會考"], "222"),
        (["獎學金", "助學金", "獎助學金", "清寒獎助"], "224"),
        (["兼課", "代課", "代理代課", "鐘點費", "超鐘點"], "212"),
        (["教學觀摩", "公開授課", "備觀議課"], "213"),
        (["幼兒園", "幼稚園", "教保", "學前"], "214"),
        (["課程計畫", "課務", "課表", "本土語", "雙語", "學習扶助", "課後照顧", "寒暑假育樂營"], "215"),
        (["訪視", "評鑑", "統合視導"], "216"),
        (["競賽", "比賽", "語文競賽", "科展", "美展", "徵文", "藝文競賽"], "217"),
        (["圖書", "教具", "專科教室", "實驗室", "閱讀推廣"], "226"),
        (["研習", "工作坊", "培訓", "講座", "說明會"], "113"),
    ],
    "student_affairs": [
        (["校園安全", "校安", "防災", "防震", "防汛", "反毒", "霸凌", "交通安全", "導護", "防護", "演練"], "312"),
        (["童軍", "幼童軍", "露營"], "313"),
        (["學生獎懲", "記功", "記過", "模範生", "孝悌"], "322"),
        (["學生平安保險", "學保", "團體保險"], "323"),
        (["衛生", "保健", "防疫", "傳染病", "腸病毒", "流感", "登革熱", "視力", "口腔", "健康檢查", "疫苗", "環境教育", "資源回收"], "331"),
        (["營養午餐", "午餐", "食材", "食安", "校園食品", "廚工", "乳品"], "332"),
        (["防護團", "民防"], "333"),
        (["體育", "運動會", "球類", "田徑", "體適能", "游泳", "聯賽", "SH150"], "339"),
        (["社教", "藝文活動", "慶典", "畢業典禮", "校慶", "品德教育", "人權", "法治"], "311"),
    ],
    "general_affairs": [
        (["營繕", "建築", "工程", "修繕", "耐震", "太陽能", "光電"], "411"),
        (["重要採購", "巨額採購"], "412"),
        (["一般採購", "公開招標", "共同供應契約", "綠色採購"], "413"),
        (["小額採購", "估價"], "414"),
        (["請款", "補助款", "經費核撥", "結報"], "416"),
        (["財產", "物品管理", "盤點", "報廢", "國有公用"], "424"),
        (["印信"], "425"),
        (["用印"], "426"),
        (["替代役"], "428"),
        (["文書", "檔案管理", "公文稽催", "電子公文"], "431"),
        (["薪津", "薪資", "年終獎金", "考績獎金", "待遇"], "451"),
        (["公保", "公教人員保險"], "453"),
        (["勞保", "健保", "勞健保", "勞退", "二代健保"], "454"),
    ],
    "counseling": [
        (["特教", "特殊教育", "身心障礙", "資優", "鑑定安置", "IEP", "助理員", "輔導", "認輔", "中輟", "家庭教育", "親職", "生命教育", "性別平等", "性平", "兒少保護", "家暴", "生涯發展", "技藝教育"], "321"),
        (["研習", "工作坊", "培訓"], "113"),
    ],
    "personnel": [
        (["組織編制", "員額", "任免", "遷調", "介聘", "銓審", "教評會", "甄選", "敘薪"], "511"),
        (["約聘僱", "留職停薪", "育嬰留停"], "512"),
        (["職務代理", "兵役", "應徵入伍", "後備"], "513"),
        (["年度考核", "考績", "重大獎懲", "師鐸獎", "資深優良教師"], "521"),
        (["平時考核", "敘獎", "嘉獎", "獎懲"], "522"),
        (["差假", "請假", "休假", "勤惰", "出勤", "簽到退", "國民旅遊卡", "國旅卡", "加班"], "523"),
        (["退休", "資遣", "撫恤", "退撫", "月退"], "531"),
        (["福利", "生活津貼", "結婚補助", "生育補助", "子女教育補助", "健檢", "健康檢查"], "532"),
        (["服務證明", "在職證明", "離職證明"], "533"),
        (["文康活動", "未婚聯誼", "員工旅遊"], "534"),
        (["教師會", "社團"], "535"),
        (["終身學習", "研習", "訓練進修"], "113"),
    ],
    "accounting": [
        (["預算", "決算", "預決算", "追加減預算"], "441"),
        (["帳簿", "傳票", "付款憑單", "原始憑證", "核銷"], "443"),
        (["統計", "報表", "公務統計"], "124"),
        (["主計", "會計", "內部控制", "財務"], "442"),
    ],
    "information": [
        (["資訊", "系統", "資通", "資安", "網路", "軟體", "硬體", "數位", "個資", "平臺", "平台", "資料庫", "雲端", "電腦", "程式", "APP", "app", "帳號", "網站", "伺服器", "生生用平板", "學習載具"], "611"),
    ]
}

IT_KEYWORDS = [
    "資訊", "系統", "資通", "資安", "網路", "軟體", "硬體",
    "數位", "個資", "平臺", "平台", "資料庫", "雲端", "電腦", "程式",
    "APP", "app", "帳號", "網站", "伺服器"
]

def get_classification_by_code(code: str, fallback_subject: str = "") -> tuple:
    """依使用者指定的分類號碼取得保存年限與說明"""
    code_str = str(code).strip()
    if code_str in ALL_CLASSIFICATIONS:
        keep, desc = ALL_CLASSIFICATIONS[code_str]
        return (code_str, keep, f"指定分類: {desc}")
    return (code_str, "5", f"自訂分類 ({code_str} / 5年)")

def determine_classification(subject: str, text: str = "", dept: str = "general_it", custom_default_cls: str = "") -> tuple:
    """
    依據使用者所屬處室範本、公文主旨與內容智慧判定預設分類號與保存年限：
    - 若為 general_it (預設)：資訊相關 -> 611 (20年)，其他總務一般 -> 415 (5年) (或使用者設定之預設分類號)
    - 若為其他處室 (教務/學務/總務/輔導/人事/主計/資訊)：優先比對該處室業務關鍵字，再比對跨處室資訊關鍵字，最後退回處室預設分類號
    """
    combined = f"{subject} {text}"

    # 1. 若為預設雙軌 (總務/資訊)，維持 611 vs 415 精準判定
    if dept == "general_it":
        if any(kw in combined for kw in IT_KEYWORDS):
            return ("611", "20", "系統自動判定: 資訊相關公文 (611 / 20年)")
        fallback_code = custom_default_cls if (custom_default_cls and custom_default_cls in ALL_CLASSIFICATIONS) else "415"
        keep, desc = ALL_CLASSIFICATIONS.get(fallback_code, ("5", f"{fallback_code} / 5年"))
        return (fallback_code, keep, f"系統自動判定: {desc}")

    # 2. 依所屬處室專屬關鍵字規則優先比對
    rules = DEPT_CLASSIFICATION_RULES.get(dept, [])
    for keywords, cls_code in rules:
        if any(kw in combined for kw in keywords):
            keep, desc = ALL_CLASSIFICATIONS[cls_code]
            return (cls_code, keep, f"處室智慧判定: {desc}")

    # 3. 若主旨明確為資訊系統/資安相關，亦可自動歸入 611
    if any(kw in combined for kw in IT_KEYWORDS):
        return ("611", "20", "系統自動判定: 資訊業務 (611 / 20年)")

    # 4. 退回使用者自訂預設分類號或處室預設分類號
    preset = manage_config.DEPARTMENT_PRESETS.get(dept, manage_config.DEPARTMENT_PRESETS["general_it"])
    fallback_code = custom_default_cls or preset.get("default_cls", "415")
    if fallback_code in ALL_CLASSIFICATIONS:
        keep, desc = ALL_CLASSIFICATIONS[fallback_code]
        return (fallback_code, keep, f"處室預設分類: {desc}")
    return (fallback_code, "5", f"處室預設分類 ({fallback_code} / 5年)")

def suggest_opinion_by_subject(subject: str, default_opinion: str = "存查") -> str:
    """依公文主旨智慧推薦參考擬辦詞（供清單預覽參考）"""
    if any(k in subject for k in ["填報", "調查表", "統計表", "請填復", "線上填報", "回報"]):
        return "擬依限填報後文存查"
    if any(k in subject for k in ["轉知", "宣導", "周知", "活動簡章", "徵件", "比賽辦法", "競賽規程"]):
        return "擬轉知所屬同仁知悉，文存查"
    if any(k in subject for k in ["研習", "工作坊", "說明會", "培訓", "講座"]):
        return default_opinion
    return default_opinion

def expand_opinion_shortcut(raw_opinion: str, shortcuts: dict = None) -> str:
    """展開擬辦快捷代號（如 @1, @2, 或單字簡碼 存/轉/參/辦/填/公/核）"""
    if not raw_opinion:
        return "存查"
    val = raw_opinion.strip()
    sc = shortcuts or manage_config.DEFAULT_OPINION_SHORTCUTS

    if val.startswith("@"):
        key = val[1:].strip()
        if key in sc:
            return sc[key]

    quick_alias = {
        "存": sc.get("1", "存查"),
        "轉": sc.get("2", "擬轉知所屬同仁知悉，文存查"),
        "參": sc.get("3", "擬請相關人員踴躍報名參加，文存查"),
        "辦": sc.get("4", "依規定辦理"),
        "填": sc.get("5", "擬依限填報後文存查"),
        "公": sc.get("6", "擬公告周知並轉知所屬，文存查"),
        "核": sc.get("7", "擬請鈞長核示"),
    }
    if val in quick_alias:
        return quick_alias[val]
    return val

def check_smart_card_reader() -> tuple:
    """
    透過 Windows WinSCard API 預先檢查讀卡機與自然人憑證 IC 卡是否已插入
    回傳: (is_ready: bool, status_message: str)
    """
    if sys.platform != "win32":
        return True, "非 Windows 環境，略過讀卡機檢查"
    try:
        winscard = ctypes.windll.winscard
        SCARD_SCOPE_USER = 0
        SCARD_STATE_PRESENT = 0x00000020

        hcontext = ctypes.c_ulong()
        res = winscard.SCardEstablishContext(SCARD_SCOPE_USER, None, None, ctypes.byref(hcontext))
        if res != 0:
            return False, "Windows 智慧卡服務 (Smart Card Service) 未啟動或無讀卡機"

        pcchReaders = ctypes.c_ulong()
        res = winscard.SCardListReadersW(hcontext, None, None, ctypes.byref(pcchReaders))
        if res != 0 or pcchReaders.value <= 2:
            winscard.SCardReleaseContext(hcontext)
            return False, "未偵測到任何晶片讀卡機，請確認讀卡機 USB 是否插妥"

        buf = ctypes.create_unicode_buffer(pcchReaders.value)
        winscard.SCardListReadersW(hcontext, None, buf, ctypes.byref(pcchReaders))
        raw = ctypes.wstring_at(buf, pcchReaders.value)
        readers = [r for r in raw.split("\x00") if r]

        class SCARD_READERSTATEW(ctypes.Structure):
            _fields_ = [
                ("szReader", ctypes.c_wchar_p),
                ("pvUserData", ctypes.c_void_p),
                ("dwCurrentState", ctypes.c_ulong),
                ("dwEventState", ctypes.c_ulong),
                ("cbAtr", ctypes.c_ulong),
                ("rgbAtr", ctypes.c_ubyte * 36),
            ]

        card_inserted = False
        active_reader = readers[0] if readers else ""
        for r_name in readers:
            rs = SCARD_READERSTATEW()
            rs.szReader = r_name
            rs.dwCurrentState = 0
            if winscard.SCardGetStatusChangeW(hcontext, 500, ctypes.byref(rs), 1) == 0:
                if rs.dwEventState & SCARD_STATE_PRESENT:
                    card_inserted = True
                    active_reader = r_name
                    break

        winscard.SCardReleaseContext(hcontext)
        if card_inserted:
            return True, f"已偵測到讀卡機 ({active_reader}) 且自然人憑證 IC 卡已插妥"
        else:
            return False, f"已連接讀卡機 ({active_reader})，但【尚未插入自然人憑證 IC 卡】"
    except Exception as e:
        return True, f"讀卡機預檢略過 ({e})"

def parse_single_item(token: str, default_opinion: str = "存查", shortcuts: dict = None):
    """
    解析單一公文項目，支援：
    1. 序號 + 擬辦 + 自訂分類號 + 自訂動作：如 '3，依規定辦理，611，歸檔'
    2. 序號 + 擬辦 + 自訂分類號：如 '3，依規定辦理，611' 或 '3.依規定辦理.611' 或 '3:@2:611'
    3. 序號 + 擬辦：如 '1.存查' 或 '2.報名參加' 或 '2.@3'
    4. 序號 + 自訂分類號：如 '1，611'
    5. 僅序號：如 '1' 或 'all'
    """
    token = token.strip()
    parts = [p.strip().rstrip('。.,') for p in re.split(r'[,，:：;；\-_/、\s.。]+', token) if p.strip().rstrip('。.,')]
    if not parts:
        return None, default_opinion, None, None

    valid_actions = {"送請簽核", "歸檔", "辦畢"}
    custom_action = None
    if len(parts) >= 2 and parts[-1] in valid_actions:
        custom_action = parts.pop()

    if len(parts) == 1:
        if parts[0] in ["存查", "全部存查", "全存查"]:
            return "all", "存查", None, custom_action
        m = re.match(r'^([0-9]+|all|全部)$', parts[0], re.I)
        target = m.group(1) if m else parts[0]
        return target, default_opinion, None, custom_action

    elif len(parts) == 2:
        target = parts[0]
        second = parts[1]
        if re.match(r'^\d{3}$', second):
            return target, default_opinion, second, custom_action
        else:
            op = expand_opinion_shortcut(second.rstrip('。.,'), shortcuts)
            return target, op, None, custom_action

    else:
        target = parts[0]
        last = parts[-1]
        if re.match(r'^\d{3}$', last):
            custom_cls = last
            opinion = "".join(parts[1:-1])
        else:
            custom_cls = None
            opinion = "".join(parts[1:])

        opinion_clean = expand_opinion_shortcut(opinion.rstrip('。.,'), shortcuts) if opinion else default_opinion
        return target, opinion_clean or default_opinion, custom_cls, custom_action

def split_choice_tokens(choice_str: str) -> list:
    """精確切分多筆公文簽辦指令"""
    choice_str = choice_str.strip()
    chunks = [c.strip() for c in re.split(r'[;；\n。]+', choice_str) if c.strip()]
    tokens = []

    for chunk in chunks:
        pattern = r'(?<=\S)[,，\s]+(?=(?:[0-9]{1,2}|all|全部|1\d{9})(?:[:：.\-_/、,，\s.]+[^\d\s]|(?:\s+[0-9]+)*$))'
        sub = re.split(pattern, chunk)
        for s in sub:
            s_clean = s.strip()
            if s_clean:
                tokens.append(s_clean)

    return tokens

def parse_selection_tokens(choice_str: str, docs: list, default_opinion: str = "存查", shortcuts: dict = None) -> list:
    """
    解析使用者輸入的選取清單、自訂擬辦內文、自訂分類號與自訂動作
    """
    choice_str = str(choice_str).strip()
    if not choice_str:
        res = []
        for d in docs:
            d_copy = dict(d)
            d_copy["opinion"] = default_opinion
            d_copy["custom_cls"] = None
            d_copy["custom_action"] = None
            res.append(d_copy)
        return res

    tokens = split_choice_tokens(choice_str)
    selected = []

    for token in tokens:
        target, opinion, custom_cls, custom_action = parse_single_item(token, default_opinion=default_opinion, shortcuts=shortcuts)
        if not target:
            continue

        if target.lower() in ["all", "全部", "存查", "全部存查", "全存查"]:
            for d in docs:
                if not any(x['docNo'] == d['docNo'] for x in selected):
                    d_copy = dict(d)
                    d_copy["opinion"] = opinion
                    d_copy["custom_cls"] = custom_cls
                    d_copy["custom_action"] = custom_action
                    selected.append(d_copy)
        elif target.isdigit():
            idx = int(target)
            if 1 <= idx <= len(docs):
                d = docs[idx - 1]
                if not any(x['docNo'] == d['docNo'] for x in selected):
                    d_copy = dict(d)
                    d_copy["opinion"] = opinion
                    d_copy["custom_cls"] = custom_cls
                    d_copy["custom_action"] = custom_action
                    selected.append(d_copy)
            else:
                matches = [d for d in docs if d['docNo'] == target]
                if matches and not any(x['docNo'] == matches[0]['docNo'] for x in selected):
                    d_copy = dict(matches[0])
                    d_copy["opinion"] = opinion
                    d_copy["custom_cls"] = custom_cls
                    d_copy["custom_action"] = custom_action
                    selected.append(d_copy)
        else:
            matches = [d for d in docs if d['docNo'] == target]
            if matches and not any(x['docNo'] == matches[0]['docNo'] for x in selected):
                d_copy = dict(matches[0])
                d_copy["opinion"] = opinion
                d_copy["custom_cls"] = custom_cls
                d_copy["custom_action"] = custom_action
                selected.append(d_copy)

    return selected


class StudyDocAutomator:
    def __init__(self, config_path: str = "config.json"):
        self.config = manage_config.load_config(decrypt_secrets=True)

        self.system_url = self.config.get("system_url", "https://ode2022.pthg.gov.tw/ms/SSO.html")
        self.username = self.config.get("username", "").strip()
        self.password = self.config.get("password", "").strip()
        self.cert_pin = self.config.get("cert_pin", "").strip()

        # 安全防呆：若帳密或 PIN 未設定，引導使用者完成設定
        if not self.username or not self.password or not self.cert_pin:
            manage_config.check_initial_setup()
            self.config = manage_config.load_config(decrypt_secrets=True)
            self.username = self.config.get("username", "").strip()
            self.password = self.config.get("password", "").strip()
            self.cert_pin = self.config.get("cert_pin", "").strip()

        self.department = self.config.get("department", "general_it")
        self.default_cls = self.config.get("default_cls", "")
        self.default_action = self.config.get("default_action", "送請簽核")
        self.approver_name = self.config.get("approver_name", "巴語暘").strip()
        self.chrome_path = self.config.get("chrome_path", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
        self.target_folder = self.config.get("target_folder", manage_config.get_default_backup_folder())
        self.folder_structure = self.config.get("folder_structure", "flat")
        self.keyword = self.config.get("search_keyword", "")
        self.opinion = self.config.get("default_opinion", "存查") or "存查"
        self.opinion_shortcuts = self.config.get("opinion_shortcuts", manage_config.DEFAULT_OPINION_SHORTCUTS)
        self.use_cdp_reuse = self.config.get("use_cdp_reuse", True)
        self.cdp_port = int(self.config.get("cdp_port", 9222))

        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.reused_session = False
        self.dialog_errors = []
        self.processed_records = []

    def _is_cdp_port_open(self) -> bool:
        try:
            with socket.create_connection(("127.0.0.1", self.cdp_port), timeout=0.6):
                return True
        except Exception:
            return False

    def _wait_js(self, expr: str, timeout_ms: int = 8000, poll_ms: int = 200) -> bool:
        """智慧動態條件輪詢，一旦條件滿足立即返回，避免死等固定秒數"""
        deadline = time.time() + (timeout_ms / 1000.0)
        while time.time() < deadline:
            try:
                if self.page.evaluate(expr):
                    return True
            except Exception:
                pass
            time.sleep(poll_ms / 1000.0)
        return False

    def start(self, headless: bool = False):
        """啟動或連接既有常駐 Chrome 瀏覽器並開啟公文系統"""
        print("\n========================================================")
        print("🚀 [1/5] 啟動 / 連接 Google Chrome 瀏覽器...")
        print("========================================================")

        self.playwright = sync_playwright().start()
        self.dialog_errors = []

        def handle_dialog(dialog):
            msg = dialog.message
            print(f"   🔔 [系統訊息提示] {msg}")
            if "失敗" in msg or "錯誤" in msg or "未插入IC卡" in msg:
                self.dialog_errors.append(msg)
            try:
                dialog.accept()
            except Exception:
                pass

        # 優先嘗試連接常駐 CDP 瀏覽器 (免二次開啟、免二次登入)
        if self.use_cdp_reuse and not headless:
            if not self._is_cdp_port_open() and os.path.exists(self.chrome_path):
                profile_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".chrome_session")
                os.makedirs(profile_dir, exist_ok=True)
                cmd = [
                    self.chrome_path,
                    f"--remote-debugging-port={self.cdp_port}",
                    f"--user-data-dir={profile_dir}",
                    "--start-maximized",
                    "--disable-blink-features=AutomationControlled",
                    "--allow-running-insecure-content",
                    "--disable-web-security",
                    "--no-first-run",
                    "--no-default-browser-check",
                ]
                subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                for _ in range(20):
                    if self._is_cdp_port_open():
                        break
                    time.sleep(0.25)

            if self._is_cdp_port_open():
                try:
                    self.browser = self.playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{self.cdp_port}")
                    self.context = self.browser.contexts[0] if self.browser.contexts else self.browser.new_context(
                        no_viewport=True, ignore_https_errors=True, accept_downloads=True
                    )
                    # 尋找是否已有公文系統分頁
                    edoc_page = None
                    for p in self.context.pages:
                        if "pthg.gov.tw" in p.url or "eDocM.html" in p.url or "SSO.html" in p.url:
                            edoc_page = p
                            break
                    if edoc_page:
                        self.page = edoc_page
                        self.reused_session = ("eDocM.html" in self.page.url)
                        if self.reused_session:
                            print("⚡ 已秒速重用既有登入之公文系統視窗 (免重複登入)！")
                    else:
                        self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
                    self.page.on("dialog", handle_dialog)
                    return
                except Exception as e:
                    print(f"ℹ️ 常駐連線切換為標準啟動模式 ({e})")

        # 標準 Playwright 啟動模式
        launch_args = [
            "--start-maximized",
            "--disable-blink-features=AutomationControlled",
            "--allow-running-insecure-content",
            "--disable-web-security"
        ]
        launch_kwargs = {
            "headless": headless,
            "args": launch_args
        }
        if os.path.exists(self.chrome_path):
            launch_kwargs["executable_path"] = self.chrome_path

        self.browser = self.playwright.chromium.launch(**launch_kwargs)
        self.context = self.browser.new_context(
            no_viewport=True,
            ignore_https_errors=True,
            accept_downloads=True
        )
        self.page = self.context.new_page()
        self.page.on("dialog", handle_dialog)

    def login(self) -> bool:
        """自動登入電子公文系統 (若常駐視窗已登入則直接略過)"""
        if self.reused_session and "eDocM.html" in self.page.url:
            try:
                is_valid = self.page.evaluate("typeof theSSO !== 'undefined' || $('#btn_mp, #todolist_tb').length > 0")
                if is_valid:
                    print("\n🌐 [2/5] 偵測到公文系統已處於登入狀態，直接進入作業！")
                    return True
            except Exception:
                pass

        print(f"\n🌐 [2/5] 連線至登入頁面: {self.system_url}")
        self.page.goto(self.system_url, wait_until="networkidle")

        if "eDocM.html" in self.page.url:
            print("✅ 公文系統已登入！")
            return True

        masked_user = (self.username[0] + "*" * (len(self.username) - 2) + self.username[-1]) if len(self.username) > 2 else "***"
        print(f"🔑 自動輸入帳號: {masked_user}")
        self.page.wait_for_selector("#in_userid", timeout=15000)
        self.page.fill("#in_userid", self.username)
        self.page.fill("#in_password", self.password)

        # 檢測圖形驗證碼
        is_captcha = self.page.evaluate("$('#verifyCodeContain').is(':visible')")
        if is_captcha:
            print("🔍 偵測到圖形驗證碼，調用本機 OCR 自動辨識中...")
            try:
                img_element = self.page.query_selector("#verifyCodeContain img")
                if img_element:
                    img_bytes = img_element.screenshot()
                    code = ocr_helper.solve_captcha(img_bytes)
                    if code:
                        print(f"🤖 OCR 辨識結果為: [{code}]")
                        self.page.fill("#in_verifyCode", code)
                    else:
                        print("⚠️ OCR 未能辨識，請在瀏覽器輸入驗證碼...")
            except Exception as e:
                print(f"⚠️ OCR 過程異常: {e}，請手動確認驗證碼。")
        else:
            print("ℹ️ 系統當前未啟用圖形驗證碼，直接送出登入。")

        self.page.click("#btn_login")

        print("⏳ 等待系統登入驗證中...")
        try:
            self.page.wait_for_url("**/eDocM.html*", timeout=25000)
            print("✅ 成功登入公文系統首頁！")
            self._wait_js("$('#btn_mp').length > 0", timeout_ms=5000)
            return True
        except Exception as e:
            if "eDocM.html" in self.page.url:
                print("✅ 成功登入公文系統首頁！")
                return True
            print(f"⚠️ 尚未偵測到登入成功 ({e})，請確認瀏覽器畫面...")
            return False

    def open_document_box(self):
        """切換至公文夾 (若已在公文夾且清單已載入則強制刷新同步伺服器最新公文)"""
        print("\n📂 [3/5] 切換至公文夾 (待辦公文)...")
        # 若當前有開啟中的公文檢視分頁，先安全關閉回到清單
        try:
            self.page.evaluate("""() => {
                if (typeof theAOL !== 'undefined' && theAOL.getCurrFolio && theAOL.getCurrFolio()) {
                    theAOL.closeCurrFolio();
                }
            }""")
        except Exception:
            pass

        already_in_box = self.page.evaluate("$('#todolist_tb:visible').length > 0")
        if not already_in_box:
            self.page.wait_for_selector("#btn_mp", timeout=20000)
            self.page.click("#btn_mp")
        else:
            # 若已在公文夾中（例如常駐 CDP 保持開啟），主動觸發「重取」同步伺服器最新進件
            try:
                print("🔄 執行待辦公文即時重取 (強制同步伺服器最新進件)...")
                reloaded = self.page.evaluate("""() => {
                    try {
                        if (typeof theSSO !== 'undefined' && theSSO.MP && theSSO.MP.todolist && typeof theSSO.MP.todolist.load === 'function') {
                            theSSO.MP.todolist.load();
                            return true;
                        }
                    } catch(e) {}
                    return false;
                }""")
                if not reloaded and self.page.is_visible("#btn_reload"):
                    self.page.click("#btn_reload")
            except Exception as e:
                print(f"⚠️ 刷新待辦公文提示: {e}")

        # 核心防呆：等待 DOM 表格就緒、AJAX 背景請求完畢 ($.active === 0)，並確保 builder 資料模型載入
        self.page.wait_for_selector("#todolist_tb", timeout=20000)
        self._wait_js(
            "typeof theSSO !== 'undefined' && theSSO.MP && theSSO.MP.todolist && theSSO.MP.todolist.builder && "
            "typeof theSSO.MP.todolist.builder.getFolderItemCount === 'function' && "
            "(typeof $ === 'undefined' || $.active === 0)",
            timeout_ms=10000
        )
        time.sleep(0.5)
        print("✅ 公文匣清單載入完成。")

    def get_pending_docs(self, kw: str = None) -> list:
        """掃描待處理匣中之待簽辦公文，並自動附加處室智慧預判分類號與建議擬辦"""
        search_desc = f"包含「{kw}」之" if kw else "所有"
        print(f"\n🔎 [4/5] 掃描「待處理」匣中{search_desc}待簽辦公文...")

        js_scan = """(kw) => {
            let b = (typeof theSSO !== 'undefined' && theSSO.MP && theSSO.MP.todolist) ? theSSO.MP.todolist.builder : null;
            let pendingCount = (b && typeof b.getFolderItemCount === 'function') ? b.getFolderItemCount('待處理') : null;
            let rows = $('.sData #todolist_tb tbody tr, #todolist_tb tbody tr');
            let results = [];
            let seen = new Set();

            rows.each(function() {
                let tr = $(this);
                let dNo = tr.find('[data-prop="docNo"]').text().trim();
                let subj = tr.find('[data-prop="subject"]').text().trim();
                let text = tr.text().replace(/\\s+/g, ' ').trim();
                if (!dNo) {
                    // 支援跨年度民國年文號 (如 114xxxxxxx, 115xxxxxxx, 116xxxxxxx)
                    let m = text.match(/\\b1\\d{2}\\d{7}\\b/);
                    if (m) dNo = m[0];
                }
                if (!dNo || seen.has(dNo)) return;
                seen.add(dNo);

                let obj = b ? b.getDocByDocNo(dNo) : null;
                let folder = (obj ? (obj.folder || (obj.ODWMSG ? obj.ODWMSG.FOLDER : '')) : '') || '';
                let subject = (subj || (obj ? obj.subject : text) || '').toString().trim();
                let fromOrg = (obj ? (obj.sourceOrgName || (obj.ODWMSG ? obj.ODWMSG.FROM_ORG_NAME : '')) : '') || tr.find('[data-prop="fromOrg"]').text() || '';
                fromOrg = fromOrg.toString().trim();
                let dueDate = (obj ? (obj.dueDate || (obj.ODWMSG ? obj.ODWMSG.DUE_DATE : '')) : '') || tr.find('[data-prop="dueDate"]').text() || '';
                dueDate = dueDate.toString().replace('€', '').trim();

                let matchKw = !kw || subject.includes(kw) || text.includes(kw);
                if (folder === '待處理' && matchKw) {
                    results.push({
                        docNo: dNo,
                        subject: subject,
                        fromOrg: fromOrg,
                        dueDate: dueDate,
                        folder: folder
                    });
                }
            });
            return {
                pendingCount: pendingCount,
                results: results,
                rowCount: rows.length
            };
        }"""

        pending_list = []
        # 雙重防護輪詢：若無關鍵字過濾且 builder 待處理件數大於目前 DOM 找到之件數，等待 DOM 渲染完成
        for retry in range(10):
            scan_data = self.page.evaluate(js_scan, kw)
            pending_count = scan_data.get("pendingCount")
            results = scan_data.get("results", [])

            if kw is None and pending_count is not None and pending_count > len(results) and retry < 9:
                time.sleep(0.5)
                continue

            pending_list = results
            break

        # 為每筆待處理公文預先計算「預判分類號/年限」與「智慧建議擬辦」
        for d in pending_list:
            cls_no, keep_yr, cls_desc = determine_classification(
                d["subject"], dept=self.department, custom_default_cls=self.default_cls
            )
            d["pred_cls"] = cls_no
            d["pred_keep"] = keep_yr
            d["pred_cls_desc"] = cls_desc
            d["suggested_opinion"] = suggest_opinion_by_subject(d["subject"], default_opinion=self.opinion)

        return pending_list

    def get_pending_study_docs(self, kw: str = None) -> list:
        """相容性別名：掃描研習或待處理公文"""
        return self.get_pending_docs(kw)

    def display_and_select_docs(self, docs: list) -> list:
        """終端展示待簽辦清單（含預判分類與建議擬辦）供使用者確認與挑選"""
        dept_info = manage_config.DEPARTMENT_PRESETS.get(self.department, manage_config.DEPARTMENT_PRESETS["general_it"])
        print("\n" + "=" * 100)
        print(f"📋【待簽辦公文清單核對 (待處理匣)】 處室模式：{dept_info['name']} | 預設動作：{self.default_action}")
        print("=" * 100)

        if not docs:
            print("🎉 待處理匣中目前沒有任何待簽辦的公文（已全數處理完畢）！")
            print("=" * 100)
            return []

        print(f"🎯 待處理匣中共有 {len(docs)} 筆待簽辦公文：\n")
        print(f"{'序號':<4} {'公文文號':<12} {'預判分類':<10} {'來文機關':<16} {'期限':<9} {'主旨摘要 (與智慧建議擬辦)'}")
        print("-" * 100)
        for i, d in enumerate(docs, 1):
            subj = d['subject'][:34] + ("..." if len(d['subject']) > 34 else "")
            cls_tag = f"{d.get('pred_cls', '415')}/{d.get('pred_keep', '5')}年"
            sug_op = d.get("suggested_opinion", self.opinion)
            sug_hint = f" 💡建議:[{sug_op}]" if sug_op != self.opinion else ""
            print(f"{i:<4} {d['docNo']:<12} {cls_tag:<10} {d.get('fromOrg', '')[:14]:<16} {d.get('dueDate', ''):<9} {subj}{sug_hint}")

        print("-" * 100)
        print("💬【常用擬辦快捷代號】：", end="")
        sc_items = [f"@{k}={v}" for k, v in list(self.opinion_shortcuts.items())[:5]]
        print(" | ".join(sc_items))
        print("👉 請輸入要簽辦的公文序號、自訂擬辦內文（或快捷碼 @1~@7）與分類號（選填）：")
        print("   - 範例 1（指定擬辦或快捷碼）：輸入「1.存查」或「2.@2」或「2.報名參加」")
        print("   - 範例 2（自訂擬辦 + 修改分類號）：如「3，依規定辦理，611」或「1，@2，211；2，報名參加，415」")
        print("   - 範例 3（臨時指定簽核動作）：如「1，存查，611，歸檔」或「1，擬請核示，415，送請簽核」")
        print(f"   - 範例 4：僅輸入序號如「1 2」或「all」或按 [Enter]（預設擬辦「{self.opinion}」+ 系統預判分類）")
        print("   - 輸入「q」：取消本次作業")

        choice = input(f"\n請輸入您的選擇 [預設 all:{self.opinion}]: ").strip()
        if choice.lower() == 'q':
            print("🛑 使用者取消執行後續作業。")
            return []

        selected = parse_selection_tokens(choice, docs, default_opinion=self.opinion, shortcuts=self.opinion_shortcuts)
        print(f"✅ 您共選取了 {len(selected)} 筆公文進行簽辦處理：")
        for s in selected:
            if s.get("custom_cls"):
                c_no, c_keep, _ = get_classification_by_code(s["custom_cls"])
                cls_txt = f"自訂分類: {c_no} ({c_keep}年)"
            else:
                cls_txt = f"預判分類: {s.get('pred_cls', '415')} ({s.get('pred_keep', '5')}年)"
            act_txt = s.get("custom_action") or self.default_action
            print(f"   • 文號: {s['docNo']} | 擬辦: 「{s.get('opinion', self.opinion)}」 | {cls_txt} | 動作: {act_txt}")
        return selected

    def _get_doc_save_dir(self, doc_no: str, subject: str) -> str:
        """根據使用者設定的備份路徑與歸檔結構 (flat 或 year_month) 取得儲存目錄"""
        clean_subj = sanitize_filename(subject)[:30]
        folder_name = f"[{doc_no}]_{clean_subj}"
        if self.folder_structure == "year_month":
            now = datetime.now()
            roc_year = f"{now.year - 1911}年"
            month_str = f"{now.month:02d}月"
            return os.path.join(self.target_folder, roc_year, month_str, folder_name)
        return os.path.join(self.target_folder, folder_name)

    def process_selected_study_docs(self, docs_to_process: list) -> list:
        """針對選取的公文執行：IC卡預檢 -> 下載備份 -> 簡易簽辦 -> 智慧/自訂分類 -> 送簽核/歸檔 -> 自然人憑證加簽 -> 累加當日報表"""
        if not docs_to_process:
            print("ℹ️ 無選取任何公文，結束處理。")
            return []

        # 簽辦前 IC 卡讀卡機硬體預檢
        card_ok, card_msg = check_smart_card_reader()
        print(f"\n💳 [憑證讀卡機預檢] {card_msg}")
        if not card_ok and sys.stdin.isatty():
            ans = input("⚠️ 尚未偵測到自然人憑證 IC 卡！請插妥卡片後按 [Enter] 繼續，或輸入 'q' 取消: ").strip().lower()
            if ans == 'q':
                print("🛑 已取消簽辦作業。")
                return []

        print("\n========================================================")
        print(f"🚀 開始執行公文線上簽辦與備份程序 (共 {len(docs_to_process)} 筆)...")
        print(f"📁 備份目標路徑: {self.target_folder}")
        print("========================================================")

        os.makedirs(self.target_folder, exist_ok=True)
        records = []

        for idx, doc in enumerate(docs_to_process, 1):
            doc_no = doc["docNo"]
            subject = doc["subject"]
            save_dir = self._get_doc_save_dir(doc_no, subject)
            os.makedirs(save_dir, exist_ok=True)

            print(f"\n--------------------------------------------------------------")
            print(f"📌 處理第 ({idx}/{len(docs_to_process)}) 筆: 文號 {doc_no}")
            print(f"   主旨: {subject}")
            print(f"   備份目錄: {save_dir}")
            print(f"--------------------------------------------------------------")

            extracted_files = []
            self.dialog_errors = []
            status_desc = "處理失敗"

            raw_opinion = doc.get("opinion", self.opinion or "存查")
            expanded_opinion = expand_opinion_shortcut(str(raw_opinion), self.opinion_shortcuts)
            opinion_clean = expanded_opinion.strip().rstrip('。.,') or "存查"
            opinion_para = f"{opinion_clean}。"
            opinion_comment = opinion_clean

            if doc.get("custom_cls"):
                cls_no, keep_yr, cls_desc = get_classification_by_code(doc["custom_cls"], subject)
            else:
                cls_no, keep_yr, cls_desc = determine_classification(
                    subject, dept=self.department, custom_default_cls=self.default_cls
                )

            desired_action = doc.get("custom_action") or self.default_action or "送請簽核"
            action_text = desired_action

            try:
                # 1. 開啟公文檢核畫面 (動態偵測取代固定 5 秒等待)
                print("   📖 [步驟 1/6] 開啟公文編輯檢核視窗...")
                self.page.evaluate("""(dNo) => {
                    let b = theSSO.MP.todolist.builder;
                    let s = b.getDocByDocNo(dNo);
                    theSSO.MP.openDocWithAOL(localStorage.Artifact, s, 'todolist', true);
                }""", doc_no)
                self._wait_js(
                    "typeof theAOL !== 'undefined' && theAOL.getCurrFolio && !!theAOL.getCurrFolio() && ($('a:contains(\"簡易簽辦\")').length > 0 || $('#btnFolioCmds').length > 0)",
                    timeout_ms=8000
                )
                time.sleep(0.5)

                # 2. 執行「簡易簽辦」加入文稿 (動態偵測草稿模型就緒，取代固定 4 秒等待)
                print("   📝 [步驟 2/6] 點選「簡易簽辦」並加入空白公文稿...")
                has_draft = self.page.evaluate("""() => {
                    let folio = typeof theAOL !== 'undefined' ? theAOL.getCurrFolio() : null;
                    return folio && folio.getCurrDraftModel ? !!folio.getCurrDraftModel() : false;
                }""")
                if not has_draft:
                    self.page.evaluate("""() => {
                        let a = $('a:contains("簡易簽辦")');
                        a.trigger('click');
                        let btn = a.find('button');
                        if (btn.length > 0) btn.trigger('click');
                    }""")
                    self._wait_js(
                        "(() => { let f = typeof theAOL !== 'undefined' ? theAOL.getCurrFolio() : null; return !!(f && f.getCurrDraftModel && f.getCurrDraftModel()); })()",
                        timeout_ms=6500
                    )
                    time.sleep(0.4)
                else:
                    print("      ℹ️ 該公文已具備文稿。")

                # 3. 在文稿及簽核意見欄位中填寫擬辦內文
                print(f"   ✍️ [步驟 3/6] 在「簡易簽辦」文稿擬辦填入「{opinion_para}」、簽核意見填入「{opinion_comment}」...")
                set_res = self.page.evaluate("""(opt) => {
                    let log = [];
                    let folio = typeof theAOL !== 'undefined' ? theAOL.getCurrFolio() : null;
                    let dm = folio ? folio.getCurrDraftModel() : null;
                    if (dm && dm.text) {
                        try {
                            // 段落[1] 為簡易簽辦公文主旨 (防止新建空白公文出現 #主旨不可為空白)
                            dm.text('/空白公文/段落[1]/文字', opt.subject);
                            log.push('dm.text subj OK');
                        } catch(e) {
                            log.push('dm.text subj err: ' + e);
                        }
                        try {
                            // 段落[2] 為簡易簽辦之擬辦內文
                            dm.text('/空白公文/段落[2]/文字', opt.para);
                            log.push('dm.text para OK');
                        } catch(e) {
                            log.push('dm.text para err: ' + e);
                        }
                    }

                    let spanSubj = $('span[sync-path="/空白公文/段落[1]/文字"]');
                    if (spanSubj.length > 0) {
                        spanSubj.text(opt.subject).trigger('input').trigger('change');
                        log.push('spanSubj OK');
                    }

                    let span = $('span[sync-path="/空白公文/段落[2]/文字"]');
                    if (span.length > 0) {
                        span.text(opt.para).trigger('input').trigger('change');
                        log.push('span OK');
                    }

                    let ta = $('.signer_comment textarea');
                    if (ta.length > 0) {
                        ta.val(opt.comment).trigger('input').trigger('change');
                        log.push('textarea OK');
                    }
                    $('.comment_text.editable').text(opt.comment);

                    return log;
                }""", {"para": opinion_para, "comment": opinion_comment, "subject": subject})
                print(f"      填寫結果: {set_res}")
                time.sleep(0.3)

                # 4. 下載完整 ZIP 封包並解壓縮至備份資料夾
                print("   📥 [步驟 4/6] 下載公文稿件 PDF 及附件檔案...")
                try:
                    self.page.wait_for_selector("#btnFolioCmds", timeout=6000)
                    try:
                        self.page.click("#btnFolioCmds", timeout=3000)
                    except Exception:
                        self.page.evaluate("$('#btnFolioCmds').trigger('click')")
                    self._wait_js("$('#menuFolio a:visible').length > 0", timeout_ms=2500)

                    with self.page.expect_download(timeout=12000) as download_info:
                        try:
                            self.page.click("#menuFolio a:has-text('另存稿件PDF檔及附件')", timeout=3000)
                        except Exception:
                            self.page.evaluate("$('#menuFolio a:contains(\"另存稿件PDF檔及附件\")').trigger('click')")

                    download = download_info.value
                    zip_path = os.path.join(save_dir, f"{doc_no}.zip")
                    download.save_as(zip_path)
                    print(f"   ✅ 已成功下載公文封包: {os.path.basename(zip_path)}")

                    try:
                        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                            extracted_files = zip_ref.namelist()
                            zip_ref.extractall(save_dir)
                        print(f"   📂 成功解壓縮 {len(extracted_files)} 個檔案至備份資料夾。")
                    except Exception as ze:
                        print(f"   ⚠️ 解壓縮過程提示: {ze}")
                except Exception as de:
                    print(f"   ℹ️ 封包下載提示 (已跳過或無附加文稿): {de}")

                # 5. 設定分類號與保存年限
                print(f"   🏷️ [步驟 5/6] 設定分類號為 [{cls_no}]、保存年限為 [{keep_yr}年] ({cls_desc})...")
                self.page.evaluate("""(data) => {
                    theAOL.docObj.set2('aol', 'ODWMSG', {'FILE_CLS': data.cls, 'KEEP_YEAR': data.keep});
                    let folio = typeof theAOL !== 'undefined' ? theAOL.getCurrFolio() : null;
                    let dm = folio ? folio.getCurrDraftModel() : null;
                    if (dm && dm.text) {
                        try { dm.text('/空白公文/分類號', data.cls); } catch(e){}
                        try { dm.text('/空白公文/保存年限', data.keep); } catch(e){}
                        try { dm.text('//分類號', data.cls); } catch(e){}
                        try { dm.text('//保存年限', data.keep); } catch(e){}
                    }
                    // 透過系統專用 theCustom.setValue 確保簡易簽辦文稿與內部模型同步寫入
                    if (typeof theCustom !== 'undefined' && theCustom.setValue) {
                        try { theCustom.setValue("分類號", data.cls, true); } catch(e){}
                        try { theCustom.setValue("保存年限", data.keep, true); } catch(e){}
                    }
                    // 同步直接更新畫面上 span 元素內容
                    let spanCls = $('span[sync-path="/空白公文/分類號"], span[aid="分類號"]');
                    if (spanCls.length > 0) {
                        spanCls.text(data.cls).trigger('input').trigger('change').trigger('apply');
                    }
                    let spanKeep = $('span[sync-path="/空白公文/保存年限"], span[aid="保存年限"]');
                    if (spanKeep.length > 0) {
                        spanKeep.text(data.keep).trigger('input').trigger('change').trigger('apply');
                    }
                    if ($('#txClsNo').length > 0) $('#txClsNo').val(data.cls).trigger('input').trigger('change');
                    if ($('#txKeepYear').length > 0) $('#txKeepYear').val(data.keep).trigger('input').trigger('change');
                }""", {"cls": cls_no, "keep": keep_yr})
                time.sleep(0.3)

                # 6. 設定處理方式與呈核對象 (支援個人化設定之預設動作與呈核對象姓名)
                approver_desc = f" (指定對象: {self.approver_name})" if self.approver_name else ""
                print(f"   📬 [步驟 6/6] 設定處理方式為 [{desired_action}]{approver_desc}...")
                action_text = self.page.evaluate("""(cfg) => {
                    // 若設定了指定呈核主管姓名，嘗試在核決/傳送對象下拉選單中配對
                    if (cfg.approver) {
                        let selectors = ['#ddlApply', '#chooseB', 'select.receiver', '#ddlReceiver'];
                        for (let sel of selectors) {
                            let ddl = $(sel);
                            if (ddl.length > 0) {
                                let optApp = ddl.find('option:contains("' + cfg.approver + '")');
                                if (optApp.length > 0) {
                                    ddl.val(optApp.first().val()).trigger('change');
                                }
                            }
                        }
                    }

                    // 優先選擇使用者指定的處理方式 (如 送請簽核 / 歸檔 / 辦畢)
                    let preferred = [cfg.action, "送請簽核", "歸檔", "辦畢"];
                    for (let act of preferred) {
                        if (!act) continue;
                        let opt = $('#chooseA option:contains("' + act + '")');
                        if (opt.length > 0) {
                            $('#chooseA').val(opt.first().val()).trigger('change');
                            // 切換 chooseA 後若動態刷新出傳送對象選單，再次確認指定主管
                            if (cfg.approver) {
                                let ddlAfter = $('#ddlApply, #chooseB');
                                ddlAfter.each(function() {
                                    let o = $(this).find('option:contains("' + cfg.approver + '")');
                                    if (o.length > 0) $(this).val(o.first().val()).trigger('change');
                                });
                            }
                            return act;
                        }
                    }
                    return $('#chooseA option:selected').text().trim() || '傳送';
                }""", {"action": desired_action, "approver": self.approver_name})
                print(f"      選定處理方式: [{action_text}]")
                time.sleep(0.5)

                # 點擊「傳送」
                print("   📤 點擊「傳送」送出系統簽核...")
                self.dialog_errors = []
                try:
                    self.page.click("#btnSubmit", timeout=5000)
                except Exception:
                    self.page.evaluate("""() => $('#btnSubmit').trigger('click')""")

                # 7. 自然人憑證加簽處理 (每 0.3 秒高頻偵測，一彈出立即填入)
                print("   🔑 偵測並處理自然人憑證電子簽章...")
                for wait_step in range(60):
                    time.sleep(0.35)
                    if self.dialog_errors:
                        break
                    has_pin_dialog = self.page.evaluate("""() => {
                        return $('#pincodeText:visible, #dlgPincode:visible').length > 0;
                    }""")
                    if has_pin_dialog:
                        elapsed = round((wait_step + 1) * 0.35, 1)
                        print(f"      🔑 偵測到自然人憑證「輸入金鑰密碼」對話框！(耗時 {elapsed} 秒)")
                        if self.cert_pin:
                            print("      🔐 自動填入 PIN 碼並送出簽章...")
                            self.page.evaluate("""(pin) => {
                                let inp = $('#pincodeText');
                                inp.val(pin).trigger('input').trigger('change');
                                let okBtn = $('#dlgPincode #OKBtn, a#OKBtn, #OKBtn');
                                if (okBtn.length > 0) {
                                    okBtn.trigger('click');
                                } else {
                                    $('a:contains("確定"), button:contains("確定")').filter(':visible').trigger('click');
                                }
                            }""", self.cert_pin)

                            print("      ⏳ 等待電子簽章加簽完成與系統傳送...")
                            for wait_cnt in range(60):
                                time.sleep(0.5)
                                if self.dialog_errors:
                                    break
                                is_submitted = self.page.evaluate("""() => {
                                    let aolVisible = $('#aol:visible').length > 0;
                                    let folio = (typeof theAOL !== 'undefined' && theAOL.getCurrFolio) ? theAOL.getCurrFolio() : null;
                                    let pinStillOpen = $('#pincodeText:visible, #dlgPincode:visible').length > 0;
                                    let loading = $('#loading:visible, .loading:visible, .ui-loading:visible').length > 0;
                                    if (!aolVisible && !folio && !loading && !pinStillOpen) return true;
                                    return false;
                                }""")
                                if is_submitted:
                                    print("      ✅ 自然人憑證簽章與公文傳送作業順利完成！")
                                    break
                            break
                        else:
                            print("      ⏳ 正在等待您於畫面中輸入 PIN 碼並按下確定...")
                            for _ in range(120):
                                time.sleep(0.5)
                                if self.page.evaluate("""() => $('#pincodeText:visible, #dlgPincode:visible').length === 0"""):
                                    print("      ✅ 憑證對話框已完成簽核關閉！")
                                    break
                            break

                time.sleep(1.0)

                # 若尚未自動返回公文匣，才執行安全關閉
                self.page.evaluate("""() => {
                    let folio = (typeof theAOL !== 'undefined' && theAOL.getCurrFolio) ? theAOL.getCurrFolio() : null;
                    if (folio) {
                        if (typeof theAOL.closeCurrFolio === 'function') {
                            theAOL.closeCurrFolio();
                        } else {
                            $('#btnClose').trigger('click');
                        }
                    }
                }""")
                self._wait_js("$('#todolist_tb:visible').length > 0", timeout_ms=6000)
                time.sleep(1.0)

                # 檢查傳送過程是否有錯誤提示
                if any("未插入IC卡" in err for err in self.dialog_errors):
                    status_desc = "失敗: 讀卡機未偵測到自然人憑證IC卡"
                    print("   ⚠️ 傳送未完成：讀卡機未偵測到自然人憑證 IC 卡，請確認卡片已正確插妥！")
                elif any("失敗" in err for err in self.dialog_errors):
                    err_msg = [err for err in self.dialog_errors if "失敗" in err][0]
                    status_desc = f"傳送失敗: {err_msg[:40]}"
                    print(f"   ⚠️ 系統傳送提示失敗: {err_msg}")
                else:
                    status_desc = f"已完成簡易簽辦({opinion_clean})並執行{action_text}"
                    print(f"   🎉 文號 {doc_no} 已順利完成簽辦送出與備份！(擬辦: {opinion_para})")

            except Exception as e:
                print(f"   ❌ 處理文號 {doc_no} 時發生異常: {e}")
                status_desc = f"異常: {e}"

            records.append({
                "序號": idx,
                "公文文號": str(doc_no),
                "來文機關": doc.get("fromOrg", ""),
                "辦理期限": doc.get("dueDate", ""),
                "公文主旨": subject,
                "擬辦內文": opinion_clean,
                "分類號": str(cls_no),
                "保存年限": f"{keep_yr}年" if not str(keep_yr).endswith("年") and str(keep_yr) != "永久" else str(keep_yr),
                "類別說明": cls_desc,
                "辦理方式": f"簡易簽辦 ({opinion_clean}) / {action_text}",
                "辦理狀態": status_desc,
                "送出時間": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "備份目錄": save_dir,
                "檔案清單": ", ".join(extracted_files) if extracted_files else f"{doc_no}.zip"
            })

            # 若第一筆就因為沒插 IC 卡失敗，且後面還有多筆公文，主動中止避免重複白跑
            if "未插入IC卡" in status_desc and idx < len(docs_to_process):
                print("   🛑 偵測到自然人憑證 IC 卡未插入，為避免後續公文重複失敗，已自動暫停後續批次送出。")
                break

        self.processed_records.extend(records)

        # 產生日期的存查清單檔案 (自動合併當日既有紀錄，不覆蓋早上的簽辦紀錄)
        self.export_daily_checklist(records)
        return records

    def export_daily_checklist(self, records: list):
        """產生以當天日期命名的存查清單檔案 (Excel, CSV, Markdown)，支援當日多次執行自動合併累加"""
        if not records:
            return

        today_str = datetime.now().strftime("%Y%m%d")
        today_display = datetime.now().strftime("%Y年%m月%d日")

        excel_path = os.path.join(self.target_folder, f"{today_str}_公文存查清單.xlsx")
        csv_path = os.path.join(self.target_folder, f"{today_str}_公文存查清單.csv")
        md_path = os.path.join(self.target_folder, f"{today_str}_公文存查清單.md")

        merged_records = []
        if os.path.exists(csv_path):
            try:
                old_df = pd.read_csv(csv_path, dtype=str).fillna("")
                merged_records = old_df.to_dict(orient="records")
            except Exception:
                merged_records = []

        # 依公文文號合併更新 (若同文號重跑則更新為最新狀態，新文號則往後累加)
        by_doc_no = {str(r.get("公文文號", "")): r for r in merged_records if r.get("公文文號")}
        for r in records:
            by_doc_no[str(r["公文文號"])] = r

        final_records = list(by_doc_no.values())
        for i, r in enumerate(final_records, 1):
            r["序號"] = i

        df = pd.DataFrame(final_records)

        # 匯出 Excel
        try:
            df.to_excel(excel_path, index=False, engine="openpyxl")
            print(f"\n📊 [清單更新 (當日累計 {len(final_records)} 筆)] Excel 報表: {excel_path}")
        except Exception as e:
            print(f"⚠️ 匯出 Excel 失敗 (請確認檔案未在 Excel 中開啟鎖定): {e}")

        # 匯出 CSV (帶 UTF-8 BOM)
        try:
            df.to_csv(csv_path, index=False, encoding="utf-8-sig")
            print(f"📄 [清單更新 (當日累計 {len(final_records)} 筆)] CSV 清單: {csv_path}")
        except Exception as e:
            print(f"⚠️ 匯出 CSV 失敗: {e}")

        # 匯出 Markdown
        try:
            dept_name = manage_config.DEPARTMENT_PRESETS.get(self.department, manage_config.DEPARTMENT_PRESETS["general_it"])["name"]
            md_content = f"# {today_display} 公文簽辦與備份清單\n\n"
            md_content += f"- 最後更新時間：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            md_content += f"- 處室範本：`{dept_name}`\n"
            md_content += f"- 備份總目錄：`{self.target_folder}`\n"
            md_content += f"- 當日累計處理筆數：{len(final_records)} 筆 (本次新增/更新 {len(records)} 筆)\n\n"
            md_content += "| 序號 | 文號 | 分類 | 來文機關 | 辦理期限 | 主旨 | 擬辦內文 | 狀態 | 檔案數量 |\n"
            md_content += "| :---: | :---: | :---: | :---: | :---: | :--- | :--- | :---: | :---: |\n"
            for r in final_records:
                f_list = str(r.get('檔案清單', ''))
                f_cnt = len([x for x in f_list.split(',') if x.strip()]) if f_list else 0
                cls_tag = f"{r.get('分類號', '')} ({r.get('保存年限', '')})"
                op_tag = r.get('擬辦內文', '存查')
                subj_short = str(r.get('公文主旨', ''))[:30]
                md_content += f"| {r['序號']} | `{r['公文文號']}` | {cls_tag} | {r.get('來文機關', '')} | {r.get('辦理期限', '')} | {subj_short}... | **{op_tag}** | **{r.get('辦理狀態', '')}** | {f_cnt} 件 |\n"

            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md_content)
            print(f"📝 [清單更新 (當日累計 {len(final_records)} 筆)] Markdown 報告: {md_path}")
        except Exception as e:
            print(f"⚠️ 匯出 Markdown 失敗: {e}")

    def close(self, keep_browser: bool = False):
        """關閉連線資源 (若啟用 CDP 常駐加速或 keep_browser=True，則保留已登入的瀏覽器視窗供下一步驟秒速重用)"""
        try:
            if not keep_browser and not self.use_cdp_reuse and self.browser:
                self.browser.close()
        except Exception:
            pass
        try:
            if self.playwright:
                self.playwright.stop()
        except Exception:
            pass
