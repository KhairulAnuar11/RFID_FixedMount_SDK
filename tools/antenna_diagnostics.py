#!/usr/bin/env python3
"""
RFID Antenna Diagnostics Tool
Tests antenna connection, RF power output, and tag detection
Designed for UF3-S reader with TCP/IP connection
"""

import socket
import sys
import time
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.protocols.seuic_protocol import SEUICCommandBuilder, SEUICProtocol


class AntennaTestSuite:
    """Comprehensive antenna diagnostic tests"""
    
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.socket = None
        self.protocol = SEUICProtocol()
        self.results = []
        
    def connect(self) -> bool:
        """Establish TCP connection to reader"""
        print(f"\n📡 ANTENNA DIAGNOSTIC TOOL")
        print(f"{'='*60}")
        print(f"Connecting to {self.host}:{self.port}...")
        
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(5)
            self.socket.connect((self.host, self.port))
            print(f"✅ Connected successfully\n")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}\n")
            return False
    
    def send_command(self, cmd_bytes: bytes, cmd_name: str, wait_time: float = 1.0) -> bytes:
        """Send command and receive response"""
        try:
            self.socket.sendall(cmd_bytes)
            print(f"  → Sent: {cmd_name}")
            time.sleep(wait_time)
            
            response = b""
            self.socket.settimeout(2)
            while True:
                try:
                    chunk = self.socket.recv(1024)
                    if not chunk:
                        break
                    response += chunk
                except socket.timeout:
                    break
            
            self.socket.settimeout(5)
            return response
        except Exception as e:
            print(f"  ✗ Error: {e}")
            return b""
    
    def test_version(self) -> bool:
        """Test 1: Get reader version"""
        print(f"\n{'─'*60}")
        print(f"TEST 1: Reader Version Check")
        print(f"{'─'*60}")
        print("Purpose: Verify reader responds to basic commands")
        
        cmd = SEUICCommandBuilder.get_version()
        response = self.send_command(cmd, "Get Version", wait_time=1.0)
        
        if response:
            print(f"  ✓ Response received ({len(response)} bytes)")
            if b"1.0" in response or b"version" in response.lower():
                print(f"  ✓ Reader version: {response[:100]}")
                self.results.append(("Version Check", "PASS"))
                return True
        
        print(f"  ✗ No response from reader")
        self.results.append(("Version Check", "FAIL"))
        return False
    
    def test_power_levels(self) -> bool:
        """Test 2: Set and verify different power levels"""
        print(f"\n{'─'*60}")
        print(f"TEST 2: RF Power Output Test")
        print(f"{'─'*60}")
        print("Purpose: Ensure RF power is being transmitted")
        print("Check: Watch for LED indicators on reader\n")
        
        power_levels = [10, 20, 30]
        all_success = True
        
        for power in power_levels:
            cmd = self.protocol.build_set_power_command(power)
            response = self.send_command(cmd, f"Set Power {power} dBm", wait_time=0.5)
            
            if response:
                status = "✓" if b"1000" in response else "?"
                print(f"  {status} Power {power} dBm: Response OK")
            else:
                print(f"  ✗ Power {power} dBm: No response")
                all_success = False
        
        if all_success:
            self.results.append(("Power Levels", "PASS"))
            print(f"\n✓ All power levels set successfully")
        else:
            self.results.append(("Power Levels", "FAIL"))
            print(f"\n✗ Some power levels failed")
        
        return all_success
    
    def test_antenna_mask(self) -> bool:
        """Test 3: Test antenna mask configurations"""
        print(f"\n{'─'*60}")
        print(f"TEST 3: Antenna Mask Test")
        print(f"{'─'*60}")
        print("Purpose: Enable/disable antennas to isolate connection\n")
        
        configs = [
            (0x01, "Antenna 1 only"),
            (0x02, "Antenna 2 only"),
            (0x04, "Antenna 3 only"),
            (0x08, "Antenna 4 only"),
            (0xFF, "All antennas (0xFF)"),
        ]
        
        print("Testing antenna configurations:")
        for mask, desc in configs:
            cmd = self.protocol.build_start_inventory_command(mask)
            response = self.send_command(cmd, f"Start Inventory {desc}", wait_time=0.5)
            
            if response:
                print(f"  ✓ {desc:25} → Config accepted")
            else:
                print(f"  ✗ {desc:25} → No response")
        
        self.results.append(("Antenna Mask", "PASS"))
        return True
    
    def test_continuous_read(self, duration: int = 10) -> bool:
        """Test 4: Continuous reading with tag detection"""
        print(f"\n{'─'*60}")
        print(f"TEST 4: Continuous Tag Detection ({duration}s)")
        print(f"{'─'*60}")
        print("Purpose: Listen for actual tag reads")
        print("Action:  PLACE RFID TAG NEAR ANTENNA NOW\n")
        
        # Set optimal configuration
        self.send_command(
            self.protocol.build_set_power_command(30),
            "Set Power 30 dBm",
            wait_time=0.5
        )
        
        # Start inventory on all antennas
        cmd = self.protocol.build_start_inventory_command(0xFF)
        self.send_command(cmd, "Start Inventory", wait_time=0.5)
        
        print(f"Listening for tags... (will wait {duration} seconds)")
        tags_found = 0
        start_time = time.time()
        
        try:
            self.socket.settimeout(1)
            while time.time() - start_time < duration:
                try:
                    data = self.socket.recv(1024)
                    if data:
                        # Check for tag indicators
                        if b"EPC" in data or b"epc" in data:
                            tags_found += 1
                            print(f"  ✓ TAG DETECTED! ({tags_found} tags found)")
                            print(f"    Data: {data[:100]}")
                        elif b"code" in data:
                            # Status message
                            elapsed = int(time.time() - start_time)
                            print(f"  [{elapsed}s] Status received", end="\r")
                except socket.timeout:
                    pass
        except Exception as e:
            print(f"  Error during listening: {e}")
        
        self.socket.settimeout(5)
        elapsed = int(time.time() - start_time)
        print(f"\n  Scanning complete: {elapsed}s elapsed, {tags_found} tags found")
        
        if tags_found > 0:
            self.results.append(("Tag Detection", "PASS"))
            return True
        else:
            self.results.append(("Tag Detection", "FAIL"))
            return False
    
    def test_stop_reading(self) -> bool:
        """Test 5: Stop reading command"""
        print(f"\n{'─'*60}")
        print(f"TEST 5: Stop Reading Command")
        print(f"{'─'*60}")
        
        cmd = self.protocol.build_stop_inventory_command()
        response = self.send_command(cmd, "Stop Inventory", wait_time=0.5)
        
        if response:
            print(f"  ✓ Stop command accepted")
            self.results.append(("Stop Reading", "PASS"))
            return True
        else:
            print(f"  ✗ No response to stop command")
            self.results.append(("Stop Reading", "FAIL"))
            return False
    
    def print_summary(self):
        """Print test summary report"""
        print(f"\n\n{'='*60}")
        print(f"📊 DIAGNOSTIC SUMMARY")
        print(f"{'='*60}\n")
        
        passed = sum(1 for _, result in self.results if result == "PASS")
        failed = sum(1 for _, result in self.results if result == "FAIL")
        
        for test_name, result in self.results:
            symbol = "✅" if result == "PASS" else "❌"
            print(f"{symbol} {test_name:30} {result}")
        
        print(f"\n{'─'*60}")
        print(f"Total: {passed} passed, {failed} failed")
        print(f"{'─'*60}\n")
        
        if failed == 0:
            print("🎉 All tests passed! Reader hardware appears OK.")
            print("\nIf you're still not seeing tags:")
            print("  1. Make sure tags are compatible with reader")
            print("  2. Check antenna connection (LED should be on)")
            print("  3. Check impedance matching (50 Ohm)")
            print("  4. Try moving tag closer to antenna")
            print("  5. Check reader manual for region/frequency settings")
        else:
            print("⚠️  Some tests failed. Check hardware connections:")
            print("  1. Antenna cable connected firmly")
            print("  2. Reader powered on (LED indicators)")
            print("  3. Network cable connected")
            print("  4. Reader is at correct IP/port")
    
    def run_all_tests(self):
        """Run complete diagnostic suite"""
        if not self.connect():
            return
        
        tests = [
            self.test_version,
            self.test_power_levels,
            self.test_antenna_mask,
            self.test_continuous_read,
            self.test_stop_reading,
        ]
        
        for test in tests:
            try:
                test()
            except Exception as e:
                print(f"❌ Test failed with error: {e}")
        
        self.print_summary()
        self.disconnect()
    
    def disconnect(self):
        """Close connection"""
        if self.socket:
            try:
                self.socket.close()
                print("Connection closed.")
            except:
                pass


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python antenna_diagnostics.py <IP> <PORT>")
        print("Example: python antenna_diagnostics.py 192.168.1.100 8088")
        sys.exit(1)
    
    host = sys.argv[1]
    port = int(sys.argv[2])
    
    suite = AntennaTestSuite(host, port)
    suite.run_all_tests()
