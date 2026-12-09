@echo off
rem Builds dist\BatteryBuddy\ (exe + install scripts). Needs Python 3.10+ on Windows.
py -m pip install -r requirements.txt pyinstaller || goto :fail
py -m PyInstaller --onefile --noconsole --clean --name BatteryBuddy run.py || goto :fail
if not exist dist\BatteryBuddy mkdir dist\BatteryBuddy
move /Y dist\BatteryBuddy.exe dist\BatteryBuddy\BatteryBuddy.exe >nul
copy /Y install.ps1 dist\BatteryBuddy\ >nul
copy /Y uninstall.ps1 dist\BatteryBuddy\ >nul
copy /Y config.example.ini dist\BatteryBuddy\ >nul
echo.
echo Built: dist\BatteryBuddy\BatteryBuddy.exe
echo Copy that folder to the laptop and run install.ps1 there.
exit /b 0
:fail
echo Build failed.
exit /b 1
