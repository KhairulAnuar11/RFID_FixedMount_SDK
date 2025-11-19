#!/usr/bin/env python3
"""
Test SEUIC UF3-S Reader Connection
Tests TCP/IP, Serial, and USB connections
"""

import socket
import sys

def test_tcp_connection(ip, port):
    """Test TCP/IP connection to reader"""
    print(f"\n[TCP/IP Test] Connecting to {ip}:{port}...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        result = sock.connect_ex((ip, port))
        sock.close()
        
        if result == 0:
            print(f"✅ TCP/IP connection successful!")
            return True
        else:
            print(f"❌ TCP/IP connection failed (Error code: {result})")
            print(f"   Port {port} is not responding")
            return False
    except socket.timeout:
        print(f"❌ Connection timeout")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_serial_connection():
    """Test Serial COM connection"""
    print(f"\n[Serial COM Test]")
    try:
        import serial.tools.list_ports
        
        ports = list(serial.tools.list_ports.comports())
        if not ports:
            print("❌ No COM ports found")
            return False
        
        print(f"✅ Found {len(ports)} COM port(s):")
        for port in ports:
            print(f"   • {port.device}: {port.description}")
        
        return True
    except ImportError:
        print("⚠️  pyserial not installed. Install with: pip install pyserial")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_usb_connection():
    """Test USB connection"""
    print(f"\n[USB Test]")
    try:
        import usb.core
        
        # SEUIC UF3-S VID/PID
        SEUIC_VENDOR_ID = 0x0525
        SEUIC_PRODUCT_ID = 0xA4A7
        
        device = usb.core.find(idVendor=SEUIC_VENDOR_ID, idProduct=SEUIC_PRODUCT_ID)
        
        if device:
            print(f"✅ SEUIC UF3-S found via USB")
            print(f"   Vendor ID: {hex(device.idVendor)}")
            print(f"   Product ID: {hex(device.idProduct)}")
            return True
        else:
            print(f"❌ SEUIC UF3-S not found via USB")
            print(f"   Looking for VID: {hex(SEUIC_VENDOR_ID)}, PID: {hex(SEUIC_PRODUCT_ID)}")
            
            # List all USB devices
            devices = list(usb.core.find(find_all=True))
            if devices:
                print(f"\n   Found {len(devices)} USB device(s):")
                for dev in devices[:5]:  # Show first 5
                    try:
                        print(f"   • VID:{hex(dev.idVendor)} PID:{hex(dev.idProduct)}")
                    except:
                        pass
            
            return False
    except ImportError:
        print("⚠️  pyusb not installed. Install with: pip install pyusb")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    print("=" * 60)
    print("SEUIC UF3-S Reader Connection Test")
    print("=" * 60)
    
    # Reader configuration
    READER_IP = "172.19.1.12"
    READER_PORT = 5084
    
    print(f"\nReader IP: {READER_IP}")
    print(f"Reader Port: {READER_PORT}")
    
    # Test all connection methods
    tcp_ok = test_tcp_connection(READER_IP, READER_PORT)
    serial_ok = test_serial_connection()
    usb_ok = test_usb_connection()
    
    # Summary
    print("\n" + "=" * 60)
    print("Connection Test Summary")
    print("=" * 60)
    print(f"TCP/IP (Ethernet): {'✅ Available' if tcp_ok else '❌ Not Available'}")
    print(f"Serial COM:        {'✅ Available' if serial_ok else '❌ Not Available'}")
    print(f"USB:               {'✅ Available' if usb_ok else '❌ Not Available'}")
    
    print("\n" + "=" * 60)
    print("Recommendations")
    print("=" * 60)
    
    if tcp_ok:
        print(f"✅ Use TCP/IP connection: {READER_IP}:{READER_PORT}")
    elif serial_ok:
        print("✅ Use Serial COM connection (check COM port in SDK)")
    elif usb_ok:
        print("✅ Use USB connection")
    else:
        print("⚠️  No connection method available!")
        print("\nTroubleshooting:")
        print("1. Check reader is powered on")
        print("2. Check cables are properly connected")
        print("3. Check reader TCP/IP mode is enabled (if using Ethernet)")
        print("4. Try installing: pip install pyserial pyusb")
    
    print("\n")

if __name__ == "__main__":
    main()
