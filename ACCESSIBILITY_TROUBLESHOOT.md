# Accessibility Monitoring Troubleshooting Guide

## Problem: Service Started But Not Grabbing Red Packets

Your log shows:
```
✅ Core engine started
✅ 7 watchers registered
✅ Monitoring for red packets
✗ But no automatic grabbing
```

## Root Cause Analysis

### Issue 1: Template Files Missing
```
Templates directory has only .gitkeep
Missing: packet_icon.png and open_button.png
```

### Issue 2: Accessibility Watcher Not Triggering
```
Watchers are registered but not firing
Possible reasons:
1. UI elements don't match keywords
2. App not in correct screen
3. Accessibility permissions not properly granted
```

---

## Solution 1: Fix Configuration

### Step 1: Update config.yaml (Already done)
```yaml
monitor:
  enable_notification: false  # Disabled
  enable_screen_scan: false  # Disabled

accessibility_monitor:
  enable: true  # Using only accessibility mode
```

### Step 2: Restart the script
```bash
python main.py -l DEBUG
```

---

## Solution 2: Test Accessibility

### Run the test script
```bash
python test_accessibility.py
```

This will:
1. Start accessibility watcher
2. Monitor for 60 seconds
3. Show all triggered events
4. Display statistics

### During the test:
1. Open WangBa app in emulator
2. Navigate to red packet screen
3. Look for UI elements with text: "红包", "领取", "开"
4. Try to find and click a red packet manually
5. Observe if events are triggered

### Expected output:
```
============================================================
EVENT TRIGGERED!
============================================================
Type: packet
Text: 红包
Position: (540, 960)
Latency: 12.34ms
============================================================
```

---

## Solution 3: Check Accessibility Permissions

### Verify permissions
1. Open emulator settings
2. Go to "Accessibility" or "辅助功能"
3. Find "uiautomator2" or "Python"
4. Make sure it's enabled
5. If prompted, grant all permissions

### Re-grant permissions
1. Disable accessibility service
2. Wait 5 seconds
3. Re-enable accessibility service
4. Restart the script

---

## Solution 4: Adjust Keywords

### Current keywords
```yaml
packet_keywords:
  - "红包"
  - "领取"
  - "领取红包"

button_keywords:
  - "开"
  - "打开"
  - "领取红包"
  - "点击领取"
```

### If no events triggered:
1. Take screenshot of red packet screen
2. Check actual text on screen
3. Update keywords to match actual text
4. Add more variations if needed

### Example: Add more keywords
```yaml
packet_keywords:
  - "红包"
  - "领取"
  - "领取红包"
  - "red"  # English
  - "hongbao"  # Pinyin

button_keywords:
  - "开"
  - "打开"
  - "领取红包"
  - "点击领取"
  - "open"  # English
  - "open it"  # English phrase
```

---

## Solution 5: Use Debug Mode

### Run with DEBUG log
```bash
python main.py -l DEBUG
```

### Look for these logs:
```
- "检测到红包元素"
- "检测到开按钮"
- "收到红包事件"
```

### If no such logs:
```
The accessibility watcher is not detecting UI elements.
Possible issues:
1. Keywords don't match
2. App not in correct screen
3. Accessibility service not working
```

---

## Solution 6: Test with Manual Interaction

### Step 1: Start script
```bash
python main.py
```

### Step 2: In emulator:
1. Open WangBa app
2. Find a red packet
3. Click on it manually
4. Wait for "open" button to appear
5. Click on "open" button manually

### Step 3: Watch logs
```
If script should automatically grab when it detects these elements,
but it doesn't, then the issue is keyword matching.
```

---

## Solution 7: Create Template Files (Optional)

Even though we disabled screen scanning, you might need templates later.

### Prepare red packet icon
1. In WangBa app, find a red packet
2. Take screenshot:
   ```bash
   adb -s 127.0.0.1:5555 shell screencap -p > screenshot.png
   ```
3. Use image editor to crop the red packet icon
4. Save as `red_packet_grabber/templates/packet_icon.png`

### Prepare "open" button
1. In red packet dialog, find the "开" button
2. Take screenshot:
   ```bash
   adb -s 127.0.0.1:5555 shell screencap -p > screenshot2.png
   ```
3. Use image editor to crop the "开" button
4. Save as `red_packet_grabber/templates/open_button.png`

### Verify files
```bash
dir red_packet_grabber\templates\

# Should show:
# packet_icon.png
# open_button.png
```

---

## Diagnostic Checklist

### Configuration
- [ ] config.yaml updated (monitor disabled)
- [ ] accessibility_monitor.enable = true
- [ ] device_id is correct
- [ ] Keywords are appropriate

### Accessibility Service
- [ ] Accessibility service enabled in emulator
- [ ] All permissions granted
- [ ] Service is running
- [ ] No errors in service status

### App State
- [ ] WangBa app is installed
- [ ] App is logged in
- [ ] App is in red packet game
- [ ] App is in focus (foreground)

### Testing
- [ ] test_accessibility.py ran
- [ ] Events were triggered
- [ ] Keywords matched
- [ ] Positions detected

---

## Expected Behavior

### Normal operation:
```
1. Script starts
2. Accessibility watcher starts
3. 7 watchers registered
4. When red packet appears → EVENT TRIGGERED
5. Script automatically clicks
6. Success
```

### If not working:
```
1. Script starts ✓
2. Accessibility watcher starts ✓
3. 7 watchers registered ✓
4. Red packet appears (manually)
5. No event triggered ✗
6. Script does nothing ✗

This means: Keywords don't match UI elements
```

---

## Quick Fix Steps

### Step 1: Run test script
```bash
python test_accessibility.py
```

### Step 2: If no events, check keywords
```bash
# Take screenshot
adb -s 127.0.0.1:5555 shell screencap -p > test.png

# Open test.png
# Look at actual text on screen
# Update config.yaml keywords to match
```

### Step 3: Restart script
```bash
python main.py
```

### Step 4: Test with manual click
```
Click on red packet manually and watch logs
```

---

## Need More Help?

If still not working, provide:

1. Output of `test_accessibility.py`
2. Screenshot of red packet screen
3. Full log from `python main.py -l DEBUG`
4. Current config.yaml content

---

**Last updated:** 2026-01-12
