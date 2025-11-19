#!/usr/bin/env python3
"""
Deep Raw Data Diagnostic
Captures EVERYTHING from reader including status messages
"""

import socket
import time
import sys

READER_IP = "192.168.1.100"
READER_PORT = 8088

print("="*80)
print("DEEP RAW DATA DIAGNOSTIC")
print("="*80)
print()
print("This will capture ALL data from reader for 30 seconds")
print("Including status messages, acknowledgments, and tag data")
print()
print(">>> PLACE TAG (BBF9416ABCDD35) NEAR ANTENNA NOW <<<")
print()
input("Press ENTER to start...")
print()

# Storage for all data
all_responses = []
unique_responses = set()

def decode_attempts(data):
    """Try multiple ways to decode data"""
    results = []
    
    # Hex
    hex_str = data.hex()
    results.append(('HEX', hex_str))
    
    # ASCII (with replacement)
    try:
        ascii_str = data.decode('ascii', errors='replace')
        if ascii_str.strip():
            results.append(('ASCII', ascii_str))
    except:
        pass
    
    # UTF-8 (with replacement)
    try:
        utf8_str = data.decode('utf-8', errors='replace')
        if utf8_str.strip() and utf8_str != ascii_str:
            results.append(('UTF-8', utf8_str))
    except:
        pass
    
    # Binary representation
    binary_str = ' '.join(f'{b:08b}' for b in data[:16])  # First 16 bytes
    results.append(('BINARY', binary_str))
    
    return results

try:
    print("[1] Connecting to reader...")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5)
    sock.connect((READER_IP, READER_PORT))
    print(f"✅ Connected to {READER_IP}:{READER_PORT}")
    print()
    
    # Set to non-blocking with short timeout
    sock.settimeout(0.5)
    
    # Send start inventory command
    print("[2] Sending START INVENTORY command...")
    cmd = bytes.fromhex("a00501fffb0d")
    sock.send(cmd)
    print(f"    Command sent: {cmd.hex()}")
    time.sleep(1)
    
    # Also send query command periodically
    print("[3] Starting continuous capture (30 seconds)...")
    print("    Sending queries every 2 seconds")
    print()
    print("="*80)
    print("CAPTURED DATA:")
    print("="*80)
    
    start_time = time.time()
    capture_count = 0
    last_query = 0
    
    while time.time() - start_time < 30:
        current_time = time.time()
        
        # Send query every 2 seconds
        if current_time - last_query >= 2.0:
            # Try sending inventory command as query
            sock.send(bytes.fromhex("a00501fffb0d"))
            last_query = current_time
            elapsed = int(current_time - start_time)
            print(f"\n[{elapsed}s] Query sent...")
        
        try:
            # Try to receive data
            data = sock.recv(4096)
            
            if data:
                capture_count += 1
                timestamp = time.time() - start_time
                
                print(f"\n{'='*80}")
                print(f"[CAPTURE #{capture_count}] Time: {timestamp:.1f}s | Size: {len(data)} bytes")
                print(f"{'='*80}")
                
                # Store for analysis
                all_responses.append({
                    'time': timestamp,
                    'data': data,
                    'size': len(data)
                })
                
                # Track unique responses
                unique_responses.add(data)
                
                # Decode in multiple ways
                decodings = decode_attempts(data)
                
                for encoding, result in decodings:
                    print(f"\n[{encoding}]")
                    if encoding == 'HEX':
                        # Print hex in chunks
                        for i in range(0, len(result), 64):
                            print(f"  {result[i:i+64]}")
                    elif encoding == 'BINARY':
                        print(f"  {result}")
                    else:
                        # Print text decodings line by line
                        for line in result.split('\n'):
                            if line.strip():
                                print(f"  {line}")
                
                # Check for known patterns
                print("\n[PATTERN CHECK]")
                
                hex_str = data.hex().upper()
                
                # Look for test tag EPC
                if 'BBF9416ABCDD35' in hex_str:
                    print("  🎯 FOUND TEST TAG EPC: BBF9416ABCDD35")
                
                # Look for any EPC-like pattern (24 chars hex = 12 bytes)
                if any(c in hex_str for c in 'ABCDEF'):
                    print("  ℹ️  Contains hex characters (possible EPC data)")
                
                # Look for JSON
                if b'{' in data and b'}' in data:
                    print("  📦 Contains JSON structure")
                    try:
                        import json
                        json_start = data.index(b'{')
                        json_end = data.rindex(b'}') + 1
                        json_data = data[json_start:json_end].decode('utf-8', errors='ignore')
                        parsed = json.loads(json_data)
                        print(f"  JSON parsed: {parsed}")
                        
                        # Check for tag data in JSON
                        if 'epc' in str(parsed).lower():
                            print("  🎯 JSON contains 'epc' field!")
                        if 'data' in parsed and isinstance(parsed['data'], dict):
                            print(f"  Data object keys: {list(parsed['data'].keys())}")
                    except:
                        print("  ⚠️  JSON parsing failed")
                
                # Look for binary frame markers
                if data[0:1] == b'\xa0':
                    print("  🔧 Starts with 0xA0 (SEUIC binary frame header)")
                
                if data[-1:] == b'\x0d':
                    print("  🔧 Ends with 0x0D (SEUIC binary frame terminator)")
        
        except socket.timeout:
            # No data available, continue
            pass
        except Exception as e:
            print(f"\n⚠️  Receive error: {e}")
        
        time.sleep(0.1)
    
    print("\n" + "="*80)
    print("[4] Stopping inventory...")
    sock.send(bytes.fromhex("a00400040d"))
    time.sleep(0.5)
    
    print("[5] Disconnecting...")
    sock.close()
    
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Analysis
print("\n" + "="*80)
print("ANALYSIS")
print("="*80)
print(f"Total captures: {capture_count}")
print(f"Unique responses: {len(unique_responses)}")
print(f"Total data received: {sum(r['size'] for r in all_responses)} bytes")
print()

if capture_count == 0:
    print("❌ NO DATA RECEIVED AT ALL")
    print()
    print("This means:")
    print("  • Reader is not sending ANYTHING over TCP")
    print("  • Not even status acknowledgments")
    print("  • TCP connection might be one-way only")
    print()
    print("Possible causes:")
    print("  1. Reader TCP output is disabled in configuration")
    print("  2. Reader is in 'command only' mode (no output)")
    print("  3. Reader firmware doesn't support TCP output")
    print("  4. Using wrong port (try other ports like 6000, 5084)")
    print()
    print("ACTION REQUIRED:")
    print("  • Check reader manual for TCP configuration")
    print("  • Try connecting to different ports")
    print("  • Use SEUIC configuration software to enable TCP output")

elif len(unique_responses) == 1:
    print("⚠️  ONLY ONE TYPE OF RESPONSE")
    print()
    print("The reader is sending the same message repeatedly.")
    print("This is typically a status acknowledgment, not tag data.")
    print()
    sample = list(unique_responses)[0]
    print("Sample response:")
    print(f"  HEX: {sample.hex()}")
    try:
        print(f"  ASCII: {sample.decode('utf-8', errors='replace')}")
    except:
        pass
    print()
    print("This confirms reader is NOT sending tag data.")

else:
    print("✅ MULTIPLE DIFFERENT RESPONSES")
    print()
    print("The reader IS sending different data.")
    print("Review the captures above for tag data patterns.")
    print()
    print("Unique response types:")
    for i, resp in enumerate(unique_responses, 1):
        print(f"\n  Type #{i} ({len(resp)} bytes):")
        print(f"    HEX: {resp.hex()[:80]}...")
        try:
            ascii_preview = resp.decode('utf-8', errors='replace')[:60]
            print(f"    ASCII: {ascii_preview}...")
        except:
            pass

print("\n" + "="*80)
print("RECOMMENDATION")
print("="*80)

if capture_count == 0:
    print("The reader is NOT outputting any data via TCP.")
    print()
    print("CRITICAL ACTION NEEDED:")
    print("  1. Check if reader has configuration software")
    print("  2. Enable 'TCP Output' or 'Data Streaming' mode")
    print("  3. Contact SEUIC support with this diagnostic log")
    print("  4. Try official SEUIC software to verify reader works")
else:
    print("Share the captured data above with SEUIC support to:")
    print("  1. Identify the correct command to trigger tag output")
    print("  2. Determine if reader firmware supports tag streaming")
    print("  3. Get proper protocol documentation for this model")

print("\n" + "="*80)
print("DIAGNOSTIC COMPLETE")
print("="*80)
