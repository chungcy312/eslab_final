@echo off
cd /d "%~dp0"
py -3 -c "import bleak" >nul 2>&1
if errorlevel 1 (
    echo Installing Python BLE dependency...
    py -3 -m pip install bleak
    if errorlevel 1 (
        echo Could not install bleak. Install Python 3 and pip, then try again.
        pause
        exit /b 1
    )
)
py -3 studio.py --ble
if errorlevel 1 pause
