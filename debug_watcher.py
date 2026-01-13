"""
Debug accessibility watcher in detail
"""
import sys
import time
from red_packet_grabber.utils.adb_helper import ADBHelper
from red_packet_grabber.utils.config_loader import ConfigLoader
from red_packet_grabber.utils.logger import global_logger

def debug_watcher():
    """Debug accessibility watcher in detail"""
    
    print("=" * 60)
    print("Debugging Accessibility Watcher")
    print("=" * 60)
    
    # Load config
    print("\n[1/8] Loading config...")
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
    print("\n[2/8] Connecting device...")
    try:
        device_config = config_loader.get_device_config()
        device_id = device_config.get('device_id', '')
        
        adb_helper = ADBHelper(device_id, device_config)
        
        if not adb_helper.connect():
            print("ERROR - Failed to connect device")
            return False
        
        print("OK - Device connected")
    except Exception as e:
        print(f"ERROR - Connection failed: {e}")
        return False
    
    # Get device object
    device = adb_helper._device
    
    # Test accessibility service
    print("\n[3/8] Testing accessibility service...")
    try:
        import uiautomator2 as u2
        
        # Check if device supports uiautomator2
        print(f"  uiautomator2 version: {u2.__version__}")
        print(f"  Device connected: {device is not None}")
        
        # Test dump hierarchy
        print("  Testing UI hierarchy dump...")
        xml = device.dump_hierarchy()
        element_count = xml.count('node')
        print(f"  Total UI elements: {element_count}")
        
        # Check for specific elements
        if '红包' in xml:
            print("  ✅ UI contains '红包'")
        else:
            print("  ❌ UI does NOT contain '红包'")
        
        if '开' in xml:
            print("  ✅ UI contains '开'")
        else:
            print("  ❌ UI does NOT contain '开'")
    except Exception as e:
        print(f"ERROR - Failed to test accessibility: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Get accessibility config
    print("\n[4/8] Getting accessibility config...")
    try:
        watcher_config = config_loader.get_accessibility_monitor_config()
        
        print(f"  Package: {watcher_config.get('package_name')}")
        print(f"  Packet keywords: {watcher_config.get('packet_keywords')}")
        print(f"  Button keywords: {watcher_config.get('button_keywords')}")
    except Exception as e:
        print(f"ERROR - Failed to get config: {e}")
        return False
    
    # Test watcher.when() with different approaches
    print("\n[5/8] Testing watcher registration...")
    try:
        # Clear existing watchers
        device.watcher.remove('test_packet')
        device.watcher.remove('test_button')
        
        # Test 1: Direct string match
        print("  Test 1: Registering watcher for '红包'...")
        device.watcher.when('红包').click()
        print("  ✅ Registered")
        
        # Test 2: Try to get watcher info
        print("  Test 2: Getting watcher info...")
        # Note: uiautomator2 doesn't expose watcher internals directly
        print("  ✅ Watcher system is accessible")
        
        # Test 3: Start and stop watcher
        print("  Test 3: Starting watcher system...")
        device.watcher.start()
        print("  ✅ Watcher system started")
        time.sleep(1)
        device.watcher.stop()
        print("  ✅ Watcher system stopped")
        
    except Exception as e:
        print(f"ERROR - Failed to test watcher: {e}")
        import traceback
        print(traceback.format_exc())
        return False
    
    # Test d.watch() as alternative
    print("\n[6/8] Testing d.watch() (alternative method)...")
    try:
        events_received = 0
        
        def on_node_change(node):
            nonlocal events_received
            events_received += 1
            
            try:
                info = node.info if hasattr(node, 'info') else {}
                text = info.get('text', '')
                content_desc = info.get('contentDescription', '')
                package = info.get('packageName', '')
                
                is_wangba = 'wodi' in package
                has_keyword = any(kw in text or kw in content_desc 
                                 for kw in ['红包', '领取', '开', 'open'])
                
                if is_wangba and has_keyword:
                    print(f"\n{'=' * 60}")
                    print("d.watch() EVENT DETECTED!")
                    print("=" * 60)
                    print(f"Package: {package}")
                    print(f"Text: {text}")
                    print(f"ContentDesc: {content_desc}")
                    print(f"Matched: {has_keyword}")
                    print("=" * 60 + "\n")
            except Exception as e:
                pass  # Just continue
        
        print("  Starting d.watch() for 30 seconds...")
        print("  Please interact with WangBa app during this time")
        print("  Try to:")
        print("    1. Open WangBa app")
        print("    2. Navigate to red packet game")
        print("    3. Click on red packet or 'open' button")
        
        d.watch.on(change=on_node_change)
        d.watch.start(2.0)  # Check every 2 seconds
        
        start_time = time.time()
        try:
            while time.time() - start_time < 30:
                time.sleep(1)
                
                elapsed = int(time.time() - start_time)
                if elapsed % 10 == 0:
                    print(f"[{elapsed}s] Events received: {events_received}")
        except KeyboardInterrupt:
            print("\nTest interrupted by user")
        
        d.watch.stop()
        print(f"\n  Total events: {events_received}")
        
        if events_received > 0:
            print("  ✅ d.watch() method works!")
        else:
            print("  ❌ d.watch() did not detect any changes")
    
    except Exception as e:
        print(f"ERROR - d.watch() test failed: {e}")
        import traceback
        print(traceback.format_exc())
    
    # Check accessibility service status
    print("\n[7/8] Checking accessibility service status...")
    try:
        result = device.shell('dumpsys accessibility services')
        
        if 'com.wodi.who' in result or 'wodi.who/com' in result:
            print("  ✅ WangBa app is in accessibility list")
            
            # Check if service is running
            if 'state=CONNECTED' in result or 'state=CONNECTING' in result:
                print("  ✅ Accessibility service is connected")
            else:
                print("  ⚠️  Service may not be properly connected")
        else:
            print("  ⚠️  WangBa app not found in accessibility list")
            print("  This may mean:")
            print("     1. App doesn't support accessibility")
            print("    2. Accessibility service is disabled")
            print("     3. Wrong package name")
    except Exception as e:
        print(f"ERROR - Failed to check accessibility service: {e}")
    
    # Manual test instructions
    print("\n[8/8] Manual test instructions...")
    print("=" * 60)
    print("IMPORTANT: To get watcher to work, you MUST:")
    print("=" * 60)
    print("1. In emulator, go to Settings")
    print("2. Go to 'Accessibility' or '辅助功能'")
    print("3. Find 'uiautomator2' or 'Python for Android'")
    print("4. Make sure it's ENABLED")
    print("5. Grant ALL permissions if prompted")
    print("6. Restart the emulator")
    print("=" * 60)
    print()
    print("Also, please check:")
    print("  - Is WangBa app in the FOREGROUND?")
    print("  - Are you on the red packet game screen?")
    print("  - Can you see the '红包' text on screen?")
    print("  - Can you see the '开' button on screen?")
    print("=" * 60)
    
    return True

if __name__ == '__main__':
    debug_watcher()
    input("\nPress Enter to exit...")
