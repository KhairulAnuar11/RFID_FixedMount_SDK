"""
SEUIC AutoID UF3-S Protocol Handler
Supports UF3-S 8-channel RFID reader communication via Serial and USB

Protocol Reference:
- UF3-S uses standard EPC Gen2 / ISO 18000-6C protocol
- Communication: RS232/485, USB, TCP/IP
- Data format: Configurable (ASCII, Binary, JSON)
"""

import struct
import time
from typing import Optional, List, Tuple

# Flexible imports - support running from any directory
try:
    from decoder import TagData
    from protocols.epc_utils import bytes_to_epc_hex, epc_hex_to_bytes
except (ModuleNotFoundError, ImportError):
    try:
        from src.decoder import TagData
        from src.protocols.epc_utils import bytes_to_epc_hex, epc_hex_to_bytes
    except (ModuleNotFoundError, ImportError):
        # Last resort - relative import
        from .epc_utils import bytes_to_epc_hex, epc_hex_to_bytes
        from ..decoder import TagData


class SEUICProtocol:
    """
    Protocol handler for SEUIC AutoID UF3-S reader
    """
    
    # Command types
    CMD_START_INVENTORY = b'\xA0\x04\x01\x89'  # Start reading tags
    CMD_STOP_INVENTORY = b'\xA0\x04\x00\x88'   # Stop reading
    CMD_SET_POWER = b'\xA0\x07'                # Set RF power
    CMD_GET_VERSION = b'\xA0\x03\x01\x00'      # Get firmware version
    CMD_SET_REGION = b'\xA0\x07\x01'           # Set frequency region
    
    # Response codes
    RESP_SUCCESS = 0x10
    RESP_TAG_DATA = 0x89
    RESP_ERROR = 0xFF
    
    # Data formats
    FORMAT_BINARY = "binary"
    FORMAT_ASCII = "ascii"
    FORMAT_JSON = "json"
    FORMAT_AUTO = "auto"
    
    # Frame structure
    FRAME_HEAD = 0xA0
    FRAME_END = 0x0D
    
    def __init__(self, data_format: str = FORMAT_BINARY):
        """
        Initialize SEUIC protocol handler
        
        Args:
            data_format: Data format to use ("binary", "ascii", or "json")
        """
        self.data_format = data_format
        self.buffer = b""
        
    def parse_tag_data(self, data: bytes) -> Optional[TagData]:
        """
        Parse tag data from SEUIC reader
        
        Args:
            data: Raw bytes from reader
            
        Returns:
            TagData object or None if parsing fails
        """
        if not data:
            return None
        
        # Add to buffer
        self.buffer += data
        if len(self.buffer) > 0:
            print(f"[SEUIC DEBUG] Buffer now has {len(self.buffer)} bytes: {self.buffer.hex()[:100]}...")

        # Try to extract complete frame
        tag_data = None

        # Auto-detect mode: inspect buffer for likely format indicators
        if self.data_format == "auto":
            # Prefer JSON if buffer contains '{'
            if b'{' in self.buffer:
                print("[SEUIC DEBUG] Auto-detect: trying JSON parse...")
                tag_data = self._parse_json_frame()
                if tag_data:
                    return tag_data

            # Try ASCII line-based formats if buffer contains ASCII letters like 'EPC:'
            try:
                ascii_preview = self.buffer.decode('ascii', errors='ignore')
                if 'EPC:' in ascii_preview or 'RSSI' in ascii_preview or '\n' in ascii_preview:
                    print("[SEUIC DEBUG] Auto-detect: trying ASCII parse...")
                    tag_data = self._parse_ascii_frame()
                    if tag_data:
                        return tag_data
            except Exception:
                pass

            # Fallback to binary if buffer starts with FRAME_HEAD
            if len(self.buffer) > 0 and self.buffer[0] == self.FRAME_HEAD:
                print("[SEUIC DEBUG] Auto-detect: trying Binary parse...")
                tag_data = self._parse_binary_frame()
                if tag_data:
                    return tag_data

            # As last resort try JSON/ASCII/binary in that order to be forgiving
            tag_data = self._parse_json_frame() or self._parse_ascii_frame() or self._parse_binary_frame()

        else:
            if self.data_format == self.FORMAT_BINARY:
                print(f"[SEUIC DEBUG] Attempting binary parse...")
                tag_data = self._parse_binary_frame()
            elif self.data_format == self.FORMAT_ASCII:
                print(f"[SEUIC DEBUG] Attempting ASCII parse...")
                tag_data = self._parse_ascii_frame()
            elif self.data_format == self.FORMAT_JSON:
                print(f"[SEUIC DEBUG] Attempting JSON parse...")
                tag_data = self._parse_json_frame()
        
        if tag_data:
            print(f"[SEUIC DEBUG] [OK] Tag parsed: EPC={tag_data.epc}, RSSI={tag_data.rssi}")
        
        return tag_data
    
    def _parse_binary_frame(self) -> Optional[TagData]:
        """
        Parse binary protocol frame
        
        Frame structure:
        [Head] [Length] [Command] [Data...] [CRC] [End]
        0xA0   1-2 bytes  1 byte   N bytes   1-2 bytes  0x0D
        
        Tag data format:
        [RSSI] [Antenna] [Count] [EPC Length] [EPC Data] [PC] [CRC]
        """
        try:
            # Find frame start
            if self.FRAME_HEAD not in self.buffer:
                return None
            
            start_idx = self.buffer.index(self.FRAME_HEAD)
            self.buffer = self.buffer[start_idx:]
            
            # Need at least minimum frame size
            if len(self.buffer) < 10:
                return None
            
            # Extract length (byte 1)
            frame_length = self.buffer[1]
            
            # Wait for complete frame
            if len(self.buffer) < frame_length + 2:
                return None
            
            # Extract frame
            frame = self.buffer[:frame_length + 2]
            self.buffer = self.buffer[frame_length + 2:]
            
            # Parse frame
            command = frame[2]
            
            # Check if this is tag data response
            if command == self.RESP_TAG_DATA:
                return self._extract_tag_from_binary(frame[3:-2])
            
        except Exception as e:
            print(f"[SEUIC] Binary parse error: {e}")
            # Clear bad data
            self.buffer = b""
        
        return None
    
    def _extract_tag_from_binary(self, data: bytes) -> Optional[TagData]:
        """
        Extract tag information from binary data
        
        Data format:
        [RSSI 1B] [Antenna 1B] [Count 1B] [EPC_Len 1B] [EPC N bytes] [PC 2B]
        """
        try:
            if len(data) < 4:
                return None
            
            idx = 0
            
            # RSSI (signed byte)
            rssi = struct.unpack('b', data[idx:idx+1])[0]
            idx += 1
            
            # Antenna ID
            antenna_id = data[idx]
            idx += 1
            
            # Read count (skip)
            idx += 1
            
            # EPC length
            epc_length = data[idx]
            idx += 1
            
            # EPC data (big-endian word format per SeUIC Section 8.2.1)
            if len(data) < idx + epc_length:
                return None
            
            epc_bytes = data[idx:idx + epc_length]
            # Use big-endian word-based conversion (bytes already in correct order from reader)
            epc = bytes_to_epc_hex(epc_bytes)
            print(f"[SEUIC] Extracted EPC bytes: {epc_bytes.hex().upper()} -> EPC: {epc}")
            
            # Create TagData
            tag_data = TagData(
                epc=epc,
                rssi=rssi,
                timestamp=int(time.time() * 1000),
                device_id="SEUIC_UF3S",
                antenna_id=antenna_id,
                tag_type="UHF"
            )
            
            return tag_data
            
        except Exception as e:
            print(f"[SEUIC] Tag extraction error: {e}")
            return None
    
    def _parse_ascii_frame(self) -> Optional[TagData]:
        """
        Parse ASCII format data
        
        ASCII format example:
        EPC:E28011700000020123456789,RSSI:-45,ANT:1
        """
        try:
            # Look for newline
            if b'\n' not in self.buffer and b'\r' not in self.buffer:
                return None
            
            # Split by newline
            if b'\n' in self.buffer:
                line, self.buffer = self.buffer.split(b'\n', 1)
            else:
                line, self.buffer = self.buffer.split(b'\r', 1)
            
            # Decode
            line_str = line.decode('utf-8', errors='ignore').strip()
            
            if not line_str:
                return None
            
            # Parse fields
            epc = None
            rssi = -50
            antenna_id = 1
            
            parts = line_str.split(',')
            for part in parts:
                part = part.strip()
                if part.startswith('EPC:'):
                    epc = part.split(':', 1)[1]
                elif part.startswith('RSSI:'):
                    try:
                        rssi = int(part.split(':', 1)[1])
                    except:
                        pass
                elif part.startswith('ANT:'):
                    try:
                        antenna_id = int(part.split(':', 1)[1])
                    except:
                        pass
            
            if epc:
                # Normalize EPC hex string (ASCII format typically comes as hex already)
                epc_normalized = epc.strip().upper()
                return TagData(
                    epc=epc_normalized,
                    rssi=rssi,
                    timestamp=int(time.time() * 1000),
                    device_id="SEUIC_UF3S",
                    antenna_id=antenna_id,
                    tag_type="UHF"
                )
                
        except Exception as e:
            print(f"[SEUIC] ASCII parse error: {e}")
            self.buffer = b""
        
        return None
    
    def _parse_json_frame(self) -> Optional[TagData]:
        """
        Parse JSON format data
        
        JSON format example:
        {"epc":"E28011700000020123456789","rssi":-45,"antenna":1}
        or
        {"code":1000,"data":{"epc":"...","rssi":-45}}
        """
        try:
            import json
            
            # Look for complete JSON object (may end with $ terminator)
            if b'{' not in self.buffer:
                return None
            
            start_idx = self.buffer.index(b'{')
            
            # Find end of JSON (either } or }$)
            end_idx = -1
            search_pos = start_idx + 1
            while search_pos < len(self.buffer):
                if self.buffer[search_pos] == ord('}'):
                    # Check if this closes the opening brace
                    try:
                        json_bytes = self.buffer[start_idx:search_pos+1]
                        json_str = json_bytes.decode('utf-8', errors='ignore')
                        json.loads(json_str)  # Try to parse
                        end_idx = search_pos + 1
                        break
                    except:
                        pass
                search_pos += 1
            
            if end_idx == -1:
                return None
            
            json_bytes = self.buffer[start_idx:end_idx]
            # Remove processed bytes (including $ if present)
            next_start = end_idx
            if end_idx < len(self.buffer) and self.buffer[end_idx] == ord('$'):
                next_start = end_idx + 1
            self.buffer = self.buffer[next_start:]
            
            # Parse JSON
            json_str = json_bytes.decode('utf-8', errors='ignore')
            data_dict = json.loads(json_str)
            
            # Check if this is a command response (has "code" and "data")
            if 'code' in data_dict and 'data' in data_dict:
                # This is a command response, check if it contains tag data
                data = data_dict['data']
                if isinstance(data, dict) and ('epc' in data or 'EPC' in data):
                    # Tag data nested in response
                    epc = data.get('epc', data.get('EPC', ''))
                    rssi = data.get('rssi', data.get('RSSI', -50))
                    antenna_id = data.get('antenna', data.get('ant', 1))
                    
                    if epc:
                        # Ensure EPC is uppercase hex string
                        epc_normalized = epc.strip().upper()
                        return TagData(
                            epc=epc_normalized,
                            rssi=rssi,
                            timestamp=int(time.time() * 1000),
                            device_id="SEUIC_UF3S",
                            antenna_id=antenna_id,
                            tag_type="UHF"
                        )
                # Not tag data, just status response
                return None
            
            # Direct format: {"epc":"...","rssi":-45}
            epc = data_dict.get('epc', data_dict.get('EPC', ''))
            rssi = data_dict.get('rssi', data_dict.get('RSSI', -50))
            antenna_id = data_dict.get('antenna', data_dict.get('ant', 1))
            
            if epc:
                # Ensure EPC is uppercase hex string
                epc_normalized = epc.strip().upper()
                return TagData(
                    epc=epc_normalized,
                    rssi=rssi,
                    timestamp=int(time.time() * 1000),
                    device_id="SEUIC_UF3S",
                    antenna_id=antenna_id,
                    tag_type="UHF"
                )
                
        except Exception as e:
            print(f"[SEUIC] JSON parse error: {e}")
            # Don't clear buffer completely, just remove the bad JSON
            if b'{' in self.buffer:
                try:
                    start = self.buffer.index(b'{')
                    if b'}' in self.buffer[start:]:
                        end = self.buffer.index(b'}', start) + 1
                        if end < len(self.buffer) and self.buffer[end] == ord('$'):
                            end += 1
                        self.buffer = self.buffer[end:]
                except:
                    self.buffer = b""
        
        return None
    
    def build_start_inventory_command(self, antenna_mask: int = 0xFF) -> bytes:
        """
        Build command to start inventory (tag reading)
        
        Args:
            antenna_mask: Bitmask for antennas (0xFF = all 8 channels)
                         Bit 0 = Antenna 1, Bit 7 = Antenna 8
        
        Returns:
            Command bytes
        """
        # Frame: [Head] [Length] [CMD] [Antenna Mask] [CRC] [End]
        cmd_data = bytes([self.FRAME_HEAD, 0x05, 0x01, antenna_mask])
        crc = self._calculate_crc(cmd_data[1:])
        return cmd_data + bytes([crc, self.FRAME_END])
    
    def build_stop_inventory_command(self) -> bytes:
        """
        Build command to stop inventory
        
        Returns:
            Command bytes
        """
        cmd_data = bytes([self.FRAME_HEAD, 0x04, 0x00])
        crc = self._calculate_crc(cmd_data[1:])
        return cmd_data + bytes([crc, self.FRAME_END])
    
    def build_set_power_command(self, power_dbm: int = 30) -> bytes:
        """
        Build command to set RF power
        
        Args:
            power_dbm: RF power in dBm (typically 0-33 dBm)
        
        Returns:
            Command bytes
        """
        # Clamp power to valid range
        power_dbm = max(0, min(33, power_dbm))
        
        cmd_data = bytes([self.FRAME_HEAD, 0x05, 0x07, power_dbm])
        crc = self._calculate_crc(cmd_data[1:])
        return cmd_data + bytes([crc, self.FRAME_END])
    
    def build_set_antenna_command(self, antenna_id: int) -> bytes:
        """
        Build command to set active antenna
        
        Args:
            antenna_id: Antenna number (1-8)
        
        Returns:
            Command bytes
        """
        antenna_id = max(1, min(8, antenna_id))
        antenna_mask = 1 << (antenna_id - 1)
        return self.build_start_inventory_command(antenna_mask)
    
    def _calculate_crc(self, data: bytes) -> int:
        """
        Calculate CRC checksum (simple XOR)
        
        Args:
            data: Data bytes to checksum
        
        Returns:
            CRC byte
        """
        crc = 0
        for byte in data:
            crc ^= byte
        return crc


class SEUICCommandBuilder:
    """
    Helper class for building SEUIC reader commands
    """
    
    @staticmethod
    def get_version() -> bytes:
        """Get firmware version command"""
        return b'\xA0\x03\x01\x00\x02\x0D'
    
    @staticmethod
    def reset_reader() -> bytes:
        """Reset reader command"""
        return b'\xA0\x03\x02\x00\x01\x0D'
    
    @staticmethod
    def set_region(region: str = "FCC") -> bytes:
        """
        Set frequency region
        
        Args:
            region: "FCC" (US), "ETSI" (EU), "CHN" (China)
        """
        region_codes = {
            "FCC": 0x01,
            "ETSI": 0x02,
            "CHN": 0x03,
            "USER": 0x04
        }
        code = region_codes.get(region, 0x01)
        return bytes([0xA0, 0x04, 0x07, code, code ^ 0x03, 0x0D])
    
    @staticmethod
    def set_session(session: int = 0) -> bytes:
        """
        Set Gen2 session (0-3)
        
        Args:
            session: Session number (0 = S0, 1 = S1, 2 = S2, 3 = S3)
        """
        session = max(0, min(3, session))
        return bytes([0xA0, 0x04, 0x10, session, session ^ 0x14, 0x0D])


# USB Device IDs for SEUIC UF3-S
SEUIC_UF3S_VENDOR_ID = 0x0525  # SEUIC vendor ID
SEUIC_UF3S_PRODUCT_ID = 0xA4A7  # UF3-S product ID

# Note: These IDs might vary. Check with:
# - Windows Device Manager → USB devices → Hardware IDs
# - Linux: lsusb command
# - Or consult SEUIC documentation
