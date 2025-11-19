#!/usr/bin/env python3
"""
Raw Reader Data Debug - Capture everything from reader
"""

import sys
import time
import socket

READER_IP = "192.168.1.100"
READER_PORT = 8088

def main():
    print("=" * 70)
    print("RAW READER DATA CAPTURE")
    print("=" * 70)
    print(f"Connecting to {READER_IP}:{READER_PORT}...")
    print()
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2.0)
    
    try:
        sock.connect((READER_IP, READER_PORT))
        print("✅ Connected!")
        print()
        
        # Send start inventory command
        print("📤 Sending START INVENTORY command...")
        cmd = bytes.fromhex("a00501fffb0d")
        sock.send(cmd)
        print(f"   Sent: {cmd.hex()}")
        print()
        
        print("=" * 70)
        print("LISTENING FOR DATA (30 seconds)")
        print("Hold your tag (EPC: BBF9416ABCDD35) near the antenna...")
        print("=" * 70)
        print()
        
        start_time = time.time()
        data_count = 0
        
        while time.time() - start_time < 30:
            try:
                data = sock.recv(4096)
                if data:
                    data_count += 1
                    print(f"\n📡 DATA PACKET #{data_count} ({len(data)} bytes)")
                    print("-" * 70)
                    
                    # Hex
                    print("HEX:")
                    hex_str = data.hex()
                    for i in range(0, len(hex_str), 64):
                        print(f"  {hex_str[i:i+64]}")
                    
                    # ASCII
                    print("\nASCII:")
                    try:
                        ascii_str = data.decode('utf-8', errors='replace')
                        print(f"  {ascii_str}")
                    except:
                        print("  (not valid ASCII)")
                    
                    # Check for EPC patterns
                    if b'epc' in data.lower() or b'EPC' in data:
                        print("\n⭐ POSSIBLE TAG DATA DETECTED!")
                    
                    if b'BBF9416ABCDD35' in data.upper():
                        print("\n🎯 YOUR TAG EPC FOUND IN DATA!")
                    
                    print("-" * 70)
                    
            except socket.timeout:
                # No data, continue
                remaining = int(30 - (time.time() - start_time))
                print(f"\r⏱️  Time remaining: {remaining}s (packets: {data_count})  ", end="", flush=True)
            except Exception as e:
                print(f"\n❌ Error receiving: {e}")
                break
        
        print("\n\n" + "=" * 70)
        print("CAPTURE COMPLETE")
        print("=" * 70)
        print(f"Total packets received: {data_count}")
        
        if data_count == 0:
            print("\n⚠️  NO DATA RECEIVED FROM READER")
            print("\nPossible issues:")
            print("  1. Reader not actually scanning")
            print("  2. Reader in wrong mode/configuration")
            print("  3. Tag not in range or not compatible frequency")
            print("  4. Reader needs different commands")
        
        # Send stop inventory
        print("\n📤 Sending STOP INVENTORY command...")
        cmd = bytes.fromhex("a00400040d")
        sock.send(cmd)
        
    except ConnectionRefusedError:
        print("❌ Connection refused - reader not available")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        sock.close()
        print("\n✅ Disconnected")

if __name__ == "__main__":
    print("\n🔍 Raw Reader Data Capture Tool")
    print("\nThis will capture ALL data from the reader for 30 seconds.")
    print("Hold your tag near the antenna during this time.")
    print()
    input("Press ENTER to start...")
    print()
    main()
