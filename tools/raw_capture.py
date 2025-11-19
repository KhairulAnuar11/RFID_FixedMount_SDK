#!/usr/bin/env python3
"""
Raw TCP capture for RFID reader
Usage: python raw_capture.py <ip> <port> [duration_seconds]
Saves output to logs/diagnostic_capture_<timestamp>.log
"""
import sys
import socket
import time
import os
import sys
from pathlib import Path

# Ensure project `src` is on sys.path when running from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

if len(sys.argv) < 3:
    print("Usage: python raw_capture.py <ip> <port> [duration_seconds]")
    sys.exit(1)

ip = sys.argv[1]
port = int(sys.argv[2])
duration = int(sys.argv[3]) if len(sys.argv) >= 4 else 60

os.makedirs('logs', exist_ok=True)
fname = Path('logs') / f"diagnostic_capture_{time.strftime('%Y%m%d_%H%M%S')}.log"

from src.protocols.seuic_protocol import SEUICProtocol
proto = SEUICProtocol()

print(f"Connecting to {ip}:{port}...")
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(5)
    s.connect((ip, port))
    s.settimeout(1)
except Exception as e:
    print(f"Connection failed: {e}")
    sys.exit(1)

print("Connected. Starting capture...")
print(f"Logging to {fname}")

with open(fname, 'wb') as f:
    # Start inventory
    try:
        s.sendall(proto.build_start_inventory_command(0xFF))
    except Exception as e:
        print(f"Failed to send start inventory: {e}")

    start = time.time()
    try:
        while time.time() - start < duration:
            try:
                data = s.recv(4096)
                if data:
                    ts = time.time()
                    header = f"[{ts:.3f}] {len(data)} bytes\n".encode('utf-8')
                    f.write(header)
                    f.write(data)
                    f.write(b"\n\n")
                    f.flush()
            except socket.timeout:
                continue
    except KeyboardInterrupt:
        print("Interrupted by user")

    # Stop inventory
    try:
        s.sendall(proto.build_stop_inventory_command())
    except Exception as e:
        print(f"Failed to send stop inventory: {e}")

    print("Capture complete")

s.close()
print(f"Saved: {fname}")
