"""
Alternative accessibility watcher using d.watch() method
More reliable than watcher() for some apps
"""
import sys
import time
from red_packet_grabber.utils.adb_helper import ADBHelper
from red_packet_grabber.utils.config_loader import ConfigLoader
from red_packet_grabber.utils.logger import global_logger

def test_dwatch():
    """Test d.watch() method"""
    
    print("=" * 60)
    print("Testing d.watch() Method (Alternative)")
    print("=" * 60)
    print("\nThis method monitors ALL accessibility node changes")
    print("It's more reliable than watcher() for some apps\n")
    
    # Load config
    print("[1/5] Loading config...")
    try:
        config_loader = ConfigLoader('red_packet_grabber/config.yaml')
        config = config_loader.load()
        logging_config = config_loader.get_logging_config()
        
        global_logger.setup(logging_config)
        logger = global_logger.get_logger()
        
        print("OK - Config loaded")
    except Exception as e:
        print(f"ERROR - Failed to load config: {e}")
        return False
    
    # Connect device
    print("\n[2/5] Connecting device...")
    try:
        device_config = config_loader.get_device_config()
        device_id = device_config.get('device_id', '')
        
        adb_helper = ADBHelper(device_id, device_config)
        
        if not adb_helper.connect():
            print("ERROR - Failed to connect device")
            return False
        
        device = adb_helper._device
        device_info = device.info
        
        print("OK - Device connected")
        print(f"  Package: {device_info.get('currentPackageName')}")
        print(f"  Screen: {device_info.get('displayWidth')}x{device_info.get('displayHeight')}")
    except Exception as e:
        print(f"ERROR - Connection failed: {e}")
        return False
    
    # Get accessibility config
    print("\n[3/5] Getting config...")
    try:
        watcher_config = config_loader.get_accessibility_monitor_config()
        
        packet_keywords = watcher_config.get('packet_keywords', [])
        button_keywords = watcher_config.get('button_keywords', [])
        package_name = watcher_config.get('package_name', '')
        
        print(f"  Package: {package_name}")
        print(f"  Packet keywords: {packet_keywords}")
        print(f"  Button keywords: {button_keywords}")
    except Exception as e:
        print(f"ERROR - Failed to get config: {e}")
        return False
    
    # Define event counter
    events_received = []
    packet_events = 0
    button_events = 0
    
    def on_node_change(node):
        """Handle node change"""
        try:
            if not hasattr(node, 'info'):
                return
            
            info = node.info
            
            # Skip non-WangBa elements
            package = info.get('packageName', '')
            if 'wodi' not in package and 'wangba' not in package:
                return
            
            text = info.get('text', '')
            content_desc = info.get('contentDescription', '')
            bounds = info.get('bounds', {})
            
            # Check for red packet keywords
            has_packet = any(kw in text or kw in content_desc 
                             for kw in packet_keywords)
            
            # Check for button keywords
            has_button = any(kw in text or kw in content_desc 
                             for kw in button_keywords)
            
            if has_packet:
                packet_events += 1
                
                print(f"\n{'=' * 60}")
                print("🎯 RED PACKET EVENT!")
                print("=" * 60)
                print(f"Text: {text}")
                print(f"ContentDesc: {content_desc}")
                print(f"Position: {bounds}")
                print("=" * 60 + "\n")
            
            elif has_button:
                button_events += 1
                
                print(f"\n{'=' * 60}")
                print("🔘 BUTTON EVENT!")
                print("=" * 60)
                print(f"Text: {text}")
                print(f"ContentDesc: {content_desc}")
                print(f"Position: {bounds}")
                print("=" * 60 + "\n")
            
            events_received.append({
                'type': 'packet' if has_packet else 'button',
                'text': text,
                'content_description': content_desc,
                'bounds': bounds,
                'package': package,
                'timestamp': time.time()
            })
            
        except Exception as e:
            # Just log and continue
            pass
    
    # Start monitoring
    print("\n[4/5] Starting d.watch()...")
    print("=" * 60)
    print("IMPORTANT:")
    print("   1. Make sure WangBa app is OPEN")
    print("   2. Navigate to RED PACKET GAME screen")
    print("   3. Click on red packet or 'open' button manually")
    print("  4. Watch for events below")
    print("=" * 60 + "\n")
    
    try:
        # Watch all accessibility changes
        device.watch.on(change=on_node_change)
        device.watch.start(1.0)  # Check every 1 second
        
        print("OK - d.watch() started")
        
        start_time = time.time()
        try:
            while time.time() - start_time < 60:
                time.sleep(1)
                
                elapsed = int(time.time() - start_time)
                if elapsed % 10 == 0 and elapsed > 0:
                    print(f"[{elapsed}s] Total: {len(events_received)}, "
                          f"Packets: {packet_events}, Buttons: {button_events}")
        except KeyboardInterrupt:
            print("\n\nTest interrupted by user")
        
        d.watch.stop()
        
        print("\n" + "=" * 60)
        print("Test completed!")
        print("=" * 60)
        print(f"Total events: {len(events_received)}")
        print(f"  Red packet events: {packet_events}")
        print(f"  Button events: {button_events}")
        
        if len(events_received) > 0:
            print("\n✅ SUCCESS!")
            print("d.watch() method is working!")
            print("We can use this for accessibility monitoring")
            print("\nNext steps:")
            print("1. Create new monitoring script using d.watch()")
            print("2. Or modify AccessibilityWatcher to use d.watch()")
            print("3. Update config to use d.watch() method")
        else:
            print("\n⚠️  WARNING!")
            print("No events detected during 60 seconds")
            print("\nPossible reasons:")
            print("1. App is not on red packet screen")
            print("2. App doesn't have accessibility nodes")
            print("3. Keywords don't match")
            print("4. Accessibility service not enabled")
        
        print("=" * 60)
        
        return len(events_received) > 0
        
    except Exception as e:
        print(f"ERROR - d.watch() failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return False

if __name__ == '__main__':
    success = test_dwatch()
    sys.exit(0 if success else 1)
