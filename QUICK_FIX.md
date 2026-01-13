# Quick Start Guide - Pure ASCII

## Quick Fix for Your Issues

### Problem 1: ADB Debug Port Not Showing

**Solution:**
1. Open Leidian Emulator settings (click the gear icon)
2. Go to "Other Settings"
3. Find "ADB Debug" and turn it ON
4. The port is 5555 by default (you don't need to see it)
5. Restart the emulator

### Problem 2: Batch File Encoding Error

**Solution:**
The previous batch file had encoding issues. Please use the new files:
- `fix_issues.bat` - Automatic fix script
- `test_adb.bat` - Simple ADB test

## How to Fix

### Method 1: Use Automatic Fix Script (Recommended)

1. Double-click `test_adb.bat`
2. Wait for it to complete
3. Check if it says "OK"

### Method 2: Manual Fix (3 Steps)

#### Step 1: Connect Emulator

Open Command Prompt (Win + R, type `cmd`, press Enter):

```bash
# Connect to emulator
adb connect 127.0.0.1:5555

# Check connection
adb devices

# Should show:
# List of devices attached
# 127.0.0.1:5555    device
```

#### Step 2: Take Screenshot

```bash
# Take screenshot
adb -s 127.0.0.1:5555 shell screencap -p > test.png

# Check file
dir test.png

# Should show file size > 100KB
```

#### Step 3: Configure Project

Edit `red_packet_grabber/config.yaml`:

```yaml
device:
  device_id: "127.0.0.1:5555"
```

## Run Test

```bash
# Check devices
python main.py --check-devices

# Start script
python main.py
```

## Common Errors

### Error: 'adb' is not recognized

**Fix:**
1. Download ADB from: https://developer.android.com/studio/releases/platform-tools
2. Extract to: `C:\Android\sdk\platform-tools`
3. Add to PATH environment variable
4. Restart Command Prompt

### Error: Connection refused

**Fix:**
```bash
# Restart ADB
adb kill-server
adb start-server

# Connect again
adb connect 127.0.0.1:5555
```

### Error: Device offline

**Fix:**
```bash
# Disconnect
adb disconnect 127.0.0.1:5555

# Restart ADB
adb kill-server
adb start-server

# Connect again
adb connect 127.0.0.1:5555
```

### Error: Image reading failed

**Fix:**
```bash
# Delete old file
del image.png

# Take new screenshot
adb -s 127.0.0.1:5555 shell screencap -p > image.png

# Test with Python
python -c "import cv2; img = cv2.imread('image.png'); print('OK' if img is not None else 'FAIL')"
```

## Quick Checklist

### Emulator Setup
- [ ] Emulator is running
- [ ] ADB debug is enabled (Settings -> Other Settings -> ADB)
- [ ] Port is 5555 (default)

### ADB Connection
- [ ] `adb devices` shows device
- [ ] `adb connect 127.0.0.1:5555` works
- [ ] Screenshot works

### Project Setup
- [ ] config.yaml device_id set to "127.0.0.1:5555"
- [ ] Python dependencies installed
- [ ] `python main.py --check-devices` works

## Next Steps

1. Run `test_adb.bat` to test connection
2. Run `fix_issues.bat` for automatic fix
3. Check if all tests pass
4. Run `python main.py` to start

## Need Help?

If you still have issues, please provide:
1. Output of `adb devices`
2. Size of test.png file
3. Full error message from Python

**Updated:** 2026-01-11
