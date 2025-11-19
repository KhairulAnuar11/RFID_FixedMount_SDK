#!/usr/bin/env python3
"""
SeUIC Reader Tag Output Tester
Tests specific promising commands from discovery phase to identify which enables tag output
Focus: Commands that got responses in discovery phase
"""

import socket
import time
import sys

class ReaderTagger:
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
            self.sock.connect((self.host, self.port))
            return True
        except Exception as e:
            print(f"[ERROR] Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from reader"""
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
    
    def send_cmd_and_listen(self, cmd_bytes, description, listen_duration=3):
        """Send command and listen for tag data"""
        print(f"\n[TEST] {description}")
        print(f"  Sending: {cmd_bytes.hex().upper()}")
        
        try:
            self.sock.send(cmd_bytes)
            time.sleep(0.5)
            
            # Listen for data
            self.sock.settimeout(0.3)
            start_time = time.time()
            data_received = []
            
            while time.time() - start_time < listen_duration:
                try:
                    data = self.sock.recv(4096)
                    if data:
                        data_received.append(data)
                        print(f"  [{len(data)} bytes] {data[:80].hex().upper()}...")
                        
                        # Parse as JSON to understand structure
                        try:
                            import json
                            decoded = data.decode('utf-8', errors='replace').rstrip('$')
                            if decoded.startswith('{'):
                                parsed = json.loads(decoded)
                                if 'data' in parsed:
                                    data_keys = parsed['data'].keys() if isinstance(parsed['data'], dict) else str(parsed['data'])
                                    print(f"    -> JSON: code={parsed.get('code')}, data keys: {data_keys}")
                                    
                                    # Look for EPC
                                    if 'epc' in str(parsed).lower():
                                        print(f"    [EPC FOUND!] - Contains EPC data!")
                        except:
                            pass
                except socket.timeout:
                    pass
            
            self.sock.settimeout(self.timeout)
            
            if data_received:
                print(f"  Result: Received {len(data_received)} messages")
                return True
            else:
                print(f"  Result: No data received (timeout)")
                return False
                
        except Exception as e:
            print(f"  ERROR: {e}")
            self.sock.settimeout(self.timeout)
            return False
    
    def run_tests(self):
        """Run focused tests on promising commands"""
        if not self.connect():
            return False
        
        try:
            print("=" * 75)
            print("SeUIC Reader - Tag Output Focused Testing")
            print("=" * 75)
            print("\nINSTRUCTIONS:")
            print("1. For EACH test below, place your RFID tag near the antenna")
            print("2. Keep it there for the entire listen period (3 seconds)")
            print("3. Check the output for 'epc' or tag-related data")
            print("\nCommands that showed responses in discovery phase:")
            print("- These are most likely to work\n")
            
            # These commands got responses in discovery
            promising_commands = [
                (b'\xa0\x06\x02\x01\x00\xfc\x0d', "SET_OUTPUT_CONFIG streaming (got response)"),
                (b'\xa0\x02\x01\xf2\x0d', "Get output mode (got response)"),
                (b'\xa0\x05\x01\xff\x08\xf5\x0d', "START_INVENTORY + flag 0x08 (got response)"),
                (b'\xa0\x06\x05\x01\xff\x01\xf8\x0d', "EXTENDED START_INVENTORY (got response)"),
                (b'\xa0\x05\x07\x02\x08\xea\x0d', "SET_REGION variant 2 (got response)"),
            ]
            
            for cmd_bytes, desc in promising_commands:
                print("\n" + "-" * 75)
                print("READY FOR TEST:")
                print(f"  {desc}")
                print("\nPlace your RFID tag near antenna NOW and keep it there for 3 seconds")
                print("Press ENTER when tag is in position...")
                input(">>> ")
                
                success = self.send_cmd_and_listen(cmd_bytes, desc, listen_duration=3)
                
                if success:
                    print("  [OK] Got response")
                else:
                    print("  [NO] No data (try again with tag closer)")
            
            # Now try the original inventory command but with longer listen
            print("\n" + "=" * 75)
            print("FINAL TEST: Original START_INVENTORY with extended listening")
            print("=" * 75)
            
            print("\nPlace tag near antenna NOW")
            print("Press ENTER when ready...")
            input(">>> ")
            
            # Send original start inventory
            cmd_start = b'\xa0\x05\x01\xff\xfb\x0d'
            print(f"\n[FINAL] Original START_INVENTORY")
            print(f"  Sending: {cmd_start.hex().upper()}")
            self.sock.send(cmd_start)
            time.sleep(0.5)
            
            # Listen longer
            self.sock.settimeout(0.5)
            start_time = time.time()
            tag_count = 0
            
            while time.time() - start_time < 10:
                try:
                    data = self.sock.recv(4096)
                    if data:
                        tag_count += 1
                        print(f"\n[Frame {tag_count}] {len(data)} bytes")
                        print(f"  Hex: {data[:100].hex().upper()}...")
                        
                        # Check for tag data
                        if 'epc' in data.lower() or 'tag' in data.lower() or '\x89' in data:
                            print(f"  [TAG DATA FOUND!] - Contains tag indicator!")
                except socket.timeout:
                    pass
            
            print(f"\n[Result] Received {tag_count} frames in 10 second window")
            
            # Stop inventory
            cmd_stop = b'\xa0\x04\x00\xf4\x0d'
            print(f"\nSending STOP_INVENTORY...")
            self.sock.send(cmd_stop)
            
            return True
            
        finally:
            self.disconnect()

def main():
    print("\n" + "=" * 75)
    print("SeUIC Reader - Tag Output Targeted Testing")
    print("=" * 75)
    print("\nThis tool tests specific commands that showed promise in discovery")
    print("to identify which enables actual tag EPC output.\n")
    
    tagger = ReaderTagger(
        host="192.168.1.100",
        port=8088,
        timeout=2
    )
    
    try:
        success = tagger.run_tests()
        if success:
            print("\n" + "=" * 75)
            print("Testing complete!")
            print("Check results above to find which command enabled tag output")
            print("=" * 75)
    except KeyboardInterrupt:
        print("\n[Interrupted by user]")
        return 1
    except Exception as e:
        print(f"\n[ERROR] {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
