# setup_ceo_briefing_scheduler.ps1
# Registers the CEO Briefing task in Windows Task Scheduler
# Run once as Administrator: powershell -ExecutionPolicy Bypass -File setup_ceo_briefing_scheduler.ps1

$pythonPath = (Get-Command python).Source
$scriptPath = "D:\Digital_FTE_FINALE\weekly_ceo_briefing.py"
$workingDir = "D:\Digital_FTE_FINALE"

$action   = New-ScheduledTaskAction -Execute $pythonPath -Argument $scriptPath -WorkingDirectory $workingDir
$trigger  = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At "21:00"
$settings = New-ScheduledTaskSettingsSet -RestartInterval (New-TimeSpan -Minutes 5) -RestartCount 2 -ExecutionTimeLimit (New-TimeSpan -Hours 1)

Register-ScheduledTask `
    -TaskName "AI_Employee_CEO_Briefing" `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Description "Weekly Monday Morning CEO Briefing — runs every Sunday at 9PM" `
    -Force

Write-Host "Task registered: AI_Employee_CEO_Briefing (Every Sunday 9PM)" -ForegroundColor Green
Write-Host "To run now:  python D:\Digital_FTE_FINALE\weekly_ceo_briefing.py"
