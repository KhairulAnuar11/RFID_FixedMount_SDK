#!/usr/bin/env python3
"""
Interactive Inventory Command Identifier

Sends a list of START_INVENTORY candidate commands to the reader one-by-one.
After each command the script asks you to observe the reader and enter what happened:
  A = LED BLINKING and BUZZER ON (inventory active)
  B = LED SOLID ON (inventory stopped / idle)
  C = NO CHANGE / nothing
  D = Other (type description)

Instructions:
- Place yourself near the reader so you can see the green LED and hear the buzzer.
- Run: `python identify_inventory_command.py`
- Follow prompts and keep a tag handy.

When a working command is identified (A), copy its hex and tell me. I'll then apply it in the SDK.
"""

import socket
import time
import sys

CANDIDATE_COMMANDS = [
    # Standard START
    (bytes.fromhex('A00501FFFB0D'), 'START_INVENTORY (standard)'),
    # START with various flags we've seen in discovery
    (bytes.fromhex('A00501FF02FB0D'), 'START_INVENTORY + flag 0x02'),
    (bytes.fromhex('A00501FF04F90D'), 'START_INVENTORY + flag 0x04'),
    (bytes.fromhex('A00501FF08F50D'), 'START_INVENTORY + flag 0x08'),
    (bytes.fromhex('A00501FF10ED0D'), 'START_INVENTORY + flag 0x10'),
    # Extended variants
    (bytes.fromhex('A0060501FF01F80D'), 'EXTENDED START_INVENTORY variant'),
    (bytes.fromhex('A0070501FF0202F70D'), 'START_INVENTORY with config'),
    # Other variants observed
    (bytes.fromhex('A006010100FD0D'), 'SET_OUTPUT_MODE variant (may trigger)')
]

STOP_CMD = bytes.fromhex('A00400040D')  # Correct stop command

HOST = '192.168.1.100'
PORT = 8088
TIMEOUT = 2


def hexstr(b: bytes) -> str:
    return b.hex().upper()


def send_and_wait(sock, cmd: bytes, wait=0.5):
    try:
        sock.sendall(cmd)
    except Exception as e:
        print(f"  ERROR sending: {e}")
        return None

    # brief listen for any immediate response
    sock.settimeout(0.7)
    try:
        resp = sock.recv(1024)
        if resp:
            print(f"  Reader responded (hex): {hexstr(resp[:200])}")
            return resp
    except socket.timeout:
        pass
    finally:
        sock.settimeout(TIMEOUT)
    return None


def main():
    print("Interactive Inventory Command Identifier")
    print("Reader: {}:{}".format(HOST, PORT))
    print("Make sure you can see the GREEN LED and hear the buzzer on the reader.")
    input("Press ENTER to connect to the reader...")

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(TIMEOUT)
        sock.connect((HOST, PORT))
        print("Connected to reader")
    except Exception as e:
        print(f"Failed to connect: {e}")
        return 1

    print("\nWe'll try each candidate command. After each command, observe LED + buzzer." )
    print("Enter A (blink+buzz), B (solid), C (no change), or D (other description)")
    print("Type 'q' to quit early.")

    results = []
    try:
        for cmd, desc in CANDIDATE_COMMANDS:
            print('\n' + '='*60)
            print(f"Trying: {desc}")
            print(f"  Command hex: {hexstr(cmd)}")
            print("  (Sending STOP first to clear state)")
            send_and_wait(sock, STOP_CMD, wait=0.3)
            time.sleep(0.5)

            print("  Sending candidate START... now")
            send_and_wait(sock, cmd, wait=0.3)

            # Wait a short moment for the reader to react
            print("  Observe LED/buzzer for 4 seconds...")
            for i in range(4):
                time.sleep(1)
                print(f"   {i+1}...")

            ans = input("  What did you observe? (A/B/C/D/q): ").strip()
            if not ans:
                ans = 'C'
            if ans.lower() == 'q':
                print("Exiting early")
                break

            if ans.upper() == 'D':
                note = input("  Describe what you saw: ")
                results.append((hexstr(cmd), desc, 'D', note))
            else:
                results.append((hexstr(cmd), desc, ans.upper(), ''))

            # send STOP between tests
            print("  Sending STOP to clear state")
            send_and_wait(sock, STOP_CMD, wait=0.2)
            time.sleep(0.6)

        print('\n' + '='*60)
        print('Test results:')
        for r in results:
            cmdhex, desc, outcome, note = r
            print(f"  {outcome} | {desc} | {cmdhex} {('- '+note) if note else ''}")

        # Identify any A results
        good = [r for r in results if r[2] == 'A']
        if good:
            print('\nCommands that triggered inventory (blink+buzz):')
            for r in good:
                print(f"  {r[1]} -> {r[0]}")
            print('\nPlease copy the hex of the working command and share it here so I can apply it to the SDK.')
        else:
            print('\nNo candidate produced blink+buzz. You can add more variants to the command list and retry.')

    finally:
        try:
            sock.close()
        except:
            pass

    return 0

if __name__ == '__main__':
    sys.exit(main())
