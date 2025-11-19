#!/usr/bin/env python3
"""
TCP Client Diagnostic - Test start_inventory directly
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from tcp_client import TCPClient

def main():
    print("=" * 70)
    print("TCP Client Start Inventory Test")
    print("=" * 70)
    
    # Create TCP client
    client = TCPClient(protocol_type='seuic')
    
    # Connect
    print("\n[1] Connecting to 192.168.1.100:8088...")
    result = client.connect(ip_address="192.168.1.100", port=8088)
    print(f"    Connected: {result}")
    print(f"    is_connected: {client.is_connected}")
    
    if not result:
        print("[ERROR] Failed to connect!")
        return 1
    
    # Check protocol
    print("\n[2] Protocol setup...")
    print(f"    Protocol type: {client.protocol_type}")
    print(f"    Protocol object: {client.protocol}")
    print(f"    Has build_start_inventory_command: {hasattr(client.protocol, 'build_start_inventory_command')}")
    
    # Build command
    print("\n[3] Building start_inventory command...")
    try:
        cmd = client.protocol.build_start_inventory_command(antenna_mask=0xFF)
        print(f"    Command: {cmd.hex().upper()}")
        print(f"    Bytes: {' '.join(f'0x{b:02X}' for b in cmd)}")
    except Exception as e:
        print(f"    ERROR building command: {e}")
        return 1
    
    # Send command
    print("\n[4] Calling start_inventory()...")
    try:
        success = client.start_inventory(antenna_mask=0xFF)
        print(f"    Result: {success}")
        print(f"    is_reading: {client.is_reading}")
    except Exception as e:
        print(f"    ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Check LED status (visually)
    print("\n[5] LED Status Check")
    print("    Check the reader's green LED:")
    print("    - If BLINKING -> Command worked!")
    print("    - If STATIC -> Command didn't work")
    
    import time
    print("\n    Waiting 5 seconds... (observe LED)")
    time.sleep(5)
    
    # Stop inventory
    print("\n[6] Stopping inventory...")
    try:
        client.stop_inventory()
        print("    Stop sent")
    except Exception as e:
        print(f"    ERROR: {e}")
    
    # Disconnect
    print("\n[7] Disconnecting...")
    client.disconnect()
    print("    Disconnected")
    
    print("\n" + "=" * 70)
    print("Test complete!")
    print("=" * 70)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
