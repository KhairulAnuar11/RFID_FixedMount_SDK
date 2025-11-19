#!/usr/bin/env python3
"""
Test JSON Parser with $ Terminator
"""

import sys
sys.path.insert(0, 'src')

from protocols.seuic_protocol import SEUICProtocol

def test_parser():
    print("Testing SEUIC JSON Parser")
    print("=" * 60)
    print()
    
    protocol = SEUICProtocol(data_format=SEUICProtocol.FORMAT_JSON)
    
    # Test 1: Command response with $ terminator (from actual reader)
    print("Test 1: Command Response with $ terminator")
    test_data = b'{"code":1000,"data":{"param":"Success"},"rtCode":0,"rtMsg":null}$'
    print(f"Input: {test_data.decode('utf-8')}")
    tag = protocol.parse_tag_data(test_data)
    print(f"Result: {tag}")
    print(f"Expected: None (not tag data)")
    print(f"✅ PASS" if tag is None else f"❌ FAIL")
    print()
    
    # Test 2: Tag data in nested response
    print("Test 2: Tag Data in Command Response")
    protocol.buffer = b""  # Reset buffer
    test_data = b'{"code":1000,"data":{"epc":"BBF9416ABCDD35","rssi":-45,"antenna":1},"rtCode":0}$'
    print(f"Input: {test_data.decode('utf-8')}")
    tag = protocol.parse_tag_data(test_data)
    print(f"Result: {tag}")
    print(f"Expected: TagData with EPC BBF9416ABCDD35")
    print(f"✅ PASS" if tag and tag.epc == "BBF9416ABCDD35" else f"❌ FAIL")
    print()
    
    # Test 3: Direct tag data format
    print("Test 3: Direct Tag Data Format")
    protocol.buffer = b""  # Reset buffer
    test_data = b'{"epc":"E28011700000020123456789","rssi":-50,"antenna":2}$'
    print(f"Input: {test_data.decode('utf-8')}")
    tag = protocol.parse_tag_data(test_data)
    print(f"Result: {tag}")
    print(f"Expected: TagData with EPC E28011700000020123456789")
    print(f"✅ PASS" if tag and tag.epc == "E28011700000020123456789" else f"❌ FAIL")
    print()
    
    # Test 4: Multiple responses
    print("Test 4: Multiple Responses")
    protocol.buffer = b""  # Reset buffer
    test_data = b'{"code":1000,"data":{"param":"OK"}}${"epc":"ABC123","rssi":-40,"antenna":1}$'
    print(f"Input: {test_data.decode('utf-8')}")
    
    tag1 = protocol.parse_tag_data(test_data)
    print(f"First parse: {tag1}")
    
    tag2 = protocol.parse_tag_data(b"")
    print(f"Second parse: {tag2}")
    print(f"Expected: None, then TagData with EPC ABC123")
    print(f"✅ PASS" if tag1 is None and tag2 and tag2.epc == "ABC123" else f"❌ FAIL")
    print()
    
    # Test 5: Response without $ terminator
    print("Test 5: Response Without $ Terminator")
    protocol.buffer = b""  # Reset buffer
    test_data = b'{"epc":"NOTERMINATOR","rssi":-55,"antenna":3}'
    print(f"Input: {test_data.decode('utf-8')}")
    tag = protocol.parse_tag_data(test_data)
    print(f"Result: {tag}")
    print(f"Expected: TagData with EPC NOTERMINATOR")
    print(f"✅ PASS" if tag and tag.epc == "NOTERMINATOR" else f"❌ FAIL")
    print()
    
    print("=" * 60)
    print("All tests completed!")

if __name__ == "__main__":
    test_parser()
