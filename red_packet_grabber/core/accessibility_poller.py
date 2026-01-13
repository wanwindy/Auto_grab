"""
Fast Accessibility Poller using u2 selectors
Poll-based approach with ~50-100ms latency (faster than scan + OCR)
"""
import time
import threading
from typing import Callable, Optional, Dict, Any, List
from ..utils.adb_helper import ADBHelper
from ..utils.logger import global_logger


class AccessibilityPoller:
    """Fast accessibility-based event poller"""
    
    def __init__(self, adb_helper: ADBHelper, config: Dict[str, Any]):
        self.adb_helper = adb_helper
        self.config = config
        self.logger = global_logger.get_logger()
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable] = None
        
        # Config
        accessibility_config = config.get('accessibility_monitor', {})
        self.package_name = accessibility_config.get('package_name', 'com.wodi.who')
        self.packet_keywords = accessibility_config.get('packet_keywords', ['红包', '领取'])
        self.button_keywords = accessibility_config.get('button_keywords', ['开', '打开', '领取红包'])
        self.poll_interval = accessibility_config.get('check_interval', 0.05)  # 50ms
        
        # Device
        self._device = None
        
        # Event deduplication
        self._last_event_text = ''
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
        
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()
        
        self.logger.info(f"Accessibility poller started (interval: {self.poll_interval*1000:.1f}ms)")
        return True
    
    def stop(self) -> None:
        if not self._running:
            return
        
        self._running = False
        
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        
        self._log_statistics()
        self.logger.info("Accessibility poller stopped")
    
    def _poll_loop(self) -> None:
        self.logger.info("Polling loop started")
        
        try:
            self._device = self.adb_helper._device
            
            while self._running:
                start_time = time.time()
                
                try:
                    # Check current app
                    current_app = self._device.app_current()
                    if not current_app or 'wodi' not in current_app.get('package', ''):
                        time.sleep(self.poll_interval)
                        continue
                    
                    # Poll for red packets
                    self._check_packets()
                    
                    # Poll for buttons
                    self._check_buttons()
                    
                    # Calculate latency
                    latency = (time.time() - start_time) * 1000
                    
                except Exception as e:
                    self.logger.error(f"Poll error: {e}")
                    time.sleep(1.0)
                    continue
                
                # Sleep
                sleep_time = self.poll_interval - (time.time() - start_time)
                if sleep_time > 0:
                    time.sleep(sleep_time)
        
        except Exception as e:
            self.logger.error(f"Polling loop error: {e}")
    
    def _check_packets(self) -> None:
        """Check for red packet elements"""
        for keyword in self.packet_keywords:
            try:
                # Check for text
                elements = self._device(text=keyword)
                if elements.exists:
                    for el in elements:
                        info = el.info
                        text = info.get('text', '')
                        
                        # Skip duplicate events
                        with self._event_lock:
                            if text == self._last_event_text and \
                               time.time() - self._last_event_time < 0.5:
                                continue
                            
                            self._last_event_text = text
                            self._last_event_time = time.time()
                            self._total_events += 1
                            self._packet_events += 1
                        
                        bounds = info.get('bounds', {})
                        x = bounds.get('left', 0) + (bounds.get('right', 0) - bounds.get('left', 0)) // 2
                        y = bounds.get('top', 0) + (bounds.get('bottom', 0) - bounds.get('top', 0)) // 2
                        
                        latency = (time.time() - self._start_time) * 1000
                        self._update_latency_stats(latency)
                        
                        if self._callback:
                            self._callback({
                                'event_type': 'packet',
                                'text': text,
                                'position': (x, y),
                                'bounds': bounds,
                                'latency': latency,
                                'timestamp': time.time()
                            })
                
                # Check for contentDescription
                elements = self._device(description=keyword)
                if elements.exists:
                    for el in elements:
                        info = el.info
                        content_desc = info.get('contentDescription', '')
                        
                        with self._event_lock:
                            if content_desc == self._last_event_text and \
                               time.time() - self._last_event_time < 0.5:
                                continue
                            
                            self._last_event_text = content_desc
                            self._last_event_time = time.time()
                            self._total_events += 1
                            self._packet_events += 1
                        
                        bounds = info.get('bounds', {})
                        x = bounds.get('left', 0) + (bounds.get('right', 0) - bounds.get('left', 0)) // 2
                        y = bounds.get('top', 0) + (bounds.get('bottom', 0) - bounds.get('top', 0)) // 2
                        
                        latency = (time.time() - self._start_time) * 1000
                        self._update_latency_stats(latency)
                        
                        if self._callback:
                            self._callback({
                                'event_type': 'packet',
                                'text': content_desc,
                                'content_description': content_desc,
                                'position': (x, y),
                                'bounds': bounds,
                                'latency': latency,
                                'timestamp': time.time()
                            })
            
            except Exception as e:
                self.logger.debug(f"Packet check error: {e}")
    
    def _check_buttons(self) -> None:
        """Check for button elements"""
        for keyword in self.button_keywords:
            try:
                # Check for text
                elements = self._device(text=keyword)
                if elements.exists:
                    for el in elements:
                        info = el.info
                        text = info.get('text', '')
                        
                        with self._event_lock:
                            if text == self._last_event_text and \
                               time.time() - self._last_event_time < 0.5:
                                continue
                            
                            self._last_event_text = text
                            self._last_event_time = time.time()
                            self._total_events += 1
                            self._button_events += 1
                        
                        bounds = info.get('bounds', {})
                        x = bounds.get('left', 0) + (bounds.get('right', 0) - bounds.get('left', 0)) // 2
                        y = bounds.get('top', 0) + (bounds.get('bottom', 0) - bounds.get('top', 0)) // 2
                        
                        latency = (time.time() - self._start_time) * 1000
                        self._update_latency_stats(latency)
                        
                        if self._callback:
                            self._callback({
                                'event_type': 'button',
                                'priority': 'high',
                                'text': text,
                                'position': (x, y),
                                'bounds': bounds,
                                'latency': latency,
                                'timestamp': time.time()
                            })
                
                # Check for contentDescription
                elements = self._device(description=keyword)
                if elements.exists:
                    for el in elements:
                        info = el.info
                        content_desc = info.get('contentDescription', '')
                        
                        with self._event_lock:
                            if content_desc == self._last_event_text and \
                               time.time() - self._last_event_time < 0.5:
                                continue
                            
                            self._last_event_text = content_desc
                            self._last_event_time = time.time()
                            self._total_events += 1
                            self._button_events += 1
                        
                        bounds = info.get('bounds', {})
                        x = bounds.get('left', 0) + (bounds.get('right', 0) - bounds.get('left', 0)) // 2
                        y = bounds.get('top', 0) + (bounds.get('bottom', 0) - bounds.get('top', 0)) // 2
                        
                        latency = (time.time() - self._start_time) * 1000
                        self._update_latency_stats(latency)
                        
                        if self._callback:
                            self._callback({
                                'event_type': 'button',
                                'priority': 'high',
                                'text': content_desc,
                                'content_description': content_desc,
                                'position': (x, y),
                                'bounds': bounds,
                                'latency': latency,
                                'timestamp': time.time()
                            })
            
            except Exception as e:
                self.logger.debug(f"Button check error: {e}")
    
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
            f"Poller stats: "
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
