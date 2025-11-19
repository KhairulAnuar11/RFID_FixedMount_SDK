"""
Quick TCP Client Test Script
Connects to RFID reader via TCP/IP and displays incoming tags
Run from project root: python tools/tcp_test.py <ip> <port>
"""

import sys
import time

# Add src to path so imports work
sys.path.insert(0, 'src')

from tcp_client import TCPClient

def on_tag(tag_data):
    """Callback when tag received"""
    print(f"✓ TAG RECEIVED: EPC={tag_data.epc}, RSSI={tag_data.rssi}, Antenna={tag_data.antenna_id}")

def on_error(error_msg):
    """Callback on error"""
    print(f"✗ ERROR: {error_msg}")

def main():
    """Main test function"""
    # Get IP and port from arguments
    if len(sys.argv) < 3:
        print("Usage: python tools/tcp_test.py <ip_address> <port>")
        print("Example: python tools/tcp_test.py 192.168.1.100 8088")
        sys.exit(1)
    
    ip_address = sys.argv[1]
    try:
        port = int(sys.argv[2])
    except ValueError:
        print(f"Error: Port must be a number, got '{sys.argv[2]}'")
        sys.exit(1)
    
    print(f"\n{'='*60}")
    print("TCP/IP RFID Reader Test")
    print(f"{'='*60}")
    print(f"Connecting to: {ip_address}:{port}")
    print("Listening for tags... (Press Ctrl+C to stop)\n")
    
    # Create client
    client = TCPClient()
    client.set_tag_callback(on_tag)
    client.set_error_callback(on_error)
    
    # Connect
    try:
        success = client.connect(ip_address, port, timeout=5)
        
        if not success:
            print("✗ Connection failed!")
            sys.exit(1)
        
        print(f"✓ Connected successfully!")
        print("Starting inventory...\n")
        
        # Start reading
        client.start_inventory(antenna_mask=0xFF)
        
        # Listen for tags
        try:
            while True:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n\nStopping...")
    
    finally:
        # Cleanup
        try:
            client.stop_inventory()
        except:
            pass
        client.disconnect()
        print("✓ Disconnected")

if __name__ == '__main__':
    main()
