# models.py

from dataclasses import dataclass
from datetime import datetime

@dataclass
class EPCRecord:
    epc: str
    rssi: float
    antenna: int
    reader_id: str
    timestamp: datetime
    raw: bytes
    protocol: str