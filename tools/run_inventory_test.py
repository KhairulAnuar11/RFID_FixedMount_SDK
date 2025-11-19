#!/usr/bin/env python3
"""
Run inventory test: set region, set power, set antenna, start inventory and capture raw data.
"""
import sys
import time
from pathlib import Path

# Ensure src is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))

from tcp_client import TCPClient

ip = '192.168.1.100'
port = 8088

client = TCPClient(protocol_type='seuic')

client.set_error_callback(lambda e: print('[ERROR]', e))
client.set_tag_callback(lambda t: print('[CALLBACK]', t))

print('[TEST] Connecting...')
if not client.connect(ip, port, timeout=5):
    print('Connect failed')
    raise SystemExit(1)

print('[TEST] Set region to MY')
client.set_region('MY')
print('[TEST] Set RF power to 30 dBm')
client.set_rf_power(30)

# Try explicitly selecting antenna 1
try:
    if hasattr(client.protocol, 'build_set_antenna_command'):
        cmd = client.protocol.build_set_antenna_command(1)
        print(f'[TEST] Sending set_antenna command: {cmd.hex()}')
        client.send_command(cmd)
    else:
        print('[TEST] Protocol has no build_set_antenna_command')
except Exception as e:
    print('[TEST] set_antenna failed:', e)

print('[TEST] Start inventory (antenna mask 0x01)')
client.start_inventory(antenna_mask=0x01)

print('[TEST] Listening for 20 seconds (place tags close to antenna)...')
start = time.time()
while time.time() - start < 20:
    time.sleep(0.5)

print('[TEST] Stopping inventory and disconnecting...')
client.stop_inventory()
client.disconnect()
print('[TEST] Done')
