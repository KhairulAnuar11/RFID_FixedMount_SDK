"""
Data Models
Defines dataclass models for the RFID SDK
"""

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional
from . import utils


@dataclass
class TagRecord:
    """Represents a single RFID tag reading with validation"""
    
    # Required fields
    epc: str
    rssi: int
    timestamp: str
    
    # Optional fields with defaults
    device_id: str = "UNKNOWN"
    antenna_id: Optional[int] = None
    tag_type: str = "Unknown"
    
    def __post_init__(self):
        """Validate fields after initialization"""
        # Validate EPC
        if not self.epc or not isinstance(self.epc, str):
            raise ValueError("EPC must be a non-empty string")
        
        # Validate RSSI
        self.rssi = int(self.rssi)  # Convert to int if string
        
        # Validate timestamp
        if not utils.validate_timestamp(self.timestamp):
            self.timestamp = utils.get_utc_timestamp()
        
        # Normalize device_id
        self.device_id = str(self.device_id or "UNKNOWN")
        
        # Validate antenna_id
        if self.antenna_id is not None:
            try:
                self.antenna_id = int(self.antenna_id)
            except (ValueError, TypeError):
                self.antenna_id = None
        
        # Normalize tag_type
        self.tag_type = str(self.tag_type or "Unknown")
    
    @property
    def datetime(self) -> datetime:
        """Get timestamp as datetime object"""
        return utils.timestamp_to_datetime(self.timestamp)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for database storage"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'TagRecord':
        """Create TagRecord from dictionary"""
        return cls(**data)
    
    def __str__(self) -> str:
        """String representation for logging"""
        return (f"TagRecord(epc={self.epc}, rssi={self.rssi}, "
                f"device={self.device_id}, antenna={self.antenna_id}, "
                f"type={self.tag_type})")