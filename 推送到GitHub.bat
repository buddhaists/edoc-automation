@echo off
chcp 65001 > nul
title 推送公文處理系統至 GitHub
cd /d "%~dp0"

echo ======================================================================
echo    正在準備推送到 GitHub (edoc-automation)...
echo    目標儲存庫：https://github.com/buddhaists/edoc-automation.git
echo ======================================================================
echo.
echo 說明：若彈出 GitHub 登入視窗，請點選【Sign in with your browser】進行授權即可。
echo.

git push -u origin main

echo.
if %errorlevel% equ 0 (
    echo ======================================================================
    echo  [成功] 專案已成功推送到 GitHub 儲存庫！
    echo  儲存庫網址：https://github.com/buddhaists/edoc-automation
    echo ======================================================================
) else (
    echo ======================================================================
    echo  [提示] 若推送失敗，請確認該 Repository 是否已在 GitHub 上建立，
    echo  或點擊視窗授權瀏覽器登入。
    echo ======================================================================
)
pause
