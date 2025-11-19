"""
TCP/IP RFID Reader Test Utility
Tests TCP/IP connection to RFID reader for RFID SDK v1.0.3
"""

import sys
import time
import argparse
from datetime import datetime

# Add src to path
sys.path.insert(0, 'src')

from tcp_client import TCPClient
from decoder import TagData


class TCPReaderTest:
    """Test utility for TCP/IP RFID reader connection"""
    
    def __init__(self, ip_address: str, port: int, duration: int = 30):
        """
        Initialize test
        
        Args:
            ip_address: Reader IP address
            port: Reader TCP port
            duration: Test duration in seconds
        """
        self.ip_address = ip_address
        self.port = port
        self.duration = duration
        
        self.client = None
        self.tag_count = 0
        self.error_count = 0
        self.start_time = None
    
    def run(self):
        """Run the test"""
        print("=" * 60)
        print("RFID SDK v1.0.3 - TCP/IP Connection Test")
        print("=" * 60)
        print()
        
        # Step 1: Test reachability
        print("[1] Testing TCP connection...")
        print(f"    Target: {self.ip_address}:{self.port}")
        is_reachable = TCPClient.test_connection(self.ip_address, self.port, timeout=3)
        
        if is_reachable:
            print(f"    ✅ Reader is reachable at {self.ip_address}:{self.port}")
        else:
            print(f"    ❌ Cannot reach reader at {self.ip_address}:{self.port}")
            print()
            print("Possible issues:")
            print("  • Reader is powered off")
            print("  • Incorrect IP address or port")
            print("  • Network firewall blocking connection")
            print("  • Reader and PC on different networks")
            return False
        
        print()
        
        # Step 2: Connect to reader
        print("[2] Connecting to reader...")
        self.client = TCPClient()
        self.client.set_tag_callback(self._on_tag_received)
        self.client.set_error_callback(self._on_error)
        self.client.set_connection_lost_callback(self._on_connection_lost)
        
        success = self.client.connect(self.ip_address, self.port, timeout=5)
        
        if not success:
            print("    ❌ Connection failed")
            return False
        
        print(f"    ✅ Connected successfully!")
        print()
        
        # Step 3: Start inventory
        print("[3] Starting RFID inventory...")
        success = self.client.start_inventory(0xFF)  # All antennas
        
        if not success:
            print("    ❌ Failed to start inventory")
            self.client.disconnect()
            return False
        
        print("    ✅ Inventory started - listening for tags...")
        print()
        
        # Step 4: Read tags
        print("-" * 60)
        print("Reading tags for {} seconds... (Ctrl+C to stop)".format(self.duration))
        print("-" * 60)
        print()
        
        self.start_time = time.time()
        
        try:
            # Wait for specified duration
            while time.time() - self.start_time < self.duration:
                time.sleep(0.1)
                
        except KeyboardInterrupt:
            print()
            print("Test interrupted by user")
        
        # Step 5: Stop and cleanup
        print()
        print("-" * 60)
        print("Stopping inventory...")
        self.client.stop_inventory()
        
        print("Disconnecting...")
        self.client.disconnect()
        
        # Step 6: Summary
        elapsed_time = time.time() - self.start_time
        print()
        print("=" * 60)
        print("Test Summary")
        print("=" * 60)
        print(f"Duration:      {elapsed_time:.1f} seconds")
        print(f"Tags Read:     {self.tag_count}")
        print(f"Errors:        {self.error_count}")
        print(f"Tags/Second:   {self.tag_count / elapsed_time:.2f}")
        print("=" * 60)
        
        if self.tag_count > 0:
            print()
            print("✅ TCP/IP connection test PASSED")
            print("   Reader is working correctly via TCP/IP")
        else:
            print()
            print("⚠️  No tags detected")
            print("   Verify:")
            print("   • RFID tags are within read range")
            print("   • Reader antennas are connected")
            print("   • Reader is properly configured")
        
        return True
    
    def _on_tag_received(self, tag_data: TagData):
        """Callback for tag received"""
        self.tag_count += 1
        
        print(f"[Tag #{self.tag_count}]")
        print(f"  EPC:      {tag_data.epc}")
        print(f"  RSSI:     {tag_data.rssi} dBm")
        print(f"  Antenna:  {tag_data.antenna_id}")
        print(f"  Time:     {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")
        print()
    
    def _on_error(self, error_msg: str):
        """Callback for errors"""
        self.error_count += 1
        print(f"[ERROR] {error_msg}")
    
    def _on_connection_lost(self):
        """Callback for connection loss"""
        print()
        print("⚠️  Connection lost to reader!")
        print("Test will stop.")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Test TCP/IP connection to RFID reader',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Test with defaults (192.168.0.100:5084 for 30 seconds)
  python test_tcp_reader.py
  
  # Test specific IP and port
  python test_tcp_reader.py --ip 192.168.1.50 --port 8080
  
  # Test for 60 seconds
  python test_tcp_reader.py --ip 192.168.0.100 --duration 60
        """
    )
    
    parser.add_argument(
        '--ip',
        type=str,
        default='192.168.0.100',
        help='Reader IP address (default: 192.168.0.100)'
    )
    
    parser.add_argument(
        '--port',
        type=int,
        default=5084,
        help='Reader TCP port (default: 5084)'
    )
    
    parser.add_argument(
        '--duration',
        type=int,
        default=30,
        help='Test duration in seconds (default: 30)'
    )
    
    args = parser.parse_args()
    
    # Run test
    test = TCPReaderTest(args.ip, args.port, args.duration)
    success = test.run()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
