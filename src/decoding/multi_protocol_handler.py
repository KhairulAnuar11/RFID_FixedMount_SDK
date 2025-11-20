# multi_protocol_handler.py

from .protocol_detector import ProtocolDetector
from .r2000_decoder import R2000Decoder
from .seuic_decoder import SEUICDecoder
from .models import EPCRecord
from datetime import datetime
import logging
import threading

# Configure logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MultiProtocolHandler:
    def __init__(self):
        self.buffer = b""
        self.on_record = None
        self._lock = threading.Lock()

    def feed(self, data: bytes):
        """
        Feed raw data into the handler.
        
        Args:
            data (bytes): Incoming data chunk.
        """
        logger.debug(f"Feeding data: {data.hex()[:50]}... (length: {len(data)})")
        with self._lock:
            self.buffer += data
            # process buffer synchronously but under lock to avoid races
            self._process_buffer()

    def _process_buffer(self):
        """
        Process the buffer to detect and decode protocols.
        """
        logger.debug(f"Processing buffer: {self.buffer.hex()[:50]}... (length: {len(self.buffer)})")
        protocol = ProtocolDetector.detect_protocol(self.buffer)
        logger.debug(f"Detected protocol: {protocol}")
        if protocol == "SEUIC":
            messages, consumed = SEUICDecoder.decode(self.buffer)
            if messages:
                for message in messages:
                    logger.debug(f"Decoded SEUIC message: {message}")
                    self._handle_record(message, protocol)
                # remove consumed bytes from buffer
                if consumed > 0:
                    logger.debug(f"Consuming {consumed} bytes from buffer (SEUIC)")
                    self.buffer = self.buffer[consumed:]
        elif protocol == "R2000":
            record, consumed = R2000Decoder.decode(self.buffer)
            if record:
                logger.debug(f"Decoded R2000 record: {record}")
                self._handle_record(record, protocol)
                if consumed > 0:
                    logger.debug(f"Consuming {consumed} bytes from buffer (R2000)")
                    self.buffer = self.buffer[consumed:]

    def _handle_record(self, record_data, protocol):
        """
        Handle a decoded record.
        
        Args:
            record_data (dict): Decoded tag data.
            protocol (str): Protocol type.
        """
        record = EPCRecord(
            epc=record_data.get("epc"),
            rssi=record_data.get("rssi"),
            antenna=record_data.get("antenna"),
            reader_id=record_data.get("reader_id"),
            timestamp=datetime.now(),
            raw=self.buffer,
            protocol=protocol
        )
        # Callbacks should be invoked outside of the lock if possible to avoid deadlocks.
        callback = self.on_record
        if callback:
            try:
                callback(record)
            except Exception:
                logger.exception('Exception in on_record callback')