"""
Simple test script for accessibility monitoring - Fixed version
"""
import sys
import time
from red_packet_grabber.core.accessibility_watcher import AccessibilityWatcher
from red_packet_grabber.utils.adb_helper import ADBHelper
from red_packet_grabber.utils.config_loader import ConfigLoader
from red_packet_grabber.utils.logger import global_logger

def test_accessibility():
    """Test accessibility monitoring"""
    
    print("=" * 60)
    print("Testing Accessibility Monitoring (Fixed)")
    print("=" * 60)
    
    # Load config
    print("\n[1/6] Loading config...")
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
        import traceback
        traceback.print_exc()
        return False
    
    # Connect device
    print("\n[2/6] Connecting device...")
    try:
        device_config = config_loader.get_device_config()
        device_id = device_config.get('device_id', '')
        
        adb_helper = ADBHelper(device_id, device_config)
        
        if not adb_helper.connect():
            print("ERROR - Failed to connect device")
            return False
        
        print("OK - Device connected")
        print(f"  Device ID: {device_id}")
        actual_package = adb_helper._device.info.get('currentPackageName', 'Unknown')
        print(f"  Current Package: {actual_package}")
    except Exception as e:
        print(f"ERROR - Connection failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Get accessibility config
    print("\n[3/6] Getting accessibility config...")
    try:
        watcher_config = config_loader.get_accessibility_monitor_config()
        
        print("OK - Config loaded")
        print(f"  Package: {watcher_config.get('package_name')}")
        print(f"  Packet keywords: {watcher_config.get('packet_keywords')}")
        print(f"  Button keywords: {watcher_config.get('button_keywords')}")
    except Exception as e:
        print(f"ERROR - Failed to get config: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Check package name
    actual_package = adb_helper._device.info.get('currentPackageName', 'Unknown')
    config_package = watcher_config.get('package_name', '')
    
    print("\n[4/6] Checking package name...")
    if actual_package != config_package:
        print(f"WARNING: Package name mismatch!")
        print(f"  Actual package: {actual_package}")
        print(f"  Config package: {config_package}")
        print("\nPlease update config.yaml:")
        print(f"  accessibility_monitor:")
        print(f"    package_name: '{actual_package}'")
        
        # Ask user if they want to continue
        response = input("\nDo you want to continue anyway? (y/n): ")
        if response.lower() != 'y':
            print("Test cancelled.")
            return False
    else:
        print("OK - Package name matches")
    
    # Create watcher
    print("\n[5/6] Creating accessibility watcher...")
    try:
        watcher = AccessibilityWatcher(
            adb_helper,
            watcher_config
        )
        print("OK - Watcher created")
    except Exception as e:
        print(f"ERROR - Failed to create watcher: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Define callback
    def on_event(event_info):
        """Handle accessibility event"""
        print(f"\n{'=' * 60}")
        print("EVENT TRIGGERED!")
        print("=" * 60)
        print(f"Type: {event_info.get('event_type', 'unknown')}")
        print(f"Text: {event_info.get('text', '')}")
        print(f"Position: {event_info.get('position', 'None')}")
        print(f"Latency: {event_info.get('latency', 0):.2f}ms")
        print("=" * 60 + "\n")
    
    # Start watcher with callback
    print("\n[6/6] Starting watcher...")
    try:
        success = watcher.start(callback=on_event)
        if not success:
            print("ERROR - Failed to start watcher")
            return False
        
        print("OK - Watcher started")
        
        # Wait a moment for watchers to be registered
        time.sleep(2)
        
        # Get watcher names (avoid concurrent iteration issue)
        if hasattr(watcher, '_watchers') and watcher._watchers:
            print(f"\nWatchers registered: {len(watcher._watchers)}")
            watcher_names = list(watcher._watchers.keys())
            for watcher_name in watcher_names:
                print(f"  - {watcher_name}")
        else:
            print("\nWatchers: No watchers registered (this is OK, will be added soon)")
    except Exception as e:
        print(f"ERROR - Failed to start: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test period
    print("\n" + "=" * 60)
    print("Testing for 60 seconds...")
    print("=" * 60)
    print("Please interact with the app now")
    print("Try to:")
    print("  1. Open WangBa app")
    print("  2. Navigate to red packet game")
    print("  3. Look for UI elements with keywords")
    print("  4. Click on red packet if available")
    print("  5. Click on 'open' button if available")
    print("=" * 60)
    
    start_time = time.time()
    try:
        while time.time() - start_time < 60:
            time.sleep(1)
            
            # Show stats every 10 seconds
            elapsed = int(time.time() - start_time)
            if elapsed % 10 == 0 and elapsed > 0:
                if hasattr(watcher, '_total_events'):
                    print(f"\n[{elapsed}s] Total events: {watcher._total_events}")
                    print(f"[{elapsed}s] Packet events: {watcher._packet_events}")
                    print(f"[{elapsed}s] Button events: {watcher._button_events}")
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    
    # Stop watcher
    print("\n\nStopping watcher...")
    watcher.stop()
    
    print("\n" + "=" * 60)
    print("Test completed!")
    print("=" * 60)
    
    if hasattr(watcher, '_total_events'):
        print(f"Total events: {watcher._total_events}")
        print(f"Packet events: {watcher._packet_events}")
        print(f"Button events: {watcher._button_events}")
        
        if watcher._total_events == 0:
            print("\nWARNING: No events detected!")
            print("Possible reasons:")
            print("  1. Accessibility service not enabled")
            print("  2. App UI doesn't contain matching keywords")
            print("  3. App not in focus")
            print("  4. Accessibility service permissions not granted")
            print("  5. App is not in the red packet game screen")
            print("\nDevice information:")
            print(f"  Current package: {actual_package}")
            print(f"  Config package: {config_package}")
            print(f"  Package match: {actual_package == config_package}")
        else:
            print("\nSUCCESS: Events were detected!")
            print("The accessibility watcher is working correctly.")
            print("You can now run: python main.py")
    else:
        print("Could not get event statistics")
    
    print("=" * 60)
    
    return hasattr(watcher, '_total_events') and watcher._total_events > 0

if __name__ == '__main__':
    success = test_accessibility()
    sys.exit(0 if success else 1)
