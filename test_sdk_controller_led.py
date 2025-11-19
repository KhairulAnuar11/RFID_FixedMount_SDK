#!/usr/bin/env python3
"""
Simple Test: SDK Controller Start/Stop
Tests if LED blinks when using SDK controller directly
"""

import sys
import os
import time

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from sdk_controller import SDKController

def main():
    print("=" * 70)
    print("SDK Controller - LED Blinking Test")
    print("=" * 70)
    
    # Create controller
    print("\n[1] Initializing SDK Controller...")
    controller = SDKController()
    print("    OK")
    
    # Connect to TCP reader
    print("\n[2] Connecting to reader at 192.168.1.100:8088...")
    try:
        success = controller.connect_tcp(ip_address="192.168.1.100", port=8088)
        print(f"    Result: {success}")
        if not success:
            print("    [ERROR] Failed to connect!")
            return 1
    except Exception as e:
        print(f"    [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print(f"    Connected: {controller.is_connected}")
    print(f"    Connection type: {controller.connection_type}")
    
    # Start reading
    print("\n[3] Starting inventory (clicking 'Start Read')...")
    try:
        result = controller.start_reading()
        print(f"    Result: {result}")
        print(f"    is_reading: {controller.is_reading}")
    except Exception as e:
        print(f"    [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Check LED
    print("\n[4] LED Status Check (5 seconds)")
    print("    Observe the reader's GREEN LED:")
    print("    - Should be BLINKING (inventory active)")
    print("    - If STATIC, command didn't work\n")
    
    for i in range(5):
        time.sleep(1)
        print(f"    {5-i} seconds remaining...")
    
    # Stop reading
    print("\n[5] Stopping inventory...")
    try:
        result = controller.stop_reading()
        print(f"    Result: {result}")
        print(f"    is_reading: {controller.is_reading}")
    except Exception as e:
        print(f"    [ERROR] {e}")
    
    # Disconnect
    print("\n[6] Disconnecting...")
    try:
        controller.disconnect()
        print("    Disconnected")
    except Exception as e:
        print(f"    [ERROR] {e}")
    
    print("\n" + "=" * 70)
    print("Test complete!")
    print("=" * 70)
    print("\nDid the LED blink in step 4?")
    print("- YES: Fix successful! Run 'python src/main.py' to use SDK")
    print("- NO: There's still an issue")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
