#!/usr/bin/env python3
"""
LED Blinking Troubleshooting Guide
Step-by-step debug to identify why LED isn't blinking
"""

import socket
import time
import sys

def hex_dump(data):
    return ' '.join(f'{b:02X}' for b in data)

def main():
    print("=" * 80)
    print("LED BLINKING TROUBLESHOOTING")
    print("=" * 80)
    
    print("\n" + "=" * 80)
    print("PRELIMINARY CHECKS")
    print("=" * 80)
    
    print("\n[CHECK 1] Reader Power LED")
    print("  Is the reader's POWER LED lit (usually green or blue)?")
    input("    Press ENTER after checking...")
    
    print("\n[CHECK 2] Network Connection")
    print("  Does the reader have a network cable connected?")
    print("  Are the network port LEDs lit?")
    input("    Press ENTER after checking...")
    
    print("\n[CHECK 3] Antenna Connection")
    print("  Is the antenna cable firmly connected to the reader?")
    print("  (Check for loose connector or bent pins)")
    input("    Press ENTER after checking...")
    
    print("\n[CHECK 4] Green LED Location")
    print("  Can you see a GREEN LED on the reader?")
    print("  (Not just the power LED - should be separate)")
    input("    Press ENTER after checking...")
    
    # Try connection
    print("\n" + "=" * 80)
    print("NETWORK TEST")
    print("=" * 80)
    
    print("\n[TEST 1] Can we reach the reader?")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        sock.connect(("192.168.1.100", 8088))
        print("  [OK] Connection successful!")
        sock.close()
    except Exception as e:
        print(f"  [ERROR] Cannot connect: {e}")
        print("  - Check IP address (should be 192.168.1.100)")
        print("  - Check port (should be 8088)")
        print("  - Check network cable")
        return 1
    
    # Test START command
    print("\n" + "=" * 80)
    print("COMMAND TEST")
    print("=" * 80)
    
    print("\n[TEST 2] Sending START_INVENTORY command...")
    print("  (Watch the reader's GREEN LED during this)")
    print("  (It should BLINK or turn on)")
    
    input("    Place physical RFID tag near antenna, then press ENTER...")
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        sock.connect(("192.168.1.100", 8088))
        
        cmd = b'\xa0\x05\x01\xff\xfb\x0d'
        print(f"\n  Sending: {hex_dump(cmd)}")
        sock.send(cmd)
        
        print("\n  [CRITICAL] Did the GREEN LED change state?")
        print("    - BLINK continuously: LED is working, might need more tags/reboot")
        print("    - Turn ON solid: Inventory mode started") 
        print("    - Stay STATIC: LED not responding to command")
        print("    - Anything else: Describe it")
        
        response = input("\n    What did the LED do? ")
        
        if "blink" in response.lower() or "on" in response.lower():
            print("\n  [OK] LED responded! Command is working.")
            print("  Problem might be:")
            print("  1. No tags in range - place tag closer to antenna")
            print("  2. Tag not compatible - try different tag")
            print("  3. Antenna not oriented correctly")
        else:
            print("\n  [ERROR] LED didn't respond to command.")
            print("  Possible causes:")
            print("  1. Wrong antenna port - try different antenna connector")
            print("  2. Reader firmware issue - try power cycle")
            print("  3. Command not reaching reader - network issue")
            print("  4. Reader in unknown state - try factory reset")
        
        # Listen for tag data
        print("\n  Listening for data (3 seconds)...")
        sock.settimeout(0.5)
        start = time.time()
        data_count = 0
        
        while time.time() - start < 3:
            try:
                data = sock.recv(1024)
                if data:
                    data_count += 1
                    print(f"    [DATA {data_count}] Received {len(data)} bytes")
            except socket.timeout:
                pass
        
        print(f"\n  Received {data_count} messages")
        if data_count > 0:
            print("  [OK] Reader is sending data!")
        else:
            print("  [ERROR] No data received (reader not streaming)")
        
        sock.close()
        
    except Exception as e:
        print(f"  [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print("\n" + "=" * 80)
    print("NEXT STEPS")
    print("=" * 80)
    
    print("""
If LED responded (blinked/turned on):
  1. Try placing multiple tags near antenna
  2. Try different antenna port on reader
  3. Power cycle reader: off 30sec, then on
  4. Contact support if still not working

If LED didn't respond:
  1. Power cycle the reader completely
  2. Try different antenna cable (test if available)
  3. Check reader LED indicators carefully
  4. May need hardware replacement/repair
    """)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
