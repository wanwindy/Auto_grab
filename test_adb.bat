@echo off
REM Simple ADB Connection Test - Pure ASCII

echo ========================================
echo Simple ADB Connection Test
echo ========================================
echo.

echo Step 1: Check ADB
adb version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: ADB not found
    echo.
    echo Please install ADB from:
    echo https://developer.android.com/studio/releases/platform-tools
    pause
    exit /b 1
)
echo OK - ADB found
echo.

echo Step 2: Connect to emulator
adb connect 127.0.0.1:5555
echo.

echo Step 3: Show devices
echo ========================================
adb devices
echo ========================================
echo.

echo Step 4: Test screenshot
adb -s 127.0.0.1:5555 shell screencap -p > test.png
if exist test.png (
    echo OK - Screenshot saved as test.png
) else (
    echo ERROR - Screenshot failed
)
echo.

pause
