@echo off
chcp 65001 > nul
title 屏東縣電子公文系統 - 個人化設定精靈 (帳密/PIN碼/備份路徑/處室範本)
cd /d "%~dp0"
python manage_config.py
pause
