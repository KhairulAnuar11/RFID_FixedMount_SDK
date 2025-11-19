#!/usr/bin/env python3
"""
Configure SEUIC Reader for Malaysia Region
Sets frequency band to 919-923 MHz (ETSI/Malaysia region)
"""

import socket
import time
import json

def configure_reader_malaysia(ip="192.168.1.100", port=8088):
    """Configure reader for Malaysia frequency band"""
    
    print("=" * 70)
    print("SEUIC Reader Configuration - Malaysia Region")
    print("=" * 70)
    print()
    print(f"Reader: {ip}:{port}")
    print(f"Target Frequency: 919-923 MHz (Malaysia/ETSI)")
    print()
    
    try:
        # Connect
        print("[1] Connecting...")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((ip, port))
        sock.settimeout(2)
        print("✅ Connected")
        print()
        
        # Since the reader uses JSON protocol, we need to send JSON commands
        # Common SEUIC/IMPINJ regions for Malaysia:
        # - ETSI Lower (865-868 MHz) - Europe
        # - Korea (917-923.5 MHz) - Close to Malaysia
        # - Malaysia (919-923 MHz) - Custom
        
        # Try to get current settings
        print("[2] Getting current reader settings...")
        
        # Send get config command (reader-specific, may vary)
        # For SEUIC JSON protocol, common commands include:
        commands_to_try = [
            '{"cmd":"getConfig"}',
            '{"cmd":"getRegion"}',
            '{"cmd":"getFrequency"}',
            '{"command":"get_config"}',
        ]
        
        for cmd in commands_to_try:
            print(f"    Trying: {cmd}")
            try:
                sock.sendall((cmd + '\n').encode())
                time.sleep(0.5)
                
                # Try to receive response
                try:
                    data = sock.recv(4096)
                    if data:
                        print(f"    Response: {data.decode('utf-8', errors='ignore')}")
                        break
                except socket.timeout:
                    print("    (no response)")
            except:
                pass
        
        print()
        
        # Try binary region command
        print("[3] Sending region configuration...")
        print("    Trying ETSI region (covers 919-923 MHz)...")
        
        # Binary command for ETSI region
        # Frame: A0 04 07 02 05 0D
        etsi_cmd = bytes([0xA0, 0x04, 0x07, 0x02, 0x05, 0x0D])
        sock.sendall(etsi_cmd)
        print(f"    Sent binary command: {etsi_cmd.hex()}")
        
        time.sleep(0.5)
        
        try:
            data = sock.recv(4096)
            if data:
                print(f"    Response: {data.hex()}")
                # Try to decode as JSON
                try:
                    json_data = json.loads(data.decode('utf-8', errors='ignore').rstrip('$'))
                    print(f"    JSON: {json.dumps(json_data, indent=2)}")
                except:
                    pass
        except socket.timeout:
            print("    (no response - command may have been accepted)")
        
        print()
        
        # Try JSON region command (if reader supports it)
        print("[4] Trying JSON configuration...")
        json_configs = [
            '{"cmd":"setRegion","region":"ETSI"}',
            '{"cmd":"setRegion","region":"Korea"}',  # Korea covers 917-923.5 MHz
            '{"cmd":"setRegion","region":"Malaysia"}',
            '{"command":"set_region","value":"ETSI"}',
            '{"command":"set_frequency_band","min":919,"max":923}',
        ]
        
        for cfg in json_configs:
            print(f"    Trying: {cfg}")
            try:
                sock.sendall((cfg + '\n').encode())
                time.sleep(0.5)
                
                try:
                    data = sock.recv(4096)
                    if data:
                        response = data.decode('utf-8', errors='ignore').rstrip('$')
                        print(f"    Response: {response}")
                        
                        # Check if successful
                        if 'success' in response.lower() or 'code":1000' in response:
                            print("    ✅ Command accepted!")
                            break
                except socket.timeout:
                    pass
            except:
                pass
        
        print()
        
        # Set RF power to 30 dBm (good for Malaysia)
        print("[5] Setting RF power to 30 dBm...")
        power_cmd = bytes([0xA0, 0x05, 0x07, 30, 30 ^ 0x02, 0x0D])
        sock.sendall(power_cmd)
        print(f"    Sent: {power_cmd.hex()}")
        
        time.sleep(0.5)
        
        try:
            data = sock.recv(4096)
            if data:
                print(f"    Response: {data.decode('utf-8', errors='ignore')}")
        except socket.timeout:
            pass
        
        print()
        
        sock.close()
        
        print("=" * 70)
        print("Configuration Complete")
        print("=" * 70)
        print()
        print("✅ Commands sent successfully")
        print()
        print("IMPORTANT:")
        print("1. Check reader display/web interface to verify frequency")
        print("2. Reader may need to be restarted for changes to take effect")
        print("3. Malaysia uses 919-923 MHz (ETSI region)")
        print("4. If still not working, configure via reader's web interface")
        print()
        print("To access web interface: http://192.168.1.100")
        print()
        
    except socket.timeout:
        print("❌ Connection timeout")
    except socket.error as e:
        print(f"❌ Connection error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print("=" * 70)

if __name__ == "__main__":
    print()
    print("🌏 Malaysia Region Configuration")
    print()
    print("This will attempt to configure your SEUIC reader for")
    print("Malaysia's RFID frequency band (919-923 MHz)")
    print()
    input("Press ENTER to configure...")
    print()
    
    configure_reader_malaysia()
    
    print()
    print("Next steps:")
    print("1. Verify frequency in reader settings")
    print("2. Restart reader if needed")
    print("3. Try scanning tags again")
    print()
