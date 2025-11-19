# TCP Reader Troubleshooting Guide

## Issue: Connected but No Tags Displaying

If you've successfully connected to the RFID reader via TCP/IP but tags are not appearing in the GUI or test scripts, follow this diagnostic guide.

---

## Quick Diagnostics

### Step 1: Verify Network Connection

```powershell
python .\tools\tcp_diagnose.py 192.168.1.100 8088
```

**Expected output:**
- ✓ Host is reachable
- ✓ Port 8088 is OPEN

If these fail, check:
- Reader IP address is correct
- Reader is powered on
- Reader is connected to same network
- Firewall is not blocking port 8088

---

### Step 2: Test TCP Connection & Commands

```powershell
python .\tools\tcp_test.py 192.168.1.100 8088
```

Wait 10-15 seconds, then press Ctrl+C.

**Expected flow:**
1. `[TCP] ✅ Connected to 192.168.1.100:8088`
2. `[TCP] Command sent: a00501fffb0d` (start inventory)
3. `[TCP] Inventory started`
4. Either:
   - `[TCP DEBUG] Received X bytes: ...` (data is arriving)
   - OR: No data (reader not sending tags)

---

### Step 3: Analyze Received Data

Check the console output for debug lines:

#### A. If you see `[TCP DEBUG] Received` lines:

The reader is sending data. Check what format:

```
[TCP DEBUG] ASCII: {"code":1000,"data":{"param":"Success"},...}
```

This is a **status response**, not tag data. Check if:
- Reader needs tags to be physically scanned
- Reader needs RF power configuration
- Reader needs region/frequency set first

**Solution:** Run enhanced test with configuration:
```powershell
python .\tools\tcp_test_advanced.py 192.168.1.100 8088
```

#### B. If you see `[SEUIC DEBUG] Auto-detect: trying JSON parse...`:

Protocol is attempting to parse. If followed by:
- `✓ Tag parsed: EPC=...` → Parser found tag data ✓
- No message → No tag data in that frame (might be status response)

#### C. If you see NO `[TCP DEBUG]` lines:

Reader is responding but socket.recv() returns empty or hangs. Possible causes:
- Reader closed connection
- Reader is not sending continuously
- Socket timeout needs adjustment

---

## Solution: Configure Reader for Tag Reading

The test output shows the reader responds to commands. You likely need to:

1. **Set frequency region** (for Malaysia):
   ```
   Command: Region MY (920-925 MHz)
   ```

2. **Set RF power**:
   ```
   Command: Power 30 dBm (adjust as needed)
   ```

3. **Start inventory** with antenna mask:
   ```
   Command: Start inventory on all 8 antennas (0xFF)
   ```

The enhanced test does these automatically:
```powershell
python .\tools\tcp_test_advanced.py 192.168.1.100 8088
```

---

## Expected Behavior After Configuration

**With tags near antenna:**
```
[TCP DEBUG] Received 65 bytes: ...
[SEUIC DEBUG] Auto-detect: trying JSON parse...
[SEUIC DEBUG] ✅ Tag parsed: EPC=E2801190..., RSSI=-45
[TCP] ✅ Tag detected: EPC=E2801190...
✓ TAG RECEIVED: EPC=E2801190..., RSSI=-45, Antenna=1
```

**Without tags:**
```
[TCP DEBUG] Received 65 bytes: {"code":1000,"data":{"param":"Success"}...}
[SEUIC DEBUG] Auto-detect: trying JSON parse...
(No tag output - this is status, not tag data)
```

---

## GUI Integration

Once tags are confirmed working via CLI test:

1. **Connect via GUI:**
   - Select "TCP/IP Reader" connection type
   - Enter IP: `192.168.1.100`
   - Enter Port: `8088`
   - Click "Connect"

2. **Start Reading:**
   - Click "Start Read" button
   - Tags should appear in the RFID Inventory table

3. **If tags still don't appear:**
   - Check `is_reading` flag (SDK must have called `start_reading()`)
   - Check database is initialized
   - Check `_on_tag_received()` callback in MainWindow
   - Check UI queuing/display logic

---

## Debug Console Output Locations

| Component | Log Lines | What to Check |
|-----------|-----------|---------------|
| TCP Layer | `[TCP] ...` | Connection, commands sent, bytes received |
| Protocol Layer | `[SEUIC DEBUG] ...` | Buffer parsing, format detection, tag extraction |
| SDK Layer | `[SDK] ...` | Callback invocation, database insert, signal emit |
| GUI Layer | Console or logger | Table updates, statistics |

---

## Common Issues & Solutions

| Issue | Symptoms | Fix |
|-------|----------|-----|
| No data received | `[TCP] Connected` but no `[TCP DEBUG]` lines | • Check antenna is connected • Verify RF power • Check reader is transmitting |
| Wrong format detected | `[SEUIC DEBUG]` but no tag output | Protocol auto-detect should handle; if not, check raw data format |
| Tags parsed but not displayed | Parser succeeds but UI blank | Check `sdk_controller.start_reading()` called; check database; check UI signal connections |
| Connection timeout | `[TCP] Connection timeout` | • Check IP/port are correct • Verify firewall • Test with tcp_diagnose.py |

---

## Collecting Debug Information

To help troubleshoot, collect and share:

1. **Network diagnostics:**
   ```powershell
   python .\tools\tcp_diagnose.py 192.168.1.100 8088 | tee diagnostics.txt
   ```

2. **TCP test output:**
   ```powershell
   python .\tools\tcp_test.py 192.168.1.100 8088 > tcp_test_output.txt 2>&1
   # Then scan a tag and wait 10 seconds before Ctrl+C
   ```

3. **GUI console output:**
   - Run `python .\src\main.py`
   - Connect and try to read tags
   - Copy console output (all `[TCP]`, `[SEUIC]`, `[SDK]` lines)

Share these outputs for detailed analysis.

---

## References

- **Config File**: `config/config.json` - Check TCP reader settings
- **TCP Client**: `src/tcp_client.py` - Connection logic, protocol handler setup
- **Protocol**: `src/protocols/seuic_protocol.py` - Format detection and parsing
- **SDK Controller**: `src/sdk_controller.py` - Data flow orchestration
- **UI Handler**: `src/ui/main_window.py` - Tag display logic
