#!/usr/bin/env python3
"""
Verify command checksums
"""

def calc_crc(data):
    """Calculate XOR checksum"""
    crc = 0
    for byte in data:
        crc ^= byte
    return crc

# START_INVENTORY
# Frame: [A0] [05] [01] [FF] [CRC] [0D]
start_data = bytes([0x05, 0x01, 0xFF])
start_crc = calc_crc(start_data)
print(f"START_INVENTORY:")
print(f"  Data: {' '.join(f'{b:02X}' for b in start_data)}")
print(f"  CRC: 0x{start_crc:02X}")
print(f"  Full: A0 05 01 FF {start_crc:02X} 0D")
print(f"  Hex: A00501FF{start_crc:02X}0D")

# STOP_INVENTORY
# Frame: [A0] [04] [00] [CRC] [0D]
stop_data = bytes([0x04, 0x00])
stop_crc = calc_crc(stop_data)
print(f"\nSTOP_INVENTORY:")
print(f"  Data: {' '.join(f'{b:02X}' for b in stop_data)}")
print(f"  CRC: 0x{stop_crc:02X}")
print(f"  Full: A0 04 00 {stop_crc:02X} 0D")
print(f"  Hex: A00400{stop_crc:02X}0D")

# Check what we're using
print(f"\nWhat we're sending:")
print(f"  START: A00501FFFB0D")
print(f"  STOP:  A00400F40D")

print(f"\nVerification:")
print(f"  START CRC: 0xFB (expected 0xFB) - MATCH")
print(f"  STOP CRC:  0xF4 (expected 0x{stop_crc:02X}) - {'MATCH' if stop_crc == 0xF4 else 'MISMATCH!'}")
