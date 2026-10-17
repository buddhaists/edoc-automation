import sys
import argparse
import manage_config
from study_doc_automator import StudyDocAutomator, parse_selection_tokens, get_classification_by_code

# 確保 Windows 終端機能正確輸出繁體中文 UTF-8
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description="屏東縣電子公文系統 - 跨處室公文自動化簽辦與備份小幫手")
    parser.add_argument("--config", "-c", action="store_true", help="啟動個人化設定精靈 (帳密/憑證PIN/備份路徑/處室範本/呈核主管)")
    parser.add_argument("--folder", "-f", help="直接指定或修改公文備份資料夾路徑")
    parser.add_argument("--list", action="store_true", help="列出待處理匣之公文清單 (含預判分類號與智慧建議擬辦)，並保持連線加速後續簽辦")
    parser.add_argument("--keyword", "-k", default="", help="關鍵字篩選 (預設不篩選，列出所有待處理公文)")
    parser.add_argument("--process", nargs="*", help="指定要處理之公文序號、文號與擬辦 (若為 all 則處理全部)")
    parser.add_argument("--headless", action="store_true", help="無前端視窗背景執行")
    parser.add_argument("--close-browser", action="store_true", help="執行完畢後強制關閉 Chrome 視窗")
    args = parser.parse_args()

    if args.config:
        sys.argv = [sys.argv[0]]
        manage_config.main()
        return

    if args.folder:
        manage_config.update_folder(target_folder=args.folder)
        if not args.list and args.process is None:
            return

    # 初次使用防呆檢查 (若帳密或 PIN 未設定則引導設定)
    manage_config.check_initial_setup()

    automator = StudyDocAutomator("config.json")
    dept_info = manage_config.DEPARTMENT_PRESETS.get(automator.department, manage_config.DEPARTMENT_PRESETS["general_it"])
    approver_str = automator.approver_name if automator.approver_name else "系統預設直屬主管"

    print(f"""
======================================================================
      屏東縣電子公文系統 - 跨處室公文自動化簽辦與備份小幫手
======================================================================
 • 處室角色範本：{dept_info['name']}
 • 預設簽核方式：{automator.default_action} (呈核對象：{approver_str})
 • 備份存檔路徑：{automator.target_folder}
 • 常駐加速模式：{'啟用 (免二次登入)' if automator.use_cdp_reuse else '停用'}
======================================================================
    """)

    try:
        automator.start(headless=args.headless)
        if not automator.login():
            print("❌ 登入失敗，請確認帳號密碼或網路連線。")
            return

        automator.open_document_box()

        # 掃描待簽辦公文 (含預判分類號與建議擬辦)
        pending_docs = automator.get_pending_docs(kw=args.keyword if args.keyword else None)

        if args.list:
            print(f"\n📋【目前待處理匣之公文清單】（處室：{dept_info['name']} | 備份：{automator.target_folder}）")
            if not pending_docs:
                print("🎉 目前待處理匣中無任何待處理公文！")
            else:
                print("-" * 105)
                print(f"{'序號':<4} | {'公文文號':<10} | {'預判分類(年限)':<12} | {'建議擬辦':<18} | {'來文機關':<14} | {'期限':<7} | {'主旨'}")
                print("-" * 105)
                for i, d in enumerate(pending_docs, 1):
                    cls_str = f"{d.get('pred_cls', '415')} ({d.get('pred_keep', '5')}年)"
                    sug_op = d.get("suggested_opinion", automator.opinion)
                    print(f"{i:<4} | {d['docNo']:<10} | {cls_str:<14} | {sug_op:<16} | {d['fromOrg'][:12]:<14} | {d['dueDate']:<7} | {d['subject']}")
                print("-" * 105)
                sc_preview = " | ".join([f"@{k}={v}" for k, v in list(automator.opinion_shortcuts.items())[:6]])
                print(f"💡 快捷擬辦代號：{sc_preview}")
            return

        if args.process is not None:
            process_input = " ".join(args.process) if args.process else "all"
            selected_docs = parse_selection_tokens(
                process_input,
                pending_docs,
                default_opinion=automator.opinion,
                shortcuts=automator.opinion_shortcuts
            )
            print(f"🎯 指定處理 {len(selected_docs)} 筆公文：")
            for s in selected_docs:
                if s.get("custom_cls"):
                    c_no, c_keep, _ = get_classification_by_code(s["custom_cls"])
                    cls_txt = f" | 自訂分類號: 「{c_no}」({c_keep}年)"
                else:
                    cls_txt = f" | 預判分類號: 「{s.get('pred_cls', '415')}」({s.get('pred_keep', '5')}年)"
                act_txt = s.get("custom_action") or automator.default_action
                print(f"   • 文號: {s['docNo']} | 擬辦內文: 「{s.get('opinion', automator.opinion)}」{cls_txt} | 動作: {act_txt}")
        else:
            # 互動式展示並讓使用者挑選
            selected_docs = automator.display_and_select_docs(pending_docs)

        # 執行簽辦處理與備份
        if selected_docs:
            automator.process_selected_study_docs(selected_docs)
        else:
            print("ℹ️ 未選取任何待簽辦公文，本次作業已結束。")

    except KeyboardInterrupt:
        print("\n🛑 使用者中斷作業。")
    except Exception as e:
        print(f"\n❌ 執行過程發生未預期錯誤: {e}")
    finally:
        is_interactive = (not args.list) and (args.process is None) and sys.stdin.isatty()
        if is_interactive and not automator.use_cdp_reuse:
            print("\n👋 程式執行完畢。若要關閉瀏覽器視窗請按 Enter...")
            try:
                input()
            except Exception:
                pass
        keep_open = (args.list or automator.use_cdp_reuse) and (not args.close_browser)
        automator.close(keep_browser=keep_open)

if __name__ == "__main__":
    main()
