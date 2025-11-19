"""
Enhanced TCP Client Test with Configuration
Connects to RFID reader, configures for Malaysia region, and captures all incoming data
"""

import sys
import time

# Add src to path
sys.path.insert(0, 'src')

from tcp_client import TCPClient

received_frames = []

def on_tag(tag_data):
    """Callback when tag received"""
    print(f"✓ TAG RECEIVED: EPC={tag_data.epc}, RSSI={tag_data.rssi}, Antenna={tag_data.antenna_id}, Device={tag_data.device_id}")

def on_error(error_msg):
    """Callback on error"""
    print(f"✗ ERROR: {error_msg}")

def main():
    """Main test function"""
    if len(sys.argv) < 3:
        print("Usage: python tools/tcp_test_advanced.py <ip_address> <port>")
        print("Example: python tools/tcp_test_advanced.py 192.168.1.100 8088")
        sys.exit(1)
    
    ip_address = sys.argv[1]
    try:
        port = int(sys.argv[2])
    except ValueError:
        print(f"Error: Port must be a number")
        sys.exit(1)
    
    print(f"\n{'='*60}")
    print("Enhanced TCP/IP RFID Reader Test")
    print(f"{'='*60}")
    print(f"Target: {ip_address}:{port}")
    print(f"Region: Malaysia (920-925 MHz)\n")
    
    # Create client
    client = TCPClient()
    client.set_tag_callback(on_tag)
    client.set_error_callback(on_error)
    
    try:
        # Connect
        print("[1/5] Connecting...")
        success = client.connect(ip_address, port, timeout=5)
        if not success:
            print("✗ Connection failed!")
            return False
        print("✓ Connected")
        
        # Wait for ready
        time.sleep(0.5)
        
        # Get version
        print("[2/5] Getting reader version...")
        client.get_version()
        time.sleep(1)
        
        # Set region (Malaysia)
        print("[3/5] Setting region to Malaysia (920-925 MHz)...")
        client.set_region("MY")
        time.sleep(1)
        
        # Set RF power
        print("[4/5] Setting RF power to 30 dBm...")
        client.set_rf_power(30)
        time.sleep(1)
        
        # Start inventory
        print("[5/5] Starting tag inventory...")
        print("     Listening for RFID tags (Ctrl+C to stop)...\n")
        client.start_inventory(antenna_mask=0xFF)
        
        # Listen for tags
        tag_count = 0
        last_tag_time = time.time()
        timeout = 30  # 30 second timeout
        
        while True:
            time.sleep(0.1)
            
            # Check timeout
            if time.time() - last_tag_time > timeout:
                if tag_count == 0:
                    print("\n⚠️  No tags detected after 30 seconds.")
                    print("   Possible causes:")
                    print("   • No RFID tags within reader range")
                    print("   • Tags are not compatible with reader")
                    print("   • Reader RF power is too low")
                    print("   • Reader antenna is not connected")
                    print("\n   Try placing tags near the antenna and press Enter to continue listening...")
                    try:
                        input()
                        last_tag_time = time.time()
                        timeout = 30
                    except KeyboardInterrupt:
                        break
            
    except KeyboardInterrupt:
        print("\n\nStopping...")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Cleanup
        try:
            print("\nShutting down...")
            client.stop_inventory()
            time.sleep(0.5)
        except:
            pass
        client.disconnect()
        print("✓ Disconnected")

if __name__ == '__main__':
    main()
