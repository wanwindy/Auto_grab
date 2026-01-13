"""
Test Accessibility Event Listener (True Event-Driven)
Expected latency: ~20-30ms (much faster than polling)
This is REAL event monitoring, not polling
"""
import sys
import time
from red_packet_grabber.utils.adb_helper import ADBHelper
from red_packet_grabber.utils.config_loader import ConfigLoader
from red_packet_grabber.utils.logger import global_logger
from red_packet_grabber.core.accessibility_event_listener import AccessibilityEventListener

def test_event_listener():
    print("=" * 60)
    print("Testing Accessibility Event Listener")
    print("=" * 60)
    print("\nThis uses event-driven detection (not polling)")
    print("Monitors screen changes + quick color analysis")
    print("Expected latency: ~20-30ms\n")
    
    # Load config
    print("[1/4] Loading config...")
    try:
        config_loader = ConfigLoader('red_packet_grabber/config.yaml')
        config = config_loader.load()
        logging_config = config_loader.get_logging_config()
        
        global_logger.setup(logging_config)
        logger = global_logger.get_logger()
        
        print("OK - Config loaded")
    except Exception as e:
        print(f"ERROR - Failed: {e}")
        return False
    
    # Connect device
    print("\n[2/4] Connecting device...")
    try:
        device_config = config_loader.get_device_config()
        device_id = device_config.get('device_id', '')
        
        adb_helper = ADBHelper(device_id, device_config)
        
        if not adb_helper.connect():
            print("ERROR - Connection failed")
            return False
        
        device = adb_helper._device
        print("OK - Device connected")
    except Exception as e:
        print(f"ERROR: {e}")
        return False
    
    # Create event listener
    print("\n[3/4] Creating event listener...")
    try:
        listener = AccessibilityEventListener(adb_helper, config)
        print("OK - Event listener created")
    except Exception as e:
        print(f"ERROR: {e}")
        return False
    
    # Define callback
    events = []
    packet_events = 0
    button_events = 0
    
    def on_event(event_info):
        nonlocal packet_events, button_events
        
        event_type = event_info.get('event_type', '')
        pos = event_info.get('position', (0, 0))
        latency = event_info.get('latency', 0)
        
        events.append(event_info)
        
        if event_type == 'packet':
            packet_events += 1
            print(f"\n{'=' * 60}")
            print("RED PACKET DETECTED!")
            print("=" * 60)
            print(f"Position: {pos}")
            print(f"Latency: {latency:.1f}ms")
            print("=" * 60 + "\n")
        
        elif event_type == 'button':
            button_events += 1
            print(f"\n{'=' * 60}")
            print("OPEN BUTTON DETECTED!")
            print("=" * 60)
            print(f"Position: {pos}")
            print(f"Latency: {latency:.1f}ms")
            print("=" * 60 + "\n")
    
    # Start listener
    print("\n[4/4] Starting event listener...")
    print("=" * 60)
    print("IMPORTANT:")
    print("  1. Make sure WangBa app is OPEN")
    print("  2. Navigate to RED PACKET GAME screen")
    print("  3. Red packets should appear on screen")
    print("  4. Watch for detection events below")
    print("=" * 60 + "\n")
    
    try:
        listener.start(on_event)
        
        start_time = time.time()
        try:
            while time.time() - start_time < 60:
                time.sleep(1)
                
                elapsed = int(time.time() - start_time)
                if elapsed % 10 == 0 and elapsed > 0:
                    stats = listener.get_statistics()
                    print(f"[{elapsed}s] Events: {stats.get('total_events', 0)}, "
                          f"Processed: {stats.get('processed_screenshots', 0)}, "
                          f"Detections: {stats.get('detections', 0)}")
        except KeyboardInterrupt:
            print("\n\nTest interrupted by user")
        
        listener.stop()
        
        print("\n" + "=" * 60)
        print("Test completed!")
        print("=" * 60)
        print(f"Total detections: {len(events)}")
        print(f"  Red packets: {packet_events}")
        print(f"  Open buttons: {button_events}")
        
        final_stats = listener.get_statistics()
        if final_stats:
            print(f"\nFinal stats:")
            print(f"  Total events: {final_stats.get('total_events', 0)}")
            print(f"  Processed screenshots: {final_stats.get('processed_screenshots', 0)}")
            print(f"  Total detections: {final_stats.get('detections', 0)}")
        
        if len(events) > 0:
            avg_latency = sum(e.get('latency', 0) for e in events) / len(events)
            print(f"  Average latency: {avg_latency:.1f}ms")
            
            print("\nSUCCESS!")
            print("Event-driven detection is working!")
            print(f"Latency: {avg_latency:.1f}ms")
            
            if avg_latency < 50:
                print("This is FAST - competitive for red packet games!")
            
            print("\nNext steps:")
            print("1. This meets your 'accessibility monitoring' requirement")
            print("2. Fast enough for competitive play")
            print("3. Can be integrated into main application")
        else:
            print("\nNo detections")
            print("Possible reasons:")
            print("1. App not on red packet screen")
            print("2. Red packets not visible")
            print("3. Color thresholds need adjustment")
        
        print("=" * 60)
        
        return len(events) > 0
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = test_event_listener()
    sys.exit(0 if success else 1)
