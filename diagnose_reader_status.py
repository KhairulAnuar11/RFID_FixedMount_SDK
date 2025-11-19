#!/usr/bin/env python3
"""
SeUIC Reader Diagnostic Tool
Checks reader status, configuration, and capabilities
"""

import socket
import time
import sys

def send_command(sock, command_bytes, description):
    """Send command and get response"""
    print(f"\n[CMD] {description}")
    print(f"  Sending: {command_bytes.hex().upper()}")
    
    sock.send(command_bytes)
    time.sleep(0.5)
    
    try:
        response = sock.recv(4096)
        if response:
            print(f"  Response ({len(response)} bytes): {response[:200]}")
            return response
        else:
            print(f"  Response: (empty)")
            return None
    except socket.timeout:
        print(f"  Response: TIMEOUT")
        return None

def main():
    """Main diagnostic routine"""
    print("=" * 70)
    print("SeUIC UF3-S Reader Diagnostic Tool")
    print("=" * 70)
    
    # Connect to reader
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        
        print("\n[CONNECTING] to 192.168.1.100:8088...")
        sock.connect(("192.168.1.100", 8088))
        print("[OK] Connected!")
        
        # Try various commands to understand reader capabilities
        
        # 1. Get version/status
        print("\n" + "=" * 70)
        print("DIAGNOSTIC COMMANDS")
        print("=" * 70)
        
        # Get firmware version
        cmd_version = b'\xa0\x03\x01\x00\x02\x0d'
        send_command(sock, cmd_version, "GET_VERSION")
        
        # Try to get reader status (common command format)
        cmd_status = b'\xa0\x02\x00\xf3\x0d'
        send_command(sock, cmd_status, "GET_STATUS")
        
        # Get antenna configuration
        cmd_antenna = b'\xa0\x05\x07\xff\xfd\x0d'
        send_command(sock, cmd_antenna, "SET_ANTENNA_MASK (all 8)")
        
        # Get power setting
        cmd_power = b'\xa0\x05\x07\x1e\xcc\x0d'
        send_command(sock, cmd_power, "SET_POWER (30 dBm)")
        
        # Start inventory with query for response
        cmd_start = b'\xa0\x05\x01\xff\xfb\x0d'
        send_command(sock, cmd_start, "START_INVENTORY (all antennas)")
        
        # Listen for any unsolicited data
        print("\n" + "=" * 70)
        print("LISTENING FOR UNSOLICITED TAG DATA (5 seconds)")
        print("=" * 70)
        
        sock.settimeout(1)
        start_time = time.time()
        tag_count = 0
        
        while time.time() - start_time < 5:
            try:
                data = sock.recv(4096)
                if data:
                    tag_count += 1
                    print(f"\n[TAG {tag_count}] Received {len(data)} bytes:")
                    print(f"  Hex: {data.hex().upper()}")
                    try:
                        print(f"  ASCII: {data.decode('ascii', errors='replace')}")
                    except:
                        pass
            except socket.timeout:
                pass
        
        print(f"\n[RESULT] Received {tag_count} tag frame(s)")
        
        # Stop inventory
        cmd_stop = b'\xa0\x04\x00\xf4\x0d'
        send_command(sock, cmd_stop, "STOP_INVENTORY")
        
        sock.close()
        
    except Exception as e:
        print(f"[ERROR] {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
