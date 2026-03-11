@echo off
title AI Employee Vault — Watcher Status
color 0B

echo.
echo ============================================================
echo   AI Employee Vault — Watcher Status
echo ============================================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$scripts = [ordered]@{" ^
  "    'gmail_watcher'          = 'Gmail Watcher       (120s poll)';" ^
  "    'whatsapp_watcher'       = 'WhatsApp Watcher    (Chromium)';" ^
  "    'email_approval_watcher' = 'Email Approval      (10s poll)';" ^
  "};" ^
  "$procs = Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' };" ^
  "$runCount = 0;" ^
  "foreach ($key in $scripts.Keys) {" ^
  "    $label = $scripts[$key];" ^
  "    $match = $procs | Where-Object { $_.CommandLine -like \"*$key*\" };" ^
  "    if ($match) {" ^
  "        $pids = ($match | ForEach-Object { $_.ProcessId }) -join ', ';" ^
  "        Write-Host \"  [RUNNING] $label   PID: $pids\" -ForegroundColor Green;" ^
  "        $runCount++;" ^
  "    } else {" ^
  "        Write-Host \"  [STOPPED] $label\" -ForegroundColor Red;" ^
  "    }" ^
  "};" ^
  "Write-Host '';" ^
  "Write-Host \"$runCount / $($scripts.Count) watchers running.\" -ForegroundColor Cyan;" ^
  "Write-Host '';" ^
  "Write-Host 'Scheduled Task Status:' -ForegroundColor Cyan;" ^
  "$taskNames = @('AI_Employee_Gmail','AI_Employee_WhatsApp','AI_Employee_EmailApproval');" ^
  "foreach ($tn in $taskNames) {" ^
  "    try {" ^
  "        $t = Get-ScheduledTask -TaskName $tn -ErrorAction Stop;" ^
  "        $state = $t.State;" ^
  "        $color = if ($state -eq 'Running') { 'Green' } elseif ($state -eq 'Ready') { 'Yellow' } else { 'Red' };" ^
  "        Write-Host \"  $tn : $state\" -ForegroundColor $color;" ^
  "    } catch {" ^
  "        Write-Host \"  $tn : NOT REGISTERED\" -ForegroundColor DarkGray;" ^
  "    }" ^
  "}"

echo.
echo ============================================================
echo.
echo   start_all_watchers.bat  — start all in new windows
echo   stop_all_watchers.bat   — stop all watcher processes
echo   setup_scheduler.ps1     — register Task Scheduler tasks
echo.
pause
