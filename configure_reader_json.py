#!/usr/bin/env python3
"""
SeUIC Reader Configuration Helper
Attempts to configure reader to send tag data via JSON protocol
"""

import socket
import json
import time

def send_json_command(sock, cmd_dict, description):
    """Send JSON command to reader"""
    print(f"\n[SEND] {description}")
    cmd_str = json.dumps(cmd_dict)
    print(f"  JSON: {cmd_str}")
    
    try:
        sock.send(cmd_str.encode() + b'\n')
        time.sleep(0.5)
        
        response = sock.recv(4096)
        if response:
            resp_str = response.decode('utf-8', errors='ignore')
            print(f"  Response: {resp_str[:200]}")
            return response
    except Exception as e:
        print(f"  Error: {e}")
    
    return None

def main():
    print("=" * 70)
    print("SeUIC Reader JSON Configuration Tool")
    print("=" * 70)
    print("\nThis tool attempts to configure the reader to output tag EPCs")
    print("using JSON protocol.\n")
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    
    try:
        print("[CONNECT] Connecting to 192.168.1.100:8088...")
        sock.connect(("192.168.1.100", 8088))
        print("[OK] Connected!\n")
        
        # Try different configuration commands
        
        # 1. Simple query for reader info
        send_json_command(sock, {
            "cmd": "getVersion"
        }, "Query: Get Reader Version")
        
        # 2. Try to enable tag output
        send_json_command(sock, {
            "cmd": "setOutputMode",
            "mode": "json"
        }, "Command: Set Output Mode to JSON")
        
        # 3. Enable tag streaming
        send_json_command(sock, {
            "cmd": "setStreamingMode",
            "enabled": True
        }, "Command: Enable Tag Streaming")
        
        # 4. Configure antenna
        send_json_command(sock, {
            "cmd": "setAntennaMask",
            "mask": 255
        }, "Command: Set All Antennas Active (mask=255)")
        
        # 5. Set power
        send_json_command(sock, {
            "cmd": "setPower",
            "power": 30
        }, "Command: Set Power to 30 dBm")
        
        # 6. Start reading
        send_json_command(sock, {
            "cmd": "startRead",
            "antennaMask": 255
        }, "Command: Start Reading (All Antennas)")
        
        # 7. Listen for tag data
        print("\n" + "=" * 70)
        print("LISTENING FOR TAG DATA (10 seconds)")
        print("=" * 70)
        print("Place tags near antenna now...\n")
        
        sock.settimeout(1)
        start = time.time()
        tag_count = 0
        
        while time.time() - start < 10:
            try:
                data = sock.recv(4096)
                if data:
                    resp_str = data.decode('utf-8', errors='ignore')
                    
                    # Check if it contains tag data (EPC info)
                    if 'epc' in resp_str.lower() or 'tag' in resp_str.lower():
                        tag_count += 1
                        print(f"[TAG {tag_count}] Found tag data:")
                        print(f"  {resp_str[:300]}\n")
                    elif '{"code"' in resp_str:
                        # Status message
                        print(f"[STATUS] {resp_str[:100]}")
                    
            except socket.timeout:
                pass
        
        print(f"\n[RESULT] Received {tag_count} tag(s) with EPC data")
        
        if tag_count == 0:
            print("\n⚠️  No tag data received. Reader may need:")
            print("   1. Web interface configuration (http://192.168.1.100:8080)")
            print("   2. Different protocol setting")
            print("   3. Factory reset and reconfiguration")
        else:
            print("\n✅ Reader is now outputting tag data!")
            print("   The SDK should now display tags when running.")
        
        sock.close()
        
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
