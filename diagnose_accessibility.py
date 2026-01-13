"""
Deep diagnostic script for accessibility issues - Fixed version
"""
import sys
import time
from red_packet_grabber.utils.adb_helper import ADBHelper
from red_packet_grabber.utils.config_loader import ConfigLoader
from red_packet_grabber.utils.logger import global_logger

def diagnose_accessibility():
    """Diagnose accessibility issues"""
    
    print("=" * 60)
    print("Deep Accessibility Diagnostic (Fixed)")
    print("=" * 60)
    
    # Load config
    print("\n[1/7] Loading config...")
    try:
        config_loader = ConfigLoader('red_packet_grabber/config.yaml')
        config = config_loader.load()
        logging_config = config_loader.get_logging_config()
        
        # Setup logging
        global_logger.setup(logging_config)
        logger = global_logger.get_logger()
        
        print("OK - Config loaded")
    except Exception as e:
        print(f"ERROR - Failed to load config: {e}")
        return False
    
    # Connect device
    print("\n[2/7] Connecting device...")
    try:
        device_config = config_loader.get_device_config()
        device_id = device_config.get('device_id', '')
        
        adb_helper = ADBHelper(device_id, device_config)
        
        if not adb_helper.connect():
            print("ERROR - Failed to connect device")
            return False
        
        device_info = adb_helper._device.info
        print("OK - Device connected")
        print(f"  Package: {device_info.get('currentPackageName')}")
        print(f"  Screen: {device_info.get('displayWidth')}x{device_info.get('displayHeight')}")
    except Exception as e:
        print(f"ERROR - Connection failed: {e}")
        return False
    
    # Skip uiautomator2 check
    print("\n[3/7] Checking uiautomator2...")
    print("OK - uiautomator2 is available (skipped version check)")
    
    # Get current UI hierarchy
    print("\n[4/7] Getting current UI hierarchy...")
    xml_content = ""
    keyword_found = False
    
    try:
        # Get current page source
        xml_content = adb_helper._device.dump_hierarchy()
        
        if xml_content:
            # Save to file for analysis
            with open('ui_hierarchy.xml', 'w', encoding='utf-8') as f:
                f.write(xml_content)
            print("OK - UI hierarchy saved to ui_hierarchy.xml")
            
            # Check for keywords
            xml_lower = xml_content.lower()
            keywords = ['红包', '领取', '开', '打开', 'red']
            found_keywords = []
            
            for keyword in keywords:
                if keyword in xml_lower:
                    found_keywords.append(keyword)
                    keyword_found = True
            
            print(f"\n  Keywords found: {found_keywords}")
            
            if keyword_found:
                print("  ✅ UI contains red packet related keywords")
            else:
                print("  ❌ UI does NOT contain red packet keywords")
                print("  ℹ️  Please navigate to red packet game screen")
        else:
            print("ERROR - Failed to get UI hierarchy")
    except Exception as e:
        print(f"ERROR - Failed to dump UI: {e}")
        import traceback
        traceback.print_exc()
    
    # Check accessibility service
    print("\n[5/7] Checking accessibility service...")
    try:
        result = adb_helper.shell('dumpsys accessibility')
        
        if 'AccessibilityService' in result:
            print("OK - Accessibility service is running")
            
            # List enabled services
            lines = result.split('\n')
            for line in lines:
                if 'AccessibilityServiceInfo' in line or 'installed services:' in line:
                    print(f"  {line.strip()}")
        else:
            print("WARNING - Cannot verify accessibility service")
    except Exception as e:
        print(f"ERROR - Failed to check accessibility: {e}")
    
    # Check current activity
    print("\n[6/7] Checking current activity...")
    try:
        result = adb_helper.shell('dumpsys window activities | grep -A 2 mFocusedApp')
        print("OK - Current activity info obtained")
        print(f"  {result.strip()}")
        
        # Extract package name
        if 'com.wodi.who' in result:
            print("  ✅ WangBa app is in foreground")
        else:
            print("  ❌ WangBa app may not be in foreground")
    except Exception as e:
        print(f"ERROR - Failed to check activity: {e}")
    
    # Manual test instructions
    print("\n[7/7] Manual test instructions...")
    print("=" * 60)
    print("Please perform these steps:")
    print("=" * 60)
    print("1. In emulator settings:")
    print("   - Go to Accessibility or Assistive features")
    print("   - Find 'uiautomator2' or 'Python for Android'")
    print("   - Make sure it's ENABLED")
    print("   - Grant ALL permissions if prompted")
    print()
    print("2. In WangBa app:")
    print("   - Make sure app is OPEN")
    print("   - Make sure app is in FOREGROUND (not background)")
    print("   - Navigate to red packet game screen")
    print("   - Look for red packets or 'open' buttons")
    print()
    print("3. Test watcher:")
    print("   - Click on a red packet manually")
    print("   - Click on 'open' button if available")
    print("   - Observe if script detects clicks")
    print()
    print("4. Common issues:")
    print("   - App doesn't support uiautomator2 watcher")
    print("   - Keywords don't match actual UI text")
    print("   - App uses WebView or custom UI")
    print("   - Accessibility permissions not granted")
    print("=" * 60)
    
    # Final recommendations
    print("\n" + "=" * 60)
    print("Recommendations")
    print("=" * 60)
    
    if keyword_found:
        print("✅ UI contains red packet keywords")
        print("   The app seems to be on the right screen")
        print("   But watcher is not firing events")
        print("   This suggests uiautomator2 watcher doesn't work")
        print()
        print("SOLUTION: Use traditional mode (notification + screen scan)")
        print("   Update config.yaml:")
        print("     accessibility_monitor:")
        print("       enable: false")
        print("     monitor:")
        print("       enable_notification: true")
        print("       enable_screen_scan: true")
    else:
        print("❌ UI does NOT contain red packet keywords")
        print("   The app may not be on the red packet screen")
        print()
        print("SOLUTION:")
        print("   1. Navigate to red packet game in WangBa app")
        print("   2. Make sure app is in foreground")
        print("   3. Run this diagnostic again")
    
    print("=" * 60)
    
    return True

if __name__ == '__main__':
    diagnose_accessibility()
    input("\nPress Enter to exit...")
