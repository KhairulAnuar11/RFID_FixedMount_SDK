"""
Serial COM Client Module
Hardware connection for RFID readers via Serial COM ports
Requires pyserial library
"""

import threading
import time
from typing import Optional, Callable, List
from PyQt6.QtCore import QObject, pyqtSignal
from decoder import decode_tag_data, TagData


class SerialClient(QObject):
    """Serial COM client for RFID reader communication"""
    
    # Signals
    tag_received = pyqtSignal(object)  # TagData object
    connection_status_changed = pyqtSignal(bool, str)  # connected, message
    error_occurred = pyqtSignal(str, str)  # error_type, error_message
    ports_detected = pyqtSignal(list)  # List of available COM ports
    
    def __init__(self):
        """Initialize Serial client"""
        super().__init__()
        
        self._serial_port = None
        self._is_connected = False
        self._is_reading = False
        self._read_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._tag_callback: Optional[Callable] = None
        
        # Serial port settings
        self.port_name = None
        self.baud_rate = 115200
        self.timeout = 1.0
        self.bytesize = 8
        self.parity = 'N'
        self.stopbits = 1
        
        print("[Serial] Serial client initialized")
    
    def set_tag_callback(self, callback: Callable):
        """
        Set callback function for tag data
        
        Args:
            callback: Function to call when tag is received
        """
        self._tag_callback = callback
    
    @staticmethod
    def list_available_ports() -> List[str]:
        """
        Detect and list available COM ports
        
        Returns:
            List of available port names
        """
        try:
            import serial.tools.list_ports
            
            ports = serial.tools.list_ports.comports()
            available_ports = [port.device for port in ports]
            
            print(f"[Serial] Available ports: {available_ports}")
            return available_ports
            
        except ImportError:
            print("[Serial] pyserial not installed. Install with: pip install pyserial")
            return []
        except Exception as e:
            print(f"[Serial] Error listing ports: {e}")
            return []
    
    def connect(self, port: str, baud_rate: int = 115200) -> bool:
        """
        Connect to Serial COM port
        
        Args:
            port: COM port name (e.g., 'COM3', '/dev/ttyUSB0')
            baud_rate: Baud rate for serial communication
        
        Returns:
            True if connection successful, False otherwise
        """
        if self._is_connected:
            print("[Serial] Already connected")
            return True
        
        try:
            import serial
            
            # Validate port
            if not port:
                error_msg = "⚠️ Serial connection failed — Invalid port"
                print(f"[Serial] {error_msg}")
                self.error_occurred.emit("Serial Error", error_msg)
                self.connection_status_changed.emit(False, error_msg)
                return False
            
            self.port_name = port
            self.baud_rate = baud_rate
            
            # Open serial port
            try:
                self._serial_port = serial.Serial(
                    port=self.port_name,
                    baudrate=self.baud_rate,
                    bytesize=self.bytesize,
                    parity=self.parity,
                    stopbits=self.stopbits,
                    timeout=self.timeout
                )
                
                # Wait for port to stabilize
                time.sleep(0.5)
                
                if not self._serial_port.is_open:
                    error_msg = f"⚠️ Serial connection failed — Port {port} could not be opened"
                    print(f"[Serial] {error_msg}")
                    self.error_occurred.emit("Serial Error", error_msg)
                    self.connection_status_changed.emit(False, error_msg)
                    return False
                
            except serial.SerialException as e:
                if "Access is denied" in str(e) or "Permission denied" in str(e):
                    error_msg = f"⚠️ Serial connection failed — Permission denied for port {port}"
                elif "could not open port" in str(e).lower():
                    error_msg = f"⚠️ Serial connection failed — Port {port} is already in use or unavailable"
                else:
                    error_msg = f"⚠️ Serial connection failed — {str(e)}"
                
                print(f"[Serial] {error_msg}")
                self.error_occurred.emit("Serial Error", error_msg)
                self.connection_status_changed.emit(False, error_msg)
                return False
            
            self._is_connected = True
            success_msg = f"🟢 Connected (Serial: {port} @ {baud_rate} baud)"
            print(f"[Serial] {success_msg}")
            self.connection_status_changed.emit(True, success_msg)
            
            # Start reading thread
            self._start_reading_thread()
            
            return True
            
        except ImportError:
            error_msg = "⚠️ Serial connection failed — pyserial library not installed. Install with: pip install pyserial"
            print(f"[Serial] {error_msg}")
            self.error_occurred.emit("Serial Error", error_msg)
            self.connection_status_changed.emit(False, error_msg)
            return False
            
        except Exception as e:
            error_msg = f"⚠️ Serial connection failed — {str(e)}"
            print(f"[Serial] {error_msg}")
            self.error_occurred.emit("Serial Error", error_msg)
            self.connection_status_changed.emit(False, error_msg)
            return False
    
    def disconnect(self):
        """Disconnect from Serial COM port"""
        if not self._is_connected:
            return
        
        print("[Serial] Disconnecting...")
        
        # Stop reading thread
        self._stop_reading_thread()
        
        # Close serial port
        if self._serial_port and self._serial_port.is_open:
            try:
                self._serial_port.close()
            except Exception as e:
                print(f"[Serial] Error closing port: {e}")
            self._serial_port = None
        
        self._is_connected = False
        disconnect_msg = "🔴 Disconnected (Serial)"
        print(f"[Serial] {disconnect_msg}")
        self.connection_status_changed.emit(False, disconnect_msg)
    
    def _start_reading_thread(self):
        """Start background thread for reading serial data"""
        if self._read_thread and self._read_thread.is_alive():
            return
        
        self._stop_event.clear()
        self._is_reading = True
        self._read_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._read_thread.start()
        print("[Serial] Read thread started")
    
    def _stop_reading_thread(self):
        """Stop background reading thread"""
        if not self._read_thread or not self._read_thread.is_alive():
            return
        
        print("[Serial] Stopping read thread...")
        self._is_reading = False
        self._stop_event.set()
        self._read_thread.join(timeout=2.0)
        print("[Serial] Read thread stopped")
    
    def _read_loop(self):
        """
        Background thread loop for reading serial data
        """
        print("[Serial] Read loop started")
        buffer = b""
        
        while not self._stop_event.is_set() and self._is_connected:
            try:
                if not self._serial_port or not self._serial_port.is_open:
                    break
                
                # Check for available data
                if self._serial_port.in_waiting > 0:
                    # Read available bytes
                    try:
                        chunk = self._serial_port.read(self._serial_port.in_waiting)
                        buffer += chunk
                        
                        # Process complete messages (assuming newline-delimited)
                        while b'\n' in buffer:
                            line, buffer = buffer.split(b'\n', 1)
                            
                            if line:
                                # Parse serial data
                                tag_data = self._parse_serial_data(line)
                                
                                if tag_data:
                                    # Emit signal
                                    self.tag_received.emit(tag_data)
                                    
                                    # Call callback if set
                                    if self._tag_callback:
                                        self._tag_callback(tag_data)
                    
                    except Exception as read_error:
                        if "timeout" not in str(read_error).lower():
                            print(f"[Serial] Read error: {read_error}")
                            # Check if connection is still valid
                            if not self._serial_port.is_open:
                                error_msg = "⚠️ Serial connection lost"
                                print(f"[Serial] {error_msg}")
                                self.error_occurred.emit("Serial Error", error_msg)
                                break
                else:
                    # Small sleep to prevent CPU spinning
                    time.sleep(0.01)
                
            except Exception as e:
                print(f"[Serial] Loop error: {e}")
                time.sleep(0.1)
        
        print("[Serial] Read loop ended")
    
    def _parse_serial_data(self, data: bytes) -> Optional[TagData]:
        """
        Parse raw serial data into TagData object
        
        Args:
            data: Raw bytes from serial port
        
        Returns:
            TagData object or None if parsing fails
        """
        try:
            # Try to decode as UTF-8 string
            decoded_str = data.decode('utf-8', errors='ignore').strip()
            
            if not decoded_str:
                return None
            
            # If data is JSON format
            if decoded_str.startswith('{'):
                tag_data = decode_tag_data(decoded_str)
                return tag_data
            
            # If data is comma-separated format (example: EPC,RSSI,ANTENNA,DEVICE_ID)
            # Adjust parsing logic based on your reader's output format
            parts = decoded_str.split(',')
            if len(parts) >= 2:
                try:
                    tag_data = TagData(
                        epc=parts[0].strip(),
                        rssi=int(parts[1].strip()) if len(parts) > 1 else -50,
                        timestamp=int(time.time() * 1000),
                        device_id=parts[3].strip() if len(parts) > 3 else "SERIAL_READER",
                        antenna_id=int(parts[2].strip()) if len(parts) > 2 else 1,
                        tag_type="UHF"
                    )
                    return tag_data
                except (ValueError, IndexError):
                    pass
            
            # If custom binary or hex format, implement parsing here
            # Example: If reader sends hex-encoded EPC
            # if len(decoded_str) == 24:  # 12-byte EPC as hex
            #     tag_data = TagData(
            #         epc=decoded_str,
            #         rssi=-50,
            #         timestamp=int(time.time() * 1000),
            #         device_id="SERIAL_READER",
            #         antenna_id=1,
            #         tag_type="UHF"
            #     )
            #     return tag_data
            
            return None
            
        except Exception as e:
            print(f"[Serial] Parse error: {e}")
            return None
    
    def write_command(self, command: str) -> bool:
        """
        Write command to serial port
        
        Args:
            command: Command string to send
        
        Returns:
            True if successful
        """
        if not self._is_connected or not self._serial_port:
            print("[Serial] Cannot write: Not connected")
            return False
        
        try:
            command_bytes = (command + '\n').encode('utf-8')
            self._serial_port.write(command_bytes)
            self._serial_port.flush()
            print(f"[Serial] Command sent: {command}")
            return True
        except Exception as e:
            print(f"[Serial] Write error: {e}")
            self.error_occurred.emit("Serial Error", f"Failed to send command: {str(e)}")
            return False
    
    @property
    def is_connected(self) -> bool:
        """Check if serial port is connected"""
        return self._is_connected and self._serial_port and self._serial_port.is_open
