# r2000_decoder.py

class R2000Decoder:
    @staticmethod
    def decode(buffer: bytes):
        """
        Decode a simple R2000-like frame from the buffer.

        This implementation expects ASCII frames that start with `$` and end with `\n`.
        Example: b'$EPC:E200001 RSSI:-50 ANT:1\n'

        Returns a tuple (record_dict, consumed_bytes) where consumed_bytes is how
        many bytes from the buffer were consumed.
        """
        if not buffer:
            return None, 0

        if not buffer.startswith(b'$'):
            return None, 0

        # look for newline terminator
        nl = buffer.find(b'\n')
        if nl == -1:
            # incomplete frame
            return None, 0

        frame = buffer[1:nl].decode('utf-8', errors='ignore').strip()
        parts = frame.split()
        data = {}
        for part in parts:
            if part.startswith('EPC:'):
                data['epc'] = part.partition('EPC:')[2]
            elif part.startswith('RSSI:'):
                try:
                    data['rssi'] = float(part.partition('RSSI:')[2])
                except ValueError:
                    data['rssi'] = None
            elif part.startswith('ANT:'):
                try:
                    data['antenna'] = int(part.partition('ANT:')[2])
                except ValueError:
                    data['antenna'] = None

        # default fields
        data.setdefault('reader_id', 'R2000')

        consumed = nl + 1
        return data, consumed