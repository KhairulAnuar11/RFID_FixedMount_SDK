#!/usr/bin/env python3
"""
Test Different Reader Commands
Try various commands to trigger tag data
"""

import socket
import time

READER_IP = "192.168.1.100"
READER_PORT = 8088

def send_and_receive(sock, command_hex, description, wait_time=2):
    """Send command and capture response"""
    print(f"\n{'='*70}")
    print(f"TEST: {description}")
    print(f"{'='*70}")
    print(f"Command: {command_hex}")
    
    try:
        cmd = bytes.fromhex(command_hex)
        sock.send(cmd)
        print(f"✅ Sent {len(cmd)} bytes")
        
        # Wait and collect responses
        time.sleep(wait_time)
        responses = []
        
        try:
            while True:
                data = sock.recv(4096)
                if data:
                    responses.append(data)
                else:
                    break
        except socket.timeout:
            pass
        
        if responses:
            print(f"\n📡 Received {len(responses)} response(s):")
            for i, resp in enumerate(responses, 1):
                print(f"\n  Response #{i} ({len(resp)} bytes):")
                print(f"    HEX: {resp.hex()}")
                try:
                    ascii_str = resp.decode('utf-8', errors='replace')
                    print(f"    ASCII: {ascii_str}")
                except:
                    print(f"    ASCII: (not valid)")
                
                # Check for tag data
                if b'epc' in resp.lower() or b'BBF9416ABCDD35' in resp.upper():
                    print("    🎯 TAG DATA DETECTED!")
        else:
            print("❌ No response received")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    print("="*70)
    print("READER COMMAND TESTING")
    print("="*70)
    print()
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1.0)
    
    try:
        print(f"Connecting to {READER_IP}:{READER_PORT}...")
        sock.connect((READER_IP, READER_PORT))
        print("✅ Connected!")
        print()
        input("Press ENTER to start testing commands...")
        
        # Test 1: Start inventory (current command)
        send_and_receive(sock, "a00501fffb0d", "Start Inventory (all antennas)")
        
        print("\n\n⏸️  Hold tag near antenna now...")
        time.sleep(3)
        
        # Test 2: Single inventory
        send_and_receive(sock, "a00501010f0d", "Start Inventory (channel 1 only)")
        
        print("\n\n⏸️  Hold tag near antenna...")
        time.sleep(3)
        
        # Test 3: Query tags command (if exists)
        send_and_receive(sock, "a00401000d", "Query/Get Tags Command")
        
        # Test 4: Read single tag
        send_and_receive(sock, "a00301000d", "Read Tag Command")
        
        # Test 5: Inventory with different parameter
        send_and_receive(sock, "a006010101020d", "Inventory Alt Format 1")
        
        # Test 6: Get inventory result
        send_and_receive(sock, "a00402000d", "Get Inventory Result")
        
        # Stop inventory
        print("\n\n📤 Stopping inventory...")
        send_and_receive(sock, "a00400040d", "Stop Inventory")
        
        print("\n\n" + "="*70)
        print("TESTING COMPLETE")
        print("="*70)
        print("\nIf no tag data was found:")
        print("  1. Try using the official SEUIC reader software")
        print("  2. Check if tags appear there")
        print("  3. Capture the commands the software sends")
        print("  4. Check reader web interface at http://192.168.1.100")
        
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
    print("\n🧪 Reader Command Testing Tool")
    print("\nThis will test various commands to try to get tag data.")
    print("Make sure your tag (EPC: BBF9416ABCDD35) is near the antenna.")
    print()
    input("Press ENTER to continue...")
    print()
    main()
