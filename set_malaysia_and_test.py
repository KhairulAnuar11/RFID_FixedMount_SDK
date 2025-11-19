#!/usr/bin/env python3
"""
Set Malaysia Region and Test Tag Scanning
Quick configuration and test script
"""

import sys
import time

sys.path.insert(0, 'src')

from tcp_client import TCPClient
from protocols.seuic_protocol import SEUICProtocol

def main():
    print("=" * 70)
    print("Malaysia Region Configuration & Tag Test")
    print("=" * 70)
    print()
    
    READER_IP = "192.168.1.100"
    READER_PORT = 8088
    
    # Create TCP client
    client = TCPClient()
    
    # Tag detection callback
    tags_found = []
    def on_tag(tag_data):
        tags_found.append(tag_data)
        print(f"✅ TAG DETECTED!")
        print(f"   EPC: {tag_data.epc}")
        print(f"   RSSI: {tag_data.rssi} dBm")
        print(f"   Antenna: {tag_data.antenna_id}")
        print()
    
    client.set_tag_callback(on_tag)
    
    try:
        # Step 1: Connect
        print("[1/5] Connecting to reader...")
        if not client.connect(READER_IP, READER_PORT):
            print("❌ Connection failed!")
            return
        print("✅ Connected")
        print()
        
        # Step 2: Set Malaysia Region
        print("[2/5] Setting Malaysia region (920-925 MHz)...")
        client.set_region("MY")  # Uses China code (0x03) which covers 920-925 MHz
        print("✅ Region command sent")
        print()
        time.sleep(1)
        
        # Step 3: Set RF Power
        print("[3/5] Setting RF power to 30 dBm...")
        client.set_rf_power(30)
        print("✅ Power set")
        print()
        time.sleep(1)
        
        # Step 4: Start Inventory
        print("[4/5] Starting inventory (all 8 channels)...")
        client.start_inventory(antenna_mask=0xFF)
        print("✅ Inventory started")
        print()
        
        # Step 5: Scan for Tags
        print("[5/5] Scanning for tags...")
        print()
        print("=" * 70)
        print(">>> HOLD YOUR TAG (EPC: BBF9416ABCDD35) NEAR ANTENNA NOW <<<")
        print("=" * 70)
        print()
        print("Scanning for 30 seconds...")
        print("💡 Will show any data received from reader")
        print()
        
        start_time = time.time()
        last_buffer_size = 0
        while time.time() - start_time < 30:
            remaining = int(30 - (time.time() - start_time))
            
            # Check for data in buffer
            if hasattr(client, 'protocol') and client.protocol:
                buffer_size = len(client.protocol.buffer)
                if buffer_size > 0 and buffer_size != last_buffer_size:
                    print(f"\n📡 Received {buffer_size} bytes:")
                    print(f"   Hex: {client.protocol.buffer[:200].hex()}")
                    try:
                        decoded = client.protocol.buffer[:200].decode('utf-8', errors='ignore')
                        print(f"   Text: {decoded}")
                    except:
                        pass
                    last_buffer_size = buffer_size
            
            print(f"\rTime remaining: {remaining} seconds  ", end="", flush=True)
            time.sleep(0.5)
        
        print("\n")
        
        # Stop
        client.stop_inventory()
        
        # Results
        print("=" * 70)
        print("SCAN RESULTS")
        print("=" * 70)
        print()
        
        if tags_found:
            print(f"✅ SUCCESS! Detected {len(tags_found)} tag read(s)")
            print()
            print("Unique tags:")
            unique_epcs = set(tag.epc for tag in tags_found)
            for epc in unique_epcs:
                tag_reads = [t for t in tags_found if t.epc == epc]
                avg_rssi = sum(t.rssi for t in tag_reads) / len(tag_reads)
                print(f"  • EPC: {epc}")
                print(f"    Reads: {len(tag_reads)}")
                print(f"    Avg RSSI: {avg_rssi:.1f} dBm")
                print()
        else:
            print("❌ NO TAGS DETECTED")
            print()
            print("Troubleshooting:")
            print("  1. Check if reader needs to be restarted after region change")
            print("  2. Verify tag EPC matches: BBF9416ABCDD35")
            print("  3. Ensure antenna is connected to Channel 1")
            print("  4. Move tag closer to antenna (10-30 cm)")
            print("  5. Try different tag orientations")
            print("  6. Check if tag frequency matches 920-925 MHz")
            print()
            print("Next steps:")
            print("  - Restart reader (power cycle)")
            print("  - Run script again")
            print("  - Check reader web interface for frequency setting")
        
        print("=" * 70)
        
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\nDisconnecting...")
        client.disconnect()
        print("Done!")

if __name__ == "__main__":
    print()
    print("🇲🇾 Malaysia Region Configuration & Test")
    print()
    print("This script will:")
    print("  1. Connect to reader")
    print("  2. Set Malaysia region (920-925 MHz)")
    print("  3. Set RF power to 30 dBm")
    print("  4. Start tag inventory")
    print("  5. Scan for 20 seconds")
    print()
    input("Press ENTER to start...")
    print()
    
    main()
