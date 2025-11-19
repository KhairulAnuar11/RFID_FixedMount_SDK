#!/usr/bin/env python3
"""
Direct Tag Detection Diagnosis
Tests reader responses and identifies why tags aren't appearing
"""

import socket
import time
import sys

READER_IP = "192.168.1.100"
READER_PORT = 8088

def hex_to_ascii(hex_bytes):
    """Convert hex bytes to ASCII with hex fallback"""
    try:
        return hex_bytes.decode('utf-8', errors='replace')
    except:
        return "[binary data]"

def main():
    print("=" * 80)
    print("TAG DETECTION DIAGNOSIS")
    print("=" * 80)
    print()
    print(f"Connecting to reader: {READER_IP}:{READER_PORT}")
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1.0)
    
    try:
        sock.connect((READER_IP, READER_PORT))
        print("✅ Connected!")
        print()
        
        # Test 1: Get reader info/version
        print("=" * 80)
        print("TEST 1: Get Reader Version")
        print("=" * 80)
        version_cmd = bytes.fromhex("a00301000d")
        sock.send(version_cmd)
        print(f"Sent: {version_cmd.hex()}")
        time.sleep(0.5)
        
        try:
            data = sock.recv(4096)
            print(f"Response ({len(data)} bytes):")
            print(f"  HEX: {data.hex()}")
            print(f"  ASCII: {hex_to_ascii(data)}")
        except socket.timeout:
            print("  No response")
        print()
        
        # Test 2: Set power to maximum
        print("=" * 80)
        print("TEST 2: Set RF Power to 33 dBm (maximum)")
        print("=" * 80)
        power_cmd = bytes.fromhex("a005072121270d")
        sock.send(power_cmd)
        print(f"Sent: {power_cmd.hex()}")
        time.sleep(0.5)
        
        try:
            data = sock.recv(4096)
            print(f"Response ({len(data)} bytes):")
            print(f"  HEX: {data.hex()}")
            print(f"  ASCII: {hex_to_ascii(data)}")
        except socket.timeout:
            print("  No response")
        print()
        
        # Test 3: Start inventory and monitor for 60 seconds
        print("=" * 80)
        print("TEST 3: Start Inventory and Monitor for 60 Seconds")
        print("=" * 80)
        print(">>> HOLD YOUR TAG (BBF9416ABCDD35) NEAR ANTENNA NOW <<<")
        print()
        
        # Start inventory - all antennas
        inventory_cmd = bytes.fromhex("a00501fffb0d")
        sock.send(inventory_cmd)
        print(f"Sent: {inventory_cmd.hex()}")
        print()
        print("Monitoring reader responses...")
        print("(This will capture EVERYTHING the reader sends)")
        print()
        
        start_time = time.time()
        response_count = 0
        tag_data_found = False
        
        while time.time() - start_time < 60:
            try:
                data = sock.recv(4096)
                if data:
                    response_count += 1
                    elapsed = int(time.time() - start_time)
                    
                    print(f"\n[{elapsed}s] RESPONSE #{response_count} ({len(data)} bytes)")
                    print("-" * 80)
                    
                    # Show HEX
                    hex_str = data.hex()
                    print(f"HEX: {hex_str}")
                    
                    # Show ASCII
                    ascii_str = hex_to_ascii(data)
                    print(f"ASCII: {ascii_str}")
                    
                    # Check for tag EPC patterns
                    data_upper = data.upper()
                    hex_upper = hex_str.upper()
                    
                    # Check if this contains our tag EPC
                    if b'BBF9416ABCDD35' in data_upper or 'BBF9416ABCDD35' in hex_upper:
                        print("\n🎯 YOUR TAG EPC FOUND IN THIS RESPONSE!")
                        tag_data_found = True
                    
                    # Check for any hex patterns that look like EPCs (12-24 hex chars)
                    if b'epc' in data.lower() or b'EPC' in data:
                        print("⭐ CONTAINS 'EPC' FIELD")
                    
                    # Check if it's a status response or tag data
                    if b'Success' in data or b'success' in data:
                        print("ℹ️  Status Response (Success)")
                    elif b'code' in data:
                        print("ℹ️  JSON Response with 'code' field")
                    elif data[0:1] == b'\xa0':
                        print("ℹ️  Binary Protocol Frame (starts with A0)")
                    
                    print("-" * 80)
                    
            except socket.timeout:
                # No data yet, show progress
                elapsed = int(time.time() - start_time)
                remaining = 60 - elapsed
                print(f"\r⏱️  {elapsed}s elapsed, {remaining}s remaining (responses: {response_count})", end="", flush=True)
            except Exception as e:
                print(f"\n❌ Error: {e}")
                break
        
        print("\n")
        
        # Stop inventory
        print("Stopping inventory...")
        stop_cmd = bytes.fromhex("a00400040d")
        sock.send(stop_cmd)
        time.sleep(0.5)
        
        # Final summary
        print("\n" + "=" * 80)
        print("DIAGNOSIS SUMMARY")
        print("=" * 80)
        print(f"Total responses received: {response_count}")
        print(f"Tag data found: {'✅ YES' if tag_data_found else '❌ NO'}")
        print()
        
        if response_count == 0:
            print("❌ NO DATA RECEIVED FROM READER")
            print()
            print("Possible causes:")
            print("  1. Reader not actually scanning (check reader LEDs)")
            print("  2. Reader in wrong mode (check web interface)")
            print("  3. Network issue (check firewall)")
            print()
        elif not tag_data_found and response_count > 0:
            print("⚠️  READER IS RESPONDING BUT NOT SENDING TAG DATA")
            print()
            print("The reader only sent status responses (Success messages).")
            print("This means:")
            print("  1. Reader is NOT detecting the tag, OR")
            print("  2. Reader is configured to NOT auto-send tag data, OR")
            print("  3. Tag frequency doesn't match reader frequency")
            print()
            print("Next steps:")
            print("  ✓ Check if tag is actually near antenna (< 30cm)")
            print("  ✓ Check reader web interface settings:")
            print("    - Auto-report: Enabled")
            print("    - Output mode: TCP/IP")
            print("    - Frequency: 920-925 MHz (Malaysia)")
            print("  ✓ Test with official SEUIC software")
            print("  ✓ Try a different tag to verify reader is working")
            print()
        elif tag_data_found:
            print("✅ TAG DATA WAS FOUND IN READER RESPONSES!")
            print()
            print("The reader IS detecting your tag. Check the response format above.")
            print("We need to update the SDK parser to handle this exact format.")
            print()
        
    except ConnectionRefusedError:
        print("❌ Connection refused - reader not responding")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        sock.close()
        print("\n✅ Disconnected")

if __name__ == "__main__":
    print()
    print("🔍 TAG DETECTION DIAGNOSIS TOOL")
    print()
    print("This will:")
    print("  1. Connect to reader")
    print("  2. Set maximum RF power")
    print("  3. Start inventory")
    print("  4. Monitor ALL reader responses for 60 seconds")
    print("  5. Identify if/how tags are being sent")
    print()
    print("Make sure:")
    print("  ✓ Tag (BBF9416ABCDD35) is ready")
    print("  ✓ Antenna connected to Channel 1")
    print("  ✓ Reader powered on")
    print()
    input("Press ENTER to start diagnosis...")
    print()
    
    main()
