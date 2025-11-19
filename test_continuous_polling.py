#!/usr/bin/env python3
"""
Continuous Polling Mode for SEUIC UF3-S
For readers that don't auto-send tags
"""

import socket
import time
import threading

READER_IP = "192.168.1.100"
READER_PORT = 8088

class PollingTCPReader:
    def __init__(self, ip, port):
        self.ip = ip
        self.port = port
        self.socket = None
        self.running = False
        self.thread = None
        self.tags_found = []
        
    def connect(self):
        """Connect to reader"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(2.0)
            self.socket.connect((self.ip, self.port))
            print(f"✅ Connected to {self.ip}:{self.port}")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def send_command(self, cmd_hex):
        """Send command to reader"""
        try:
            cmd = bytes.fromhex(cmd_hex)
            self.socket.send(cmd)
            return True
        except Exception as e:
            print(f"❌ Command failed: {e}")
            return False
    
    def receive_data(self, timeout=1.0):
        """Receive data from reader"""
        try:
            self.socket.settimeout(timeout)
            data = self.socket.recv(4096)
            return data
        except socket.timeout:
            return None
        except Exception as e:
            print(f"❌ Receive error: {e}")
            return None
    
    def poll_loop(self):
        """Continuous polling loop"""
        print("\n🔄 Starting continuous polling mode...")
        print("This will continuously ask the reader for tags every 2 seconds.")
        print()
        
        # Start inventory once
        print("Starting inventory...")
        self.send_command("a00501fffb0d")
        time.sleep(1)
        
        poll_count = 0
        
        while self.running:
            poll_count += 1
            print(f"\n[Poll #{poll_count}] Querying reader for tags...")
            
            # Try multiple query methods
            query_commands = [
                "a00402000d",  # Method 1
                "a00403000d",  # Method 2  
                "a00502000d",  # Method 3
            ]
            
            for cmd in query_commands:
                self.send_command(cmd)
                time.sleep(0.3)
                
                data = self.receive_data(timeout=0.5)
                if data:
                    hex_str = data.hex()
                    print(f"  Response: {hex_str[:100]}...")
                    
                    # Check for EPC in response
                    if 'BBF9416ABCDD35' in hex_str.upper():
                        print(f"  🎯 TAG FOUND: BBF9416ABCDD35")
                        self.tags_found.append({
                            'epc': 'BBF9416ABCDD35',
                            'time': time.time(),
                            'hex': hex_str
                        })
                    
                    # Check for JSON epc field
                    try:
                        ascii_str = data.decode('utf-8', errors='replace')
                        if 'epc' in ascii_str.lower():
                            print(f"  💡 EPC field found: {ascii_str[:200]}")
                    except:
                        pass
            
            # Wait before next poll
            time.sleep(2)
    
    def start_polling(self):
        """Start polling thread"""
        self.running = True
        self.thread = threading.Thread(target=self.poll_loop, daemon=True)
        self.thread.start()
    
    def stop_polling(self):
        """Stop polling"""
        print("\n⏹️  Stopping polling...")
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        
        # Stop inventory
        self.send_command("a00400040d")
    
    def disconnect(self):
        """Disconnect from reader"""
        if self.socket:
            self.socket.close()
            print("Disconnected")

def main():
    print("="*80)
    print("CONTINUOUS POLLING MODE TEST")
    print("="*80)
    print()
    print("This mode will:")
    print("  1. Connect to reader")
    print("  2. Start inventory ONCE")
    print("  3. CONTINUOUSLY poll/query for tags every 2 seconds")
    print("  4. Show any tag data found")
    print()
    print(">>> PLACE TAG (BBF9416ABCDD35) NEAR ANTENNA NOW <<<")
    print()
    input("Press ENTER to start...")
    print()
    
    reader = PollingTCPReader(READER_IP, READER_PORT)
    
    if not reader.connect():
        return
    
    # Set power
    print("Setting RF power to 33 dBm...")
    reader.send_command("a005072121270d")
    time.sleep(1)
    
    # Start polling
    reader.start_polling()
    
    try:
        print("\nPolling active. Press Ctrl+C to stop...")
        print("="*80)
        
        # Run for 60 seconds or until Ctrl+C
        time.sleep(60)
        
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    
    finally:
        reader.stop_polling()
        time.sleep(1)
        reader.disconnect()
        
        # Summary
        print("\n" + "="*80)
        print("POLLING SUMMARY")
        print("="*80)
        print(f"Total tags found: {len(reader.tags_found)}")
        
        if reader.tags_found:
            print("\n✅ SUCCESS! Tags were detected:")
            for tag in reader.tags_found:
                print(f"  EPC: {tag['epc']}")
                print(f"  Time: {time.strftime('%H:%M:%S', time.localtime(tag['time']))}")
                print(f"  Response: {tag['hex'][:100]}...")
                print()
        else:
            print("\n❌ NO TAGS FOUND")
            print()
            print("This means:")
            print("  - Reader is NOT detecting the tag")
            print("  - Tag frequency mismatch (US tag with Malaysia reader)")
            print("  - Tag too far from antenna")
            print("  - Antenna not working")
            print()
            print("Next steps:")
            print("  1. Test with SEUIC handheld on SAME antenna")
            print("  2. Try different tag (confirmed 920-925 MHz)")
            print("  3. Check reader's screen/LEDs when tag is near")
            print("  4. Contact SEUIC support for configuration help")
        print("="*80)

if __name__ == "__main__":
    print("\n🔄 CONTINUOUS POLLING MODE")
    print()
    print("For SEUIC readers that DON'T auto-report tags.")
    print("This will continuously query the reader for tag data.")
    print()
    main()
