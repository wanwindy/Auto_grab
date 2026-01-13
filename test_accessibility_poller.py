"""
Test fast accessibility poller using u2 selectors
Expected latency: 50-100ms (much faster than scan + OCR)
"""
import sys
import time
from red_packet_grabber.utils.adb_helper import ADBHelper
from red_packet_grabber.utils.config_loader import ConfigLoader
from red_packet_grabber.utils.logger import global_logger
from red_packet_grabber.core.accessibility_poller import AccessibilityPoller

def test_poller():
    print("=" * 60)
    print("Testing Accessibility Poller (Selector-based)")
    print("=" * 60)
    print("\nThis uses polling with u2 selectors")
    print("Expected latency: ~50-100ms\n")
    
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
    
    # Create poller
    print("\n[3/4] Creating poller...")
    try:
        poller = AccessibilityPoller(adb_helper, config)
        print("OK - Poller created")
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
        text = event_info.get('text', '')
        pos = event_info.get('position', (0, 0))
        latency = event_info.get('latency', 0)
        
        events.append(event_info)
        
        if event_type == 'packet':
            packet_events += 1
            print(f"\n{'=' * 60}")
            print("🎯 PACKET EVENT!")
            print("=" * 60)
            print(f"Text: {text}")
            print(f"Position: {pos}")
            print(f"Latency: {latency:.1f}ms")
            print("=" * 60 + "\n")
        
        elif event_type == 'button':
            button_events += 1
            print(f"\n{'=' * 60}")
            print("🔘 BUTTON EVENT!")
            print("=" * 60)
            print(f"Text: {text}")
            print(f"Position: {pos}")
            print(f"Latency: {latency:.1f}ms")
            print("=" * 60 + "\n")
    
    # Start poller
    print("\n[4/4] Starting poller...")
    print("=" * 60)
    print("IMPORTANT:")
    print("  1. Make sure WangBa app is OPEN")
    print("  2. Navigate to RED PACKET GAME screen")
    print("  3. Click on red packet or 'open' button")
    print("  4. Watch for events below")
    print("=" * 60 + "\n")
    
    try:
        poller.start(on_event)
        
        start_time = time.time()
        try:
            while time.time() - start_time < 60:
                time.sleep(1)
                
                elapsed = int(time.time() - start_time)
                if elapsed % 10 == 0 and elapsed > 0:
                    stats = poller.get_statistics()
                    print(f"[{elapsed}s] Total: {stats.get('total_events', 0)}, "
                          f"Packets: {stats.get('packet_events', 0)}, "
                          f"Buttons: {stats.get('button_events', 0)}, "
                          f"Avg Latency: {stats.get('average_latency_ms', 0):.1f}ms")
        except KeyboardInterrupt:
            print("\n\nTest interrupted by user")
        
        poller.stop()
        
        print("\n" + "=" * 60)
        print("Test completed!")
        print("=" * 60)
        print(f"Total events: {len(events)}")
        print(f"  Red packets: {packet_events}")
        print(f"  Buttons: {button_events}")
        
        final_stats = poller.get_statistics()
        if final_stats:
            print(f"\nFinal stats:")
            print(f"  Total events: {final_stats.get('total_events', 0)}")
            print(f"  Packet events: {final_stats.get('packet_events', 0)}")
            print(f"  Button events: {final_stats.get('button_events', 0)}")
            print(f"  Avg latency: {final_stats.get('average_latency_ms', 0):.2f}ms")
            print(f"  Max latency: {final_stats.get('max_latency_ms', 0):.2f}ms")
            print(f"  Min latency: {final_stats.get('min_latency_ms', 0):.2f}ms")
        
        if len(events) > 0:
            print("\n✅ SUCCESS!")
            print("Accessibility poller is working!")
            print("This is faster than scan + OCR (50-100ms)")
            print("\nNext steps:")
            print("1. Replace AccessibilityWatcher with AccessibilityPoller")
            print("2. Update config to use poller")
            print("3. Test with real red packet game")
        else:
            print("\n⚠️  WARNING!")
            print("No events detected during 60 seconds")
            print("\nPossible reasons:")
            print("1. App not on red packet screen")
            print("2. Keywords don't match UI elements")
            print("3. Polling interval too short")
            print("4. Check log file for details")
        
        print("=" * 60)
        
        return len(events) > 0
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = test_poller()
    sys.exit(0 if success else 1)
