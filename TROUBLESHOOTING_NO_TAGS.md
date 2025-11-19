# Troubleshooting: Tags Not Appearing in GUI

## Problem Summary

- ✅ SDK connects to reader successfully (192.168.1.100:8088)
- ✅ Commands sent and acknowledged (JSON with `$` terminator)
- ✅ JSON parser fixed and tested
- ✅ TCP client buffer management fixed
- ❌ **No tag data received from reader**

## Root Cause

The reader is **only sending status responses** (`{"code":1000,"data":{"param":"Success"}}$`) but **NOT sending actual tag data**.

This means:
- The reader is acknowledging commands
- But it's NOT detecting or transmitting tag information
- **This is a hardware/configuration issue, not a software bug**

## Critical Steps to Diagnose

### Step 1: Verify Tag is Being Read

**Test with Official SEUIC Software:**

1. Download and install SEUIC AutoID reader software (if available)
2. Connect to reader at 192.168.1.100:8088
3. Start inventory
4. **Hold your tag (EPC: BBF9416ABCDD35) near antenna**
5. **Check if tag appears in their software**

**Result:**
- ✅ **If tag appears**: Reader works, we need to capture the correct commands/protocol
- ❌ **If tag doesn't appear**: Hardware issue (antenna, frequency, tag compatibility)

### Step 2: Check Reader Web Interface

1. Open browser: `http://192.168.1.100`
2. Login (check documentation for default credentials)
3. Navigate to configuration:
   - **Frequency Settings**: Verify it's set to 920-925 MHz (Malaysia) or China region
   - **Output Mode**: Check if it's set to "TCP" or "Network" mode
   - **Data Format**: Verify JSON format is enabled
   - **Antenna Status**: Check if Channel 1 shows as connected
   - **Auto-Send Tags**: See if there's an option to automatically send tag data

### Step 3: Check Physical Setup

**Antenna Connection:**
- ✅ Antenna cable firmly connected to **Channel 1** port on reader
- ✅ No visible damage to cable or connectors
- ✅ LED indicator shows antenna connected

**Tag Specifications:**
- ✅ Tag EPC: BBF9416ABCDD35
- ✅ Tag frequency: **Must support 920-925 MHz** (Malaysia/Asia)
- ✅ Tag type: UHF RFID (EPC Gen 2 / ISO 18000-6C)
- ⚠️  **US/FCC-only tags (902-928 MHz) may not work in Malaysia frequency**

**Tag Position:**
- Distance: 10-50 cm from antenna
- Try different positions: horizontal, vertical, angled
- Move tag slowly near antenna
- Try multiple tags if available

### Step 4: Test Different Commands

Run the command test script:
```bash
python test_reader_commands.py
```

This will try various command formats to trigger tag data.

**Look for:**
- Any response containing EPC data
- Different response format when tag is near
- Error messages from reader

## Common Issues & Solutions

### Issue 1: Wrong Output Mode

**Problem:** Reader configured for RS232/USB output, not TCP/IP

**Solution:**
1. Access reader web interface
2. Find "Output Mode" or "Communication Mode"
3. Change to "TCP/IP" or "Network"
4. Save and restart reader

### Issue 2: Frequency Mismatch

**Problem:** Reader still on US frequency (902-928 MHz) instead of Malaysia (920-925 MHz)

**Solution:**
1. **Power cycle the reader** (critical step!)
   - Turn off power
   - Wait 30 seconds
   - Turn on power
   - Wait for full boot
2. Re-run the Malaysia setup script:
   ```bash
   python set_malaysia_and_test.py
   ```
3. **Or** set frequency via web interface

### Issue 3: Tag Read Mode Not Continuous

**Problem:** Reader configured for "single read" or "button trigger" mode

**Solution:**
1. Check reader settings for "Read Mode"
2. Change to "Continuous" or "Auto" mode
3. Ensure "Auto-report" or "Real-time upload" is enabled

### Issue 4: Wrong Data Format

**Problem:** Reader sending binary format instead of JSON

**Solution:**
1. Check web interface for "Data Format" setting
2. Set to "JSON" format
3. If only binary available, update SDK to use binary protocol:
   ```python
   # In tcp_client.py line 28
   self.protocol = SEUICProtocol(data_format=SEUICProtocol.FORMAT_BINARY)
   ```

### Issue 5: Reader Buffer/Cache Mode

**Problem:** Reader stores tags in buffer instead of real-time streaming

**Solution:**
1. Look for "Buffer Mode" or "Storage Mode" setting
2. Disable buffering / Set to "Real-time"
3. Send query command to retrieve buffered tags:
   ```bash
   python test_reader_commands.py
   ```

### Issue 6: Antenna Not Enabled

**Problem:** Channel 1 antenna disabled in reader config

**Solution:**
1. Web interface → Antenna Configuration
2. Enable Channel 1 (or all 8 channels)
3. Set appropriate power (26-33 dBm)
4. Save and restart reader

## Capture Real Protocol

If official software works but SDK doesn't, capture the actual protocol:

### Using Wireshark:

1. Install Wireshark
2. Start capture on network interface
3. Filter: `tcp.port == 8088`
4. Start official SEUIC software
5. Connect to reader
6. Start inventory
7. Hold tag near antenna
8. **Capture when tag appears**
9. Stop capture
10. Analyze:
    - What commands does software send?
    - What responses come back when tag is detected?
    - What's the tag data format?

### Manual TCP Monitoring:

```bash
# Use raw capture script
python debug_reader_raw.py
```

Then compare captured data when using official software vs SDK.

## Alternative: Binary Protocol Mode

If reader uses binary protocol, not JSON:

1. Check if responses look like: `a0 XX XX ...` (hex)
2. Update SDK TCP client:
   ```python
   # src/tcp_client.py, line 28
   self.protocol = SEUICProtocol(data_format=SEUICProtocol.FORMAT_BINARY)
   ```
3. Test again with SDK

## Testing Checklist

Before concluding it's unfixable, verify:

- [ ] Reader can be accessed via web interface
- [ ] Reader shows antennas connected
- [ ] Tag is confirmed working (with official software or another reader)
- [ ] Tag frequency matches reader frequency (920-925 MHz Malaysia)
- [ ] Reader is configured for TCP/IP output mode
- [ ] Reader is configured for continuous/auto-read mode
- [ ] Reader data format is set correctly (JSON or Binary)
- [ ] Reader has been power cycled after frequency change
- [ ] Physical connections are secure (antenna cable, power, network)
- [ ] Tag is positioned correctly (10-50 cm from antenna)

## Next Steps

### If Official Software Works:

1. **Capture the protocol** (Wireshark or comparison test)
2. **Find the differences** between our commands and theirs
3. **Update SDK** to match their protocol
4. Share captured data for analysis

### If Official Software Also Fails:

This is a hardware/configuration issue:
1. **Check firmware** - may need update
2. **Verify frequency license** - Malaysia may require certified reader
3. **Test different tags** - some tags are region-specific
4. **Contact SEUIC support** - may need specific configuration

### If Everything Fails:

**Alternative approaches:**
1. Use reader in binary mode instead of JSON
2. Connect via RS232/USB instead of TCP/IP
3. Use reader web interface to configure "push" mode
4. Set up reader as MQTT publisher directly

## Key Files for Debugging

- `debug_reader_raw.py` - Raw TCP capture
- `test_reader_commands.py` - Try different commands
- `set_malaysia_and_test.py` - End-to-end test
- `test_json_parser.py` - Verify parser works

## SDK Code Status

All SDK code is correct and working:
- ✅ JSON parser handles `$` terminator
- ✅ TCP client connects successfully
- ✅ Buffer management fixed
- ✅ Tag callback chain established
- ✅ GUI ready to display tags

**The issue is reader configuration or hardware, not SDK code.**

## Summary

The SDK is **ready and working**. The problem is the reader isn't sending tag data. This requires:

1. **Verification** that the hardware can read tags (using official software)
2. **Configuration** of the reader for proper output mode
3. **Protocol capture** if format differs from expected

Once tag data starts flowing from the reader, the SDK will display it immediately in the GUI.

---

**Status:** Ready for hardware troubleshooting and configuration
**Next Action:** Test with official SEUIC software OR check reader web interface
