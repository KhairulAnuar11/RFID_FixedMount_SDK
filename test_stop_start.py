#!/usr/bin/env python3
"""
Test: STOP then START inventory
Maybe reader is stuck in inventory mode
"""

import socket
import time
import sys

def hex_dump(data):
    """Format hex"""
    return ' '.join(f'{b:02X}' for b in data)

def send_cmd(sock, cmd, desc, wait=0.5):
    """Send command and check response"""
    print(f"\n[CMD] {desc}")
    print(f"      Send: {hex_dump(cmd)}")
    
    sock.send(cmd)
    time.sleep(wait)
    
    try:
        resp = sock.recv(1024)
        if resp:
            print(f"      Recv: {hex_dump(resp[:50])}")
            return resp
    except socket.timeout:
        print(f"      Recv: TIMEOUT")
    
    return None

def main():
    print("=" * 80)
    print("Test: STOP then START Inventory")
    print("=" * 80)
    
    # Commands
    cmd_stop = b'\xa0\x04\x00\xf4\x0d'
    cmd_start = b'\xa0\x05\x01\xff\xfb\x0d'
    
    try:
        # Connect
        print("\n[1] Connecting to 192.168.1.100:8088...")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        sock.connect(("192.168.1.100", 8088))
        print("    Connected!")
        
        # Step 1: Send STOP (in case reader is stuck in inventory)
        print("\n[2] First, STOP any active inventory...")
        send_cmd(sock, cmd_stop, "STOP_INVENTORY (clear any stuck state)", wait=0.5)
        
        # Step 2: Wait a bit
        print("\n[3] Waiting 2 seconds...")
        time.sleep(2)
        
        # Step 3: Send START
        print("\n[4] Now send START_INVENTORY...")
        send_cmd(sock, cmd_start, "START_INVENTORY (should work now)", wait=0.5)
        
        print("\n[5] LED Check (5 seconds)")
        print("    Check if GREEN LED is BLINKING now...")
        for i in range(5):
            time.sleep(1)
            print(f"    {5-i} seconds left...")
        
        # Step 4: Stop
        print("\n[6] Stopping inventory...")
        send_cmd(sock, cmd_stop, "STOP_INVENTORY", wait=0.5)
        
        # Close
        print("\n[7] Closing...")
        sock.close()
        
        print("\n" + "=" * 80)
        print("Did the LED blink in step 5?")
        print("=" * 80)
        
        return 0
        
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
