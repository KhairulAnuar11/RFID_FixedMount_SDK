# seuic_decoder.py

import json
from typing import List, Tuple


class SEUICDecoder:
    @staticmethod
    def decode(buffer: bytes) -> Tuple[List[dict], int]:
        """
        Attempt to decode one or more JSON objects from the front of the buffer.

        Args:
            buffer (bytes): Byte buffer which may contain one or more JSON objects.

        Returns:
            (messages, consumed): Tuple where messages is a list of parsed dicts and
            consumed is the number of bytes consumed from the buffer.
        """
        messages: List[dict] = []
        consumed = 0
        s = buffer.lstrip()
        offset = len(buffer) - len(s)

        while True:
            if not s:
                break
            if not (s.startswith(b'{') or s.startswith(b'[')):
                break
            # Find a closing brace - naive approach: find matching '}'
            try:
                # This finds the first '}' and attempts to parse up to that point
                end_idx = None
                depth = 0
                for i, ch in enumerate(s):
                    if ch == 123:  # '{'
                        depth += 1
                    elif ch == 125:  # '}'
                        depth -= 1
                        if depth == 0:
                            end_idx = i
                            break
                if end_idx is None:
                    break

                candidate = s[: end_idx + 1]
                try:
                    obj = json.loads(candidate.decode('utf-8'))
                    messages.append(obj)
                    consumed = offset + end_idx + 1
                    # advance s
                    s = s[end_idx + 1 :].lstrip()
                    offset = len(buffer) - len(s)
                    continue
                except json.JSONDecodeError:
                    # not a complete JSON yet
                    break
            except Exception:
                break

        return messages, consumed