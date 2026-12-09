# Battery Buddy

A small Windows agent that watches your laptop battery and sends a cheeky message to your phone
(through Telegram) at **30%** and again at **10%**.

- Runs silently in the background, started at every login by a Windows scheduled task.
- Alerts only while you are **on battery**. Each level fires once per discharge and re-arms when you plug in.
- If sending fails (no internet), it retries on the next check instead of giving up.
- Messages are pre-written (10 per level, no repeats back to back). Edit `battery_agent/messages.py` to add your own.

## What you need
- A Windows laptop with Python 3.10+ (only to build the exe) or a prebuilt exe from the GitHub Actions workflow
- Telegram on your phone (free)

## 1. Get the exe

**Option A: GitHub Actions (no Python needed on the laptop).** Push this folder to a GitHub repo. The
`build-windows-exe` workflow runs the tests, builds `BatteryBuddy.exe`, smoke-tests it, and uploads a
`BatteryBuddy` artifact. Download and unzip it.

**Option B: build locally.** On Windows, in this folder, run `build.bat`. The result is `dist\BatteryBuddy\`.

## 2. Install on the laptop
1. Copy the `BatteryBuddy` folder somewhere permanent, for example `C:\Tools\BatteryBuddy`.
2. Open PowerShell in that folder and run:
   ```
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```
3. Follow the prompts. The script will:
   - ask you to create a bot with **@BotFather** (`/newbot`) and paste the token (input is hidden),
   - ask you to send any message to your new bot, and find your chat id by itself,
   - save `config.ini` (readable only by your Windows account) and send a test message to your phone,
   - create the scheduled task, allowed to start on battery, and start it now.

If task creation says "Access is denied", run PowerShell as administrator and repeat. Your config is kept.

## Try it without draining the battery
```
BatteryBuddy.exe --simulate 60,31,30,25,12,10,9,9p,28
```
This replays those readings and shows what would be sent (a `p` means plugged in). Nothing is sent to your phone.
Because the exe has no console window, read the output in the log: `%LOCALAPPDATA%\BatteryBuddy\agent.log`.
From source (with Python), `python run.py --simulate ...` prints to the terminal instead.

Other options: `--test` sends one test message, `--status` shows the battery, `--config PATH`, `-v` for detail.

## Settings (`config.ini`)
```
[agent]
warn_percent = 30
final_percent = 10
poll_seconds = 30
```
Restart the task after editing: `Stop-ScheduledTask BatteryBuddy; Start-ScheduledTask BatteryBuddy`.

## Security notes
- The bot token lets anyone send messages as your bot. It is stored only in `config.ini`, restricted to your user.
  Never commit or share that file (it is in `.gitignore`). If the laptop is lost, send `/revoke` to @BotFather.
- Telegram messages are encrypted in transit but are not end-to-end encrypted. Messages contain only the battery %
  and your computer name.
- Windows SmartScreen or antivirus may warn about an unsigned exe built by PyInstaller. Building it yourself
  from this source (or via your own GitHub Actions run) is the way to trust it.

## Limits to know about
- The laptop needs internet when the battery crosses the level. If it is offline, the alert is sent as soon as it reconnects,
  provided the charge is still low.
- While the laptop sleeps, nothing runs. If it wakes already below a level, you get the most severe pending alert once.
- Battery % comes from Windows (via psutil), the same figure as the taskbar.
- Desktops without a battery: the agent logs that and exits.

## Remove
Run `uninstall.ps1`, then delete the folder.

## Develop
```
pip install -r requirements.txt pytest
python -m pytest -q
```
