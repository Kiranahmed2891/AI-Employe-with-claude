# AI Employee Vault - Register Task Scheduler Tasks
# Run this script in PowerShell as Administrator

$settings = New-ScheduledTaskSettingsSet -RestartInterval (New-TimeSpan -Minutes 1) -RestartCount 3

# Gmail Watcher
$action  = New-ScheduledTaskAction -Execute "python" -Argument "D:\Digital_FTE_FINALE\gmail_watcher.py" -WorkingDirectory "D:\Digital_FTE_FINALE"
$trigger = New-ScheduledTaskTrigger -AtLogon
Register-ScheduledTask -TaskName "AI_Employee_Gmail" -Action $action -Trigger $trigger -Settings $settings -Force
Write-Host "Registered: AI_Employee_Gmail"

# WhatsApp Watcher
$action  = New-ScheduledTaskAction -Execute "python" -Argument "D:\Digital_FTE_FINALE\whatsapp_watcher.py" -WorkingDirectory "D:\Digital_FTE_FINALE"
$trigger = New-ScheduledTaskTrigger -AtLogon
Register-ScheduledTask -TaskName "AI_Employee_WhatsApp" -Action $action -Trigger $trigger -Settings $settings -Force
Write-Host "Registered: AI_Employee_WhatsApp"

# Email Approval Watcher
$action  = New-ScheduledTaskAction -Execute "python" -Argument "D:\Digital_FTE_FINALE\email_approval_watcher.py" -WorkingDirectory "D:\Digital_FTE_FINALE"
$trigger = New-ScheduledTaskTrigger -AtLogon
Register-ScheduledTask -TaskName "AI_Employee_EmailApproval" -Action $action -Trigger $trigger -Settings $settings -Force
Write-Host "Registered: AI_Employee_EmailApproval"

Write-Host ""
Write-Host "Done. All 3 tasks registered. They will start automatically at next logon."
