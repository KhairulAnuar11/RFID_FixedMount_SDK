"""
Test utility for SEUIC AutoID UF3-S Reader
Tests both Serial COM and USB connections

Usage:
    python test_seuic_reader.py --mode serial --port COM3
    python test_seuic_reader.py --mode usb
"""

import sys
import time
import argparse
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

# Add src to path
sys.path.insert(0, 'src')

from serial_client import SerialClient
from usb_client import USBClient


class SEUICTester:
    """Test utility for SEUIC reader"""
    
    def __init__(self, mode='serial', port='COM3'):
        self.mode = mode
        self.port = port
        self.client = None
        self.tag_count = 0
        
    def test_serial(self):
        """Test Serial connection"""
        print("=" * 60)
        print("SEUIC UF3-S Serial Connection Test")
        print("=" * 60)
        
        # List available ports
        print("\n[1] Detecting COM ports...")
        ports = SerialClient.list_available_ports()
        if ports:
            print(f"    Available ports: {', '.join(ports)}")
        else:
            print("    No COM ports detected!")
            return False
        
        # Connect to specified port
        print(f"\n[2] Connecting to {self.port}...")
        self.client = SerialClient()
        self.client.set_tag_callback(self.on_tag_received)
        self.client.error_occurred.connect(self.on_error)
        
        success = self.client.connect(self.port, 115200)
        if not success:
            print("    Connection FAILED!")
            return False
        
        print("    Connected successfully!")
        
        # Send start inventory command
        print("\n[3] Starting RFID inventory (all 8 antennas)...")
        if self.client.start_inventory(0xFF):
            print("    Inventory started - waiting for tags...")
            print("    (Scan RFID tags near the reader)")
            print("\n" + "-" * 60)
            print("Listening for tags... (Ctrl+C to stop)")
            print("-" * 60)
        else:
            print("    Failed to start inventory!")
            return False
        
        return True
    
    def test_usb(self):
        """Test USB connection"""
        print("=" * 60)
        print("SEUIC UF3-S USB Connection Test")
        print("=" * 60)
        
        print("\n[1] Searching for USB device...")
        print("    Vendor ID:  0x0525")
        print("    Product ID: 0xA4A7")
        
        self.client = USBClient()
        self.client.set_tag_callback(self.on_tag_received)
        self.client.error_occurred.connect(self.on_error)
        
        print("\n[2] Connecting to USB device...")
        success = self.client.connect()
        if not success:
            print("    Connection FAILED!")
            print("\n    Troubleshooting:")
            print("    1. Check if device is connected")
            print("    2. Verify VID/PID in Device Manager")
            print("    3. Install USB drivers if needed")
            return False
        
        print("    Connected successfully!")
        
        # Start inventory
        print("\n[3] Starting RFID inventory...")
        if self.client.start_inventory(0xFF):
            print("    Inventory started - waiting for tags...")
            print("\n" + "-" * 60)
            print("Listening for tags... (Ctrl+C to stop)")
            print("-" * 60)
        else:
            print("    Failed to start inventory!")
            return False
        
        return True
    
    def on_tag_received(self, tag_data):
        """Callback when tag is detected"""
        self.tag_count += 1
        print(f"\n[Tag #{self.tag_count}]")
        print(f"  EPC:      {tag_data.epc}")
        print(f"  RSSI:     {tag_data.rssi} dBm")
        print(f"  Antenna:  {tag_data.antenna_id}")
        print(f"  Device:   {tag_data.device_id}")
        print(f"  Type:     {tag_data.tag_type}")
    
    def on_error(self, error_type, error_msg):
        """Callback for errors"""
        print(f"\n[ERROR] {error_type}: {error_msg}")
    
    def cleanup(self):
        """Clean up connection"""
        if self.client:
            print("\n\nStopping inventory...")
            if hasattr(self.client, 'stop_inventory'):
                self.client.stop_inventory()
            
            print("Disconnecting...")
            self.client.disconnect()
            
            print(f"\nTotal tags detected: {self.tag_count}")
            print("Test completed.")


def main():
    parser = argparse.ArgumentParser(description='Test SEUIC UF3-S RFID Reader')
    parser.add_argument('--mode', choices=['serial', 'usb'], default='serial',
                       help='Connection mode: serial or usb')
    parser.add_argument('--port', default='COM3',
                       help='Serial COM port (e.g., COM3, /dev/ttyUSB0)')
    parser.add_argument('--duration', type=int, default=30,
                       help='Test duration in seconds (default: 30)')
    
    args = parser.parse_args()
    
    # Create QApplication
    app = QApplication(sys.argv)
    
    # Create tester
    tester = SEUICTester(mode=args.mode, port=args.port)
    
    # Run test
    try:
        if args.mode == 'serial':
            success = tester.test_serial()
        else:
            success = tester.test_usb()
        
        if success:
            # Run for specified duration
            timer = QTimer()
            timer.singleShot(args.duration * 1000, app.quit)
            
            # Run event loop
            app.exec()
        
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user.")
    
    finally:
        tester.cleanup()


if __name__ == '__main__':
    main()
