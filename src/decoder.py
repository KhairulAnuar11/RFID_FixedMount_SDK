"""
RFID Tag Data Decoder
Parses and validates RFID tag data from MQTT messages
"""

import json
from datetime import datetime
from typing import Dict, Any, Optional
from dateutil import parser as date_parser


class TagData:
    """Represents a single RFID tag reading"""
    
    def __init__(self, epc: str, rssi: int, timestamp: str, 
                 device_id: str = None, antenna_id: int = None, tag_type: str = None):
        """
        Initialize tag data
        
        Args:
            epc: Electronic Product Code (tag ID)
            rssi: Received Signal Strength Indicator
            timestamp: ISO format timestamp
            device_id: Reader device identifier
            antenna_id: Antenna port number
            tag_type: Tag type classification
        """
        self.epc = epc
        self.rssi = rssi
        self.timestamp = self._parse_timestamp(timestamp)
        self.device_id = device_id or "UNKNOWN"
        self.antenna_id = antenna_id
        self.tag_type = tag_type or "Unknown"
    
    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """Parse timestamp string to datetime object"""
        try:
            return date_parser.parse(timestamp_str)
        except Exception:
            # If parsing fails, use current time
            return datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert tag data to dictionary"""
        return {
            'epc': self.epc,
            'rssi': self.rssi,
            'timestamp': self.timestamp.isoformat(),
            'device_id': self.device_id,
            'antenna_id': self.antenna_id,
            'tag_type': self.tag_type
        }
    
    def __repr__(self) -> str:
        return (f"TagData(epc={self.epc}, rssi={self.rssi}, "
                f"device_id={self.device_id}, antenna_id={self.antenna_id})")


class TagDecoder:
    """Decoder for RFID tag data from MQTT messages"""
    
    @staticmethod
    def decode_json(payload: str) -> Optional[TagData]:
        """
        Decode JSON payload to TagData object
        
        Args:
            payload: JSON string containing tag data
            
        Returns:
            TagData object if successful, None if parsing fails
        """
        try:
            data = json.loads(payload)
            return TagDecoder._parse_data(data)
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            return None
        except Exception as e:
            print(f"Error decoding tag data: {e}")
            return None
    
    @staticmethod
    def _parse_data(data: Dict[str, Any]) -> Optional[TagData]:
        """
        Parse dictionary data to TagData object
        
        Args:
            data: Dictionary containing tag fields
            
        Returns:
            TagData object if required fields present, None otherwise
        """
        # Required fields
        epc = data.get('epc') or data.get('EPC')
        rssi = data.get('rssi') or data.get('RSSI')
        timestamp = data.get('timestamp') or data.get('time')
        
        if not epc:
            print("Missing required field: epc")
            return None
        
        # Use current time if timestamp not provided
        if not timestamp:
            timestamp = datetime.now().isoformat()
        
        # Default RSSI if not provided
        if rssi is None:
            rssi = 0
        
        # Optional fields
        device_id = (data.get('device_id') or data.get('deviceId') or 
                    data.get('reader_id') or data.get('readerId'))
        antenna_id = (data.get('antenna_id') or data.get('antennaId') or 
                     data.get('ant') or data.get('antenna'))
        tag_type = (data.get('tag_type') or data.get('tagType') or 
                   data.get('type') or data.get('category'))
        
        # Convert types
        try:
            rssi = int(rssi)
        except (ValueError, TypeError):
            rssi = 0
        
        if antenna_id is not None:
            try:
                antenna_id = int(antenna_id)
            except (ValueError, TypeError):
                antenna_id = None
        
        return TagData(
            epc=str(epc),
            rssi=rssi,
            timestamp=timestamp,
            device_id=device_id,
            antenna_id=antenna_id,
            tag_type=tag_type
        )
    
    @staticmethod
    def validate_epc(epc: str) -> bool:
        """
        Validate EPC format (basic validation)
        
        Args:
            epc: EPC string to validate
            
        Returns:
            True if EPC appears valid
        """
        if not epc:
            return False
        
        # EPC should be hexadecimal string
        # Typical length: 24-96 characters (12-48 bytes)
        if len(epc) < 12 or len(epc) > 96:
            return False
        
        try:
            int(epc, 16)  # Try to parse as hex
            return True
        except ValueError:
            return False


def decode_tag_data(payload) -> Optional[TagData]:
    """
    Backwards-compatible wrapper to decode tag data.

    Accepts either a JSON string (as published over MQTT), a Python
    dictionary (already-parsed JSON), or bytes. Returns a `TagData`
    instance on success or `None` on failure.
    """
    try:
        # If payload is already a dict, parse it directly
        if isinstance(payload, dict):
            return TagDecoder._parse_data(payload)

        # If payload is bytes, decode to string first
        if isinstance(payload, (bytes, bytearray)):
            payload = payload.decode('utf-8', errors='ignore')

        # If payload is a string, treat it as JSON
        if isinstance(payload, str):
            return TagDecoder.decode_json(payload)

        # Fallback: try to convert to string and parse
        return TagDecoder.decode_json(str(payload))
    except Exception as e:
        print(f"decode_tag_data error: {e}")
        return None
