#!/usr/bin/env python3
"""
SeUIC Reader Command Discovery Tool
Systematically tests different command formats to discover how to enable tag output

Since there's no web interface, we need to find the correct TCP/binary command sequence
that enables the reader to stream tag EPCs continuously.
"""

import socket
import time
import sys
import struct

class ReaderCommandDiscovery:
    def __init__(self, host="192.168.1.100", port=8088, timeout=2):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.sock = None
        
    def connect(self):
        """Connect to reader"""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(self.timeout)
            print(f"[CONNECTING] to {self.host}:{self.port}...")
            self.sock.connect((self.host, self.port))
            print("[OK] Connected!\n")
            return True
        except Exception as e:
            print(f"[ERROR] Connection failed: {e}\n")
            return False
    
    def disconnect(self):
        """Disconnect from reader"""
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
    
    def send_and_receive(self, cmd_bytes, description, wait_time=0.5, listen_duration=1):
        """Send command and receive response"""
        print(f"[CMD] {description}")
        print(f"  Tx: {cmd_bytes.hex().upper()}")
        
        try:
            self.sock.send(cmd_bytes)
            time.sleep(wait_time)
            
            # Try immediate response
            try:
                response = self.sock.recv(4096)
                if response:
                    print(f"  Rx: {response[:100].hex().upper()} ({len(response)} bytes)")
                    # Check for tag data indicators
                    if b'epc' in response.lower() or b'\x89' in response:
                        print(f"  ✓ Contains potential tag data!")
                    return response
            except socket.timeout:
                print(f"  Rx: TIMEOUT (no immediate response)")
            
            return None
            
        except Exception as e:
            print(f"  ERROR: {e}")
            return None
    
    def test_output_mode_commands(self):
        """Test commands to enable/configure output mode"""
        print("=" * 75)
        print("PHASE 1: Testing Output Mode Configuration Commands")
        print("=" * 75)
        print("These commands might configure the reader to output tag data\n")
        
        commands = [
            # Format: (bytes, description)
            
            # ASCII-like commands (might be echo'ed back)
            (b'AT+MODE=STREAM\r\n', "ASCII: AT+MODE=STREAM"),
            (b'AT+OUTPUT=ON\r\n', "ASCII: AT+OUTPUT=ON"),
            (b'AT+STREAM=ON\r\n', "ASCII: AT+STREAM=ON"),
            (b'SETMODE STREAMING\r\n', "ASCII: SETMODE STREAMING"),
            (b'ENABLE OUTPUT\r\n', "ASCII: ENABLE OUTPUT"),
            
            # Binary protocol variations (based on SEUIC format)
            (b'\xa0\x06\x01\x01\x00\xfd\x0d', "Binary: SET_OUTPUT_MODE 0x01 (streaming?)"),
            (b'\xa0\x06\x02\x01\x00\xfc\x0d', "Binary: SET_OUTPUT_CONFIG streaming"),
            (b'\xa0\x07\x06\x01\xf1\x0d', "Binary: ENABLE_STREAMING"),
            (b'\xa0\x08\x02\x02\x01\xf0\x0d', "Binary: OUTPUT_MODE variant"),
            (b'\xa0\x09\x03\x01\x01\xee\x0d', "Binary: CONFIG_OUTPUT variant"),
            
            # Query/Status commands
            (b'\xa0\x03\x00\x00\x00\xfc\x0d', "Binary: Query status/config"),
            (b'\xa0\x02\x01\xf2\x0d', "Binary: Get output mode"),
            (b'\xa0\x02\x06\xed\x0d', "Binary: Get streaming status"),
        ]
        
        for cmd_bytes, desc in commands:
            self.send_and_receive(cmd_bytes, desc, wait_time=0.3, listen_duration=1)
            print()
    
    def test_inventory_with_output_flag(self):
        """Test inventory commands with various flags that might enable output"""
        print("=" * 75)
        print("PHASE 2: Testing Inventory Commands with Output Flags")
        print("=" * 75)
        print("These variations might enable tag output during inventory\n")
        
        commands = [
            # Different START_INVENTORY parameter combinations
            (b'\xa0\x05\x01\xff\xfb\x0d', "Original START_INVENTORY (all antennas)"),
            (b'\xa0\x05\x01\xff\x02\xfb\x0d', "START_INVENTORY + output flag 0x02"),
            (b'\xa0\x05\x01\xff\x04\xf9\x0d', "START_INVENTORY + output flag 0x04"),
            (b'\xa0\x05\x01\xff\x08\xf5\x0d', "START_INVENTORY + output flag 0x08"),
            (b'\xa0\x05\x01\xff\x10\xed\x0d', "START_INVENTORY + output flag 0x10"),
            
            # Query inventory status
            (b'\xa0\x04\x01\x89\x0d', "Query inventory status"),
            (b'\xa0\x04\x02\x88\x0d', "Query inventory variant"),
            
            # Extended inventory format
            (b'\xa0\x06\x05\x01\xff\x01\xf8\x0d', "EXTENDED START_INVENTORY"),
            (b'\xa0\x07\x05\x01\xff\x02\x02\xf7\x0d', "START_INVENTORY with config"),
        ]
        
        for cmd_bytes, desc in commands:
            self.send_and_receive(cmd_bytes, desc, wait_time=0.5, listen_duration=1)
            print()
    
    def test_region_and_power_setup(self):
        """Test region/power configuration that might affect output"""
        print("=" * 75)
        print("PHASE 3: Testing Region & Power Setup (might enable output)")
        print("=" * 75)
        print("Some readers enable output after proper configuration\n")
        
        commands = [
            # Region settings (Malaysia: 920-925 MHz)
            (b'\xa0\x06\x01\x01\x08\xf0\x0d', "SET_REGION Malaysia (0x08)"),
            (b'\xa0\x06\x01\x02\x08\xef\x0d', "SET_FREQUENCY Malaysia"),
            (b'\xa0\x05\x07\x01\x08\xeb\x0d', "SET_REGION variant 1"),
            (b'\xa0\x05\x07\x02\x08\xea\x0d', "SET_REGION variant 2"),
            
            # Power settings
            (b'\xa0\x05\x07\x1e\xcc\x0d', "SET_POWER 30dBm (0x1E)"),
            (b'\xa0\x05\x07\x20\xca\x0d', "SET_POWER 32dBm"),
            (b'\xa0\x06\x07\x1e\x01\xcb\x0d', "SET_POWER with flag"),
            
            # Combined: Region + Power
            (b'\xa0\x07\x06\x01\x08\x1e\xc8\x0d', "REGION + POWER config"),
        ]
        
        for cmd_bytes, desc in commands:
            self.send_and_receive(cmd_bytes, desc, wait_time=0.3)
            print()
    
    def listen_for_tags(self, duration=5):
        """Listen for any unsolicited tag data"""
        print("=" * 75)
        print(f"PHASE 4: Listening for Tag Data ({duration} seconds)")
        print("=" * 75)
        print("Place tag near antenna during this time\n")
        
        self.sock.settimeout(0.5)
        start_time = time.time()
        tag_count = 0
        
        while time.time() - start_time < duration:
            try:
                data = self.sock.recv(4096)
                if data:
                    tag_count += 1
                    print(f"[TAG {tag_count}] {len(data)} bytes")
                    print(f"  Hex: {data[:50].hex().upper()}...")
                    
                    # Check for EPC indicators
                    if b'EPC' in data or b'epc' in data:
                        print(f"  ✓✓✓ Contains 'EPC' keyword! ✓✓✓")
                    if b'\x89' in data:
                        print(f"  ✓ Contains RESP_TAG_DATA (0x89)")
                    
                    try:
                        ascii_preview = data[:100].decode('ascii', errors='replace')
                        print(f"  ASCII: {ascii_preview}")
                    except:
                        pass
                    print()
            except socket.timeout:
                pass
        
        print(f"[RESULT] Received {tag_count} frames during {duration}s listen")
        self.sock.settimeout(self.timeout)
        print()
        
        return tag_count
    
    def run_discovery(self):
        """Run full discovery sequence"""
        if not self.connect():
            return False
        
        try:
            # Phase 1: Try output mode commands
            self.test_output_mode_commands()
            
            # Phase 2: Try inventory with flags
            self.test_inventory_with_output_flag()
            
            # Phase 3: Setup region and power
            self.test_region_and_power_setup()
            
            # Phase 4: Listen for results
            tag_count = self.listen_for_tags(duration=5)
            
            if tag_count > 0:
                print("\n" + "=" * 75)
                print("SUCCESS! Reader is outputting data!")
                print("=" * 75)
                print("Next steps:")
                print("1. Review the commands sent above")
                print("2. Identify which command sequence enabled output")
                print("3. Update seuic_protocol.py with the working sequence")
                print()
            else:
                print("\n" + "=" * 75)
                print("No tag data received yet")
                print("=" * 75)
                print("Possible reasons:")
                print("- Reader requires a different command sequence")
                print("- Reader needs initialization/setup commands first")
                print("- Reader configuration is locked/protected")
                print("- Physical tag not placed near antenna during listen phase")
                print()
            
            return True
            
        finally:
            self.disconnect()

def main():
    """Main entry point"""
    print("\n" + "=" * 75)
    print("SeUIC Reader Command Discovery Tool")
    print("=" * 75)
    print("This tool systematically discovers the correct command sequence")
    print("to enable tag output streaming from the reader.\n")
    print("Make sure a physical RFID tag is available for testing.")
    print("Place it near the antenna when prompted.\n")
    
    discoverer = ReaderCommandDiscovery(
        host="192.168.1.100",
        port=8088,
        timeout=2
    )
    
    success = discoverer.run_discovery()
    
    if success:
        print("\n" + "=" * 75)
        print("Discovery complete!")
        print("=" * 75)
    else:
        print("\n[ERROR] Discovery failed")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
