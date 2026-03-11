@echo off
title AI Employee Vault — Start All Watchers
color 0A

echo.
echo ============================================================
echo   AI Employee Vault — Starting All Watchers
echo ============================================================
echo.

cd /d D:\Digital_FTE_FINALE

echo [1/3] Starting Gmail Watcher...
start "AI Gmail Watcher" cmd /k "cd /d D:\Digital_FTE_FINALE && echo [Gmail Watcher] Starting... && python gmail_watcher.py"

timeout /t 2 /nobreak >nul

echo [2/3] Starting WhatsApp Watcher...
start "AI WhatsApp Watcher" cmd /k "cd /d D:\Digital_FTE_FINALE && echo [WhatsApp Watcher] Starting... && python whatsapp_watcher.py"

timeout /t 2 /nobreak >nul

echo [3/3] Starting Email Approval Watcher...
start "AI Email Approval Watcher" cmd /k "cd /d D:\Digital_FTE_FINALE && echo [Email Approval Watcher] Starting... && python email_approval_watcher.py"

echo.
echo ============================================================
echo   All 3 watchers launched in separate windows.
echo ============================================================
echo.
echo   Gmail Watcher        — polls Gmail every 120s
echo   WhatsApp Watcher     — monitors WhatsApp Web (Chromium)
echo   Email Approval       — watches Approved/ every 10s
echo.
echo   To stop all watchers: run stop_all_watchers.bat
echo   To check status:      run status_watchers.bat
echo.
pause
