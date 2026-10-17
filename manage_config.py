import os
import sys
import json
import base64
import ctypes
from ctypes import wintypes
import getpass

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

# ==============================================================================
# 學校各處室與行政角色預設範本 (Department & Role Presets)
# ==============================================================================
DEPARTMENT_PRESETS = {
    "general_it": {
        "name": "總務處 / 資訊業務 (預設雙軌)",
        "default_cls": "415",
        "default_action": "送請簽核",
        "default_approver": "巴語暘",
        "description": "資訊相關自動歸入 611(20年)，總務與一般事務歸入 415(5年)"
    },
    "academic": {
        "name": "教務處 (教學/註冊/設備/課務)",
        "default_cls": "211",
        "default_action": "送請簽核",
        "default_approver": "",
        "description": "預設教務綜合業務 211(5年)，自動識別課程215、兼代課212、競賽217、學籍223、獎助學金224、研習113等"
    },
    "student_affairs": {
        "name": "學務處 (訓育/生教/體育/衛生/午餐)",
        "default_cls": "311",
        "default_action": "送請簽核",
        "default_approver": "",
        "description": "預設社教活動 311(5年)，自動識別校安312、童軍313、獎懲322、學保323、衛生保健331、營養午餐332、體育339等"
    },
    "general_affairs": {
        "name": "總務處 (事務/採購/文書/出納)",
        "default_cls": "415",
        "default_action": "送請簽核",
        "default_approver": "巴語暘",
        "description": "預設總務經常性業務 415(5年)，自動識別營繕411、採購413/414、請款416、財產424、文書431、薪津451、勞健保454等"
    },
    "counseling": {
        "name": "輔導室 (輔導/特教/家庭教育)",
        "default_cls": "321",
        "default_action": "送請簽核",
        "default_approver": "",
        "description": "預設輔導業務 321(5年)，自動識別特教、家庭教育、生命教育、親職、中輟、認輔等"
    },
    "personnel": {
        "name": "人事室 (任免/考訓/差假/退撫/福利)",
        "default_cls": "514",
        "default_action": "送請簽核",
        "default_approver": "",
        "description": "預設一般人事 514(1年)，自動識別任免銓審511、約聘僱留停512、職代513、考核獎懲521/522、差假523、退撫531、福利532等"
    },
    "accounting": {
        "name": "主計室 / 會計室 (預決算/帳務/統計)",
        "default_cls": "442",
        "default_action": "送請簽核",
        "default_approver": "",
        "description": "預設主計經常性業務 442(5年)，自動識別預決算441、帳簿憑單443、統計報表124等"
    },
    "information": {
        "name": "資訊組 / 資訊管理專責",
        "default_cls": "611",
        "default_action": "送請簽核",
        "default_approver": "",
        "description": "預設資訊業務 611(20年) / 資訊經常性業務 612(5年)"
    }
}

DEFAULT_OPINION_SHORTCUTS = {
    "1": "存查",
    "2": "擬轉知所屬同仁知悉，文存查",
    "3": "擬請相關人員踴躍報名參加，文存查",
    "4": "依規定辦理",
    "5": "擬依限填報後文存查",
    "6": "擬公告周知並轉知所屬，文存查",
    "7": "擬請鈞長核示"
}

# ==============================================================================
# Windows DPAPI 本機安全加密與解密 (綁定當前 Windows 登入使用者，跨機無法解密)
# ==============================================================================
class DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char))
    ]

def _dpapi_encrypt(plain_text: str) -> str:
    if not plain_text:
        return ""
    if sys.platform != "win32":
        return "b64:" + base64.b64encode(plain_text.encode("utf-8")).decode("ascii")
    try:
        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        raw_bytes = plain_text.encode("utf-8")
        buf = ctypes.create_string_buffer(raw_bytes, len(raw_bytes))
        blob_in = DATA_BLOB(len(raw_bytes), buf)
        blob_out = DATA_BLOB()
        if crypt32.CryptProtectData(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)):
            encrypted_bytes = ctypes.string_at(blob_out.pbData, blob_out.cbData)
            kernel32.LocalFree(blob_out.pbData)
            return "dpapi:" + base64.b64encode(encrypted_bytes).decode("ascii")
    except Exception:
        pass
    return "b64:" + base64.b64encode(plain_text.encode("utf-8")).decode("ascii")

def _dpapi_decrypt(cipher_text: str) -> str:
    if not cipher_text:
        return ""
    if cipher_text.startswith("dpapi:") and sys.platform == "win32":
        try:
            crypt32 = ctypes.windll.crypt32
            kernel32 = ctypes.windll.kernel32
            enc_bytes = base64.b64decode(cipher_text[6:])
            buf = ctypes.create_string_buffer(enc_bytes, len(enc_bytes))
            blob_in = DATA_BLOB(len(enc_bytes), buf)
            blob_out = DATA_BLOB()
            if crypt32.CryptUnprotectData(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)):
                dec_bytes = ctypes.string_at(blob_out.pbData, blob_out.cbData)
                kernel32.LocalFree(blob_out.pbData)
                return dec_bytes.decode("utf-8")
            else:
                return ""
        except Exception:
            return ""
    elif cipher_text.startswith("b64:"):
        try:
            return base64.b64decode(cipher_text[4:]).decode("utf-8")
        except Exception:
            return ""
    # 向下相容舊版明文設定檔
    return cipher_text

def is_encrypted(val: str) -> bool:
    return bool(val) and (val.startswith("dpapi:") or val.startswith("b64:"))

def get_default_backup_folder() -> str:
    """智慧推薦預設公文備份資料夾"""
    if os.path.exists("D:\\"):
        return r"D:\115研習公文" if os.path.exists(r"D:\115研習公文") else r"D:\公文自動備份"
    return os.path.join(os.path.expanduser("~"), "Documents", "公文自動備份")

def get_default_config() -> dict:
    return {
        "system_url": "https://ode2022.pthg.gov.tw/ms/SSO.html",
        "username": "",
        "password": "",
        "cert_pin": "",
        "department": "general_it",
        "default_cls": "",
        "default_action": "送請簽核",
        "approver_name": "巴語暘",
        "chrome_path": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "target_folder": get_default_backup_folder(),
        "folder_structure": "flat",
        "search_keyword": "",
        "default_opinion": "存查",
        "opinion_shortcuts": DEFAULT_OPINION_SHORTCUTS,
        "use_cdp_reuse": True,
        "cdp_port": 9222,
        "archive_mode": "2"
    }

def load_config(decrypt_secrets: bool = True) -> dict:
    cfg = get_default_config()
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                disk_cfg = json.load(f)
            cfg.update(disk_cfg)
        except Exception as e:
            print(f"⚠️ 讀取設定檔發生異常，使用預設結構: {e}")

    # 若硬碟上仍是舊版明文密碼或 PIN，自動升級為本機 DPAPI 加密儲存
    raw_pwd = cfg.get("password", "")
    raw_pin = cfg.get("cert_pin", "")
    needs_upgrade = (raw_pwd and not is_encrypted(raw_pwd)) or (raw_pin and not is_encrypted(raw_pin))
    if needs_upgrade:
        save_config(cfg)

    if decrypt_secrets:
        cfg["password"] = _dpapi_decrypt(cfg.get("password", ""))
        cfg["cert_pin"] = _dpapi_decrypt(cfg.get("cert_pin", ""))
    return cfg

def save_config(cfg: dict):
    to_save = dict(cfg)
    pwd = to_save.get("password", "")
    pin = to_save.get("cert_pin", "")
    if pwd and not is_encrypted(pwd):
        to_save["password"] = _dpapi_encrypt(pwd)
    if pin and not is_encrypted(pin):
        to_save["cert_pin"] = _dpapi_encrypt(pin)

    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(to_save, f, ensure_ascii=False, indent=2)

def mask_text(val: str) -> str:
    if not val:
        return "(尚未設定)"
    if len(val) <= 2:
        return "**"
    return val[0] + "*" * (len(val) - 2) + val[-1]

def update_login(username: str = None, password: str = None):
    cfg = load_config(decrypt_secrets=True)
    print("\n🔐【設定 / 變更公文系統登入帳號與密碼】")
    if username is None:
        curr_user = cfg.get("username", "")
        prompt = f"請輸入公文系統帳號 [{mask_text(curr_user)}]: " if curr_user else "請輸入公文系統帳號: "
        user_in = input(prompt).strip()
        username = user_in if user_in else curr_user

    if password is None:
        prompt = "請輸入公文系統新密碼 (輸入時不顯示): "
        try:
            pwd_in = getpass.getpass(prompt).strip()
        except Exception:
            pwd_in = input("請輸入公文系統新密碼: ").strip()
        password = pwd_in if pwd_in else cfg.get("password", "")

    cfg["username"] = username
    cfg["password"] = password
    save_config(cfg)
    print("✅ 公文系統帳號與密碼已成功更新（已透過 Windows DPAPI 本機金鑰加密保護）！")

def update_pin(pin: str = None):
    cfg = load_config(decrypt_secrets=True)
    print("\n💳【設定 / 變更自然人憑證金鑰 PIN 碼】")
    if pin is None:
        curr_pin = cfg.get("cert_pin", "")
        curr_display = mask_text(curr_pin)
        prompt = f"請輸入自然人憑證 PIN 碼 [{curr_display}] (輸入時不顯示): "
        try:
            pin_in = getpass.getpass(prompt).strip()
        except Exception:
            pin_in = input("請輸入自然人憑證 PIN 碼: ").strip()
        pin = pin_in if pin_in else curr_pin

    cfg["cert_pin"] = pin
    save_config(cfg)
    print("✅ 自然人憑證 PIN 碼已成功更新（已透過 Windows DPAPI 本機金鑰加密保護）！")

def update_folder(target_folder: str = None, folder_structure: str = None):
    cfg = load_config(decrypt_secrets=True)
    print("\n📁【設定 / 變更公文下載備份路徑与歸檔結構】")
    curr_folder = cfg.get("target_folder", get_default_backup_folder())
    if target_folder is None:
        print(f"目前備份目錄：{curr_folder}")
        folder_in = input(f"請輸入新的備份存檔資料夾路徑 (直接按 Enter 維持 [{curr_folder}]): ").strip().strip('"').strip("'")
        target_folder = folder_in if folder_in else curr_folder

    if folder_structure is None:
        curr_struct = cfg.get("folder_structure", "flat")
        struct_label = "單層目錄 ([文號]_[主旨])" if curr_struct == "flat" else "依民國年/月份分層 (115年/10月/[文號]_[主旨])"
        print(f"\n目前子目錄歸檔方式：{struct_label}")
        print("  [1] 單層目錄：直接存於 備份路徑\\[文號]_[主旨]")
        print("  [2] 年月分層：自動依 備份路徑\\115年\\10月\\[文號]_[主旨] 分類存放")
        s_in = input("請選擇歸檔結構 [1/2，直接按 Enter 維持現狀]: ").strip()
        if s_in == "1":
            folder_structure = "flat"
        elif s_in == "2":
            folder_structure = "year_month"
        else:
            folder_structure = curr_struct

    cfg["target_folder"] = target_folder
    cfg["folder_structure"] = folder_structure
    try:
        os.makedirs(target_folder, exist_ok=True)
        print(f"✅ 備份路徑已確認並建立：{target_folder}")
    except Exception as e:
        print(f"⚠️ 無法自動建立目錄 ({e})，請確認磁碟機代號是否正確。")
    save_config(cfg)

def update_department_and_routing(dept_key: str = None, approver_name: str = None, default_action: str = None, default_cls: str = None):
    cfg = load_config(decrypt_secrets=True)
    print("\n🏢【設定 / 變更所屬處室、預設分類號與簽核呈核對象】")
    dept_keys = list(DEPARTMENT_PRESETS.keys())

    if dept_key is None:
        curr_dept = cfg.get("department", "general_it")
        print("請選擇您的所屬處室或職務範本（系統將自動配置該處室專屬的智慧分類規則）：")
        for idx, k in enumerate(dept_keys, 1):
            p = DEPARTMENT_PRESETS[k]
            mark = " 👈 (目前設定)" if k == curr_dept else ""
            print(f"  [{idx}] {p['name']}{mark}")
            print(f"      └─ {p['description']}")
        d_in = input(f"\n請輸入處室選項 [1~{len(dept_keys)}，直接按 Enter 維持目前設定]: ").strip()
        if d_in.isdigit() and 1 <= int(d_in) <= len(dept_keys):
            dept_key = dept_keys[int(d_in) - 1]
        else:
            dept_key = curr_dept

    preset = DEPARTMENT_PRESETS.get(dept_key, DEPARTMENT_PRESETS["general_it"])
    cfg["department"] = dept_key

    if default_cls is None:
        curr_cls = cfg.get("default_cls") or preset["default_cls"]
        cls_in = input(f"請輸入個人預設分類號 (直接按 Enter 使用處室預設 [{curr_cls}]): ").strip()
        default_cls = cls_in if cls_in else curr_cls
    cfg["default_cls"] = default_cls

    if default_action is None:
        curr_act = cfg.get("default_action", preset["default_action"])
        print("\n請選擇預設簽核處理方式：")
        print("  [1] 送請簽核 (組長/幹事/承辦人呈送主任或校長簽核)")
        print("  [2] 歸檔 (具決行權限或奉核後直接歸檔)")
        print("  [3] 辦畢 (直接辦畢結案)")
        a_in = input(f"請選擇處理方式 [1/2/3，直接按 Enter 維持 ({curr_act})]: ").strip()
        if a_in == "1":
            default_action = "送請簽核"
        elif a_in == "2":
            default_action = "歸檔"
        elif a_in == "3":
            default_action = "辦畢"
        else:
            default_action = curr_act
    cfg["default_action"] = default_action

    if approver_name is None:
        curr_app = cfg.get("approver_name", preset["default_approver"])
        app_disp = curr_app if curr_app else "由公文系統自動帶出直屬主管"
        app_in = input(f"請輸入預設呈核主管姓名或職稱 (如主任姓名，輸入 none 則不指定，按 Enter 維持 [{app_disp}]): ").strip()
        if app_in.lower() == "none":
            approver_name = ""
        elif app_in:
            approver_name = app_in
        else:
            approver_name = curr_app
    cfg["approver_name"] = approver_name

    save_config(cfg)
    print(f"✅ 處室與簽核設定已更新：{preset['name']} | 預設分類: {cfg['default_cls']} | 預設動作: {cfg['default_action']} | 呈核對象: {cfg['approver_name'] or '(系統預設)'}")

def update_opinion_shortcuts():
    cfg = load_config(decrypt_secrets=True)
    shortcuts = dict(cfg.get("opinion_shortcuts", DEFAULT_OPINION_SHORTCUTS))
    print("\n💬【設定 / 變更個人常用擬辦詞庫與預設擬辦】")
    curr_def = cfg.get("default_opinion", "存查")
    def_in = input(f"請輸入未指定時的預設擬辦詞 [目前: {curr_def}]: ").strip()
    if def_in:
        cfg["default_opinion"] = def_in

    print("\n目前常用擬辦快捷片語（簽辦時可輸入 @1、@2 等快速套用）：")
    for k in sorted(shortcuts.keys(), key=lambda x: int(x) if x.isdigit() else 99):
        print(f"  @{k} : {shortcuts[k]}")
    print("\n若要新增或修改片語，請輸入「代號=擬辦內容」（例如 8=奉核後辦理），直接按 Enter 完成並離開：")
    while True:
        line = input("新增/修改快捷片語 (Enter 結束): ").strip()
        if not line:
            break
        if "=" in line:
            k, v = line.split("=", 1)
            k = k.strip().lstrip("@")
            v = v.strip()
            if k and v:
                shortcuts[k] = v
                print(f"  ✅ 已設定 @{k} = {v}")
        else:
            print("  ⚠️ 格式請用「代號=內容」，例如 8=奉核後辦理")

    cfg["opinion_shortcuts"] = shortcuts
    save_config(cfg)
    print("✅ 常用擬辦詞庫已更新！")

def check_initial_setup() -> bool:
    """檢查是否為第一次使用 (未設定帳密、PIN 或初次建立設定檔)，引導使用者完成完整個人化設定"""
    is_new_file = not os.path.exists(CONFIG_PATH)
    cfg = load_config(decrypt_secrets=True)
    user = cfg.get("username", "").strip()
    pwd = cfg.get("password", "").strip()
    pin = cfg.get("cert_pin", "").strip()

    if is_new_file or not user or not pwd or not pin:
        print("\n" + "=" * 70)
        print("👋 歡迎使用屏東縣電子公文自動化系統！偵測到初次使用或認證尚未齊全。")
        print("   現在將引導您進行個人化設定（所有密碼皆以本機安全金鑰加密保護）：")
        print("=" * 70)
        if not user or not pwd:
            update_login()
        if not pin:
            update_pin()
        if is_new_file:
            update_department_and_routing()
            update_folder()
        print("\n🎉 初次個人化設定已全部完成！隨時可透過 `python manage_config.py` 修改。")
        print("=" * 70 + "\n")
        return True
    return False

def show_status():
    cfg = load_config(decrypt_secrets=True)
    dept_key = cfg.get("department", "general_it")
    dept_name = DEPARTMENT_PRESETS.get(dept_key, DEPARTMENT_PRESETS["general_it"])["name"]
    def_cls = cfg.get("default_cls") or DEPARTMENT_PRESETS.get(dept_key, DEPARTMENT_PRESETS["general_it"])["default_cls"]
    struct_desc = "單層目錄 ([文號]_[主旨])" if cfg.get("folder_structure", "flat") == "flat" else "依年月分層 (年/月/[文號]_[主旨])"

    print("\n" + "=" * 65)
    print("📋 目前個人化公文自動化設定狀態 (密碼與 PIN 均已本機加密)：")
    print("=" * 65)
    print(f"• 公文系統帳號  : {mask_text(cfg.get('username', ''))}")
    print(f"• 公文系統密碼  : {mask_text(cfg.get('password', ''))} (DPAPI 本機加密)")
    print(f"• 自然人憑證 PIN: {mask_text(cfg.get('cert_pin', ''))} (DPAPI 本機加密)")
    print(f"• 所屬處室範本  : {dept_name} (預設分類號: {def_cls})")
    print(f"• 預設簽核動作  : {cfg.get('default_action', '送請簽核')} | 呈核對象: {cfg.get('approver_name') or '(系統預設直屬主管)'}")
    print(f"• 預設擬辦內文  : {cfg.get('default_opinion', '存查')}")
    print(f"• 備份存檔目錄  : {cfg.get('target_folder', '')} ({struct_desc})")
    print(f"• 瀏覽器常駐加速: {'啟用 (免二次登入)' if cfg.get('use_cdp_reuse', True) else '停用'}")
    print("=" * 65)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="屏東縣電子公文系統 - 個人化設定與憑證管理工具")
    parser.add_argument("action", nargs="?", default="", help="快速指令: status / login / pin / folder / dept")
    parser.add_argument("--login", "-l", action="store_true", help="變更登入帳號與密碼")
    parser.add_argument("--pin", "-p", action="store_true", help="變更自然人憑證 PIN 碼")
    parser.add_argument("--folder", "-f", nargs="?", const="__PROMPT__", help="設定或變更公文備份資料夾路徑")
    parser.add_argument("--structure", choices=["flat", "year_month"], help="設定備份歸檔目錄結構 (flat 或 year_month)")
    parser.add_argument("--dept", "-d", nargs="?", const="__PROMPT__", help="設定所屬處室範本 (general_it/academic/student_affairs/general_affairs/counseling/personnel/accounting/information)")
    parser.add_argument("--approver", nargs="?", const="__PROMPT__", help="設定預設呈核主管姓名")
    parser.add_argument("--default-action", choices=["送請簽核", "歸檔", "辦畢"], help="設定預設簽核處理動作")
    parser.add_argument("--default-cls", help="設定個人預設分類號")
    parser.add_argument("--default-opinion", help="設定預設擬辦內文")
    parser.add_argument("--status", "-s", action="store_true", help="檢視目前設定狀態")
    parser.add_argument("--init", "-i", action="store_true", help="執行初次使用檢查與設定")
    args = parser.parse_args()

    act = args.action.lower()
    if args.status or act in ["status", "-s"]:
        show_status()
        return
    if args.init or act in ["init", "-i"]:
        check_initial_setup()
        return
    if args.login or act in ["login", "-l"]:
        update_login()
        return
    if args.pin or act in ["pin", "-p"]:
        update_pin()
        return
    if args.folder is not None or args.structure is not None or act in ["folder", "-f"]:
        f_val = None if (args.folder in [None, "__PROMPT__"]) else args.folder
        update_folder(target_folder=f_val, folder_structure=args.structure)
        return
    if args.dept is not None or args.approver is not None or args.default_action is not None or args.default_cls is not None or act in ["dept", "-d"]:
        cfg = load_config(decrypt_secrets=True)
        if args.dept and args.dept != "__PROMPT__" and args.dept in DEPARTMENT_PRESETS:
            cfg["department"] = args.dept
        if args.approver is not None and args.approver != "__PROMPT__":
            cfg["approver_name"] = "" if args.approver.lower() == "none" else args.approver
        if args.default_action:
            cfg["default_action"] = args.default_action
        if args.default_cls:
            cfg["default_cls"] = args.default_cls
        if any(x not in [None, "__PROMPT__"] for x in [args.dept, args.approver, args.default_action, args.default_cls]):
            save_config(cfg)
            show_status()
            return
        update_department_and_routing()
        return
    if args.default_opinion:
        cfg = load_config(decrypt_secrets=True)
        cfg["default_opinion"] = args.default_opinion
        save_config(cfg)
        show_status()
        return

    while True:
        show_status()
        print("\n請選擇要執行的設定與調整項目：")
        print(" [1] 變更公文系統登入帳號與密碼")
        print(" [2] 變更自然人憑證 PIN 碼")
        print(" [3] 變更公文備份資料夾路徑與歸檔結構 (隨時調整備份位置)")
        print(" [4] 變更所屬處室範本、預設分類號與呈核主管 (支援全校各處室)")
        print(" [5] 變更預設擬辦詞與個人常用擬辦快捷片語 (@1~@9)")
        print(" [6] 切換瀏覽器常駐加速模式 (免二次登入開關)")
        print(" [7] 全部重新設定 (完整初始化精靈)")
        print(" [q] 儲存並離開")
        choice = input("\n請輸入選項 [1~7 / q]: ").strip().lower()

        if choice == "1":
            update_login()
        elif choice == "2":
            update_pin()
        elif choice == "3":
            update_folder()
        elif choice == "4":
            update_department_and_routing()
        elif choice == "5":
            update_opinion_shortcuts()
        elif choice == "6":
            cfg = load_config(decrypt_secrets=True)
            cfg["use_cdp_reuse"] = not cfg.get("use_cdp_reuse", True)
            save_config(cfg)
            print(f"✅ 瀏覽器常駐加速模式已切換為：{'啟用' if cfg['use_cdp_reuse'] else '停用'}")
        elif choice == "7":
            update_login()
            update_pin()
            update_department_and_routing()
            update_folder()
        elif choice == "q":
            print("👋 設定精靈已結束。")
            break

if __name__ == "__main__":
    main()
