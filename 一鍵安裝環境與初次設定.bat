@echo off
chcp 65001 > nul
title 屏東縣電子公文自動化 - 新公務電腦一鍵安裝與個人化設定精靈
cd /d "%~dp0"

echo ======================================================================
echo       屏東縣電子公文自動化系統 - 新使用者環境安裝精靈
echo ======================================================================
echo.

echo [1/3] 正在檢查 Python 環境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [錯誤] 找不到 Python！請確認本電腦已安裝 Python 3.8 以上版本並已加入 PATH。
    pause
    exit /b 1
)

echo [2/3] 正在安裝或檢查必要相依套件...
pip install -r requirements.txt >nul 2>&1
if %errorlevel% neq 0 (
    pip install playwright pillow pandas openpyxl cryptography requests >nul 2>&1
)

echo [3/3] 正在啟動初次個人化設定精靈 (DPAPI 金鑰加密)...
python manage_config.py --init

echo.
echo ======================================================================
echo   安裝與設定完成！日後請直接雙擊【啟動公文自動簽辦.bat】即可開始作業。
echo ======================================================================
pause
