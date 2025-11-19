#!/usr/bin/env python3
"""
Debug Reader Data - Capture raw data from SEUIC reader
This will show us exactly what format the reader is using
"""

import socket
import time
import sys

def capture_reader_data(ip="192.168.1.100", port=8088, duration=15):
    """Capture raw data from reader"""
    
    print("=" * 70)
    print("SEUIC Reader Data Capture")
    print("=" * 70)
    print(f"\nReader: {ip}:{port}")
    print(f"Duration: {duration} seconds")
    print("\nThis will capture ALL data sent by the reader...")
    print()
    
    try:
        # Connect
        print(f"[1] Connecting to {ip}:{port}...")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((ip, port))
        sock.settimeout(0.5)
        print("✅ Connected!")
        print()
        
        # Send start inventory command
        print("[2] Sending start inventory command...")
        # SEUIC start inventory: a0 05 01 ff fb 0d
        start_cmd = bytes([0xA0, 0x05, 0x01, 0xFF, 0xFB, 0x0D])
        sock.sendall(start_cmd)
        print(f"    Sent: {start_cmd.hex()}")
        print()
        
        print("[3] Listening for data...")
        print("    >>> SCAN YOUR TAG NOW <<<")
        print()
        
        data_received = False
        start_time = time.time()
        all_data = bytearray()
        
        while time.time() - start_time < duration:
            try:
                data = sock.recv(4096)
                if data:
                    data_received = True
                    all_data.extend(data)
                    
                    # Display immediately
                    print(f"[{time.time()-start_time:.1f}s] Received {len(data)} bytes")
                    print(f"    HEX: {data.hex()}")
                    
                    # Try ASCII
                    try:
                        ascii_data = data.decode('ascii', errors='replace').strip()
                        if ascii_data:
                            print(f"    ASCII: {ascii_data}")
                    except:
                        pass
                    
                    # Try to identify format
                    if data[0:1] == b'\xa0':
                        print("    Format: BINARY (starts with 0xA0)")
                    elif data[0:1] == b'{':
                        print("    Format: JSON (starts with {)")
                    elif b'EPC' in data or b'epc' in data:
                        print("    Format: ASCII (contains 'EPC')")
                    
                    print()
                    
            except socket.timeout:
                continue
            except Exception as e:
                print(f"Error: {e}")
                break
        
        # Send stop command
        print("[4] Sending stop inventory command...")
        stop_cmd = bytes([0xA0, 0x04, 0x00, 0x04, 0x0D])
        sock.sendall(stop_cmd)
        print(f"    Sent: {stop_cmd.hex()}")
        print()
        
        # Summary
        print("=" * 70)
        print("CAPTURE SUMMARY")
        print("=" * 70)
        
        if data_received:
            print(f"✅ Total data received: {len(all_data)} bytes")
            print()
            print("Complete data dump:")
            print(all_data.hex())
            print()
            
            # Analysis
            print("Analysis:")
            if len(all_data) > 0:
                if all_data[0] == 0xA0:
                    print("  • Binary protocol detected (0xA0 header)")
                    print("  • Frame structure: [A0] [Len] [Cmd] [Data...] [CRC] [0D]")
                elif all_data[0:1] == b'{':
                    print("  • JSON protocol detected")
                elif b'EPC' in all_data:
                    print("  • ASCII protocol detected")
                else:
                    print("  • Unknown protocol format")
                    print(f"  • First byte: 0x{all_data[0]:02x}")
        else:
            print("❌ No data received from reader!")
            print()
            print("Possible reasons:")
            print("  1. No tags were scanned during capture")
            print("  2. Reader not sending data via TCP")
            print("  3. Reader in wrong mode")
            print("  4. Antenna not connected")
        
        sock.close()
        
    except socket.timeout:
        print("❌ Connection timeout!")
        print("   Check if reader IP is correct")
    except socket.error as e:
        print(f"❌ Connection error: {e}")
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print()
    print("=" * 70)

if __name__ == "__main__":
    print()
    print("📡 RFID Reader Data Capture Tool")
    print()
    print("This will capture raw data from your SEUIC reader")
    print("to help debug why tags aren't appearing.")
    print()
    input("Press ENTER to start capture (15 seconds)...")
    print()
    
    capture_reader_data()
    
    print()
    print("Done! Review the output above to see:")
    print("  • What data format the reader is using")
    print("  • The exact bytes received")
    print("  • Whether any data was received at all")
    print()
