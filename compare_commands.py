#!/usr/bin/env python3
"""
Command Comparison Test
Shows what the SDK generates vs what the diagnostic uses
"""

# Working command from diagnostic tool
diagnostic_cmd = b'\xa0\x05\x01\xff\xfb\x0d'

print("=" * 70)
print("COMMAND COMPARISON")
print("=" * 70)

print("\n[1] DIAGNOSTIC TOOL (WORKS - LED BLINKS)")
print(f"    Command: {diagnostic_cmd.hex().upper()}")
print(f"    Bytes breakdown:")
print(f"      0xA0 = Frame header")
print(f"      0x05 = Length")
print(f"      0x01 = Command (START_INVENTORY)")
print(f"      0xFF = Antenna mask (all antennas)")
print(f"      0xFB = Checksum")
print(f"      0x0D = Frame end")

# Verify checksum
header = 0xA0
length = 0x05
cmd = 0x01
antenna = 0xFF

# Calculate XOR checksum (based on SEUIC protocol)
# CRC = Length XOR CMD XOR Antenna
crc_calc = length ^ cmd ^ antenna
print(f"\n    CRC Calculation (XOR method):")
print(f"      0x05 ^ 0x01 ^ 0xFF = 0x{crc_calc:02X}")
print(f"      Expected: 0xFB")
print(f"      Match: {crc_calc == 0xFB}")

# Now simulate SDK generation
print("\n[2] SDK PROTOCOL GENERATION (CHECK IF IT MATCHES)")

# Simulate what seuic_protocol.py does
cmd_data = bytes([0xA0, 0x05, 0x01, 0xFF])
print(f"    cmd_data = {cmd_data.hex().upper()}")

# Calculate CRC on cmd_data[1:] (which is 0x05, 0x01, 0xFF)
data_for_crc = cmd_data[1:]
print(f"    data_for_crc = {data_for_crc.hex().upper()}")

crc = 0
for byte in data_for_crc:
    crc ^= byte
print(f"    CRC calculation:")
for i, byte in enumerate(data_for_crc):
    print(f"      Step {i+1}: crc ^= 0x{byte:02X}")

print(f"    Final CRC: 0x{crc:02X}")

sdk_cmd = cmd_data + bytes([crc, 0x0D])
print(f"\n    SDK command: {sdk_cmd.hex().upper()}")

print(f"\n[3] COMPARISON")
print(f"    Diagnostic: {diagnostic_cmd.hex().upper()}")
print(f"    SDK:        {sdk_cmd.hex().upper()}")
print(f"    Match: {diagnostic_cmd == sdk_cmd}")

if diagnostic_cmd == sdk_cmd:
    print("\n[OK] Commands are IDENTICAL - SDK should work!")
else:
    print("\n[ERROR] Commands are DIFFERENT!")
    print(f"    Position differences:")
    for i, (d, s) in enumerate(zip(diagnostic_cmd, sdk_cmd)):
        if d != s:
            print(f"      Byte {i}: diagnostic=0x{d:02X}, sdk=0x{s:02X}")
