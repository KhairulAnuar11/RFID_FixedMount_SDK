"""
TCP/IP Client
Handles TCP/IP socket connection to RFID reader via Ethernet/IP address
"""

import socket
import threading
import time
from typing import Optional, Callable

# Flexible imports to handle both relative and absolute paths
try:
    from decoder import TagData
    from protocols.seuic_protocol import SEUICProtocol, SEUICCommandBuilder
    from protocols.r2000_protocol import R2000Decoder
except ModuleNotFoundError:
    from src.decoder import TagData
    from src.protocols.seuic_protocol import SEUICProtocol, SEUICCommandBuilder
    from src.protocols.r2000_protocol import R2000Decoder


class TCPClient:
    """TCP/IP client for RFID reader communication over Ethernet"""
    
    def __init__(self, protocol_type: str = 'seuic'):
        """
        Initialize TCP/IP client
        
        Args:
            protocol_type: Protocol to use ('seuic' or 'r2000')
        """
        self.socket: Optional[socket.socket] = None
        self.is_connected = False
        self.is_reading = False
        
        # Connection parameters
        self.ip_address = "192.168.0.100"
        self.port = 5084
        self.timeout = 5  # Socket timeout in seconds
        
        # Reconnection settings
        self.auto_reconnect = True
        self.reconnect_interval = 5.0  # seconds
        self.max_reconnect_attempts = 3
        self._reconnect_thread: Optional[threading.Thread] = None
        self._reconnect_attempts = 0
        self._last_connection_params = {}
        self._manual_disconnect = False
        
        # Keep-alive settings
        self.enable_keepalive = True
        self.keepalive_interval = 30  # seconds
        self._last_keepalive = 0
        
        # Polling settings (for readers without auto-report)
        # IMPORTANT: Polling is disabled by default because once START_INVENTORY is sent,
        # the reader automatically streams tag data. Polling would re-start inventory repeatedly,
        # which interferes with LED blinking and reader operation.
        self.enable_polling = False  # Disabled - let reader stream continuously
        self.polling_interval = 1.5  # Poll every 1.5 seconds (if polling enabled)
        self._polling_thread: Optional[threading.Thread] = None
        self._stop_polling = threading.Event()
        self._last_poll_time = 0
        
        # Protocol handler - can be SEUIC or R2000
        self.protocol_type = protocol_type.lower()
        if self.protocol_type == 'r2000':
            # Use R2000 binary protocol decoder
            self.protocol = R2000Decoder(debug=False)
            print("[TCP] Using R2000 binary protocol decoder")
        else:
            # Use auto-detect so the client can handle JSON, ASCII or binary outputs
            self.protocol = SEUICProtocol(data_format=SEUICProtocol.FORMAT_AUTO)
            print("[TCP] Using SEUIC protocol with auto-detect")
        
        # Callbacks
        self.on_tag_received: Optional[Callable[[TagData], None]] = None
        self.on_error: Optional[Callable[[str], None]] = None
        self.on_connection_lost: Optional[Callable[[], None]] = None
        self.on_reconnected: Optional[Callable[[], None]] = None
        
        # Reader thread
        self._reader_thread: Optional[threading.Thread] = None
        self._stop_reading = threading.Event()
        
        # Buffer for incomplete data
        self._buffer = bytearray()
        
        print("[TCP] TCP/IP client initialized")
    
    def configure(self, auto_reconnect: bool = None, reconnect_interval: float = None,
                 max_reconnect_attempts: int = None, enable_keepalive: bool = None):
        """
        Configure connection settings
        
        Args:
            auto_reconnect: Enable automatic reconnection
            reconnect_interval: Interval between reconnection attempts (seconds)
            max_reconnect_attempts: Maximum reconnection attempts
            enable_keepalive: Enable TCP keep-alive packets
        """
        if auto_reconnect is not None:
            self.auto_reconnect = auto_reconnect
        if reconnect_interval is not None:
            self.reconnect_interval = reconnect_interval
        if max_reconnect_attempts is not None:
            self.max_reconnect_attempts = max_reconnect_attempts
        if enable_keepalive is not None:
            self.enable_keepalive = enable_keepalive
        
        print(f"[TCP] Configured: auto_reconnect={self.auto_reconnect}, "
              f"reconnect_interval={self.reconnect_interval}s, "
              f"max_attempts={self.max_reconnect_attempts}")
    
    def connect(self, ip_address: str, port: int, timeout: int = 5) -> bool:
        """
        Connect to RFID reader via TCP/IP
        
        Args:
            ip_address: IP address of the RFID reader (e.g., "192.168.0.100")
            port: TCP port number (e.g., 5084)
            timeout: Connection timeout in seconds
        
        Returns:
            True if connection successful
        """
        if self.is_connected:
            print("[TCP] Already connected")
            return True
        
        try:
            # Store connection parameters for reconnection
            self._last_connection_params = {
                'ip_address': ip_address,
                'port': port,
                'timeout': timeout
            }
            
            self.ip_address = ip_address
            self.port = port
            self.timeout = timeout
            self._manual_disconnect = False
            
            print(f"[TCP] Connecting to {ip_address}:{port}...")
            
            # Create TCP socket
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(timeout)
            
            # Enable TCP keep-alive if configured
            if self.enable_keepalive:
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                print("[TCP] Keep-alive enabled")
            
            # Connect to reader
            self.socket.connect((ip_address, port))
            
            # Wait a moment for reader to stabilize
            time.sleep(0.5)
            
            # Set to non-blocking mode after connection
            self.socket.settimeout(0.1)
            
            self.is_connected = True
            self._reconnect_attempts = 0  # Reset reconnect counter
            print(f"[TCP] [CONNECTED] Connected to {ip_address}:{port}")
            
            # Start reader thread
            self._start_reader_thread()
            
            return True
            
        except socket.timeout:
            print(f"[TCP] Connection timeout - {ip_address}:{port}")
            if self.on_error:
                self.on_error(f"Connection timeout to {ip_address}:{port}")
            return False
            
        except socket.error as e:
            print(f"[TCP] Connection error: {e}")
            if self.on_error:
                self.on_error(f"Connection error: {str(e)}")
            return False
            
        except Exception as e:
            print(f"[TCP] Unexpected error during connection: {e}")
            if self.on_error:
                self.on_error(f"Connection failed: {str(e)}")
            return False
    
    def disconnect(self, manual: bool = True) -> None:
        """
        Disconnect from TCP/IP reader
        
        Args:
            manual: If True, marks this as a manual disconnect (disables auto-reconnect)
        """
        if not self.is_connected:
            return
        
        print("[TCP] Disconnecting...")
        
        # Mark as manual disconnect if requested
        if manual:
            self._manual_disconnect = True
            self.auto_reconnect = False
        
        # Stop reconnection thread if running
        self._stop_reconnect_thread()
        
        # Stop reading thread
        self._stop_reader_thread()
        
        # Close socket
        if self.socket:
            try:
                self.socket.close()
            except Exception as e:
                print(f"[TCP] Error closing socket: {e}")
            finally:
                self.socket = None
        
        self.is_connected = False
        self._buffer.clear()
        print("[TCP] Disconnected")
    
    def send_command(self, command: bytes) -> bool:
        """
        Send command to RFID reader
        
        Args:
            command: Command bytes to send
        
        Returns:
            True if command sent successfully
        """
        if not self.is_connected or not self.socket:
            print("[TCP] Cannot send command: Not connected")
            return False
        
        try:
            self.socket.sendall(command)
            print(f"[TCP] Command sent: {command.hex()}")
            return True
            
        except socket.error as e:
            print(f"[TCP] Error sending command: {e}")
            if self.on_error:
                self.on_error(f"Send error: {str(e)}")
            return False
    
    def start_inventory(self, antenna_mask: int = 0xFF) -> bool:
        """
        Start RFID tag inventory
        
        Args:
            antenna_mask: Antenna selection bitmask (0xFF = all antennas)
        
        Returns:
            True if command sent successfully
        """
        if not self.is_connected:
            print("[TCP] Cannot start inventory: Not connected")
            return False
        
        # If using R2000 decoder (binary passive frames), there may be no
        # command builder available on the decoder. Many fixed readers
        # stream tag reports continuously or are controlled outside this
        # SDK. In that case, treat start/stop as a local flag change.
        if getattr(self, 'protocol_type', '').lower() == 'r2000':
            # Mark reading active locally; no command sent
            self.is_reading = True
            print(f"[TCP] (R2000) Inventory started locally (antenna mask: 0x{antenna_mask:02X})")
            return True

        # Build start inventory command using protocol (SEUIC or others)
        if hasattr(self.protocol, 'build_start_inventory_command'):
            command = self.protocol.build_start_inventory_command(antenna_mask)
            success = self.send_command(command)

            if success:
                self.is_reading = True
                print(f"[TCP] Inventory started (antenna mask: 0x{antenna_mask:02X})")
                print(f"[TCP] Reader will stream tag data continuously (polling disabled)")
                
                # Start polling thread if enabled (for readers without auto-report)
                if self.enable_polling:
                    self._start_polling_thread()
                    print("[TCP] Continuous polling enabled (reader doesn't auto-report tags)")

            return success

        # Protocol does not support building inventory commands
        print('[TCP] Protocol does not support start_inventory command')
        return False
    
    def stop_inventory(self) -> bool:
        """
        Stop RFID tag inventory
        
        Returns:
            True if command sent successfully
        """
        if not self.is_connected:
            print("[TCP] Cannot stop inventory: Not connected")
            return False
        
        # Stop polling thread if running
        if self.enable_polling:
            self._stop_polling_thread()
        
        # If using R2000 decoder, no stop command available — toggle local flag
        if getattr(self, 'protocol_type', '').lower() == 'r2000':
            self.is_reading = False
            print("[TCP] (R2000) Inventory stopped locally")
            return True

        # Build stop inventory command using protocol (SEUIC or others)
        if hasattr(self.protocol, 'build_stop_inventory_command'):
            command = self.protocol.build_stop_inventory_command()
            success = self.send_command(command)

            if success:
                self.is_reading = False
                print("[TCP] Inventory stopped")

            return success

        # Protocol does not support stop inventory command
        print('[TCP] Protocol does not support stop_inventory command')
        return False
    
    def set_rf_power(self, power_dbm: int) -> bool:
        """
        Set RF power level
        
        Args:
            power_dbm: Power level in dBm (typically 0-33)
        
        Returns:
            True if command sent successfully
        """
        if not self.is_connected:
            print("[TCP] Cannot set RF power: Not connected")
            return False
        
        # Build set power command using protocol
        command = self.protocol.build_set_power_command(power_dbm)
        success = self.send_command(command)
        
        if success:
            print(f"[TCP] RF power set to {power_dbm} dBm")
        
        return success
    
    def set_region(self, region: str) -> bool:
        """
        Set frequency region
        
        Args:
            region: Region code ("FCC", "ETSI", "CHN", "KR", "MY")
        
        Returns:
            True if command sent successfully
        """
        if not self.is_connected:
            print("[TCP] Cannot set region: Not connected")
            return False
        
        # Region mapping
        region_codes = {
            "FCC": 0x01,  # US: 902-928 MHz
            "ETSI": 0x02,  # EU: 865-868 MHz
            "CHN": 0x03,  # China: 920-925 MHz
            "MY": 0x03,   # Malaysia: use China code (closest)
            "KR": 0x03,   # Korea: use China code (closest)
            "JP": 0x04    # Japan: 916.7-920.9 MHz
        }
        
        code = region_codes.get(region.upper(), 0x03)
        
        # Build region command: A0 04 07 [code] [crc] 0D
        cmd_data = bytes([0xA0, 0x04, 0x07, code])
        crc = code ^ 0x03
        command = cmd_data + bytes([crc, 0x0D])
        
        success = self.send_command(command)
        
        if success:
            print(f"[TCP] Region set to {region} (code: 0x{code:02x})")
            print(f"[TCP] NOTE: Reader may need to be restarted for changes to take effect")
        
        return success
    
    def get_version(self) -> bool:
        """
        Request reader firmware version
        
        Returns:
            True if command sent successfully
        """
        if not self.is_connected:
            return False
        
        command = SEUICCommandBuilder.get_version()
        return self.send_command(command)
    
    def _start_reader_thread(self):
        """Start background thread to read data from socket"""
        if self._reader_thread and self._reader_thread.is_alive():
            return
        
        self._stop_reading.clear()
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()
        print("[TCP] Reader thread started")
    
    def _stop_reader_thread(self):
        """Stop background reader thread"""
        if self._reader_thread and self._reader_thread.is_alive():
            self._stop_reading.set()
            self._reader_thread.join(timeout=2)
            print("[TCP] Reader thread stopped")
    
    def _read_loop(self):
        """Background thread loop to continuously read data from socket"""
        print("[TCP] Read loop started")
        
        while not self._stop_reading.is_set() and self.is_connected:
            try:
                # Receive data from socket
                data = self.socket.recv(4096)
                
                if not data:
                    # Connection closed by remote host
                    print("[TCP] ⚠️ Connection closed by reader")
                    self.is_connected = False
                    if self.on_connection_lost:
                        self.on_connection_lost()
                    self._handle_connection_loss()
                    break
                
                # DEBUG: Print raw received data (hex, ASCII and Python repr) before any parsing
                if len(data) > 0:
                    from datetime import datetime
                    ts = datetime.now().isoformat()
                    # Full hex (truncate for very long packets)
                    hex_all = data.hex()
                    hex_preview = hex_all if len(hex_all) <= 512 else hex_all[:512] + '...'
                    print(f"[TCP DEBUG] {ts} - Received {len(data)} bytes (hex preview): {hex_preview}")
                    # ASCII view (replace non-printable characters)
                    try:
                        ascii_view = data.decode('ascii', errors='replace')
                        if ascii_view.strip():
                            print(f"[TCP DEBUG] {ts} - ASCII: {ascii_view}")
                    except Exception:
                        pass
                    # Python bytes repr for exact byte values (useful for non-ASCII frames)
                    try:
                        print(f"[TCP DEBUG] {ts} - Bytes repr: {data!r}")
                    except Exception:
                        pass
                
                # Add to buffer
                self._buffer.extend(data)
                
                # Process buffer for complete frames
                self._process_buffer()
                
            except socket.timeout:
                # Normal timeout, continue reading
                continue
                
            except socket.error as e:
                if self.is_connected:  # Only log if we didn't intentionally disconnect
                    print(f"[TCP] ⚠️ Socket error: {e}")
                    if self.on_error:
                        self.on_error(f"Socket error: {str(e)}")
                    self._handle_connection_loss()
                break
                
            except Exception as e:
                print(f"[TCP] Unexpected error in read loop: {e}")
                if self.on_error:
                    self.on_error(f"Read error: {str(e)}")
                break
        
        print("[TCP] Read loop ended")
    
    def _process_buffer(self):
        """Process buffered data to extract complete frames and parse tags"""
        if len(self._buffer) == 0:
            return
        
        # Pass data to protocol parser (it manages its own internal buffer)
        data_chunk = bytes(self._buffer)
        self._buffer.clear()  # Clear our temporary buffer
        
        if self.protocol_type == 'r2000':
            # R2000 decoder uses parse_frame method
            tag_data = self.protocol.parse_frame(data_chunk)
            
            # If we got valid tag data, call the callback
            if tag_data and self.on_tag_received:
                print(f"[TCP] [TAG] R2000 Tag detected: EPC={tag_data.epc}, RSSI={tag_data.rssi}, ANT={tag_data.antenna_id}")
                self.on_tag_received(tag_data)
            
            # Keep parsing buffer in case there are multiple tags
            while True:
                tag_data = self.protocol.parse_frame(b"")
                if not tag_data:
                    break
                if self.on_tag_received:
                    print(f"[TCP] [TAG] R2000 Additional tag detected: EPC={tag_data.epc}, RSSI={tag_data.rssi}")
                    self.on_tag_received(tag_data)
        else:
            # SEUIC protocol uses parse_tag_data method
            tag_data = self.protocol.parse_tag_data(data_chunk)
            
            # If we got valid tag data, call the callback
            if tag_data and self.on_tag_received:
                print(f"[TCP] [TAG] Tag detected: EPC={tag_data.epc}, RSSI={tag_data.rssi}")
                self.on_tag_received(tag_data)
            
            # Keep parsing buffer in case there are multiple tags
            # The protocol keeps its own buffer, so we try again with empty data
            while True:
                tag_data = self.protocol.parse_tag_data(b"")
                if not tag_data:
                    break
                if self.on_tag_received:
                    print(f"[TCP] [TAG] Additional tag detected: EPC={tag_data.epc}, RSSI={tag_data.rssi}")
                    self.on_tag_received(tag_data)
    
    def set_tag_callback(self, callback: Callable[[TagData], None]) -> None:
        """
        Set callback function for tag data
        
        Args:
            callback: Function to call when tag is received
        """
        self.on_tag_received = callback
        print("[TCP] Tag callback registered")
    
    def set_error_callback(self, callback: Callable[[str], None]) -> None:
        """
        Set callback function for errors
        
        Args:
            callback: Function to call when error occurs
        """
        self.on_error = callback
        print("[TCP] Error callback registered")
    
    def set_connection_lost_callback(self, callback: Callable[[], None]) -> None:
        """
        Set callback function for connection loss
        
        Args:
            callback: Function to call when connection is lost
        """
        self.on_connection_lost = callback
        print("[TCP] Connection lost callback registered")
    
    def set_reconnected_callback(self, callback: Callable[[], None]) -> None:
        """
        Set callback function for successful reconnection
        
        Args:
            callback: Function to call when reconnection succeeds
        """
        self.on_reconnected = callback
        print("[TCP] Reconnected callback registered")
    
    @staticmethod
    def test_connection(ip_address: str, port: int, timeout: int = 3) -> bool:
        """
        Test if TCP connection is possible without establishing a client
        
        Args:
            ip_address: IP address to test
            port: Port number to test
            timeout: Connection timeout in seconds
        
        Returns:
            True if connection is possible
        """
        try:
            test_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            test_socket.settimeout(timeout)
            test_socket.connect((ip_address, port))
            test_socket.close()
            return True
        except:
            return False
    
    def _handle_connection_loss(self):
        """Handle unexpected connection loss"""
        print("[TCP] Connection lost, checking reconnection policy...")
        self.is_connected = False
        
        # Close socket
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
        
        if not self._manual_disconnect and self.auto_reconnect and self._last_connection_params:
            print("[TCP] Auto-reconnect enabled, starting reconnection thread...")
            self._start_reconnect_thread()
    
    def _start_reconnect_thread(self):
        """Start background thread for reconnection attempts"""
        if self._reconnect_thread and self._reconnect_thread.is_alive():
            return
        
        self._reconnect_thread = threading.Thread(target=self._reconnect_loop, daemon=True)
        self._reconnect_thread.start()
        print("[TCP] Reconnect thread started")
    
    def _stop_reconnect_thread(self):
        """Stop reconnection thread"""
        self._reconnect_attempts = self.max_reconnect_attempts  # Force stop
        if self._reconnect_thread and self._reconnect_thread.is_alive():
            self._reconnect_thread.join(timeout=1.0)
    
    def _reconnect_loop(self):
        """Background thread loop for reconnection attempts"""
        self._reconnect_attempts = 0
        
        while self._reconnect_attempts < self.max_reconnect_attempts:
            if self.is_connected or self._manual_disconnect:  # Stop if reconnected or manual disconnect
                break
            
            self._reconnect_attempts += 1
            print(f"[TCP] Reconnection attempt {self._reconnect_attempts}/{self.max_reconnect_attempts}...")
            
            # Attempt to reconnect
            try:
                # Close existing socket if still open
                if self.socket:
                    try:
                        self.socket.close()
                    except:
                        pass
                    self.socket = None
                
                # Attempt reconnection with saved parameters
                if self.connect(**self._last_connection_params):
                    print(f"[TCP] [RECONNECTED] Reconnected successfully")
                    if self.on_reconnected:
                        self.on_reconnected()
                    return
                
            except Exception as e:
                print(f"[TCP] Reconnection failed: {e}")
            
            # Wait before next attempt
            if self._reconnect_attempts < self.max_reconnect_attempts:
                time.sleep(self.reconnect_interval)
        
        # All reconnection attempts failed
        print(f"[TCP] ❌ Failed to reconnect after {self.max_reconnect_attempts} attempts")
        if self.on_error:
            self.on_error(f"TCP reconnection failed after {self.max_reconnect_attempts} attempts")
    
    def _start_polling_thread(self):
        """Start background thread for continuous tag polling"""
        if self._polling_thread and self._polling_thread.is_alive():
            return
        
        self._stop_polling.clear()
        self._polling_thread = threading.Thread(target=self._polling_loop, daemon=True)
        self._polling_thread.start()
        print("[TCP] Polling thread started")
    
    def _stop_polling_thread(self):
        """Stop polling thread"""
        if self._polling_thread and self._polling_thread.is_alive():
            self._stop_polling.set()
            self._polling_thread.join(timeout=2)
            print("[TCP] Polling thread stopped")
    
    def _polling_loop(self):
        """
        Background thread loop for continuous tag polling
        
        For SEUIC readers without auto-report feature:
        - Sends periodic query commands to request tag data
        - Reader responds with tag data in JSON/Binary/ASCII format
        """
        print("[TCP] Polling loop started - querying reader every {:.1f}s".format(self.polling_interval))
        
        poll_count = 0
        
        while not self._stop_polling.is_set() and self.is_connected and self.is_reading:
            try:
                current_time = time.time()
                
                # Check if it's time to poll
                if current_time - self._last_poll_time >= self.polling_interval:
                    poll_count += 1
                    self._last_poll_time = current_time
                    
                    # Send query command (using inventory command as query)
                    # For SEUIC: This triggers the reader to check for tags and respond
                    if hasattr(self.protocol, 'build_start_inventory_command'):
                        # Re-send inventory command as a "query" to get current tags
                        command = self.protocol.build_start_inventory_command(0xFF)
                        self.send_command(command)
                        
                        if poll_count % 10 == 0:  # Log every 10th poll to reduce noise
                            print(f"[TCP] Polling #{poll_count} - querying reader for tags...")
                
                # Sleep briefly to avoid busy-waiting
                time.sleep(0.1)
                
            except Exception as e:
                print(f"[TCP] Polling error: {e}")
                break
        
        print(f"[TCP] Polling loop ended (total polls: {poll_count})")
    
    def __del__(self):
        """Cleanup when object is destroyed"""
        self.disconnect(manual=True)
