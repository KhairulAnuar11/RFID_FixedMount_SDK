# protocol_detector.py

class ProtocolDetector:
    @staticmethod
    def detect_protocol(data: bytes) -> str:
        """
        Detect the protocol based on the incoming data.
        - SEUIC JSON: Starts with '{' or '[', contains valid JSON markers.
        - R2000 Binary: Starts with a specific byte pattern (e.g., $ delimiter).
        
        Args:
            data (bytes): Incoming data buffer.
        
        Returns:
            str: Detected protocol ('SEUIC' or 'R2000').
        """
        if data.startswith(b'{') or data.startswith(b'['):
            return "SEUIC"
        elif data.startswith(b'$'):
            return "R2000"
        return "UNKNOWN"