# Battery Buddy installer: connects your Telegram bot and starts the agent at every login.
# Run from the folder that contains BatteryBuddy.exe:
#   powershell -ExecutionPolicy Bypass -File .\install.ps1
# If you see "Access is denied" when creating the task, run PowerShell as administrator and try again.

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$exe  = Join-Path $here 'BatteryBuddy.exe'
$cfg  = Join-Path $here 'config.ini'
$taskName = 'BatteryBuddy'

if (-not (Test-Path $exe)) { throw "BatteryBuddy.exe not found next to this script ($here)." }

function Invoke-Telegram($token, $method, $body) {
    $uri = "https://api.telegram.org/bot$token/$method"
    if ($body) { return Invoke-RestMethod -Method Post -Uri $uri -Body $body }
    return Invoke-RestMethod -Uri $uri
}

if (-not (Test-Path $cfg)) {
    Write-Host ''
    Write-Host 'Step 1: in Telegram, open @BotFather, send /newbot, follow the prompts and copy the token it gives you.'
    $secure = Read-Host 'Paste the bot token here (input is hidden)' -AsSecureString
    $token  = [Net.NetworkCredential]::new('', $secure).Password
    if (-not $token) { throw 'No token entered.' }

    try { $me = Invoke-Telegram $token 'getMe' $null } catch { throw 'Telegram rejected that token. Check it and run this script again.' }
    $botName = $me.result.username

    Write-Host ''
    Write-Host "Step 2: open Telegram, search for @$botName, press Start, and send it any message (for example: hi)."
    Write-Host 'Waiting up to 2 minutes for your message...'
    $chat = $null
    for ($i = 0; $i -lt 60 -and -not $chat; $i++) {
        $updates = Invoke-Telegram $token 'getUpdates' $null
        $last = $updates.result | Where-Object { $_.message } | Select-Object -Last 1
        if ($last) { $chat = $last.message.chat } else { Start-Sleep -Seconds 2 }
    }
    if (-not $chat) { throw 'No message received. Send a message to your bot and run this script again.' }

    $who = "$($chat.first_name) $($chat.last_name)".Trim()
    $answer = Read-Host "Found chat with '$who' (id $($chat.id)). Send alerts there? (y/n)"
    if ($answer -notmatch '^(y|yes)$') { throw 'Cancelled. Nothing was saved.' }

    $lines = @(
        '[telegram]',
        "bot_token = $token",
        "chat_id = $($chat.id)",
        '',
        '[agent]',
        'warn_percent = 30',
        'final_percent = 10',
        'poll_seconds = 30'
    )
    Set-Content -Path $cfg -Value $lines -Encoding UTF8
    # Only your Windows account may read the file that contains the token.
    icacls $cfg /inheritance:r /grant:r "${env:USERNAME}:(R,W)" | Out-Null
    Write-Host "Saved $cfg"

    Invoke-Telegram $token 'sendMessage' @{ chat_id = $chat.id; text = 'Battery Buddy is connected. Test message successful.' } | Out-Null
    Write-Host 'A test message was sent to your phone.'
} else {
    Write-Host "Using existing $cfg"
}

# Scheduled task: run at logon, allowed on battery (the default would block it!), restart if it crashes.
$action    = New-ScheduledTaskAction -Execute $exe -WorkingDirectory $here
$trigger   = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
              -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) `
              -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal `
    -Description 'Sends cheeky low-battery alerts to your phone' -Force | Out-Null
Start-ScheduledTask -TaskName $taskName
Write-Host ''
Write-Host "Done. '$taskName' is running and will start at every login."
Write-Host "Log file: $env:LOCALAPPDATA\BatteryBuddy\agent.log"
