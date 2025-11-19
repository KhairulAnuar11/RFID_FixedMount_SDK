"""
Protocol Handler for RFID Readers
Supports multiple reader protocols and data formats
"""

import json
import time
from typing import Optional, Dict, Any
from decoder import TagData


class ProtocolHandler:
    """
    Universal protocol handler for different RFID reader formats
    """
    
    # Protocol types
    PROTOCOL_JSON = "json"
    PROTOCOL_CSV = "csv"
    PROTOCOL_HEX = "hex"
    PROTOCOL_BINARY = "binary"
    PROTOCOL_ASCII = "ascii"
    PROTOCOL_CUSTOM = "custom"
    
    def __init__(self, protocol_type: str = PROTOCOL_JSON):
        """
        Initialize protocol handler
        
        Args:
            protocol_type: Type of protocol to use
        """
        self.protocol_type = protocol_type
        self.custom_parser = None
    
    def set_custom_parser(self, parser_func):
        """
        Set custom parser function
        
        Args:
            parser_func: Function that takes bytes and returns TagData
        """
        self.custom_parser = parser_func
    
    def parse(self, data: bytes) -> Optional[TagData]:
        """
        Parse data according to protocol type
        
        Args:
            data: Raw bytes from reader
            
        Returns:
            TagData object or None
        """
        if not data:
            return None
        
        # Try custom parser first
        if self.custom_parser:
            try:
                return self.custom_parser(data)
            except Exception as e:
                print(f"[Protocol] Custom parser error: {e}")
        
        # Try built-in parsers
        if self.protocol_type == self.PROTOCOL_JSON:
            return self._parse_json(data)
        elif self.protocol_type == self.PROTOCOL_CSV:
            return self._parse_csv(data)
        elif self.protocol_type == self.PROTOCOL_HEX:
            return self._parse_hex(data)
        elif self.protocol_type == self.PROTOCOL_ASCII:
            return self._parse_ascii(data)
        elif self.protocol_type == self.PROTOCOL_BINARY:
            return self._parse_binary(data)
        
        # Auto-detect if no specific protocol set
        return self._auto_detect_and_parse(data)
    
    def _parse_json(self, data: bytes) -> Optional[TagData]:
        """
        Parse JSON format data
        
        Example: {"epc": "E28011...", "rssi": -45, ...}
        """
        try:
            decoded_str = data.decode('utf-8', errors='ignore').strip()
            
            if decoded_str.startswith('{'):
                tag_dict = json.loads(decoded_str)
                
                return TagData(
                    epc=tag_dict.get('epc', ''),
                    rssi=tag_dict.get('rssi', -50),
                    timestamp=tag_dict.get('timestamp', int(time.time() * 1000)),
                    device_id=tag_dict.get('device_id', 'UNKNOWN'),
                    antenna_id=tag_dict.get('antenna_id', 1),
                    tag_type=tag_dict.get('tag_type', 'UHF')
                )
        except Exception as e:
            print(f"[Protocol] JSON parse error: {e}")
        
        return None
    
    def _parse_csv(self, data: bytes) -> Optional[TagData]:
        """
        Parse CSV format data
        
        Formats supported:
        1. EPC,RSSI,ANTENNA,DEVICE_ID
        2. EPC,RSSI,TIMESTAMP,ANTENNA,DEVICE_ID
        3. EPC,RSSI  (minimal)
        """
        try:
            decoded_str = data.decode('utf-8', errors='ignore').strip()
            
            if ',' in decoded_str:
                parts = [p.strip() for p in decoded_str.split(',')]
                
                if len(parts) >= 1:
                    epc = parts[0]
                    rssi = int(parts[1]) if len(parts) > 1 else -50
                    antenna_id = int(parts[2]) if len(parts) > 2 else 1
                    device_id = parts[3] if len(parts) > 3 else "READER"
                    
                    return TagData(
                        epc=epc,
                        rssi=rssi,
                        timestamp=int(time.time() * 1000),
                        device_id=device_id,
                        antenna_id=antenna_id,
                        tag_type="UHF"
                    )
        except Exception as e:
            print(f"[Protocol] CSV parse error: {e}")
        
        return None
    
    def _parse_hex(self, data: bytes) -> Optional[TagData]:
        """
        Parse hexadecimal ASCII format
        
        Example: "E28011700000020123456789"
        """
        try:
            decoded_str = data.decode('utf-8', errors='ignore').strip()
            
            # Check if it's a valid hex string
            if len(decoded_str) >= 12 and all(c in '0123456789ABCDEFabcdef' for c in decoded_str):
                return TagData(
                    epc=decoded_str.upper(),
                    rssi=-50,
                    timestamp=int(time.time() * 1000),
                    device_id="READER",
                    antenna_id=1,
                    tag_type="UHF"
                )
        except Exception as e:
            print(f"[Protocol] HEX parse error: {e}")
        
        return None
    
    def _parse_ascii(self, data: bytes) -> Optional[TagData]:
        """
        Parse ASCII format (simple text)
        
        Example: "TAG: E28011700000020123456789 RSSI: -45"
        """
        try:
            decoded_str = data.decode('utf-8', errors='ignore').strip()
            
            # Extract EPC
            epc = None
            rssi = -50
            
            # Try to find EPC pattern (uppercase hex string)
            words = decoded_str.split()
            for i, word in enumerate(words):
                if len(word) >= 12 and all(c in '0123456789ABCDEFabcdef' for c in word):
                    epc = word.upper()
                    
                    # Try to find RSSI nearby
                    if i + 2 < len(words) and words[i+1].upper() == 'RSSI:':
                        try:
                            rssi = int(words[i+2])
                        except:
                            pass
                    break
            
            if epc:
                return TagData(
                    epc=epc,
                    rssi=rssi,
                    timestamp=int(time.time() * 1000),
                    device_id="READER",
                    antenna_id=1,
                    tag_type="UHF"
                )
        except Exception as e:
            print(f"[Protocol] ASCII parse error: {e}")
        
        return None
    
    def _parse_binary(self, data: bytes) -> Optional[TagData]:
        """
        Parse binary protocol
        
        Common binary formats:
        - Bytes 0-11: EPC (12 bytes)
        - Bytes 12-13: RSSI (2 bytes, signed int)
        - Byte 14: Antenna ID (1 byte)
        - Bytes 15-18: Timestamp (4 bytes)
        
        Adjust based on your reader's specification
        """
        try:
            if len(data) >= 12:
                # Extract EPC (first 12 bytes as hex)
                epc = data[0:12].hex().upper()
                
                # Extract RSSI if available
                rssi = -50
                if len(data) >= 14:
                    rssi = int.from_bytes(data[12:14], byteorder='big', signed=True)
                
                # Extract antenna ID if available
                antenna_id = 1
                if len(data) >= 15:
                    antenna_id = int(data[14])
                
                return TagData(
                    epc=epc,
                    rssi=rssi,
                    timestamp=int(time.time() * 1000),
                    device_id="READER",
                    antenna_id=antenna_id,
                    tag_type="UHF"
                )
        except Exception as e:
            print(f"[Protocol] Binary parse error: {e}")
        
        return None
    
    def _auto_detect_and_parse(self, data: bytes) -> Optional[TagData]:
        """
        Auto-detect format and parse
        
        Tries different formats in order of likelihood
        """
        # Try JSON
        result = self._parse_json(data)
        if result:
            return result
        
        # Try CSV
        result = self._parse_csv(data)
        if result:
            return result
        
        # Try HEX
        result = self._parse_hex(data)
        if result:
            return result
        
        # Try ASCII
        result = self._parse_ascii(data)
        if result:
            return result
        
        # Try Binary
        result = self._parse_binary(data)
        if result:
            return result
        
        return None


# Specific protocol implementations for common readers

class ImpinjProtocolHandler(ProtocolHandler):
    """Protocol handler for Impinj readers"""
    
    def __init__(self):
        super().__init__(protocol_type=ProtocolHandler.PROTOCOL_JSON)


class AlienProtocolHandler(ProtocolHandler):
    """Protocol handler for Alien Technology readers"""
    
    def __init__(self):
        super().__init__(protocol_type=ProtocolHandler.PROTOCOL_ASCII)
    
    def _parse_ascii(self, data: bytes) -> Optional[TagData]:
        """
        Alien format: "Tag:<EPC>, Antenna:<ID>, Time:<timestamp>"
        """
        try:
            decoded_str = data.decode('utf-8', errors='ignore').strip()
            
            # Parse Alien format
            epc = None
            antenna_id = 1
            
            if 'Tag:' in decoded_str:
                parts = decoded_str.split(',')
                for part in parts:
                    part = part.strip()
                    if part.startswith('Tag:'):
                        epc = part.split(':')[1].strip()
                    elif part.startswith('Antenna:'):
                        try:
                            antenna_id = int(part.split(':')[1].strip())
                        except:
                            pass
            
            if epc:
                return TagData(
                    epc=epc.upper(),
                    rssi=-50,
                    timestamp=int(time.time() * 1000),
                    device_id="ALIEN_READER",
                    antenna_id=antenna_id,
                    tag_type="UHF"
                )
        except Exception as e:
            print(f"[Alien] Parse error: {e}")
        
        return None


class ZebraProtocolHandler(ProtocolHandler):
    """Protocol handler for Zebra/Motorola readers"""
    
    def __init__(self):
        super().__init__(protocol_type=ProtocolHandler.PROTOCOL_HEX)


# Factory function
def get_protocol_handler(reader_type: str = "auto") -> ProtocolHandler:
    """
    Get appropriate protocol handler for reader type
    
    Args:
        reader_type: Type of reader ("auto", "impinj", "alien", "zebra", etc.)
    
    Returns:
        ProtocolHandler instance
    """
    reader_type = reader_type.lower()
    
    if reader_type == "impinj":
        return ImpinjProtocolHandler()
    elif reader_type == "alien":
        return AlienProtocolHandler()
    elif reader_type == "zebra":
        return ZebraProtocolHandler()
    else:
        # Auto-detect mode
        return ProtocolHandler()
