#!/usr/bin/env python3
"""
SeUIC Reader JSON Mode Test
Tests if reader responds to JSON commands
"""

import socket
import json
import time

def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    
    try:
        print("[TEST] Connecting to 192.168.1.100:8088...")
        sock.connect(("192.168.1.100", 8088))
        print("[OK] Connected")
        
        # Try JSON-formatted command
        print("\n[TEST 1] Try JSON command to get status")
        json_cmd = json.dumps({
            "command": "getReaderInfo",
            "data": {}
        })
        print(f"Sending: {json_cmd}")
        sock.send(json_cmd.encode() + b'\n')
        time.sleep(1)
        
        try:
            resp = sock.recv(4096)
            print(f"Response: {resp}")
        except socket.timeout:
            print("Response: TIMEOUT")
        
        # Try simple command to get version
        print("\n[TEST 2] Try ASCII query command")
        sock.send(b'version\n')
        time.sleep(1)
        
        try:
            resp = sock.recv(4096)
            print(f"Response: {resp}")
        except socket.timeout:
            print("Response: TIMEOUT")
        
        # Try starting inventory with JSON
        print("\n[TEST 3] Try JSON startRead command")
        json_cmd = json.dumps({
            "command": "startRead",
            "data": {"antennaMask": 255}
        })
        print(f"Sending: {json_cmd}")
        sock.send(json_cmd.encode() + b'\n')
        time.sleep(1)
        
        try:
            resp = sock.recv(4096)
            print(f"Response: {resp}")
        except socket.timeout:
            print("Response: TIMEOUT")
        
        # Listen for tag data
        print("\n[TEST 4] Listening for tag data (3 seconds)...")
        sock.settimeout(0.5)
        start = time.time()
        while time.time() - start < 3:
            try:
                resp = sock.recv(4096)
                if resp:
                    print(f"Received: {resp}")
            except socket.timeout:
                pass
        
        sock.close()
        
    except Exception as e:
        print(f"[ERROR] {e}")

if __name__ == "__main__":
    main()
