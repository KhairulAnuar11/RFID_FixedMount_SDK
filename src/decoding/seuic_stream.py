# seuic_stream.py

class SEUICStream:
    def __init__(self):
        self.buffer = b""

    def feed(self, data: bytes):
        """
        Feed data into the SEUIC stream buffer.
        
        Args:
            data (bytes): Incoming data chunk.
        """
        self.buffer += data

    def extract_messages(self):
        """
        Extract complete JSON messages from the buffer.
        
        Returns:
            list: List of complete JSON messages.
        """
        messages = []
        while b'}' in self.buffer:
            end_idx = self.buffer.index(b'}') + 1
            message = self.buffer[:end_idx]
            self.buffer = self.buffer[end_idx:]
            messages.append(message)
        return messages