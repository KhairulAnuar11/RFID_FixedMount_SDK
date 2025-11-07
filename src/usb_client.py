"""
USB Client Module
Hardware-only USB connection for RFID readers
Requires pyusb library for USB communication
"""

import threading
import time
from typing import Optional, Callable
from PyQt6.QtCore import QObject, pyqtSignal
from decoder import decode_tag_data, TagData


class USBClient(QObject):
    """USB client for hardware RFID reader communication"""
    
    # Signals
    tag_received = pyqtSignal(object)  # TagData object
    connection_status_changed = pyqtSignal(bool, str)  # connected, message
    error_occurred = pyqtSignal(str, str)  # error_type, error_message
    
    def __init__(self):
        """Initialize USB client"""
        super().__init__()
        
        self._device = None
        self._is_connected = False
        self._is_reading = False
        self._read_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._tag_callback: Optional[Callable] = None
        
        # USB device identifiers (update these for your specific reader)
        self.vendor_id = 0x1234  # Replace with actual vendor ID
        self.product_id = 0x5678  # Replace with actual product ID
        
        print("[USB] USB client initialized")
    
    def set_tag_callback(self, callback: Callable):
        """
        Set callback function for tag data
        
        Args:
            callback: Function to call when tag is received
        """
        self._tag_callback = callback
    
    def connect(self) -> bool:
        """
        Connect to USB RFID reader hardware
        
        Returns:
            True if connection successful, False otherwise
        """
        if self._is_connected:
            print("[USB] Already connected")
            return True
        
        try:
            import usb.core
            import usb.util
            
            # Find USB device
            self._device = usb.core.find(idVendor=self.vendor_id, idProduct=self.product_id)
            
            if self._device is None:
                error_msg = "⚠️ USB connection failed — No device detected or unavailable port."
                print(f"[USB] {error_msg}")
                self.error_occurred.emit("USB Error", error_msg)
                self.connection_status_changed.emit(False, error_msg)
                return False
            
            # Detach kernel driver if necessary (Linux)
            try:
                if self._device.is_kernel_driver_active(0):
                    self._device.detach_kernel_driver(0)
            except:
                pass  # Not applicable on Windows
            
            # Set configuration
            try:
                self._device.set_configuration()
            except usb.core.USBError as e:
                error_msg = f"⚠️ USB connection failed — Device configuration error: {str(e)}"
                print(f"[USB] {error_msg}")
                self.error_occurred.emit("USB Error", error_msg)
                self.connection_status_changed.emit(False, error_msg)
                return False
            
            self._is_connected = True
            success_msg = "🟢 Connected (USB)"
            print(f"[USB] {success_msg}")
            self.connection_status_changed.emit(True, success_msg)
            
            # Start reading thread
            self._start_reading_thread()
            
            return True
            
        except ImportError:
            error_msg = "⚠️ USB connection failed — pyusb library not installed. Install with: pip install pyusb"
            print(f"[USB] {error_msg}")
            self.error_occurred.emit("USB Error", error_msg)
            self.connection_status_changed.emit(False, error_msg)
            return False
            
        except Exception as e:
            error_msg = f"⚠️ USB connection failed — {str(e)}"
            print(f"[USB] {error_msg}")
            self.error_occurred.emit("USB Error", error_msg)
            self.connection_status_changed.emit(False, error_msg)
            return False
    
    def disconnect(self):
        """Disconnect from USB device"""
        if not self._is_connected:
            return
        
        print("[USB] Disconnecting...")
        
        # Stop reading thread
        self._stop_reading_thread()
        
        # Release device
        if self._device:
            try:
                import usb.util
                usb.util.dispose_resources(self._device)
            except:
                pass
            self._device = None
        
        self._is_connected = False
        disconnect_msg = "🔴 Disconnected (USB)"
        print(f"[USB] {disconnect_msg}")
        self.connection_status_changed.emit(False, disconnect_msg)
    
    def _start_reading_thread(self):
        """Start background thread for reading USB data"""
        if self._read_thread and self._read_thread.is_alive():
            return
        
        self._stop_event.clear()
        self._is_reading = True
        self._read_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._read_thread.start()
        print("[USB] Read thread started")
    
    def _stop_reading_thread(self):
        """Stop background reading thread"""
        if not self._read_thread or not self._read_thread.is_alive():
            return
        
        print("[USB] Stopping read thread...")
        self._is_reading = False
        self._stop_event.set()
        self._read_thread.join(timeout=2.0)
        print("[USB] Read thread stopped")
    
    def _read_loop(self):
        """
        Background thread loop for reading USB data
        """
        print("[USB] Read loop started")
        
        while not self._stop_event.is_set() and self._is_connected:
            try:
                # Read data from USB endpoint
                # Adjust endpoint address (0x81) for your specific reader
                endpoint = 0x81
                timeout = 1000  # 1 second timeout
                
                try:
                    data = self._device.read(endpoint, 64, timeout=timeout)
                    
                    if data and len(data) > 0:
                        # Parse USB data and convert to tag data
                        tag_data = self._parse_usb_data(bytes(data))
                        
                        if tag_data:
                            # Emit signal
                            self.tag_received.emit(tag_data)
                            
                            # Call callback if set
                            if self._tag_callback:
                                self._tag_callback(tag_data)
                
                except Exception as read_error:
                    if "timeout" not in str(read_error).lower():
                        print(f"[USB] Read error: {read_error}")
                
            except Exception as e:
                print(f"[USB] Loop error: {e}")
                time.sleep(0.1)
        
        print("[USB] Read loop ended")
    
    def _parse_usb_data(self, data: bytes) -> Optional[TagData]:
        """
        Parse raw USB data into TagData object
        
        Args:
            data: Raw bytes from USB device
        
        Returns:
            TagData object or None if parsing fails
        """
        try:
            # This is a placeholder implementation
            # You need to implement actual parsing logic based on your reader's protocol
            
            # Example: Assume data format is reader-specific binary protocol
            # Convert to string or decode according to your reader's documentation
            
            # For demonstration, try to decode as ASCII/UTF-8
            try:
                decoded_str = data.decode('utf-8', errors='ignore').strip()
                if decoded_str:
                    # If the reader sends JSON-formatted data
                    if decoded_str.startswith('{'):
                        tag_data = decode_tag_data(decoded_str)
                        return tag_data
            except:
                pass
            
            # If binary protocol, implement custom parsing here
            # Example binary parsing (adjust to your reader's protocol):
            # tag_data = TagData(
            #     epc=data[0:12].hex(),
            #     rssi=int.from_bytes(data[12:14], 'big'),
            #     timestamp=int(time.time() * 1000),
            #     device_id="USB_READER",
            #     antenna_id=1,
            #     tag_type="UHF"
            # )
            # return tag_data
            
            return None
            
        except Exception as e:
            print(f"[USB] Parse error: {e}")
            return None
    
    @property
    def is_connected(self) -> bool:
        """Check if USB device is connected"""
        return self._is_connected
