# Tags Not Displaying - Quick Fix Guide

## Problem Summary

**Issue:** Tag EPC (BBF9416ABCDD35) not appearing in SDK inventory table  
**Root Cause:** Reader is sending only status responses (`{"code":1000,"data":{"param":"Success"}}`) but NOT actual tag data

## The EPC Format is Already Correct ✅

The SDK already stores and displays EPCs in **hexadecimal format**. The EPC `BBF9416ABCDD35` is already hex. This is NOT the issue.

## The Real Issue: Reader Not Sending Tag Data

The reader acknowledges commands but doesn't transmit tag readings when tags are detected. This means the reader needs configuration changes.

---

## Solution: Configure Reader to Send Tag Data

### Option 1: Check Reader Web Interface (RECOMMENDED)

1. **Open browser and go to:** `http://192.168.1.100`

2. **Login** (check manual for credentials, typically `admin/admin`)

3. **Find these settings:**
   - **Communication Mode / Output Mode**
     - ✅ Set to: **TCP/IP** or **Network**
     - ❌ NOT: RS232, USB, or Storage

   - **Data Upload / Auto-Report**
     - ✅ Enable: **Auto Upload**
     - ✅ Enable: **Real-time Report**
     - ❌ Disable: **Buffer Mode** or **Storage Mode**

   - **Output Format**
     - ✅ Set to: **JSON** (recommended)
     - Alternative: **Binary** (SDK supports both)

   - **TCP Settings**
     - ✅ Port: **8088**
     - ✅ Mode: **Server** or **Client**

   - **Frequency**
     - ✅ Set to: **920-925 MHz** (Malaysia)
     - Or: **China** (920-925 MHz)

   - **Antenna**
     - ✅ Enable: **Channel 1** (or all channels)
     - ✅ Power: **26-33 dBm**

4. **Save Settings**

5. **Restart Reader** (power cycle)

6. **Test Again**

---

### Option 2: Use Diagnosis Script

Run the diagnosis tool to see exactly what the reader sends:

```bash
python diagnose_tag_issue.py
```

**What to look for:**
- ✅ If you see your EPC in the responses → Parser needs update
- ❌ If you only see "Success" messages → Reader config issue
- ❌ If no responses at all → Connection issue

**Hold tag near antenna during the 60-second test!**

---

### Option 3: Test with Official Software

1. **Download SEUIC AutoID software** (if available)
2. **Connect to 192.168.1.100:8088**
3. **Start inventory**
4. **Check if tag appears**

**Result:**
- ✅ **Tag appears**: Reader works, capture the protocol
- ❌ **Tag doesn't appear**: Hardware/frequency issue

---

## Common Reader Configuration Issues

### Issue 1: Buffer Mode Enabled
**Problem:** Reader stores tags internally, doesn't auto-send  
**Fix:** Disable "Buffer Mode", enable "Auto-Report"

### Issue 2: Wrong Output Mode
**Problem:** Reader configured for RS232/USB, not TCP/IP  
**Fix:** Set output mode to "TCP/IP" or "Network"

### Issue 3: TCP Mode is "Client"
**Problem:** Reader expects to connect OUT, not accept connections  
**Fix:** Set TCP mode to "Server" or configure as passive

### Issue 4: Data Format is Binary (but parser expects JSON)
**Problem:** Reader sends binary but SDK expects JSON  
**Fix:** Either change reader to JSON, OR change SDK to binary:
```python
# In src/tcp_client.py line 28
self.protocol = SEUICProtocol(data_format=SEUICProtocol.FORMAT_BINARY)
```

### Issue 5: Trigger Mode
**Problem:** Reader waits for button press or external trigger  
**Fix:** Set read mode to "Continuous" or "Auto"

### Issue 6: Frequency Mismatch
**Problem:** Reader on 902-928 MHz, tag only works 920-925 MHz  
**Fix:** Set reader to China/Malaysia frequency (920-925 MHz)

---

## Verify Reader is Actually Reading Tags

### Physical Indicators

**Check reader LEDs:**
- 🟢 **Green steady**: Reader powered on
- 🟡 **Yellow blinking**: Reading/scanning active
- 🔵 **Blue blink**: Tag detected

**If no tag detection LED:**
- Tag too far (try 10-30 cm)
- Wrong frequency
- Antenna disconnected
- Tag damaged/incompatible

---

## Step-by-Step Diagnostic Process

### Step 1: Run Diagnosis Tool
```bash
python diagnose_tag_issue.py
```
Hold tag near antenna during 60-second scan.

### Step 2: Analyze Results

**Scenario A: No responses at all**
- Check network connection
- Check reader is powered on
- Check IP/Port are correct

**Scenario B: Only "Success" responses**
- Reader config issue (auto-report disabled)
- Reader not detecting tag (frequency/distance)
- Wrong reader mode (buffer/trigger)

**Scenario C: Tag EPC appears in responses**
- ✅ Reader working!
- Share the hex/ASCII output
- We'll update SDK parser

### Step 3: Check Web Interface

1. Open `http://192.168.1.100`
2. Screenshot the settings page
3. Look for:
   - Communication mode
   - Auto-report settings
   - Frequency settings
   - Antenna settings

### Step 4: Power Cycle

After changing settings:
1. Power OFF reader
2. Wait 30 seconds
3. Power ON reader
4. Wait for full boot
5. Test again

---

## If Reader Sends Tag Data in Wrong Format

If diagnosis shows tag data BUT in different format:

### Example: Binary Format
```
HEX: a00e01d4010ce28011700000020123456789...
```

**Fix:** Change SDK to binary mode:
```python
# Edit src/tcp_client.py line 28
self.protocol = SEUICProtocol(data_format=SEUICProtocol.FORMAT_BINARY)
```

### Example: Different JSON Structure
```json
{"tags":[{"epc":"BBF9416ABCDD35","rssi":-45}]}
```

**Fix:** Update JSON parser to handle this structure.

---

## Quick Test Commands

### Test 1: Check Connection
```bash
ping 192.168.1.100
```

### Test 2: Check Port Open
```bash
telnet 192.168.1.100 8088
```
(Press Ctrl+C to exit)

### Test 3: Raw Data Capture
```bash
python debug_reader_raw.py
```

### Test 4: Full Diagnosis
```bash
python diagnose_tag_issue.py
```

---

## Expected Behavior When Fixed

Once properly configured, you should see:

1. **Run SDK:**
   ```bash
   python main.py
   ```

2. **Connect via TCP/IP:**
   - IP: 192.168.1.100
   - Port: 8088
   - Click "Connect"

3. **Start Reading:**
   - Click "Start Read" or press Ctrl+R

4. **Hold tag near antenna**

5. **Tag appears in table:**
   ```
   Timestamp          | EPC            | RSSI  | Device | Ant | Type | Count
   2025-01-17 14:30:22| BBF9416ABCDD35 | -45   | UF3S   | 1   | UHF  | 1
   ```

6. **Tag updates when scanned again:**
   - Count increments
   - RSSI updates
   - Timestamp updates
   - Row highlights yellow

---

## Contact Info for Further Help

If issue persists after trying all steps:

**Provide:**
1. Output from `diagnose_tag_issue.py`
2. Screenshots of reader web interface
3. Reader model and firmware version
4. Tag specifications (frequency, type)

**We need to see:**
- What the reader actually sends (hex dump)
- Reader configuration settings
- Whether tag appears in official software

---

## Summary Checklist

**Before contacting for help, verify:**

- [ ] Reader is powered on and connected
- [ ] PC can ping 192.168.1.100
- [ ] Tag is physically near antenna (< 30 cm)
- [ ] Reader web interface settings checked
- [ ] Auto-report / Auto-upload is ENABLED
- [ ] Output mode set to TCP/IP
- [ ] Frequency set to 920-925 MHz
- [ ] Reader has been power cycled after changes
- [ ] Diagnosis script has been run
- [ ] Tag tested with different orientations
- [ ] Tried multiple tags (if available)

---

**Last Updated:** January 17, 2025  
**Status:** Reader configuration required  
**Next Step:** Run `python diagnose_tag_issue.py` with tag near antenna
