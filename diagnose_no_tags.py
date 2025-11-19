#!/usr/bin/env python3
"""
Diagnostic script to troubleshoot why tags are not appearing
"""

import sys
import socket
import time

def test_connection(ip, port):
    """Test basic TCP connection"""
    print(f"\n[TEST 1] TCP Connection to {ip}:{port}")
    print("-" * 60)
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        sock.connect((ip, port))
        print("✅ TCP connection successful")
        sock.close()
        return True
    except Exception as e:
        print(f"❌ TCP connection failed: {e}")
        return False

def test_reader_acknowledgment(ip, port):
    """Test if reader responds to commands"""
    print(f"\n[TEST 2] Reader Acknowledgment")
    print("-" * 60)
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        sock.connect((ip, port))
        
        # Send start inventory command
        cmd = bytes.fromhex('a00501fffb0d')
        print(f"Sending start inventory command: {cmd.hex()}")
        sock.send(cmd)
        
        # Wait for response
        data = sock.recv(1024)
        sock.close()
        
        if data:
            print(f"✅ Reader responded: {data.decode('utf-8', errors='ignore')}")
            return True
        else:
            print("❌ No response from reader")
            return False
    except Exception as e:
        print(f"❌ Reader test failed: {e}")
        return False

def test_tag_frames(ip, port, duration=20):
    """Test if reader sends tag frames"""
    print(f"\n[TEST 3] Tag Frame Capture ({duration} seconds)")
    print("-" * 60)
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        sock.connect((ip, port))
        
        # Send start inventory
        cmd = bytes.fromhex('a00501fffb0d')
        sock.send(cmd)
        
        # Capture for specified duration
        start_time = time.time()
        ack_count = 0
        tag_count = 0
        other_count = 0
        
        print(f"Listening for data (place tags near antenna)...")
        
        while time.time() - start_time < duration:
            try:
                data = sock.recv(1024)
                if not data:
                    break
                
                # Classify the data
                if b'code' in data and b'Success' in data:
                    ack_count += 1
                elif b'epc' in data.lower() or len(data) < 100:
                    tag_count += 1
                    print(f"  → Potential tag frame ({len(data)} bytes): {data[:50]}")
                else:
                    other_count += 1
                    print(f"  → Other data ({len(data)} bytes): {data[:50]}")
            except socket.timeout:
                pass
        
        sock.close()
        
        print(f"\nResults:")
        print(f"  • Acknowledgments: {ack_count}")
        print(f"  • Tag frames: {tag_count}")
        print(f"  • Other: {other_count}")
        
        if tag_count > 0:
            print("✅ Tag frames detected!")
            return True
        else:
            print("❌ No tag frames detected")
            print("\nPossible causes:")
            print("  1. No tags in the reader field (distance > 30cm)")
            print("  2. Tags are powered off or inactive")
            print("  3. Reader antenna is disabled or not connected")
            print("  4. Reader is in wrong mode (should be inventory/read mode)")
            print("  5. Reader RF power is set too low (check power settings)")
            return False
            
    except Exception as e:
        print(f"❌ Tag frame test failed: {e}")
        return False

def main():
    """Main diagnostic"""
    ip = "192.168.1.100"
    port = 8088
    
    print(f"\n{'='*60}")
    print("RFID Reader Diagnostic")
    print(f"{'='*60}")
    print(f"Reader IP: {ip}")
    print(f"Reader Port: {port}")
    
    # Run tests
    test1 = test_connection(ip, port)
    test2 = test_reader_acknowledgment(ip, port)
    test3 = test_tag_frames(ip, port, duration=15)
    
    # Summary
    print(f"\n{'='*60}")
    print("Diagnostic Summary")
    print(f"{'='*60}")
    print(f"TCP Connection: {'✅ PASS' if test1 else '❌ FAIL'}")
    print(f"Reader Responds: {'✅ PASS' if test2 else '❌ FAIL'}")
    print(f"Tags Detected: {'✅ PASS' if test3 else '❌ FAIL'}")
    
    if not test3:
        print(f"\n⚠️  ACTION REQUIRED:")
        print(f"1. Verify tags are powered and within 10-30cm of antenna")
        print(f"2. Check reader antenna connection (LED should be on)")
        print(f"3. Check reader configuration (region, power, antenna settings)")
        print(f"4. Use reader web interface (browser: http://{ip}:8080) to verify settings")

if __name__ == "__main__":
    main()
