#!/usr/bin/env python3
"""
Test Query-Based Tag Reading
The reader stores tags and we need to query/retrieve them
"""

import socket
import time

READER_IP = "192.168.1.100"
READER_PORT = 8088

def test_command(sock, cmd_hex, description):
    """Send command and show response"""
    print(f"\n{'='*80}")
    print(f"Testing: {description}")
    print(f"Command: {cmd_hex}")
    print(f"{'='*80}")
    
    try:
        cmd = bytes.fromhex(cmd_hex)
        sock.send(cmd)
        print(f"✓ Sent: {cmd.hex()}")
        time.sleep(0.5)
        
        # Try to receive response
        responses = []
        start = time.time()
        while time.time() - start < 2:
            try:
                data = sock.recv(4096)
                if data:
                    responses.append(data)
            except socket.timeout:
                break
        
        if responses:
            for i, data in enumerate(responses, 1):
                print(f"\nResponse #{i} ({len(data)} bytes):")
                print(f"  HEX: {data.hex()}")
                try:
                    ascii_str = data.decode('utf-8', errors='replace')
                    print(f"  ASCII: {ascii_str}")
                except:
                    print(f"  ASCII: [binary data]")
                
                # Check for EPC
                if b'BBF9416ABCDD35' in data.upper() or 'BBF9416ABCDD35' in data.hex().upper():
                    print(f"  🎯 TAG FOUND!")
                    return True
        else:
            print("  No response")
            
    except Exception as e:
        print(f"  ❌ Error: {e}")
    
    return False

def main():
    print("="*80)
    print("QUERY-BASED TAG READING TEST")
    print("="*80)
    print()
    print("This reader appears to use QUERY mode, not AUTO-REPORT mode.")
    print("We need to ASK the reader for tags, it won't send automatically.")
    print()
    print(">>> HOLD YOUR TAG (BBF9416ABCDD35) NEAR ANTENNA NOW <<<")
    print()
    input("Press ENTER when tag is near antenna...")
    print()
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1.0)
    
    try:
        print(f"Connecting to {READER_IP}:{READER_PORT}...")
        sock.connect((READER_IP, READER_PORT))
        print("✅ Connected!")
        print()
        
        # Set maximum power first
        print("Setting maximum RF power (33 dBm)...")
        test_command(sock, "a005072121270d", "Set Power to 33 dBm")
        time.sleep(1)
        
        # Start inventory
        print("\nStarting inventory...")
        test_command(sock, "a00501fffb0d", "Start Inventory (All Antennas)")
        time.sleep(2)
        
        # Now test various query commands
        commands = [
            ("a00402000d", "Query/Get Tags - Method 1"),
            ("a00403000d", "Query/Get Tags - Method 2"),
            ("a00502000d", "Query/Get Tags - Method 3"),
            ("a00503000d", "Read Tag Buffer - Method 1"),
            ("a00504000d", "Read Tag Buffer - Method 2"),
            ("a00601000d", "Get Inventory Result - Method 1"),
            ("a00602000d", "Get Inventory Result - Method 2"),
            ("a00701000d", "Read EPC - Method 1"),
            ("a00702000d", "Read EPC - Method 2"),
            ("a00301020d", "Get Tag Count"),
            ("a00401ff0d", "Read All Tags"),
        ]
        
        print("\n" + "="*80)
        print("TESTING QUERY COMMANDS")
        print("="*80)
        print("Trying different commands to retrieve tags from reader...")
        print()
        
        found_working_command = None
        
        for cmd_hex, desc in commands:
            if test_command(sock, cmd_hex, desc):
                found_working_command = (cmd_hex, desc)
                print(f"\n✅ SUCCESS! This command retrieves tags: {desc}")
                break
            time.sleep(0.5)
        
        # Stop inventory
        print("\n\nStopping inventory...")
        test_command(sock, "a00400040d", "Stop Inventory")
        
        # Summary
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)
        
        if found_working_command:
            cmd, desc = found_working_command
            print(f"\n✅ FOUND WORKING COMMAND!")
            print(f"   Command: {cmd}")
            print(f"   Description: {desc}")
            print()
            print("Next steps:")
            print(f"  1. Update SDK to poll this command periodically")
            print(f"  2. Parse the response to extract tag data")
            print()
        else:
            print("\n❌ NO QUERY COMMAND FOUND")
            print()
            print("This means:")
            print("  1. Tag is NOT being detected by reader, OR")
            print("  2. Reader uses a different query protocol, OR")
            print("  3. Need to check reader manual for correct query command")
            print()
            print("Please provide:")
            print("  - Reader manual/documentation")
            print("  - Reader model and firmware version")
            print("  - Test with official SEUIC software to verify tag detection")
            print()
        
    except ConnectionRefusedError:
        print("❌ Connection refused")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        sock.close()
        print("\n✅ Disconnected")

if __name__ == "__main__":
    print("\n🔍 QUERY-BASED TAG READING TEST")
    print()
    print("Many RFID readers use QUERY mode:")
    print("  - Reader detects and STORES tags internally")
    print("  - We must QUERY/ASK to retrieve the stored tags")
    print("  - Tags are NOT automatically sent")
    print()
    print("This test will try different query commands to find")
    print("which command retrieves your tag from the reader.")
    print()
    main()
