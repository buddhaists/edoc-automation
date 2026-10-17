import sys
from study_doc_automator import StudyDocAutomator

# 確保 Windows 終端機能正確輸出繁體中文 UTF-8
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

def run_archive_and_list(cert_pin: str = None, selected_doc_nos: list = None):
    automator = StudyDocAutomator("config.json")
    if cert_pin:
        automator.cert_pin = cert_pin
        
    try:
        automator.start(headless=False)
        if not automator.login():
            return
            
        automator.open_document_box()
        pending_docs = automator.get_pending_study_docs()
        
        if selected_doc_nos:
            docs_to_process = [d for d in pending_docs if d['docNo'] in selected_doc_nos]
        else:
            docs_to_process = automator.display_and_select_docs(pending_docs)
            
        if docs_to_process:
            automator.process_selected_study_docs(docs_to_process)
    finally:
        automator.close()

if __name__ == "__main__":
    pin = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "all" else None
    run_archive_and_list(pin)
