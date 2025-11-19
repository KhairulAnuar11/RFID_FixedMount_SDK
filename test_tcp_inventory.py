#!/usr/bin/env python3
"""
Test SEUIC Reader TCP Inventory
Quick test to verify start/stop inventory commands
"""

import sys
import time

# Add src to path
sys.path.insert(0, 'src')

from tcp_client import TCPClient
from protocols.seuic_protocol import SEUICProtocol

def main():
    print("=" * 60)
    print("SEUIC UF3-S TCP Inventory Test")
    print("=" * 60)
    print()
    
    # Reader configuration
    READER_IP = "192.168.1.100"
    READER_PORT = 8088
    
    # Create TCP client
    client = TCPClient()
    
    # Set up callback to see tags
    def on_tag(tag_data):
        print(f"📡 TAG DETECTED: EPC={tag_data.epc}, RSSI={tag_data.rssi}")
    
    client.set_tag_callback(on_tag)
    
    # Connect
    print(f"Connecting to {READER_IP}:{READER_PORT}...")
    success = client.connect(READER_IP, READER_PORT, timeout=5)
    
    if not success:
        print("❌ Connection failed!")
        print("\nTroubleshooting:")
        print("1. Check network configuration (PC should be on 192.168.1.x)")
        print("2. Verify reader is powered on")
        print("3. Check Ethernet cable connection")
        return
    
    print("✅ Connected!")
    print()
    
    try:
        # Start inventory
        print("Starting inventory (all 8 channels)...")
        success = client.start_inventory(antenna_mask=0xFF)
        
        if not success:
            print("❌ Failed to start inventory!")
            print("Check if reader is ready and configured for TCP/IP mode")
            return
        
        print("✅ Inventory started!")
        print()
        print("Scanning for tags for 10 seconds...")
        print("Hold RFID tags near the antenna...")
        print()
        
        # Wait for tags
        time.sleep(10)
        
        # Stop inventory
        print()
        print("Stopping inventory...")
        client.stop_inventory()
        print("✅ Inventory stopped")
        
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        client.stop_inventory()
    
    finally:
        # Cleanup
        print("\nDisconnecting...")
        client.disconnect()
        print("✅ Disconnected")
    
    print()
    print("=" * 60)
    print("Test Complete")
    print("=" * 60)

if __name__ == "__main__":
    main()
