"""
Enhanced TCP/IP Client with R2000 Decoder
Non-blocking async socket reading with frame reconstruction and thread-safe callbacks
"""

import socket
import threading
import time
from typing import Optional, Callable, List
from queue import Queue, Empty
from datetime import datetime

try:
    from decoder import TagData
    from protocols.r2000_protocol import R2000Decoder, R2000TagData
except ModuleNotFoundError:
    from src.decoder import TagData
    from src.protocols.r2000_protocol import R2000Decoder, R2000TagData


class EnhancedTCPClient:
    """
    Enhanced TCP/IP client with R2000 protocol support
    - Non-blocking async socket reading
    - Persistent reconnect on connection loss
    - Thread-safe tag callbacks
    - Raw frame logging and debug mode
    """
    
    def __init__(self, debug: bool = False):
        """
        Initialize Enhanced TCP Client
        
        Args:
            debug: Enable debug logging for raw frames and decoding
        """
        self.socket: Optional[socket.socket] = None
        self.is_connected = False
        self.is_reading = False
        self.debug = debug
        
        # Connection parameters
        self.ip_address = "192.168.0.100"
        self.port = 5084
        self.timeout = 5
        
        # Protocol decoder
        self.decoder = R2000Decoder(debug=debug)
        
        # Threading
        self._reader_thread: Optional[threading.Thread] = None
        self._stop_reading = threading.Event()
        self._stop_reading.set()  # Start in stopped state
        
        # Tag queue for thread-safe callbacks
        self._tag_queue: Queue[R2000TagData] = Queue()
        self._callback_thread: Optional[threading.Thread] = None
        
        # Callbacks
        self.on_tag_received: Optional[Callable[[TagData], None]] = None
        self.on_error: Optional[Callable[[str], None]] = None
        self.on_connection_lost: Optional[Callable[[], None]] = None
        self.on_reconnected: Optional[Callable[[], None]] = None
        
        # Reconnection settings
        self.auto_reconnect = True
        self.reconnect_interval = 5.0
        self.max_reconnect_attempts = 5
        self._reconnect_attempts = 0
        self._reconnect_thread: Optional[threading.Thread] = None
        self._manual_disconnect = False
        
        # Statistics
        self.stats = {
            'packets_received': 0,
            'frames_received': 0,
            'tags_decoded': 0,
            'errors': 0,
            'crc_errors': 0,
            'bytes_received': 0,
            'connection_attempts': 0,
            'successful_connections': 0,
        }
        
        # Raw frame logging
        self.raw_frame_log: List[dict] = []
        self.max_log_entries = 1000
        
        print("[TCP-E] Enhanced TCP Client initialized")
    
    def connect(self, ip_address: str, port: int, timeout: int = 5) -> bool:
        """
        Connect to RFID reader via TCP/IP
        
        Args:
            ip_address: Reader IP address
            port: Reader TCP port
            timeout: Connection timeout in seconds
            
        Returns:
            True if connection successful
        """
        if self.is_connected:
            if self.debug:
                print("[TCP-E] Already connected")
            return True
        
        self.ip_address = ip_address
        self.port = port
        self.timeout = timeout
        self._manual_disconnect = False
        
        try:
            self.stats['connection_attempts'] += 1
            print(f"[TCP-E] Connecting to {ip_address}:{port}...")
            
            # Create socket
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(timeout)
            
            # Connect
            self.socket.connect((ip_address, port))
            
            # Switch to non-blocking mode
            self.socket.setblocking(False)
            self.socket.settimeout(0.1)
            
            self.is_connected = True
            self._reconnect_attempts = 0
            self.stats['successful_connections'] += 1
            
            print(f"[TCP-E] ✅ Connected to {ip_address}:{port}")
            
            # Start reader thread
            self._start_reader_thread()
            
            return True
            
        except socket.timeout:
            print(f"[TCP-E] Connection timeout - {ip_address}:{port}")
            if self.on_error:
                self.on_error(f"Connection timeout to {ip_address}:{port}")
            return False
            
        except socket.error as e:
            print(f"[TCP-E] Connection error: {e}")
            if self.on_error:
                self.on_error(f"Connection error: {str(e)}")
            return False
    
    def disconnect(self, manual: bool = True) -> None:
        """
        Disconnect from reader
        
        Args:
            manual: If True, disable auto-reconnect
        """
        if not self.is_connected:
            return
        
        print("[TCP-E] Disconnecting...")
        
        if manual:
            self._manual_disconnect = True
            self.auto_reconnect = False
        
        self._stop_reader_thread()
        self._stop_callback_thread()
        
        if self.socket:
            try:
                self.socket.close()
            except Exception as e:
                if self.debug:
                    print(f"[TCP-E] Error closing socket: {e}")
            finally:
                self.socket = None
        
        self.is_connected = False
        self.is_reading = False
        print("[TCP-E] Disconnected")
    
    def start_inventory(self, antenna_mask: int = 0xFF) -> bool:
        """
        Start RFID tag inventory
        
        Args:
            antenna_mask: Antenna bitmask (0xFF = all antennas)
            
        Returns:
            True if command sent successfully
        """
        if not self.is_connected:
            print("[TCP-E] Cannot start inventory: Not connected")
            return False
        
        self.is_reading = True
        print(f"[TCP-E] Inventory started (antenna mask: 0x{antenna_mask:02X})")
        
        return True
    
    def stop_inventory(self) -> bool:
        """Stop RFID tag inventory"""
        if not self.is_connected:
            return False
        
        self.is_reading = False
        print("[TCP-E] Inventory stopped")
        
        return True
    
    def set_tag_callback(self, callback: Callable[[TagData], None]) -> None:
        """Set callback for tag reception"""
        self.on_tag_received = callback
        print("[TCP-E] Tag callback registered")
    
    def set_error_callback(self, callback: Callable[[str], None]) -> None:
        """Set callback for errors"""
        self.on_error = callback
        print("[TCP-E] Error callback registered")
    
    def set_connection_lost_callback(self, callback: Callable[[], None]) -> None:
        """Set callback for connection loss"""
        self.on_connection_lost = callback
    
    def set_reconnected_callback(self, callback: Callable[[], None]) -> None:
        """Set callback for successful reconnection"""
        self.on_reconnected = callback
    
    def _start_reader_thread(self):
        """Start background thread to read from socket"""
        if self._reader_thread and self._reader_thread.is_alive():
            return
        
        self._stop_reading.clear()
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()
        
        # Also start callback dispatcher thread
        if not self._callback_thread or not self._callback_thread.is_alive():
            self._callback_thread = threading.Thread(target=self._callback_loop, daemon=True)
            self._callback_thread.start()
        
        print("[TCP-E] Reader thread started")
    
    def _stop_reader_thread(self):
        """Stop background reader thread"""
        if self._reader_thread and self._reader_thread.is_alive():
            self._stop_reading.set()
            self._reader_thread.join(timeout=2)
            print("[TCP-E] Reader thread stopped")
    
    def _stop_callback_thread(self):
        """Stop callback dispatcher thread"""
        if self._callback_thread and self._callback_thread.is_alive():
            self._callback_thread.join(timeout=1)
    
    def _read_loop(self):
        """Background thread loop to read from socket"""
        print("[TCP-E] Read loop started")
        
        while not self._stop_reading.is_set() and self.is_connected:
            try:
                # Non-blocking socket read
                data = self.socket.recv(4096)
                
                if not data:
                    # Connection closed by remote
                    print("[TCP-E] ⚠️ Connection closed by reader")
                    self.is_connected = False
                    if self.on_connection_lost:
                        self.on_connection_lost()
                    self._handle_connection_loss()
                    break
                
                # Update statistics
                self.stats['packets_received'] += 1
                self.stats['bytes_received'] += len(data)
                
                # Debug: Log raw data
                if self.debug:
                    print(f"[TCP-E] Received {len(data)} bytes: {data[:64].hex()}...")
                
                # Log raw frame
                self._log_raw_frame(data)
                
                # Pass to decoder
                self._process_received_data(data)
                
            except socket.timeout:
                # Normal timeout in non-blocking mode
                continue
                
            except BlockingIOError:
                # No data available (non-blocking mode)
                time.sleep(0.01)
                continue
                
            except socket.error as e:
                if self.is_connected:
                    print(f"[TCP-E] ⚠️ Socket error: {e}")
                    if self.on_error:
                        self.on_error(f"Socket error: {str(e)}")
                    self._handle_connection_loss()
                break
                
            except Exception as e:
                print(f"[TCP-E] Unexpected error in read loop: {e}")
                if self.on_error:
                    self.on_error(f"Read error: {str(e)}")
                break
        
        print("[TCP-E] Read loop ended")
    
    def _process_received_data(self, data: bytes):
        """
        Process received data through R2000 decoder
        
        Handles multiple frames within single TCP packet
        """
        try:
            # Decoder maintains its own buffer for partial frames
            tag_data = self.decoder.parse_frame(data)
            
            while tag_data:
                self.stats['tags_decoded'] += 1
                self.stats['frames_received'] += 1
                
                if self.debug:
                    print(f"[TCP-E] ✅ Tag: EPC={tag_data.epc}, RSSI={tag_data.rssi}dBm, "
                          f"ANT={tag_data.antenna_id}")
                
                # Queue tag for callback (thread-safe)
                self._tag_queue.put(tag_data)
                
                # Try to extract next frame from buffer
                tag_data = self.decoder._extract_frame()
            
        except Exception as e:
            print(f"[TCP-E] Error processing data: {e}")
            self.stats['errors'] += 1
    
    def _callback_loop(self):
        """Background thread loop to dispatch callbacks"""
        print("[TCP-E] Callback dispatcher started")
        
        while not self._stop_reading.is_set():
            try:
                # Get next tag from queue (non-blocking with timeout)
                tag_data = self._tag_queue.get(timeout=0.5)
                
                # Call registered callback with converted TagData
                if self.on_tag_received and self.is_reading:
                    try:
                        tag_obj = tag_data.to_tag_data()
                        self.on_tag_received(tag_obj)
                    except Exception as e:
                        print(f"[TCP-E] Callback error: {e}")
                        self.stats['errors'] += 1
                
            except Empty:
                # Queue empty, continue waiting
                continue
                
            except Exception as e:
                print(f"[TCP-E] Callback loop error: {e}")
                break
        
        print("[TCP-E] Callback dispatcher stopped")
    
    def _handle_connection_loss(self):
        """Handle connection loss and attempt reconnection"""
        if self._manual_disconnect:
            return
        
        if not self.auto_reconnect:
            return
        
        print(f"[TCP-E] Attempting to reconnect ({self._reconnect_attempts + 1}/{self.max_reconnect_attempts})...")
        
        self._reconnect_attempts += 1
        
        if self._reconnect_attempts >= self.max_reconnect_attempts:
            print(f"[TCP-E] Max reconnect attempts reached")
            return
        
        time.sleep(self.reconnect_interval)
        
        if self.connect(self.ip_address, self.port, self.timeout):
            self._reconnect_attempts = 0
            if self.on_reconnected:
                self.on_reconnected()
    
    def _log_raw_frame(self, data: bytes):
        """
        Log raw frame for debugging
        
        Args:
            data: Raw bytes received
        """
        entry = {
            'timestamp': datetime.now().isoformat(),
            'size': len(data),
            'hex': data.hex(),
            'preview': data[:32].hex()
        }
        
        self.raw_frame_log.append(entry)
        
        # Keep log size bounded
        if len(self.raw_frame_log) > self.max_log_entries:
            self.raw_frame_log = self.raw_frame_log[-self.max_log_entries:]
    
    def get_statistics(self) -> dict:
        """Get client statistics"""
        stats = self.stats.copy()
        stats['decoder_stats'] = self.decoder.get_statistics()
        stats['queue_size'] = self._tag_queue.qsize()
        stats['is_connected'] = self.is_connected
        stats['is_reading'] = self.is_reading
        return stats
    
    def get_raw_frame_log(self, limit: int = 100) -> List[dict]:
        """Get recent raw frame logs"""
        return self.raw_frame_log[-limit:]
    
    def save_raw_log_to_file(self, filepath: str):
        """Save raw frame log to file for analysis"""
        try:
            with open(filepath, 'w') as f:
                f.write("TCP Raw Frame Log\n")
                f.write("=" * 80 + "\n\n")
                
                for entry in self.raw_frame_log:
                    f.write(f"Time: {entry['timestamp']}\n")
                    f.write(f"Size: {entry['size']} bytes\n")
                    f.write(f"Data: {entry['hex']}\n\n")
            
            print(f"[TCP-E] Saved {len(self.raw_frame_log)} frames to {filepath}")
            
        except Exception as e:
            print(f"[TCP-E] Error saving log: {e}")
