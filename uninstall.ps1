# Removes the scheduled task and stops the agent. Your config.ini is left in place.
$ErrorActionPreference = 'Stop'
$taskName = 'BatteryBuddy'
if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) {
    Stop-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    Write-Host "Removed scheduled task '$taskName'."
} else {
    Write-Host "Scheduled task '$taskName' was not found."
}
Get-Process -Name BatteryBuddy -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Host 'To fully remove it: delete this folder. If the laptop is lost, revoke the bot token with @BotFather (/revoke).'
