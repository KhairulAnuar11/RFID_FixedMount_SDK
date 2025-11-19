#!/usr/bin/env python3
"""
Test script for verifying big-endian EPC format handling per SeUIC UF3-S manual Section 8.2.1

This script demonstrates:
1. Big-endian byte-to-hex EPC conversions (as received from reader)
2. Big-endian hex-to-bytes conversions (for sending to reader)
3. Integration with the SEUIC protocol parser
4. Real-world tag data parsing with correct big-endian format

Per SeUIC Manual Section 8.2.1:
"High word of each word is in front, and the high byte of each word is in front"
This means: MSB of each 2-byte word comes first (big-endian/network byte order)

Usage:
    python test_epc_bigendian.py              # Run all tests
    python test_epc_bigendian.py --verbose    # Detailed output
"""

import sys
import os
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from protocols.epc_utils import (
    bytes_to_epc_hex,
    epc_hex_to_bytes,
    epc_bytes_to_words,
    validate_epc_format,
    debug_epc_conversion
)


def test_bytes_to_epc_hex():
    """Test conversion of bytes (from reader) to hex string"""
    print("\n" + "="*70)
    print("TEST 1: Big-Endian Bytes → Hex String (Reader RX)")
    print("="*70)
    
    test_cases = [
        (bytes([0xCC, 0xE4, 0x21, 0x7A, 0xBC, 0xDD, 0x48]), "CCE4217ABCDD48"),
        (bytes([0xE2, 0x80, 0x11, 0x70, 0x00, 0x00, 0x02, 0x01, 0x23, 0x45, 0x67, 0x89]),
         "E28011700000020123456789"),
        (bytes([0xAB, 0xCD, 0xEF]), "ABCDEF"),
        (bytes([0x00, 0x01, 0x00, 0x02]), "00010002"),
    ]
    
    passed = 0
    for epc_bytes, expected_hex in test_cases:
        result = bytes_to_epc_hex(epc_bytes)
        status = "✓ PASS" if result == expected_hex else "✗ FAIL"
        print(f"\n  {status}")
        print(f"    Input bytes:  {epc_bytes.hex().upper()} ({epc_bytes})")
        print(f"    Expected:     {expected_hex}")
        print(f"    Got:          {result}")
        if result == expected_hex:
            passed += 1
        else:
            print(f"    ERROR: Mismatch!")
    
    print(f"\n  Result: {passed}/{len(test_cases)} tests passed")
    return passed == len(test_cases)


def test_epc_hex_to_bytes():
    """Test conversion of hex string to bytes (for sending to reader)"""
    print("\n" + "="*70)
    print("TEST 2: Big-Endian Hex String → Bytes (Reader TX)")
    print("="*70)
    
    test_cases = [
        ("CCE4217ABCDD48", bytes([0xCC, 0xE4, 0x21, 0x7A, 0xBC, 0xDD, 0x48])),
        ("E28011700000020123456789", bytes([0xE2, 0x80, 0x11, 0x70, 0x00, 0x00, 0x02, 0x01, 0x23, 0x45, 0x67, 0x89])),
        ("ABCDEF", bytes([0xAB, 0xCD, 0xEF])),
        ("00010002", bytes([0x00, 0x01, 0x00, 0x02])),
    ]
    
    passed = 0
    for hex_str, expected_bytes in test_cases:
        result = epc_hex_to_bytes(hex_str)
        status = "✓ PASS" if result == expected_bytes else "✗ FAIL"
        print(f"\n  {status}")
        print(f"    Input hex:    {hex_str}")
        print(f"    Expected:     {expected_bytes.hex().upper()}")
        print(f"    Got:          {result.hex().upper()}")
        if result == expected_bytes:
            passed += 1
        else:
            print(f"    ERROR: Mismatch!")
    
    print(f"\n  Result: {passed}/{len(test_cases)} tests passed")
    return passed == len(test_cases)


def test_roundtrip_conversion():
    """Test round-trip conversion: hex → bytes → hex"""
    print("\n" + "="*70)
    print("TEST 3: Round-Trip Conversion (Hex → Bytes → Hex)")
    print("="*70)
    
    test_cases = [
        "CCE4217ABCDD48",
        "E28011700000020123456789",
        "ABCDEF",
        "00010002",
        "0102030405060708090A0B0C",
    ]
    
    passed = 0
    for original_hex in test_cases:
        # Convert hex to bytes
        epc_bytes = epc_hex_to_bytes(original_hex)
        
        # Convert bytes back to hex
        result_hex = bytes_to_epc_hex(epc_bytes)
        
        status = "✓ PASS" if result_hex == original_hex else "✗ FAIL"
        print(f"\n  {status}")
        print(f"    Original:     {original_hex}")
        print(f"    Hex → Bytes:  {epc_bytes.hex().upper()}")
        print(f"    Bytes → Hex:  {result_hex}")
        
        if result_hex == original_hex:
            passed += 1
        else:
            print(f"    ERROR: Round-trip failed!")
    
    print(f"\n  Result: {passed}/{len(test_cases)} tests passed")
    return passed == len(test_cases)


def test_epc_word_breakdown():
    """Test EPC word breakdown to show 2-byte word structure"""
    print("\n" + "="*70)
    print("TEST 4: EPC Word Breakdown (2-Byte Words per Manual Section 8.2.1)")
    print("="*70)
    
    test_cases = [
        bytes([0xCC, 0xE4, 0x21, 0x7A, 0xBC, 0xDD, 0x48]),
        bytes([0xE2, 0x80, 0x11, 0x70, 0x00, 0x00]),
        bytes([0xAB, 0xCD, 0xEF]),
    ]
    
    for epc_bytes in test_cases:
        print(f"\n  EPC Bytes: {epc_bytes.hex().upper()}")
        words = epc_bytes_to_words(epc_bytes)
        for word in words:
            if len(word) == 4:  # (index, high, low, word_hex)
                idx, high_byte, low_byte, word_hex = word
                if low_byte is not None:
                    print(f"    Word {idx}: 0x{word_hex} (MSB=0x{high_byte:02X}, LSB=0x{low_byte:02X})")
                else:
                    print(f"    Word {idx}: 0x{word_hex} (single byte)")
    
    print(f"\n  Note: Manual states 'high word...high byte in front' = MSB-first big-endian")
    return True


def test_epc_validation():
    """Test EPC format validation"""
    print("\n" + "="*70)
    print("TEST 5: EPC Format Validation")
    print("="*70)
    
    # Note: validate_epc_format() returns warnings for unusual lengths but still validates
    # It only returns False for truly invalid EPCs (non-hex chars)
    test_cases = [
        ("CCE4217ABCDD48", True, "Valid - warns about unusual length 14"),
        ("E28011700000020123456789", True, "Valid - standard 24 hex chars (12 bytes)"),
        ("ABCDEF", True, "Valid - warns about unusual short length 6"),
        ("ABC123DEF", True, "Valid - warns about odd length 9"),
        ("GHIJKL", False, "Invalid - non-hex characters"),
    ]
    
    passed = 0
    for epc_hex, expected_valid, description in test_cases:
        is_valid, message = validate_epc_format(epc_hex, verbose=False)
        status = "✓ PASS" if is_valid == expected_valid else "✗ FAIL"
        print(f"\n  {status}")
        print(f"    Input:        '{epc_hex}' ({description})")
        print(f"    Expected:     {'Valid' if expected_valid else 'Invalid'}")
        print(f"    Got:          {'Valid' if is_valid else 'Invalid'} - {message}")
        
        if is_valid == expected_valid:
            passed += 1
    
    print(f"\n  Result: {passed}/{len(test_cases)} tests passed")
    return passed == len(test_cases)


def test_debug_output():
    """Test detailed debug output for EPC conversion"""
    print("\n" + "="*70)
    print("TEST 6: Debug Output (Conversion Steps)")
    print("="*70)
    
    test_cases = [
        "CCE4217ABCDD48",
        "ABC123",
    ]
    
    for epc_hex in test_cases:
        print(f"\n  Converting: {epc_hex}")
        debug_epc_conversion(epc_hex)
    
    return True


def test_protocol_integration():
    """Test that epc_utils integrates correctly with seuic_protocol"""
    print("\n" + "="*70)
    print("TEST 7: Protocol Integration Check")
    print("="*70)
    
    try:
        from protocols.seuic_protocol import SEUICProtocol
        print("\n  ✓ Successfully imported SEUICProtocol")
        print("  ✓ epc_utils integration ready")
        
        # Check if the protocol handler methods exist
        handler = SEUICProtocol()
        methods = [
            '_extract_tag_from_binary',
            '_parse_binary_frame',
            '_parse_ascii_frame',
            '_parse_json_frame',
        ]
        
        for method_name in methods:
            if hasattr(handler, method_name):
                print(f"  ✓ Method {method_name} exists")
            else:
                print(f"  ✗ Method {method_name} NOT FOUND")
                return False
        
        return True
    except Exception as e:
        print(f"\n  ✗ Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("BIG-ENDIAN EPC HANDLING TEST SUITE")
    print("SeUIC UF3-S Reader Manual Section 8.2.1")
    print("="*70)
    
    tests = [
        ("Bytes to Hex (RX)", test_bytes_to_epc_hex),
        ("Hex to Bytes (TX)", test_epc_hex_to_bytes),
        ("Round-Trip", test_roundtrip_conversion),
        ("Word Breakdown", test_epc_word_breakdown),
        ("Format Validation", test_epc_validation),
        ("Debug Output", test_debug_output),
        ("Protocol Integration", test_protocol_integration),
    ]
    
    results = {}
    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f"\n  ✗ EXCEPTION: {e}")
            import traceback
            traceback.print_exc()
            results[test_name] = False
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {test_name}")
    
    total_passed = sum(1 for r in results.values() if r)
    total_tests = len(results)
    
    print(f"\n  Overall: {total_passed}/{total_tests} test suites passed")
    print("="*70)
    
    return all(results.values())


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
