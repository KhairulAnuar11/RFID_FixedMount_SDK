# Tag Detection Testing Guide - Malaysia Frequency

## Current Status ✅

### What's Working:
- ✅ TCP connection to reader (192.168.1.100:8088)
- ✅ JSON protocol with `$` terminator parsing
- ✅ Commands sent successfully (region, power, inventory)
- ✅ Reader acknowledges commands with success responses
- ✅ Malaysia region configured (920-925 MHz via China code 0x03)

### What's Not Working Yet:
- ❌ No tag data received from reader
- ❌ Reader only sends status responses, not tag data

## JSON Parser Fix Applied ✅

The JSON parser in `src/protocols/seuic_protocol.py` has been updated to:
1. Handle `$` terminator character correctly
2. Parse nested JSON responses: `{"code":1000,"data":{...}}`
3. Extract tag data from both direct and nested formats
4. Process multiple JSON messages in the buffer

**Verified working with test cases:**
- Command responses: `{"code":1000,"data":{"param":"Success"}}$` → parsed correctly
- Tag data in response: `{"code":1000,"data":{"epc":"BBF9416ABCDD35","rssi":-45}}$` → extracts tag
- Direct format: `{"epc":"E28011...","rssi":-50}$` → extracts tag

## Next Steps for Testing

### Step 1: Restart the Reader ⚡

**IMPORTANT:** The frequency change may require a reader restart to take effect.

1. Power off the SEUIC UF3-S reader
2. Wait 10 seconds
3. Power on the reader
4. Wait for reader to boot up completely (LED indicators stable)

### Step 2: Verify Reader Configuration

Check the reader's web interface or application:
- IP: 192.168.1.100
- Frequency: Should be 920-925 MHz (or China/Malaysia region)
- Power: 30 dBm
- Antennas: Channel 1 enabled

### Step 3: Prepare Physical Setup

**Tag:**
- EPC: BBF9416ABCDD35
- Frequency: Must support 920-925 MHz (UHF Gen2)

**Antenna:**
- Connected to Channel 1 on reader
- Cable connections secure
- Antenna positioned properly

**Position:**
- Place tag 10-30 cm from antenna
- Try different orientations (horizontal, vertical, angled)

### Step 4: Run Test Script

```bash
python set_malaysia_and_test.py
```

**What to look for:**
- Connection success
- Commands acknowledged
- **New data format** when tag is near antenna

### Step 5: Monitor Raw Data

The test script will now show any data received from the reader:
```
📡 Received X bytes:
   Hex: 7b22...
   Text: {"epc":"BBF9416ABCDD35"...
```

## Expected Tag Data Formats

The reader might send tag data in one of these formats:

### Format 1: Direct JSON
```json
{"epc":"BBF9416ABCDD35","rssi":-45,"antenna":1}$
```

### Format 2: Nested in Response
```json
{"code":1000,"data":{"epc":"BBF9416ABCDD35","rssi":-45,"antenna":1}}$
```

### Format 3: Array of Tags
```json
{"code":1000,"data":[{"epc":"BBF9416ABCDD35","rssi":-45}]}$
```

### Format 4: Binary Protocol
If JSON doesn't work, the reader might be using binary protocol:
```
A0 [len] [cmd] [data...] 0D
```

## Troubleshooting

### No Tags Detected After Restart

**1. Verify Frequency Match**
- Reader: 920-925 MHz (Malaysia)
- Tag: Must support this frequency
- Some tags only work in specific regions

**2. Check Antenna Connection**
- LED on reader should show antenna connected
- Cable connections tight
- No damage to cable or antenna

**3. Test Tag Validity**
- Try with multiple tags if available
- Test with a known-good tag
- Verify tag is not damaged

**4. Increase RF Power**
Edit `set_malaysia_and_test.py` line 57:
```python
client.set_rf_power(33)  # Maximum power
```

**5. Try Different Antenna Mask**
Edit `set_malaysia_and_test.py` line 64:
```python
client.start_inventory(antenna_mask=0x01)  # Only Channel 1
```

**6. Check Reader Application**
- Open SEUIC reader software on PC
- Connect to reader
- Try inventory from official application
- Verify tag can be read there

### Reader Sends Different Format

If you see data but it's not being parsed, capture the raw hex and text output and we can update the parser to handle it.

### Binary Protocol Mode

If the reader is in binary mode instead of JSON:

1. Check `src/tcp_client.py` line 28:
```python
self.protocol = SEUICProtocol(data_format=SEUICProtocol.FORMAT_BINARY)
```

2. Binary format looks like:
```
a0 0e 01 d4 01 0c e2 80 11 70 ... 0d
```

## Test with SDK GUI

After getting tags detected via script:

1. Launch the SDK:
```bash
python main.py
```

2. Configure TCP connection:
   - Settings → Reader Configuration
   - Protocol: TCP/IP
   - IP: 192.168.1.100
   - Port: 8088

3. Select Malaysia region:
   - Settings → Reader Parameters
   - Frequency: Malaysia (920-925 MHz)

4. Click "Start Reading"
5. Hold tag near antenna
6. Tags should appear in the table

## Files Modified

### Core Protocol Fix
- `src/protocols/seuic_protocol.py` - Lines 248-347
  - Fixed `_parse_json_frame()` to handle `$` terminator
  - Added support for nested JSON responses
  - Improved error handling

### Test Scripts
- `set_malaysia_and_test.py` - Enhanced with debug output
- `test_json_parser.py` - Validation tests for parser

### Configuration
- `src/config.py` - Default TCP settings
- `src/ui/settings_dialogs.py` - Malaysia region in GUI

## Success Criteria

✅ Tag detection successful when:
1. Script shows: `✅ TAG DETECTED!`
2. EPC displayed: `BBF9416ABCDD35`
3. RSSI value shown: e.g., `-45 dBm`
4. Antenna channel: `1`

## Contact Points

If tags still not detected after:
- Restarting reader
- Verifying physical setup
- Trying different power levels
- Testing with multiple tags

Then capture:
1. Raw hex data from script output
2. Reader model and firmware version
3. Tag specifications (frequency, type)
4. Reader web interface screenshots

This will help diagnose if it's a protocol format issue or hardware configuration problem.

## Quick Reference Commands

```python
# Connect
client = TCPClient()
client.connect("192.168.1.100", 8088)

# Configure
client.set_region("MY")        # Malaysia 920-925 MHz
client.set_rf_power(30)        # 30 dBm

# Read tags
client.start_inventory(0xFF)   # All channels
time.sleep(10)                 # Scan
client.stop_inventory()

# Disconnect
client.disconnect()
```

---

**Last Updated:** After JSON parser fix and test validation
**Status:** Ready for hardware testing with reader restart
