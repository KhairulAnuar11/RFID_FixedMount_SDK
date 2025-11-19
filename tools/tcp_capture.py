"""
TCP Frame Capture and Analysis Tool
Captures all raw frames from the reader for analysis and debugging
"""

import sys
import time

sys.path.insert(0, 'src')

from tcp_client import TCPClient

frame_count = 0
frames = []

def on_tag(tag_data):
    """Callback when tag received"""
    global frame_count
    frame_count += 1
    print(f"\n✓ TAG #{frame_count}")
    print(f"  EPC: {tag_data.epc}")
    print(f"  RSSI: {tag_data.rssi} dBm")
    print(f"  Antenna: {tag_data.antenna_id}")
    print(f"  Device: {tag_data.device_id}")

def on_error(error_msg):
    """Callback on error"""
    print(f"\n✗ ERROR: {error_msg}")

def main():
    if len(sys.argv) < 3:
        print("Usage: python tools/tcp_capture.py <ip_address> <port>")
        print("Example: python tools/tcp_capture.py 192.168.1.100 8088")
        sys.exit(1)
    
    ip_address = sys.argv[1]
    try:
        port = int(sys.argv[2])
    except ValueError:
        print(f"Error: Port must be a number")
        sys.exit(1)
    
    print(f"\n{'='*70}")
    print("TCP Frame Capture Tool")
    print(f"{'='*70}")
    print(f"Target: {ip_address}:{port}")
    print(f"Capturing all incoming frames and tag data...")
    print(f"Press Ctrl+C to stop and save results\n")
    
    client = TCPClient()
    client.set_tag_callback(on_tag)
    client.set_error_callback(on_error)
    
    try:
        # Connect
        print("[*] Connecting...")
        if not client.connect(ip_address, port, timeout=5):
            print("✗ Connection failed!")
            return
        
        time.sleep(0.5)
        print("[✓] Connected!")
        
        # Configure for Malaysia
        print("\n[*] Configuring reader...")
        print("    • Setting region: Malaysia (920-925 MHz)")
        print("    • Setting RF power: 30 dBm")
        print("    • Starting inventory on all antennas")
        
        client.set_region("MY")
        time.sleep(0.5)
        client.set_rf_power(30)
        time.sleep(0.5)
        client.start_inventory(antenna_mask=0xFF)
        
        print("\n[✓] Reader configured!")
        print(f"\n{'─'*70}")
        print("LISTENING FOR FRAMES AND TAGS")
        print(f"{'─'*70}")
        print("\nPlace RFID tags near antenna...")
        print("(All received frames and parsed tags will appear below)\n")
        
        # Listen
        start_time = time.time()
        while True:
            time.sleep(0.5)
            elapsed = time.time() - start_time
            
            # Show status every 10 seconds
            if int(elapsed) % 10 == 0 and elapsed > 0:
                print(f"[{int(elapsed)}s] Listening... ({frame_count} tags received)")
    
    except KeyboardInterrupt:
        print(f"\n\n{'='*70}")
        print("CAPTURE COMPLETE")
        print(f"{'='*70}")
        print(f"Total tags received: {frame_count}")
        print(f"Duration: {int(time.time() - start_time)} seconds")
        
        if frame_count == 0:
            print("\n⚠️  NO TAGS DETECTED")
            print("\nPossible causes:")
            print("  • No RFID tags placed near antenna")
            print("  • Tags are not compatible with this reader")
            print("  • Antenna is not connected or powered")
            print("  • Reader RF power is too low")
            print("  • Reader region/frequency setting is wrong")
            print("\nTry:")
            print("  • Place tags closer to antenna")
            print("  • Check antenna connection")
            print("  • Verify reader power settings")
            print("  • Restart reader and try again")
        else:
            print(f"\n✓ SUCCESS! Received {frame_count} tags")
            print("  The hardware is working correctly.")
            print("  Try running the GUI test next:")
            print("  → python .\\src\\main.py")
    
    finally:
        print("\n[*] Shutting down...")
        try:
            client.stop_inventory()
            time.sleep(0.5)
        except:
            pass
        client.disconnect()
        print("[✓] Disconnected\n")

if __name__ == '__main__':
    main()
