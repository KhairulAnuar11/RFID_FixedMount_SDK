#!/usr/bin/env python3
"""
SeUIC Reader - Direct Analysis Tool
Directly connects and logs all data the reader sends for analysis
"""

import socket
import time
import sys
import struct

def hex_dump(data, prefix=""):
    """Pretty print hex and ASCII"""
    hex_str = data.hex().upper()
    # Format as: 00 01 02 03 ... (spaces between bytes)
    hex_formatted = ' '.join([hex_str[i:i+2] for i in range(0, len(hex_str), 2)])
    
    # Try ASCII decoding
    ascii_str = ""
    try:
        ascii_str = data.decode('ascii', errors='replace')
        # Clean up for display
        ascii_str = ''.join(c if 32 <= ord(c) < 127 else '.' for c in ascii_str)
    except:
        ascii_str = "[binary]"
    
    print(f"{prefix}HEX:   {hex_formatted}")
    print(f"{prefix}ASCII: {ascii_str}")

def test_sequence_with_analysis():
    """Test specific command sequence and analyze response"""
    
    print("=" * 80)
    print("SeUIC Reader - Direct Data Analysis")
    print("=" * 80)
    print("\n[1] Connecting to reader at 192.168.1.100:8088...")
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        sock.connect(("192.168.1.100", 8088))
        print("[OK] Connected!\n")
        
        # Test 1: Original START_INVENTORY
        print("=" * 80)
        print("[TEST 1] Original START_INVENTORY Command")
        print("=" * 80)
        
        cmd_start = b'\xa0\x05\x01\xff\xfb\x0d'
        print(f"\nSending: {cmd_start.hex().upper()}")
        print("Interpretation: 0xA0 (header) 0x05 (length) 0x01 (cmd) 0xFF (antennas) 0xFB (checksum) 0x0D (end)")
        
        sock.send(cmd_start)
        time.sleep(0.5)
        
        print("\nListening for 10 seconds...(place tag near antenna)")
        print("-" * 80)
        
        sock.settimeout(1)
        start_time = time.time()
        frame_count = 0
        
        while time.time() - start_time < 10:
            try:
                data = sock.recv(4096)
                if data:
                    frame_count += 1
                    elapsed = time.time() - start_time
                    print(f"\n[FRAME {frame_count} at {elapsed:.1f}s] Received {len(data)} bytes")
                    hex_dump(data, "  ")
                    
                    # Parse as JSON if it looks like JSON
                    if data.startswith(b'{'):
                        try:
                            import json
                            decoded = data.decode('utf-8', errors='replace').rstrip('$')
                            parsed = json.loads(decoded)
                            print(f"  [JSON] code={parsed.get('code')}, data={parsed.get('data')}")
                            if 'epc' in str(parsed).lower():
                                print(f"  >>> EPC DATA FOUND <<<")
                        except Exception as e:
                            print(f"  [JSON parse error: {e}]")
            except socket.timeout:
                pass
        
        print(f"\n[Result] Received {frame_count} frames\n")
        
        # Test 2: Try with extended listening and stopping
        print("=" * 80)
        print("[TEST 2] Extended START_INVENTORY with multiple antennas")
        print("=" * 80)
        
        cmd_start2 = b'\xa0\x06\x05\x01\xff\x01\xf8\x0d'
        print(f"\nSending: {cmd_start2.hex().upper()}")
        print("Note: Extended format (0x06 length)")
        
        sock.send(cmd_start2)
        time.sleep(0.5)
        
        print("\nListening for 10 seconds...(place tag near antenna)")
        print("-" * 80)
        
        sock.settimeout(1)
        start_time = time.time()
        frame_count = 0
        
        while time.time() - start_time < 10:
            try:
                data = sock.recv(4096)
                if data:
                    frame_count += 1
                    elapsed = time.time() - start_time
                    print(f"\n[FRAME {frame_count} at {elapsed:.1f}s] Received {len(data)} bytes")
                    hex_dump(data, "  ")
                    
                    if data.startswith(b'{'):
                        try:
                            import json
                            decoded = data.decode('utf-8', errors='replace').rstrip('$')
                            parsed = json.loads(decoded)
                            print(f"  [JSON] code={parsed.get('code')}")
                            if 'epc' in str(parsed).lower():
                                print(f"  >>> EPC DATA FOUND <<<")
                        except:
                            pass
            except socket.timeout:
                pass
        
        print(f"\n[Result] Received {frame_count} frames\n")
        
        # Stop inventory
        print("=" * 80)
        print("Stopping inventory...")
        print("=" * 80)
        
        cmd_stop = b'\xa0\x04\x00\xf4\x0d'
        print(f"\nSending STOP: {cmd_stop.hex().upper()}")
        sock.send(cmd_stop)
        time.sleep(0.5)
        
        try:
            response = sock.recv(4096)
            if response:
                print(f"Stop response: {len(response)} bytes")
                hex_dump(response, "  ")
        except socket.timeout:
            print("(no response)")
        
        sock.close()
        print("\n[OK] Connection closed\n")
        
        # Analysis
        print("=" * 80)
        print("ANALYSIS")
        print("=" * 80)
        print("\nObservations:")
        print("1. Reader responds with JSON format: {code:1000, data:{param:Success}, ...}")
        print("2. No EPC data has been received yet")
        print("3. Reader may need to be in a specific configuration/mode")
        print("\nPossibilities:")
        print("A. Reader is set to 'query only' mode (doesn't stream tags)")
        print("B. Reader has antenna issue - not detecting tags")
        print("C. Tag is not compatible or too far from antenna")
        print("D. Serial/command format needs adjustment")
        print("\nNext steps:")
        print("1. Check if tag is actually being detected by reader hardware")
        print("2. Try different antenna masks (0x01, 0x02, 0x04, etc.)")
        print("3. Consider checking reader hardware LED indicators")
        
        return 0
        
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(test_sequence_with_analysis())
