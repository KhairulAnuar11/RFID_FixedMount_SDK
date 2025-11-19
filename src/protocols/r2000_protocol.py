"""
Impinj R2000 Protocol Decoder
Decodes raw binary R2000 frames from SeUIC UF3-S reader over TCP/IP

Frame Format:
- Header: 0xBB
- Length: 1 byte (payload length, excludes header, length, and CRC)
- Command: 1 byte (0x01=Inventory response, 0x02=Command response, 0x22=Status, etc.)
- Payload: N bytes (command-specific data)
- CRC: 2 bytes (CRC-CCITT)
- Tail: 0x7E

EPC Data Format (from inventory response):
- [RSSI 1B] [Antenna 1B] [PC 2B] [EPC_LEN 1B] [EPC N bytes] [CRC 2B]

Reference:
- SeUIC UF3-S uses Impinj R2000 chipset
- Binary protocol: Little-endian for multi-byte values
- Inventory command: 0x01, returns multiple tag frames
"""

import struct
import time
from typing import Optional, List, Tuple
from datetime import datetime

try:
    from decoder import TagData
except ModuleNotFoundError:
    from src.decoder import TagData


class R2000TagData:
    """Extended TagData specifically for R2000 decoded tags"""
    
    def __init__(self, epc: str, rssi: int, antenna_id: int, 
                 pc: str = None, timestamp: int = None, device_id: str = "R2000_Reader"):
        """
        Initialize R2000 tag data
        
        Args:
            epc: EPC hex string (e.g., "E28011700000020123456789")
            rssi: RSSI value (typically -50 to -120 dBm)
            antenna_id: Antenna port (1-8 for 8-port reader)
            pc: Protocol Control hex string (typically 2-4 bytes)
            timestamp: Millisecond timestamp (defaults to current)
            device_id: Reader identifier
        """
        self.epc = epc
        self.rssi = rssi
        self.antenna_id = antenna_id
        self.pc = pc or "3000"  # Default PC for Gen2 tag
        self.timestamp = timestamp or int(time.time() * 1000)
        self.device_id = device_id
        self.tag_type = "GEN2_PASSIVE"
        self.read_count = 1  # For tracking repeated reads of same tag
        
    def to_tag_data(self) -> TagData:
        """Convert to standard TagData format"""
        return TagData(
            epc=self.epc,
            rssi=self.rssi,
            timestamp=datetime.fromtimestamp(self.timestamp / 1000).isoformat(),
            device_id=self.device_id,
            antenna_id=self.antenna_id,
            tag_type=self.tag_type
        )
    
    def __repr__(self) -> str:
        return (f"R2000Tag(epc={self.epc}, rssi={self.rssi}dBm, "
                f"ant={self.antenna_id}, pc={self.pc})")


class R2000Decoder:
    """
    Impinj R2000 Protocol Decoder
    Handles binary frame parsing, CRC validation, and EPC extraction
    """
    
    # Frame structure constants
    FRAME_HEADER = 0xBB
    FRAME_TAIL = 0x7E
    
    # Command codes
    CMD_INVENTORY_RESPONSE = 0x01
    CMD_TAG_RESPONSE = 0x80  # Alternative tag response code
    CMD_COMMAND_RESPONSE = 0x02
    CMD_STATUS = 0x22
    CMD_REPORT = 0xF0
    
    # CRC-CCITT polynomial
    CRC_POLY = 0x1021
    
    def __init__(self, debug: bool = False):
        """
        Initialize R2000 decoder
        
        Args:
            debug: Enable debug logging
        """
        self.debug = debug
        self.buffer = bytearray()
        self.frame_count = 0
        self.tag_count = 0
        self.error_count = 0
        self.crc_errors = 0
        
        # Statistics
        self.last_frame_time = 0
        self.frame_rate = 0
        
        print("[R2000] Decoder initialized")
    
    def parse_frame(self, data: bytes) -> Optional[R2000TagData]:
        """
        Parse incoming TCP data for complete R2000 frames
        
        Args:
            data: Raw bytes from TCP socket
            
        Returns:
            R2000TagData if frame parsed successfully, None otherwise
        """
        if not data:
            return None
        
        # Add to buffer
        self.buffer.extend(data)
        
        if self.debug:
            print(f"[R2000] Buffer size: {len(self.buffer)} bytes")
        
        # Try to extract complete frames from buffer
        return self._extract_frame()
    
    def _extract_frame(self) -> Optional[R2000TagData]:
        """
        Extract and parse a complete frame from buffer
        
        Returns:
            R2000TagData if frame found and valid, None otherwise
        """
        while len(self.buffer) > 0:
            # Look for frame header
            header_idx = -1
            for i in range(len(self.buffer)):
                if self.buffer[i] == self.FRAME_HEADER:
                    header_idx = i
                    break
            
            if header_idx == -1:
                # No header found, clear invalid prefix
                self.buffer.clear()
                return None
            
            # Discard data before header
            if header_idx > 0:
                if self.debug:
                    print(f"[R2000] Discarding {header_idx} bytes before header")
                self.buffer = self.buffer[header_idx:]
            
            # Need at least: header(1) + length(1) + command(1) + crc(2) + tail(1) = 6 bytes
            if len(self.buffer) < 6:
                return None
            
            # Extract frame length (payload length, excludes header, length byte, CRC, tail)
            frame_length = self.buffer[1]
            
            # Total frame size = header(1) + length(1) + payload(N) + crc(2) + tail(1)
            total_frame_size = 1 + 1 + frame_length + 2 + 1
            
            if len(self.buffer) < total_frame_size:
                # Incomplete frame, wait for more data
                if self.debug:
                    print(f"[R2000] Incomplete frame: have {len(self.buffer)}, need {total_frame_size}")
                return None
            
            # Extract complete frame
            frame = bytes(self.buffer[:total_frame_size])
            self.buffer = self.buffer[total_frame_size:]
            
            # Validate frame
            tag_data = self._parse_frame_data(frame)
            if tag_data:
                self.frame_count += 1
                # Calculate frame rate
                now = time.time()
                if self.last_frame_time > 0:
                    time_delta = now - self.last_frame_time
                    if time_delta > 0:
                        self.frame_rate = 1.0 / time_delta
                    else:
                        # Frames arriving too fast, estimate high frame rate
                        self.frame_rate = 1000.0  # Assume > 1000 fps
                self.last_frame_time = now
                return tag_data
            else:
                self.error_count += 1
    
    def _parse_frame_data(self, frame: bytes) -> Optional[R2000TagData]:
        """
        Parse a complete frame and extract tag data
        
        Frame: [HEADER=0xBB] [LENGTH] [CMD] [PAYLOAD...] [CRC_H] [CRC_L] [TAIL=0x7E]
        
        Args:
            frame: Complete frame bytes
            
        Returns:
            R2000TagData if valid tag data found, None for command responses
        """
        try:
            # Validate header and tail
            if frame[0] != self.FRAME_HEADER:
                print(f"[R2000] Invalid header: {frame[0]:02X}")
                return None
            
            if frame[-1] != self.FRAME_TAIL:
                print(f"[R2000] Invalid tail: {frame[-1]:02X}")
                return None
            
            # Extract frame components
            frame_length = frame[1]
            command = frame[2]
            payload = frame[3:3+frame_length-1]  # -1 for command byte
            crc_received = struct.unpack('<H', frame[-3:-1])[0]
            
            # Calculate and verify CRC (over length, command, payload)
            crc_data = frame[1:3+frame_length-1]
            crc_calculated = self.calculate_crc(crc_data)
            
            if crc_calculated != crc_received:
                self.crc_errors += 1
                if self.debug:
                    print(f"[R2000] CRC mismatch: calculated {crc_calculated:04X}, "
                          f"received {crc_received:04X}")
                return None
            
            if self.debug:
                print(f"[R2000] Frame: CMD={command:02X}, LEN={frame_length}, "
                      f"Payload={payload.hex()}")
            
            # Parse based on command type
            if command == self.CMD_INVENTORY_RESPONSE or command == self.CMD_TAG_RESPONSE:
                return self._parse_inventory_data(payload)
            elif command == self.CMD_COMMAND_RESPONSE:
                if self.debug:
                    print(f"[R2000] Command response: {payload.hex()}")
                return None  # Not a tag
            elif command == self.CMD_STATUS:
                if self.debug:
                    print(f"[R2000] Status: {payload.hex()}")
                return None  # Not a tag
            else:
                if self.debug:
                    print(f"[R2000] Unknown command: {command:02X}")
                return None
            
        except Exception as e:
            print(f"[R2000] Frame parse error: {e}")
            self.error_count += 1
            return None
    
    def _parse_inventory_data(self, payload: bytes) -> Optional[R2000TagData]:
        """
        Parse inventory response payload to extract tag data
        
        Payload format:
        [RSSI 1B] [Antenna 1B] [PC 2B] [EPC_LEN 1B] [EPC N bytes]
        
        Args:
            payload: Payload bytes
            
        Returns:
            R2000TagData with extracted tag information
        """
        try:
            if len(payload) < 6:  # Minimum: rssi + antenna + pc + epc_len + at least 1 epc byte
                if self.debug:
                    print(f"[R2000] Payload too short: {len(payload)} bytes")
                return None
            
            idx = 0
            
            # Extract RSSI (signed 8-bit)
            rssi = struct.unpack('b', payload[idx:idx+1])[0]
            idx += 1
            
            # Extract Antenna ID
            antenna_id = payload[idx]
            idx += 1
            
            # Extract Protocol Control (2 bytes, little-endian)
            pc_bytes = payload[idx:idx+2]
            pc = pc_bytes.hex().upper()
            idx += 2
            
            # Extract EPC length (in bytes)
            epc_length = payload[idx]
            idx += 1
            
            # Extract EPC bytes
            if len(payload) < idx + epc_length:
                if self.debug:
                    print(f"[R2000] Incomplete EPC: expected {epc_length}, "
                          f"have {len(payload) - idx}")
                return None
            
            epc_bytes = payload[idx:idx+epc_length]
            epc = epc_bytes.hex().upper()
            idx += epc_length
            
            # Validate EPC
            if not self._validate_epc(epc):
                if self.debug:
                    print(f"[R2000] Invalid EPC: {epc}")
                return None
            
            self.tag_count += 1
            
            # Create tag data
            tag_data = R2000TagData(
                epc=epc,
                rssi=rssi,
                antenna_id=antenna_id,
                pc=pc
            )
            
            if self.debug:
                print(f"[R2000] ✅ Tag parsed: {tag_data}")
            
            return tag_data
            
        except Exception as e:
            print(f"[R2000] Inventory parse error: {e}")
            self.error_count += 1
            return None
    
    def calculate_crc(self, data: bytes) -> int:
        """
        Calculate CRC-CCITT for frame validation
        
        CRC-CCITT (0xFFFF init, 0x1021 poly, no final XOR)
        
        Args:
            data: Bytes to calculate CRC over
            
        Returns:
            CRC-16 value
        """
        crc = 0xFFFF
        
        for byte in data:
            crc ^= byte << 8
            for _ in range(8):
                crc <<= 1
                if crc & 0x10000:
                    crc ^= self.CRC_POLY
                crc &= 0xFFFF
        
        return crc
    
    def _validate_epc(self, epc: str) -> bool:
        """
        Validate EPC format
        
        Args:
            epc: EPC hex string
            
        Returns:
            True if EPC is valid
        """
        if not epc:
            return False
        
        # EPC should be hex string with even length (2 hex chars per byte)
        if len(epc) % 2 != 0:
            return False
        
        # Typical EPC length: 24-96 characters (12-48 bytes)
        if len(epc) < 12 or len(epc) > 96:
            if self.debug:
                print(f"[R2000] EPC length out of range: {len(epc)}")
            return False
        
        # Must be valid hex
        try:
            int(epc, 16)
            return True
        except ValueError:
            return False
    
    def get_statistics(self) -> dict:
        """Get decoder statistics"""
        return {
            'frames_processed': self.frame_count,
            'tags_decoded': self.tag_count,
            'errors': self.error_count,
            'crc_errors': self.crc_errors,
            'frame_rate': self.frame_rate,
            'buffer_size': len(self.buffer)
        }
    
    def reset_statistics(self):
        """Reset decoder statistics"""
        self.frame_count = 0
        self.tag_count = 0
        self.error_count = 0
        self.crc_errors = 0
        self.frame_rate = 0


# Backward compatibility wrapper
class FrameDecoder:
    """Backward-compatible frame decoder (alias for R2000Decoder)"""
    
    def __init__(self, debug: bool = False):
        self.decoder = R2000Decoder(debug=debug)
    
    def decode_frame(self, data: bytes) -> Optional[R2000TagData]:
        """Decode frame from raw bytes"""
        return self.decoder.parse_frame(data)
    
    def extract_tags_from_buffer(self, data: bytes) -> List[R2000TagData]:
        """Extract multiple tags from buffer"""
        tags = []
        tag_data = self.decoder.parse_frame(data)
        while tag_data:
            tags.append(tag_data)
            # Try to extract next frame (pass empty data to continue parsing buffer)
            tag_data = self.decoder._extract_frame()
        return tags
