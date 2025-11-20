**Decoding Layer**

- **Purpose**: Add new decoders under `src/decoding` and wire them into the `MultiProtocolHandler`.

- **How to add a new decoder**:
  - Create a new module `src/decoding/your_decoder.py` implementing a `decode(buffer: bytes)` function that returns a tuple `(messages, consumed)` where `messages` is a list of parsed dicts (or a single dict in a list) and `consumed` is the number of bytes consumed from the buffer.
  - Update `src/decoding/protocol_detector.py` to return a new protocol name for your message format.
  - Import and use the decoder in `src/decoding/multi_protocol_handler.py` and handle the returned messages similarly to existing decoders.

- **Notes**:
  - Decoders should be resilient: return `(None, 0)` when the buffer doesn't contain a complete message yet.
  - Keep decoding logic non-blocking and avoid long-running operations inside `decode()`.
  - Use the `EPCRecord` dataclass from `src/decoding/models.py` to produce unified records for downstream consumers.
