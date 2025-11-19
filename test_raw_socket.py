#!/usr/bin/env python3
"""
Deep Socket Debug - Check if data actually leaves the system
"""

import socket
import sys
import time

def hex_dump(data):
    """Format hex for display"""
    return ' '.join(f'{b:02X}' for b in data)

def main():
    print("=" * 80)
    print("Deep Socket Debug - Verify data transmission")
    print("=" * 80)
    
    # The working command from diagnostic
    cmd = b'\xa0\x05\x01\xff\xfb\x0d'
    
    print(f"\n[INFO] Command to send: {hex_dump(cmd)}")
    print(f"[INFO] Target: 192.168.1.100:8088")
    
    try:
        # Create raw socket
        print("\n[1] Creating socket...")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)  # Disable Nagle's algorithm
        print("    Socket created (TCP_NODELAY enabled)")
        
        # Connect
        print("\n[2] Connecting...")
        sock.settimeout(5)
        sock.connect(("192.168.1.100", 8088))
        print("    Connected!")
        
        # Send command 3 times with delays
        for attempt in range(3):
            print(f"\n[3.{attempt+1}] Sending command (attempt {attempt+1}/3)...")
            print(f"    Bytes: {hex_dump(cmd)}")
            
            try:
                # Send with explicit length check
                bytes_sent = sock.sendall(cmd)
                print(f"    sendall returned: {bytes_sent}")
                print(f"    Command sent successfully!")
                
                # Try to receive response
                print(f"    Listening for response (2 seconds)...")
                sock.settimeout(2)
                try:
                    response = sock.recv(1024)
                    if response:
                        print(f"    Response received: {hex_dump(response[:50])}")
                    else:
                        print(f"    No response (socket closed?)")
                except socket.timeout:
                    print(f"    No response (timeout)")
                
                sock.settimeout(5)
                time.sleep(1)
                
            except Exception as e:
                print(f"    ERROR sending: {e}")
        
        # Close
        print("\n[4] Closing socket...")
        sock.close()
        print("    Closed")
        
        print("\n" + "=" * 80)
        print("Test complete!")
        print("=" * 80)
        print("\nDuring the test above, did you see the reader's GREEN LED BLINK?")
        print("(Check during steps 3.1, 3.2, 3.3)")
        print("\nIf LED blinked: Connection is working, may be GUI issue")
        print("If LED didn't blink: Network/socket issue")
        
        return 0
        
    except ConnectionRefusedError:
        print(f"[ERROR] Connection refused - reader not listening on port 8088")
        return 1
    except ConnectionError as e:
        print(f"[ERROR] Connection error: {e}")
        return 1
    except socket.timeout:
        print(f"[ERROR] Connection timeout - reader unreachable")
        return 1
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
