#!/usr/bin/env python3
"""
FINAL LED TEST - Clear Instructions
Run this and tell me EXACTLY what the LED does
"""

import socket
import time

print("=" * 80)
print("FINAL LED BLINKING TEST")
print("=" * 80)

print("""
INSTRUCTIONS:
1. Read all instructions below first
2. Prepare to watch the reader's GREEN LED (not power LED)
3. I will send commands and you will tell me what the LED does
4. Be very specific about LED behavior

""")

input("Press ENTER when ready to proceed...")

# Connect
print("\n[STEP 1] Connecting to reader...")
try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(3)
    sock.connect(("192.168.1.100", 8088))
    print("[OK] Connected!")
except Exception as e:
    print(f"[ERROR] Cannot connect: {e}")
    exit(1)

# Get ready
print("\n[STEP 2] PREPARE FOR LED OBSERVATION")
print("  - WAIT 3 seconds")
print("  - WATCH the GREEN LED on the reader")
print("  - I will send START command...")
print("\nWatch the LED NOW!")

input("  (Press ENTER when you're watching the LED...)")

# Send START
print("\n[STEP 3] SENDING START_INVENTORY command NOW...")
cmd = b'\xa0\x05\x01\xff\xfb\x0d'
print(f"Command bytes: {cmd.hex().upper()}")

sock.send(cmd)

# Observe
print("\n[STEP 4] OBSERVING FOR 10 SECONDS...")
print("Keep watching the GREEN LED...")

for i in range(10):
    time.sleep(1)
    print(f"  {i+1}. still watching...")

# Question
print("\n[STEP 5] PLEASE DESCRIBE THE LED BEHAVIOR")
print("\nDuring those 10 seconds, what did the GREEN LED do?")
print("\nChoices:")
print("  A) Blinked continuously (fast blink)")
print("  B) Turned ON and stayed on (solid)")
print("  C) Stayed OFF / static (no change)")
print("  D) Did something else (describe)")
print("  E) Can't see a green LED at all")

response = input("\nEnter A, B, C, D, or E: ").strip().upper()

# Stop
sock.send(b'\xa0\x04\x00\x04\x0d')
sock.close()

# Analysis
print("\n" + "=" * 80)
print("ANALYSIS")
print("=" * 80)

if response == "A":
    print("\n✓ LED is blinking!")
    print("  This means the START command worked!")
    print("  Reader is in inventory mode.")
    print("\n  Next: Place tags near antenna to test")
    
elif response == "B":
    print("\n~ LED turned ON (solid)")
    print("  This might indicate inventory mode too (different LED pattern)")
    print("  Check if you have tags in range")
    
elif response == "C":
    print("\n✗ LED didn't change (stayed static)")
    print("  Command didn't trigger LED response")
    print("\n  Possible causes:")
    print("  1. Wrong LED - check for different LED")
    print("  2. Reader not responding to this command format")
    print("  3. Reader in unknown state - needs reboot")
    print("  4. Antenna not connected/recognized")
    
elif response == "D":
    print("\n? LED did something unexpected")
    print("  Please describe exactly what you saw in detail")
    print("  Reply with specific LED behavior for investigation")
    
elif response == "E":
    print("\n✗ No green LED visible")
    print("  Please look for any indicator LED on the reader")
    print("  It might be:")
    print("  - Different color (red, blue, amber)")
    print("  - Different location on reader")
    print("  - Inside the reader (check docs)")
    
print("\n" + "=" * 80)
print("Please reply with your observation (A, B, C, D, or E)")
print("=" * 80)
