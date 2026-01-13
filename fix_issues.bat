@echo off
REM Quick Fix Script for ADB and Image Issues
REM Pure ASCII version to avoid encoding problems

echo ========================================
echo Quick Fix Script
echo ========================================
echo.

REM Step 1: Restart ADB
echo [1/5] Restarting ADB service...
adb kill-server 2>nul
adb start-server 2>nul
if %errorlevel% neq 0 (
    echo ERROR: ADB command not found
    echo.
    echo Please install ADB tools:
    echo Download: https://developer.android.com/studio/releases/platform-tools
    pause
    exit /b 1
)
echo OK - ADB service restarted
echo.

REM Step 2: Connect to emulator
echo [2/5] Connecting to emulator (default port 5555)...
adb connect 127.0.0.1:5555
if %errorlevel% neq 0 (
    echo WARNING: Connection failed, but continuing...
)
echo.

REM Step 3: Show connected devices
echo [3/5] Showing connected devices...
echo ========================================
adb devices
echo ========================================
echo.

REM Step 4: Check if device is connected
adb devices | find "device" >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: No connected device found
    echo.
    echo Please ensure:
    echo 1. Emulator is running
    echo 2. ADB debug is enabled (Settings - Other Settings - ADB)
    echo 3. Port is 5555
    pause
    exit /b 1
)
echo OK - Device detected
echo.

REM Step 5: Take screenshot
echo [4/5] Taking screenshot (save as test_screenshot.png)...
adb -s 127.0.0.1:5555 shell screencap -p > test_screenshot.png 2>nul
if %errorlevel% neq 0 (
    echo ERROR: Screenshot failed
    pause
    exit /b 1
)

REM Check file size
for %%A in (test_screenshot.png) do set size=%%~zA
if %size% lss 1024 (
    echo ERROR: Screenshot file too small (%size% bytes)
    echo.
    echo Possible reasons:
    echo 1. Device ID is incorrect
    echo 2. Emulator not started
    echo 3. ADB connection failed
    pause
    exit /b 1
)
echo OK - Screenshot successful (%size% bytes)
echo.

REM Step 6: Test image reading
echo [5/5] Testing image reading...
python -c "import cv2; img = cv2.imread('test_screenshot.png'); print('OK' if img is not None else 'ERROR')" 2>nul
if %errorlevel% neq 0 (
    echo ERROR: OpenCV not installed or image reading failed
    echo.
    echo Please check:
    echo 1. Python is installed
    echo 2. Dependencies installed: pip install -r requirements.txt
    echo 3. Image file is not corrupted
    pause
    exit /b 1
)
echo OK - Image reading successful
echo.

echo ========================================
echo All checks passed!
echo ========================================
echo.
echo Next steps:
echo 1. Install WangBa APP in emulator
echo 2. Configure project files
echo 3. Run test script
echo.
pause
