"""
USB Client Module
Hardware-only USB connection for RFID readers
Requires pyusb library for USB communication
"""

import threading
import time
from typing import Optional, Callable
from PyQt6.QtCore import QObject, pyqtSignal

# Flexible imports to handle both relative and absolute paths
try:
    from decoder import decode_tag_data, TagData
    from protocols.seuic_protocol import SEUICProtocol, SEUIC_UF3S_VENDOR_ID, SEUIC_UF3S_PRODUCT_ID
except ModuleNotFoundError:
    from src.decoder import decode_tag_data, TagData
    from src.protocols.seuic_protocol import SEUICProtocol, SEUIC_UF3S_VENDOR_ID, SEUIC_UF3S_PRODUCT_ID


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
        
        # USB device identifiers for SEUIC UF3-S
        self.vendor_id = SEUIC_UF3S_VENDOR_ID  # 0x0525
        self.product_id = SEUIC_UF3S_PRODUCT_ID  # 0xA4A7
        
        # USB endpoint configuration
        self.endpoint_in = 0x81  # Default IN endpoint
        self.endpoint_out = 0x01  # Default OUT endpoint
        self.interface = 0  # Default interface
        
        # SEUIC protocol handler
        self.protocol = SEUICProtocol(data_format=SEUICProtocol.FORMAT_BINARY)
        self.use_seuic_protocol = True
        
        print(f"[USB] USB client initialized for SEUIC UF3-S (VID:{hex(self.vendor_id)}, PID:{hex(self.product_id)})")
    
    def set_tag_callback(self, callback: Callable):
        """
        Set callback function for tag data
        
        Args:
            callback: Function to call when tag is received
        """
        self._tag_callback = callback
    
    @staticmethod
    def list_available_devices():
        """
        Detect and list available USB RFID devices
        
        Returns:
            List of dictionaries containing device information
        """
        try:
            import usb.core
            
            devices = []
            
            # Find all USB devices
            all_devices = usb.core.find(find_all=True)
            
            for dev in all_devices:
                try:
                    # Try to get device info (some may fail due to permissions)
                    vendor_id = dev.idVendor
                    product_id = dev.idProduct
                    
                    # Try to get manufacturer and product strings
                    try:
                        manufacturer = usb.util.get_string(dev, dev.iManufacturer) if dev.iManufacturer else "Unknown"
                        product = usb.util.get_string(dev, dev.iProduct) if dev.iProduct else "Unknown"
                    except:
                        manufacturer = "Unknown"
                        product = "Unknown"
                    
                    # Check if this is a known RFID reader vendor
                    is_rfid = (
                        vendor_id == SEUIC_UF3S_VENDOR_ID or
                        "rfid" in manufacturer.lower() or
                        "rfid" in product.lower() or
                        "reader" in product.lower()
                    )
                    
                    if is_rfid:
                        device_info = {
                            'vendor_id': vendor_id,
                            'product_id': product_id,
                            'manufacturer': manufacturer,
                            'product': product,
                            'bus': dev.bus,
                            'address': dev.address,
                            'port': dev.port_number if hasattr(dev, 'port_number') else None
                        }
                        devices.append(device_info)
                        print(f"[USB] Found device: {manufacturer} {product} (VID:{hex(vendor_id)}, PID:{hex(product_id)})")
                    
                except Exception as e:
                    continue
            
            return devices
            
        except ImportError:
            print("[USB] pyusb not installed. Install with: pip install pyusb")
            return []
        except Exception as e:
            print(f"[USB] Error listing devices: {e}")
            return []
    
    def connect(self, vendor_id: int = None, product_id: int = None) -> bool:
        """
        Connect to USB RFID reader hardware
        
        Args:
            vendor_id: USB Vendor ID (optional, uses default if not provided)
            product_id: USB Product ID (optional, uses default if not provided)
        
        Returns:
            True if connection successful, False otherwise
        """
        if self._is_connected:
            print("[USB] Already connected")
            return True
        
        # Use provided IDs or defaults
        vid = vendor_id if vendor_id is not None else self.vendor_id
        pid = product_id if product_id is not None else self.product_id
        
        try:
            import usb.core
            import usb.util
            
            print(f"[USB] Searching for device (VID:{hex(vid)}, PID:{hex(pid)})...")
            
            # Find USB device
            self._device = usb.core.find(idVendor=vid, idProduct=pid)
            
            if self._device is None:
                # Try to list available devices to help with debugging
                devices = self.list_available_devices()
                if devices:
                    device_list = "\n".join([f"  • {d['manufacturer']} {d['product']} (VID:{hex(d['vendor_id'])}, PID:{hex(d['product_id'])})" for d in devices])
                    error_msg = f"⚠️ USB connection failed — Device not found.\n\nAvailable RFID devices:\n{device_list}"
                else:
                    error_msg = "⚠️ USB connection failed — No RFID device detected. Check USB connection and permissions."
                
                print(f"[USB] {error_msg}")
                self.error_occurred.emit("USB Error", error_msg)
                self.connection_status_changed.emit(False, error_msg)
                return False
            
            # Get device info
            try:
                manufacturer = usb.util.get_string(self._device, self._device.iManufacturer) if self._device.iManufacturer else "Unknown"
                product = usb.util.get_string(self._device, self._device.iProduct) if self._device.iProduct else "Unknown"
                print(f"[USB] Found device: {manufacturer} {product}")
            except:
                manufacturer = "Unknown"
                product = "Unknown"
            
            # Detach kernel driver if necessary (Linux)
            try:
                if self._device.is_kernel_driver_active(self.interface):
                    print(f"[USB] Detaching kernel driver from interface {self.interface}")
                    self._device.detach_kernel_driver(self.interface)
            except Exception as e:
                # Not applicable on Windows or if driver not active
                if "not found" not in str(e).lower():
                    print(f"[USB] Kernel driver detach note: {e}")
            
            # Set configuration
            try:
                print("[USB] Setting device configuration...")
                self._device.set_configuration()
                
                # Claim interface
                try:
                    print(f"[USB] Claiming interface {self.interface}...")
                    usb.util.claim_interface(self._device, self.interface)
                except Exception as claim_error:
                    print(f"[USB] Interface claim note: {claim_error}")
                    # Continue anyway - some systems auto-claim
                
            except usb.core.USBError as e:
                error_msg = f"⚠️ USB connection failed — Device configuration error: {str(e)}"
                print(f"[USB] {error_msg}")
                self.error_occurred.emit("USB Error", error_msg)
                self.connection_status_changed.emit(False, error_msg)
                return False
            
            # Validate device is ready
            if not self._validate_device():
                error_msg = "⚠️ USB connection failed — Device validation failed"
                print(f"[USB] {error_msg}")
                self.error_occurred.emit("USB Error", error_msg)
                self.connection_status_changed.emit(False, error_msg)
                return False
            
            self._is_connected = True
            success_msg = f"🟢 Connected (USB: {manufacturer} {product})"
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
    
    def _validate_device(self) -> bool:
        """
        Validate that the USB device is properly initialized
        
        Returns:
            True if device is valid and ready
        """
        try:
            # Check device has valid configuration
            if self._device.get_active_configuration() is None:
                print("[USB] Validation failed: No active configuration")
                return False
            
            print("[USB] Device validation successful")
            return True
            
        except Exception as e:
            print(f"[USB] Device validation error: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from USB device"""
        if not self._is_connected:
            return
        
        print("[USB] Disconnecting...")
        
        # Stop reading thread
        self._stop_reading_thread()
        
        # Release device resources
        if self._device:
            try:
                import usb.util
                
                # Release interface
                try:
                    usb.util.release_interface(self._device, self.interface)
                    print(f"[USB] Interface {self.interface} released")
                except:
                    pass
                
                # Dispose resources
                usb.util.dispose_resources(self._device)
                print("[USB] Device resources disposed")
                
            except Exception as e:
                print(f"[USB] Error during disconnect: {e}")
            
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
                timeout = 1000  # 1 second timeout
                
                try:
                    data = self._device.read(self.endpoint_in, 64, timeout=timeout)
                    
                    if data and len(data) > 0:
                        # Parse USB data
                        if self.use_seuic_protocol:
                            tag_data = self.protocol.parse_tag_data(bytes(data))
                        else:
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
                        # Check if device is still connected
                        if "device" in str(read_error).lower() or "no such" in str(read_error).lower():
                            error_msg = "⚠️ USB device disconnected"
                            print(f"[USB] {error_msg}")
                            self.error_occurred.emit("USB Error", error_msg)
                            self._is_connected = False
                            break
                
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
    
    def write_command(self, command_bytes: bytes) -> bool:
        """
        Write command to USB device (SEUIC specific)
        
        Args:
            command_bytes: Binary command bytes
        
        Returns:
            True if successful
        """
        if not self._is_connected or not self._device:
            print("[USB] Cannot write: Not connected")
            return False
        
        try:
            self._device.write(self.endpoint_out, command_bytes)
            print(f"[USB] Command sent: {command_bytes.hex()}")
            return True
        except Exception as e:
            print(f"[USB] Write error: {e}")
            self.error_occurred.emit("USB Error", f"Failed to send command: {str(e)}")
            return False
    
    def start_inventory(self, antenna_mask: int = 0xFF) -> bool:
        """
        Start RFID tag inventory (SEUIC specific)
        
        Args:
            antenna_mask: Bitmask for antennas (0xFF = all 8 channels)
        
        Returns:
            True if successful
        """
        if self.use_seuic_protocol:
            cmd = self.protocol.build_start_inventory_command(antenna_mask)
            return self.write_command(cmd)
        return False
    
    def stop_inventory(self) -> bool:
        """
        Stop RFID tag inventory (SEUIC specific)
        
        Returns:
            True if successful
        """
        if self.use_seuic_protocol:
            cmd = self.protocol.build_stop_inventory_command()
            return self.write_command(cmd)
        return False
    
    def set_rf_power(self, power_dbm: int = 30) -> bool:
        """
        Set RF power (SEUIC specific)
        
        Args:
            power_dbm: RF power in dBm (0-33)
        
        Returns:
            True if successful
        """
        if self.use_seuic_protocol:
            cmd = self.protocol.build_set_power_command(power_dbm)
            return self.write_command(cmd)
        return False
    
    @property
    def is_connected(self) -> bool:
        """Check if USB device is connected"""
        return self._is_connected
