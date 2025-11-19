"""
Serial COM Client Module
Hardware connection for RFID readers via Serial COM ports
Requires pyserial library
"""

import threading
import time
from typing import Optional, Callable, List
from PyQt6.QtCore import QObject, pyqtSignal

# Flexible imports to handle both relative and absolute paths
try:
    from decoder import decode_tag_data, TagData
    from protocols.seuic_protocol import SEUICProtocol, SEUICCommandBuilder
except ModuleNotFoundError:
    from src.decoder import decode_tag_data, TagData
    from src.protocols.seuic_protocol import SEUICProtocol, SEUICCommandBuilder


class SerialClient(QObject):
    """Serial COM client for RFID reader communication"""
    
    # Signals
    tag_received = pyqtSignal(object)  # TagData object
    connection_status_changed = pyqtSignal(bool, str)  # connected, message
    error_occurred = pyqtSignal(str, str)  # error_type, error_message
    ports_detected = pyqtSignal(list)  # List of available COM ports
    
    # Standard baud rates
    BAUD_RATES = [9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600]
    
    # Parity options
    PARITY_OPTIONS = {
        'None': 'N',
        'Even': 'E',
        'Odd': 'O',
        'Mark': 'M',
        'Space': 'S'
    }
    
    # Stop bits options
    STOPBITS_OPTIONS = {
        '1': 1,
        '1.5': 1.5,
        '2': 2
    }
    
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
        
        # Reconnection settings
        self.auto_reconnect = True
        self.reconnect_interval = 3.0  # seconds
        self.max_reconnect_attempts = 5
        self._reconnect_thread: Optional[threading.Thread] = None
        self._reconnect_attempts = 0
        self._last_connection_params = {}
        
        # SEUIC protocol handler
        self.protocol = SEUICProtocol(data_format=SEUICProtocol.FORMAT_BINARY)
        self.use_seuic_protocol = True  # Set to True for SEUIC UF3-S reader
        
        print("[Serial] Serial client initialized with SEUIC protocol")
    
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
            import serial.tools.list_ports  # type: ignore
            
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
    
    def configure_port(self, baud_rate: int = None, parity: str = None, 
                      stopbits: float = None, bytesize: int = None,
                      timeout: float = None, auto_reconnect: bool = None):
        """
        Configure serial port settings
        
        Args:
            baud_rate: Baud rate (e.g., 9600, 115200)
            parity: Parity ('N', 'E', 'O', 'M', 'S')
            stopbits: Stop bits (1, 1.5, 2)
            bytesize: Data bits (5, 6, 7, 8)
            timeout: Read timeout in seconds
            auto_reconnect: Enable automatic reconnection
        """
        if baud_rate is not None:
            self.baud_rate = baud_rate
        if parity is not None:
            self.parity = parity
        if stopbits is not None:
            self.stopbits = stopbits
        if bytesize is not None:
            self.bytesize = bytesize
        if timeout is not None:
            self.timeout = timeout
        if auto_reconnect is not None:
            self.auto_reconnect = auto_reconnect
        
        print(f"[Serial] Port configured: {self.baud_rate} baud, Parity={self.parity}, "
              f"StopBits={self.stopbits}, DataBits={self.bytesize}")
    
    def connect(self, port: str, baud_rate: int = 115200, parity: str = 'N', 
                stopbits: float = 1, bytesize: int = 8) -> bool:
        """
        Connect to Serial COM port
        
        Args:
            port: COM port name (e.g., 'COM3', '/dev/ttyUSB0')
            baud_rate: Baud rate for serial communication
            parity: Parity ('N'=None, 'E'=Even, 'O'=Odd, 'M'=Mark, 'S'=Space)
            stopbits: Stop bits (1, 1.5, 2)
            bytesize: Data bits (5, 6, 7, 8)
        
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
            
            # Store connection parameters for reconnection
            self._last_connection_params = {
                'port': port,
                'baud_rate': baud_rate,
                'parity': parity,
                'stopbits': stopbits,
                'bytesize': bytesize
            }
            
            self.port_name = port
            self.baud_rate = baud_rate
            self.parity = parity
            self.stopbits = stopbits
            self.bytesize = bytesize
            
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
            self._reconnect_attempts = 0  # Reset reconnect counter on successful connection
            success_msg = f"🟢 Connected (Serial: {port} @ {baud_rate} baud, {parity}-{stopbits})"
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
    
    def disconnect(self, disable_auto_reconnect: bool = True):
        """
        Disconnect from Serial COM port
        
        Args:
            disable_auto_reconnect: If True, disable auto-reconnect after disconnect
        """
        if not self._is_connected:
            return
        
        print("[Serial] Disconnecting...")
        
        # Disable auto-reconnect if requested
        if disable_auto_reconnect:
            self.auto_reconnect = False
        
        # Stop reconnection thread
        self._stop_reconnect_thread()
        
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
                                if self.use_seuic_protocol:
                                    tag_data = self.protocol.parse_tag_data(line)
                                else:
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
                                self._handle_connection_loss()
                                break
                else:
                    # Small sleep to prevent CPU spinning
                    time.sleep(0.01)
                
            except Exception as e:
                print(f"[Serial] Loop error: {e}")
                # Check if this is a fatal connection error
                if "device" in str(e).lower() or "disconnected" in str(e).lower():
                    self._handle_connection_loss()
                    break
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
    
    def write_binary_command(self, command_bytes: bytes) -> bool:
        """
        Write binary command to serial port (for SEUIC protocol)
        
        Args:
            command_bytes: Binary command bytes
        
        Returns:
            True if successful
        """
        if not self._is_connected or not self._serial_port:
            print("[Serial] Cannot write: Not connected")
            return False
        
        try:
            self._serial_port.write(command_bytes)
            self._serial_port.flush()
            print(f"[Serial] Binary command sent: {command_bytes.hex()}")
            return True
        except Exception as e:
            print(f"[Serial] Write error: {e}")
            self.error_occurred.emit("Serial Error", f"Failed to send command: {str(e)}")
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
            return self.write_binary_command(cmd)
        return False
    
    def stop_inventory(self) -> bool:
        """
        Stop RFID tag inventory (SEUIC specific)
        
        Returns:
            True if successful
        """
        if self.use_seuic_protocol:
            cmd = self.protocol.build_stop_inventory_command()
            return self.write_binary_command(cmd)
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
            return self.write_binary_command(cmd)
        return False
    
    def _handle_connection_loss(self):
        """Handle unexpected connection loss"""
        print("[Serial] Connection lost, attempting reconnection...")
        self._is_connected = False
        
        if self.auto_reconnect and self._last_connection_params:
            self._start_reconnect_thread()
        else:
            disconnect_msg = "🔴 Connection lost (Serial)"
            self.connection_status_changed.emit(False, disconnect_msg)
    
    def _start_reconnect_thread(self):
        """Start background thread for reconnection attempts"""
        if self._reconnect_thread and self._reconnect_thread.is_alive():
            return
        
        self._reconnect_thread = threading.Thread(target=self._reconnect_loop, daemon=True)
        self._reconnect_thread.start()
        print("[Serial] Reconnect thread started")
    
    def _stop_reconnect_thread(self):
        """Stop reconnection thread"""
        self._reconnect_attempts = self.max_reconnect_attempts  # Force stop
        if self._reconnect_thread and self._reconnect_thread.is_alive():
            self._reconnect_thread.join(timeout=1.0)
    
    def _reconnect_loop(self):
        """Background thread loop for reconnection attempts"""
        self._reconnect_attempts = 0
        
        while self._reconnect_attempts < self.max_reconnect_attempts:
            if self._is_connected:  # Successfully reconnected
                break
            
            self._reconnect_attempts += 1
            print(f"[Serial] Reconnection attempt {self._reconnect_attempts}/{self.max_reconnect_attempts}...")
            
            # Attempt to reconnect
            try:
                # Close existing port if still open
                if self._serial_port:
                    try:
                        self._serial_port.close()
                    except:
                        pass
                    self._serial_port = None
                
                # Attempt reconnection with saved parameters
                if self.connect(**self._last_connection_params):
                    print(f"[Serial] ✅ Reconnected successfully")
                    reconnect_msg = f"🟢 Reconnected (Serial: {self.port_name})"
                    self.connection_status_changed.emit(True, reconnect_msg)
                    return
                
            except Exception as e:
                print(f"[Serial] Reconnection failed: {e}")
            
            # Wait before next attempt
            if self._reconnect_attempts < self.max_reconnect_attempts:
                time.sleep(self.reconnect_interval)
        
        # All reconnection attempts failed
        print(f"[Serial] ❌ Failed to reconnect after {self.max_reconnect_attempts} attempts")
        error_msg = f"⚠️ Serial reconnection failed after {self.max_reconnect_attempts} attempts"
        self.error_occurred.emit("Serial Error", error_msg)
        self.connection_status_changed.emit(False, error_msg)
    
    @property
    def is_connected(self) -> bool:
        """Check if serial port is connected"""
        return self._is_connected and self._serial_port and self._serial_port.is_open
