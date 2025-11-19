"""
Big-Endian Word-based EPC Conversion Utilities
For SeUIC UF3-S RFID Reader (Section 8.2.1 - Big-Endian Format)

According to SeUIC manual:
- "the high word of each word is in front, and the high byte of each word is in front"
- EPCs are transmitted/received in big-endian 2-byte word chunks
- When converting bytes to hex string: group into 2-byte words, reverse within each word
- When converting hex string to bytes: group into 2-char pairs, reverse pairs into words

Example:
- Hex string: "CCE4217ABCDD48"  (typical EPC)
- Grouped in pairs: CC E4 21 7A BC DD 48
- Since odd length, interpret as words: CC E4 | 21 7A | BC DD | 48 (with padding if needed)
- Big-endian reception: bytes arrive as [CC, E4, 21, 7A, BC, DD, 48]
- Convert to hex: "CCE4217ABCDD48"
"""

from typing import Tuple


def bytes_to_epc_hex(data: bytes, pad_to_even: bool = True) -> str:
    """
    Convert raw bytes received from SeUIC reader to EPC hex string.
    
    Handles big-endian word-based format:
    - Bytes are already in big-endian word order from the reader
    - Simply convert to uppercase hex string
    
    Args:
        data: Raw bytes from reader (big-endian word format)
        pad_to_even: If True and length is odd, pad with leading zero
    
    Returns:
        Uppercase hex string (e.g., "CCE4217ABCDD48")
    
    Example:
        >>> bytes_to_epc_hex(b'\\xCC\\xE4\\x21\\x7A\\xBC\\xDD\\x48')
        'CCE4217ABCDD48'
    """
    hex_str = data.hex().upper()
    
    # If odd length and padding requested, prepend '0'
    if pad_to_even and len(hex_str) % 2 == 1:
        hex_str = '0' + hex_str
    
    return hex_str


def epc_hex_to_bytes(hex_string: str) -> bytes:
    """
    Convert EPC hex string to raw bytes for sending commands to SeUIC reader.
    
    Handles big-endian word-based format:
    - Groups hex string into 2-byte words
    - No byte reversal needed within words (already big-endian from reader perspective)
    - Simply convert hex string directly to bytes
    
    Args:
        hex_string: Hex string (e.g., "CCE4217ABCDD48")
    
    Returns:
        Raw bytes in big-endian format
    
    Raises:
        ValueError: If hex_string has invalid format
    
    Example:
        >>> epc_hex_to_bytes('CCE4217ABCDD48')
        b'\\xCC\\xE4\\x21\\x7A\\xBC\\xDD\\x48'
    """
    # Remove whitespace and validate
    hex_string = hex_string.strip().upper()
    
    # Check valid hex characters
    if not all(c in '0123456789ABCDEF' for c in hex_string):
        raise ValueError(f"Invalid hex string: {hex_string}")
    
    # Odd-length strings get padded with leading zero
    if len(hex_string) % 2 == 1:
        hex_string = '0' + hex_string
    
    return bytes.fromhex(hex_string)


def validate_epc_format(epc_hex: str, verbose: bool = False) -> Tuple[bool, str]:
    """
    Validate EPC hex string format.
    
    Args:
        epc_hex: Hex string to validate
        verbose: If True, return detailed message
    
    Returns:
        Tuple of (is_valid, message)
    """
    epc_hex = epc_hex.strip().upper()
    
    # Check characters
    if not all(c in '0123456789ABCDEF' for c in epc_hex):
        msg = f"Invalid characters in EPC: {epc_hex}"
        return False, msg
    
    # Typical EPC lengths: 12, 14, 16, 24 bytes (24, 28, 32, 48 hex chars)
    valid_lengths = (24, 28, 32, 48, 96)  # Common EPC lengths in hex chars
    if len(epc_hex) not in valid_lengths:
        msg = f"Unusual EPC length {len(epc_hex)} hex chars (typical: {valid_lengths})"
        return True, msg if verbose else (False, msg)  # Warn but don't fail
    
    return True, "Valid EPC format"


def epc_bytes_to_words(data: bytes) -> list:
    """
    Split EPC bytes into 2-byte big-endian words.
    
    For display/analysis purposes.
    
    Args:
        data: Raw EPC bytes
    
    Returns:
        List of (word_index, high_byte, low_byte, word_hex)
    
    Example:
        >>> epc_bytes_to_words(b'\\xCC\\xE4\\x21\\x7A')
        [(0, 0xCC, 0xE4, 'CCE4'), (1, 0x21, 0x7A, '217A')]
    """
    words = []
    for i in range(0, len(data), 2):
        if i + 1 < len(data):
            high = data[i]
            low = data[i + 1]
            word_hex = f"{high:02X}{low:02X}"
            words.append((i // 2, high, low, word_hex))
        elif i < len(data):
            # Odd byte at end
            high = data[i]
            word_hex = f"{high:02X}"
            words.append((i // 2, high, None, word_hex))
    
    return words


def debug_epc_conversion(hex_string: str) -> None:
    """
    Debug helper to show EPC conversion steps.
    
    Args:
        hex_string: Input EPC hex string
    """
    print(f"\n[EPC DEBUG] Input hex string: {hex_string}")
    
    try:
        # Validate
        is_valid, msg = validate_epc_format(hex_string, verbose=True)
        print(f"[EPC DEBUG] Validation: {msg}")
        
        # Convert to bytes
        data = epc_hex_to_bytes(hex_string)
        print(f"[EPC DEBUG] Converted to bytes: {data.hex().upper()}")
        print(f"[EPC DEBUG] Byte length: {len(data)}")
        
        # Show as words
        words = epc_bytes_to_words(data)
        print(f"[EPC DEBUG] Words breakdown:")
        for word_idx, high, low, word_hex in words:
            if low is not None:
                print(f"  Word {word_idx}: {word_hex} (high=0x{high:02X}, low=0x{low:02X})")
            else:
                print(f"  Word {word_idx}: {word_hex} (single byte)")
        
        # Convert back to hex
        back_to_hex = bytes_to_epc_hex(data)
        print(f"[EPC DEBUG] Converted back to hex: {back_to_hex}")
        
        # Verify round-trip
        normalized_input = hex_string.strip().upper()
        if len(normalized_input) % 2 == 1:
            normalized_input = '0' + normalized_input
        
        matches = back_to_hex == normalized_input
        print(f"[EPC DEBUG] Round-trip match: {matches}")
        
    except Exception as e:
        print(f"[EPC DEBUG] Error: {e}")


if __name__ == "__main__":
    # Test cases
    test_epcs = [
        "CCE4217ABCDD48",
        "E28011700000020123456789",
        "ABC123DEF456",
    ]
    
    for epc in test_epcs:
        debug_epc_conversion(epc)
        print()
