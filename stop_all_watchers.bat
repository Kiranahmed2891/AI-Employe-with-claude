@echo off
title AI Employee Vault — Stop All Watchers
color 0C

echo.
echo ============================================================
echo   AI Employee Vault — Stopping All Watchers
echo ============================================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$scripts = @('gmail_watcher', 'whatsapp_watcher', 'email_approval_watcher');" ^
  "$procs = Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' };" ^
  "$stopped = 0;" ^
  "foreach ($script in $scripts) {" ^
  "    $match = $procs | Where-Object { $_.CommandLine -like \"*$script*\" };" ^
  "    if ($match) {" ^
  "        foreach ($p in $match) {" ^
  "            Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue;" ^
  "            Write-Host \"  [STOPPED] $script  (PID: $($p.ProcessId))\" -ForegroundColor Green;" ^
  "            $stopped++;" ^
  "        }" ^
  "    } else {" ^
  "        Write-Host \"  [NOT RUNNING] $script\" -ForegroundColor DarkGray;" ^
  "    }" ^
  "}" ^
  "Write-Host '';" ^
  "if ($stopped -gt 0) { Write-Host \"Stopped $stopped process(es).\" -ForegroundColor Green } else { Write-Host 'No watcher processes were running.' -ForegroundColor Yellow }"

echo.
echo ============================================================
echo.
pause
