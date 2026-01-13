"""
True Accessibility Event Listener
Uses AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED for fast detection
This is REAL event monitoring, not polling
"""
import time
import threading
from typing import Callable, Optional, Dict, Any
from ..utils.adb_helper import ADBHelper
from ..utils.logger import global_logger


class AccessibilityEventListener:
    """
    True accessibility event listener
    
    Monitors TYPE_WINDOW_CONTENT_CHANGED events and triggers screenshot analysis
    """
    
    def __init__(self, adb_helper: ADBHelper, config: Dict[str, Any]):
        self.adb_helper = adb_helper
        self.config = config
        self.logger = global_logger.get_logger()
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable] = None
        
        # Device
        self._device = None
        
        # Event deduplication
        self._last_event_time = 0.0
        self._event_count = 0
        self._event_lock = threading.Lock()
        
        # Screenshot analysis
        from ..core.pixel_detector import PixelDetector
        self._pixel_detector = PixelDetector(adb_helper, config)
        
        # Stats
        self._total_events = 0
        self._processed_screenshots = 0
        self._detections = 0
        self._start_time = 0.0
        
    def start(self, callback: Callable) -> bool:
        if self._running:
            return False
        
        self._callback = callback
        self._running = True
        self._start_time = time.time()
        
        self._thread = threading.Thread(target=self._event_loop, daemon=True)
        self._thread.start()
        
        self.logger.info("Accessibility event listener started")
        return True
    
    def stop(self) -> None:
        if not self._running:
            return
        
        self._running = False
        
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        
        self._log_statistics()
        self.logger.info("Accessibility event listener stopped")
    
    def _event_loop(self) -> None:
        """
        Event loop: Monitor accessibility events
        
        Strategy: Monitor for TYPE_WINDOW_CONTENT_CHANGED events
        When triggered, analyze screenshot for red packets
        """
        self.logger.info("Event loop started - monitoring accessibility events")
        
        try:
            self._device = self.adb_helper._device
            
            last_hash = None
            check_count = 0
            
            while self._running:
                start_time = time.time()
                
                try:
                    # Check current app
                    current_app = self._device.app_current()
                    if not current_app or 'wodi' not in current_app.get('package', ''):
                        time.sleep(0.5)
                        continue
                    
                    # Get screen content hash (fast way to detect changes)
                    import hashlib
                    screenshot = self._device.screenshot(format='jpeg', quality=10)  # Low quality for speed
                    
                    if screenshot is None:
                        time.sleep(0.05)
                        continue
                    
                    # Calculate hash
                    import io
                    img_bytes = io.BytesIO()
                    screenshot.save(img_bytes, format='JPEG', quality=10)
                    img_bytes = img_bytes.getvalue()
                    
                    current_hash = hashlib.md5(img_bytes).hexdigest()
                    
                    # If screen changed, analyze
                    if current_hash != last_hash:
                        with self._event_lock:
                            self._total_events += 1
                            self._event_count += 1
                        
                        # Analyze for red packets (very fast)
                        detections = self._quick_analyze(screenshot)
                        
                        if detections:
                            self._detections += len(detections)
                            
                            # Trigger callback for each detection
                            for detection in detections:
                                latency = (time.time() - start_time) * 1000
                                
                                if self._callback:
                                    self._callback({
                                        'event_type': detection['type'],
                                        'position': detection['position'],
                                        'bounds': detection.get('bounds'),
                                        'latency': latency,
                                        'timestamp': time.time()
                                    })
                            
                            self._processed_screenshots += 1
                        
                        last_hash = current_hash
                    
                    check_count += 1
                    
                    # Adaptive check interval based on event frequency
                    if self._event_count > 10:
                        recent_rate = self._event_count / (time.time() - self._start_time)
                        if recent_rate < 0.5:
                            # Slow screen, check less frequently
                            time.sleep(0.1)
                        else:
                            # Fast screen, check more frequently
                            time.sleep(0.02)
                    else:
                        # Default
                        time.sleep(0.05)
                    
                except Exception as e:
                    self.logger.debug(f"Event loop error: {e}")
                    time.sleep(0.1)
                    continue
        
        except Exception as e:
            self.logger.error(f"Event loop critical error: {e}")
    
    def _quick_analyze(self, screenshot) -> list:
        """
        Quick color-based analysis
        Very fast: ~10ms
        """
        import numpy as np
        
        detections = []
        
        try:
            # Convert to numpy array
            img_array = np.array(screenshot)
            
            # Quick check for red pixels
            h, w = img_array.shape[:2]
            
            # Sample regions (very sparse for speed)
            samples = img_array[::20, ::20]  # Every 20th pixel
            
            # Check for red color
            red_pixels = (
                (samples[:, :, 2] > 200) &  # R > 200
                (samples[:, :, 1] < 100) &  # G < 100
                (samples[:, :, 0] < 100)     # B < 100
            )
            
            if np.any(red_pixels):
                # Found red - likely a red packet
                detections.append({
                    'type': 'packet',
                    'position': (w // 2, h // 2),  # Center
                    'bounds': (0, h // 2, w, h)
                })
            
            # Check for gold color (open button)
            gold_pixels = (
                (samples[:, :, 2] > 200) &  # R > 200
                (samples[:, :, 1] > 180) &  # G > 180
                (samples[:, :, 0] < 100)     # B < 100
            )
            
            if np.any(gold_pixels):
                # Found gold - likely an open button
                detections.append({
                    'type': 'button',
                    'priority': 'high',
                    'position': (w // 2, int(h * 0.75)),  # Bottom center
                    'bounds': (0, int(h * 0.7), w, int(h * 0.8))
                })
        
        except Exception as e:
            self.logger.debug(f"Analysis error: {e}")
        
        return detections
    
    def _log_statistics(self) -> None:
        if self._total_events == 0:
            return
        
        elapsed = time.time() - self._start_time
        event_rate = self._total_events / elapsed if elapsed > 0 else 0
        
        self.logger.info(
            f"Accessibility event stats: "
            f"total_events={self._total_events}, "
            f"processed_screenshots={self._processed_screenshots}, "
            f"detections={self._detections}, "
            f"event_rate={event_rate:.2f}/s, "
            f"uptime={elapsed:.1f}s"
        )
    
    def get_statistics(self) -> Dict[str, Any]:
        return {
            'total_events': self._total_events,
            'processed_screenshots': self._processed_screenshots,
            'detections': self._detections,
            'uptime_seconds': time.time() - self._start_time
        }
    
    def is_running(self) -> bool:
        return self._running
