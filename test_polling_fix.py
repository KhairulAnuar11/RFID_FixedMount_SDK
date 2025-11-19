#!/usr/bin/env python3
"""
Test Continuous Polling Fix for SEUIC UF3-S
Tests if the new polling mechanism detects tags
"""

import sys
import time
from datetime import datetime

# Add src to path
sys.path.insert(0, 'src')

from tcp_client import TCPClient
from decoder import TagData

# Configuration
READER_IP = "192.168.1.100"
READER_PORT = 8088
TEST_EPC = "BBF9416ABCDD35"  # Your test tag

print("="*80)
print("TESTING CONTINUOUS POLLING FIX")
print("="*80)
print()
print(f"Reader: {READER_IP}:{READER_PORT}")
print(f"Test Tag: {TEST_EPC}")
print()
print("This test will:")
print("  1. Connect to reader using TCP client")
print("  2. Enable continuous polling mode")
print("  3. Start inventory (with polling)")
print("  4. Listen for tags for 30 seconds")
print("  5. Display any tags detected")
print()
print(">>> PLACE TAG NEAR ANTENNA NOW <<<")
print()

# Track tags
tags_detected = []
tag_count = 0

def on_tag_received(tag_data: TagData):
    """Callback when tag is detected"""
    global tag_count
    tag_count += 1
    
    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"\n🎯 [{timestamp}] TAG #{tag_count} DETECTED!")
    print(f"   EPC:      {tag_data.epc}")
    print(f"   RSSI:     {tag_data.rssi} dBm")
    print(f"   Antenna:  {tag_data.antenna_id}")
    print(f"   Device:   {tag_data.device_id}")
    
    # Check if it's our test tag
    if TEST_EPC in tag_data.epc.upper():
        print(f"   ✅ MATCH! This is the test tag: {TEST_EPC}")
    
    tags_detected.append({
        'epc': tag_data.epc,
        'rssi': tag_data.rssi,
        'antenna': tag_data.antenna_id,
        'time': timestamp
    })

def on_error(error_msg: str):
    """Callback for errors"""
    print(f"❌ ERROR: {error_msg}")

def main():
    print("="*80)
    print("[STEP 1] Creating TCP client with SEUIC protocol...")
    
    # Create TCP client with polling enabled
    client = TCPClient(protocol_type='seuic')
    
    # Verify polling is enabled
    print(f"   Polling enabled: {client.enable_polling}")
    print(f"   Polling interval: {client.polling_interval}s")
    
    # Set callbacks
    client.set_tag_callback(on_tag_received)
    client.set_error_callback(on_error)
    
    print("\n[STEP 2] Connecting to reader...")
    if not client.connect(READER_IP, READER_PORT, timeout=5):
        print("❌ Connection failed!")
        print("\nTroubleshooting:")
        print("  • Check reader is powered on")
        print("  • Verify IP address: {}".format(READER_IP))
        print("  • Verify port: {}".format(READER_PORT))
        print("  • Check PC and reader are on same network")
        return False
    
    print("✅ Connected!")
    
    # Wait a moment for connection to stabilize
    time.sleep(1)
    
    print("\n[STEP 3] Setting RF power to 33 dBm...")
    client.set_rf_power(33)
    time.sleep(0.5)
    
    print("\n[STEP 4] Starting inventory with continuous polling...")
    print("          (Polling will query reader every 1.5 seconds)")
    
    if not client.start_inventory(antenna_mask=0xFF):
        print("❌ Failed to start inventory!")
        client.disconnect()
        return False
    
    print("✅ Inventory started - polling active")
    print("\n" + "="*80)
    print("LISTENING FOR TAGS (30 seconds)...")
    print("Polling is running in background. Tags will appear below.")
    print("="*80)
    
    try:
        # Listen for 30 seconds
        for i in range(30):
            time.sleep(1)
            if i % 5 == 0 and i > 0:
                print(f"[{i}s] Still listening... (Tags detected so far: {tag_count})")
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
    
    finally:
        print("\n" + "="*80)
        print("[STEP 5] Stopping inventory...")
        client.stop_inventory()
        time.sleep(0.5)
        
        print("[STEP 6] Disconnecting...")
        client.disconnect()
        time.sleep(0.5)
    
    # Display results
    print("\n" + "="*80)
    print("TEST RESULTS")
    print("="*80)
    print(f"Total tags detected: {tag_count}")
    print()
    
    if tag_count > 0:
        print("✅ SUCCESS! Tags were detected:")
        print()
        
        # Show unique EPCs
        unique_epcs = set(tag['epc'] for tag in tags_detected)
        print(f"Unique EPCs found: {len(unique_epcs)}")
        for epc in unique_epcs:
            tag_reads = [t for t in tags_detected if t['epc'] == epc]
            rssi_avg = sum(t['rssi'] for t in tag_reads) / len(tag_reads)
            print(f"  • {epc}")
            print(f"    Read count: {len(tag_reads)}")
            print(f"    Avg RSSI: {rssi_avg:.1f} dBm")
            print(f"    Antennas: {set(t['antenna'] for t in tag_reads)}")
        
        # Check for test tag
        print()
        if any(TEST_EPC in tag['epc'].upper() for tag in tags_detected):
            print(f"✅ TEST TAG ({TEST_EPC}) WAS DETECTED!")
            print("\n🎉 CONTINUOUS POLLING FIX IS WORKING!")
        else:
            print(f"⚠️  Test tag ({TEST_EPC}) was NOT detected")
            print("   But other tags were found, so polling is working!")
            print("   The test tag might be:")
            print("     - Out of range")
            print("     - Wrong frequency (US tag with Malaysia reader)")
            print("     - Not placed near antenna")
        
        return True
    
    else:
        print("❌ NO TAGS DETECTED")
        print()
        print("Possible reasons:")
        print("  1. Reader NOT sending tag data even with polling")
        print("  2. Reader requires different command format")
        print("  3. Reader firmware doesn't support this mode")
        print("  4. Tag is not being read by reader hardware")
        print()
        print("Next steps:")
        print("  • Check reader's screen/LEDs when tag is present")
        print("  • Test with SEUIC handheld reader to confirm tag works")
        print("  • Contact SEUIC support for reader configuration")
        print("  • Try reader's official software to verify it works")
        
        return False

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
