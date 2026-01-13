"""
Fast pixel-based red packet detector
Uses pixel color analysis for ~50-100ms latency
Faster than image recognition, works with game engines
"""
import time
import threading
from typing import Callable, Optional, Dict, Any, List, Tuple
from ..utils.adb_helper import ADBHelper
from ..utils.logger import global_logger


class PixelDetector:
    """Fast pixel-based red packet detector"""
    
    # Color signatures (R, G, B) for red packets
    RED_PACKET_COLORS = [
        (255, 0, 0),      # Pure red
        (255, 50, 50),    # Light red
        (220, 20, 60),    # Crimson
        (255, 100, 0),    # Red-orange
        (255, 69, 0),     # Red-orange
    ]
    
    # Color signature for "open" button (gold/yellow)
    BUTTON_COLORS = [
        (255, 215, 0),    # Gold
        (255, 255, 0),    # Yellow
        (255, 200, 0),    # Golden yellow
    ]
    
    def __init__(self, adb_helper: ADBHelper, config: Dict[str, Any]):
        self.adb_helper = adb_helper
        self.config = config
        self.logger = global_logger.get_logger()
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable] = None
        
        # Config
        accessibility_config = config.get('accessibility_monitor', {})
        self.check_interval = accessibility_config.get('check_interval', 0.05)  # 50ms
        self.color_tolerance = 30  # Color matching tolerance
        
        # Detection regions (if known)
        self._packet_regions = [
            (400, 600, 680, 1200),  # Center screen area
            (100, 600, 340, 1200),  # Left side
            (740, 600, 980, 1200),  # Right side
        ]
        
        # Device
        self._device = None
        self._screen_width = 0
        self._screen_height = 0
        
        # Event deduplication
        self._last_event_type = ''
        self._last_event_time = 0.0
        self._event_lock = threading.Lock()
        
        # Stats
        self._total_events = 0
        self._packet_events = 0
        self._button_events = 0
        self._failed_events = 0
        self._latencies: List[float] = []
        self._start_time = 0.0
        
        # Performance stats
        self._max_latency = 0.0
        self._min_latency = float('inf')
        self._total_latency = 0.0
    
    def start(self, callback: Callable) -> bool:
        if self._running:
            return False
        
        self._callback = callback
        self._running = True
        self._start_time = time.time()
        
        self._thread = threading.Thread(target=self._detect_loop, daemon=True)
        self._thread.start()
        
        self.logger.info(f"Pixel detector started (interval: {self.check_interval*1000:.1f}ms)")
        return True
    
    def stop(self) -> None:
        if not self._running:
            return
        
        self._running = False
        
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        
        self._log_statistics()
        self.logger.info("Pixel detector stopped")
    
    def _detect_loop(self) -> None:
        self.logger.info("Detection loop started")
        
        try:
            self._device = self.adb_helper._device
            self._screen_width = self._device.info.get('displayWidth', 1080)
            self._screen_height = self._device.info.get('displayHeight', 1920)
            
            while self._running:
                start_time = time.time()
                
                try:
                    # Check current app
                    current_app = self._device.app_current()
                    if not current_app or 'wodi' not in current_app.get('package', ''):
                        time.sleep(self.check_interval)
                        continue
                    
                    # Take screenshot (minimal size)
                    screenshot = self._device.screenshot()
                    
                    if screenshot is None:
                        time.sleep(0.1)
                        continue
                    
                    # Convert to numpy array
                    import numpy as np
                    img_array = np.array(screenshot)
                    
                    # Check for red packets
                    self._check_red_packets(img_array)
                    
                    # Check for open buttons
                    self._check_open_buttons(img_array)
                    
                except Exception as e:
                    self.logger.debug(f"Detection error: {e}")
                    time.sleep(0.1)
                    continue
                
                # Sleep
                sleep_time = self.check_interval - (time.time() - start_time)
                if sleep_time > 0:
                    time.sleep(sleep_time)
        
        except Exception as e:
            self.logger.error(f"Detection loop error: {e}")
    
    def _check_red_packets(self, img_array) -> None:
        """Check for red packets using color analysis"""
        import numpy as np
        
        for region in self._packet_regions:
            x1, y1, x2, y2 = region
            
            # Sample pixels from region
            region_pixels = img_array[y1:y2:10, x1:x2:10]  # Sample every 10th pixel
            
            # Count red pixels
            red_pixel_count = 0
            total_pixels = 0
            
            for color in self.RED_PACKET_COLORS:
                r, g, b = color
                r_min = max(0, r - self.color_tolerance)
                r_max = min(255, r + self.color_tolerance)
                g_min = max(0, g - self.color_tolerance)
                g_max = min(255, g + self.color_tolerance)
                b_min = max(0, b - self.color_tolerance)
                b_max = min(255, b + self.color_tolerance)
                
                red_mask = (
                    (region_pixels[:, :, 2] >= r_min) & 
                    (region_pixels[:, :, 2] <= r_max) &
                    (region_pixels[:, :, 1] >= g_min) & 
                    (region_pixels[:, :, 1] <= g_max) &
                    (region_pixels[:, :, 0] >= b_min) & 
                    (region_pixels[:, :, 0] <= b_max)
                )
                
                red_pixel_count += np.sum(red_mask)
            
            total_pixels = region_pixels.shape[0] * region_pixels.shape[1]
            
            # If enough red pixels found
            if red_pixel_count > total_pixels * 0.1:  # 10% threshold
                self._trigger_event('packet', x1 + (x2 - x1) // 2, y1 + (y2 - y1) // 2, region)
    
    def _check_open_buttons(self, img_array) -> None:
        """Check for open buttons using color analysis"""
        import numpy as np
        
        # Check center and bottom areas
        button_regions = [
            (400, 1300, 680, 1600),  # Bottom center
            (400, 1000, 680, 1300),  # Middle center
        ]
        
        for region in button_regions:
            x1, y1, x2, y2 = region
            
            # Sample pixels from region
            region_pixels = img_array[y1:y2:10, x1:x2:10]
            
            # Count gold pixels
            gold_pixel_count = 0
            total_pixels = 0
            
            for color in self.BUTTON_COLORS:
                r, g, b = color
                r_min = max(0, r - self.color_tolerance)
                r_max = min(255, r + self.color_tolerance)
                g_min = max(0, g - self.color_tolerance)
                g_max = min(255, g + self.color_tolerance)
                b_min = max(0, b - self.color_tolerance)
                b_max = min(255, b + self.color_tolerance)
                
                gold_mask = (
                    (region_pixels[:, :, 2] >= r_min) & 
                    (region_pixels[:, :, 2] <= r_max) &
                    (region_pixels[:, :, 1] >= g_min) & 
                    (region_pixels[:, :, 1] <= g_max) &
                    (region_pixels[:, :, 0] >= b_min) & 
                    (region_pixels[:, :, 0] <= b_max)
                )
                
                gold_pixel_count += np.sum(gold_mask)
            
            total_pixels = region_pixels.shape[0] * region_pixels.shape[1]
            
            # If enough gold pixels found
            if gold_pixel_count > total_pixels * 0.1:  # 10% threshold
                self._trigger_event('button', x1 + (x2 - x1) // 2, y1 + (y2 - y1) // 2, region)
    
    def _trigger_event(self, event_type: str, x: int, y: int, bounds: Tuple) -> None:
        """Trigger event with deduplication"""
        current_time = time.time()
        
        with self._event_lock:
            # Check deduplication
            if event_type == self._last_event_type and \
               current_time - self._last_event_time < 0.5:
                return
            
            self._last_event_type = event_type
            self._last_event_time = current_time
            
            if event_type == 'packet':
                self._total_events += 1
                self._packet_events += 1
            else:
                self._total_events += 1
                self._button_events += 1
        
        latency = (current_time - self._start_time) * 1000
        self._update_latency_stats(latency)
        
        if self._callback:
            self._callback({
                'event_type': event_type,
                'priority': 'high' if event_type == 'button' else 'normal',
                'position': (x, y),
                'bounds': bounds,
                'latency': latency,
                'timestamp': current_time
            })
    
    def _update_latency_stats(self, latency: float) -> None:
        self._latencies.append(latency)
        
        if latency > self._max_latency:
            self._max_latency = latency
        if latency < self._min_latency:
            self._min_latency = latency
        
        self._total_latency += latency
        
        if len(self._latencies) > 1000:
            self._latencies = self._latencies[-500:]
    
    def _log_statistics(self) -> None:
        if self._total_events == 0:
            return
        
        avg_latency = self._total_latency / self._total_events
        elapsed = time.time() - self._start_time
        event_rate = self._total_events / elapsed if elapsed > 0 else 0
        
        self.logger.info(
            f"Pixel detector stats: "
            f"total={self._total_events}, "
            f"packets={self._packet_events}, "
            f"buttons={self._button_events}, "
            f"avg_latency={avg_latency:.2f}ms, "
            f"max={self._max_latency:.2f}ms, "
            f"min={self._min_latency:.2f}ms, "
            f"rate={event_rate:.2f}/s, "
            f"uptime={elapsed:.1f}s"
        )
    
    def get_statistics(self) -> Dict[str, Any]:
        if self._total_events == 0:
            return {}
        
        avg_latency = self._total_latency / self._total_events
        
        return {
            'total_events': self._total_events,
            'packet_events': self._packet_events,
            'button_events': self._button_events,
            'failed_events': self._failed_events,
            'average_latency_ms': avg_latency,
            'max_latency_ms': self._max_latency,
            'min_latency_ms': self._min_latency if self._min_latency != float('inf') else 0,
            'uptime_seconds': time.time() - self._start_time
        }
    
    def is_running(self) -> bool:
        return self._running
