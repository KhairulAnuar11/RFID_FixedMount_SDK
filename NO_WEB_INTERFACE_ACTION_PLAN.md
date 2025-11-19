# No Web Interface - Hardware Configuration Guide

## Status Summary

**Finding:** The reader does NOT have a web management interface (port 8080 is not accessible).

**What We Discovered:**
- Reader DOES respond to TCP commands on port 8088
- Reader ONLY sends JSON acknowledgments (code: 1000, Success messages)
- Reader NEVER sends actual tag EPC data
- **This is a HARDWARE issue, not a software issue**

---

## Root Cause Analysis

The reader has been configured (via unknown method) to be in **status-only mode** instead of **tag output mode**. Since there's no web interface, this must be changed via one of these methods:

1. **Physical hardware reset** ← Most likely solution
2. **Serial/USB configuration** (if available)
3. **Binary protocol configuration commands** (advanced)

---

## Action Plan - Try These Steps

### STEP 1: Visual Hardware Inspection (2 minutes)

Before running any diagnostics, verify the physical setup:

- [ ] **Antenna cable firmly connected** to reader antenna port
  - Should not wiggle or move
  - No bent pins on connector or reader port
  - Check for corrosion/discoloration

- [ ] **Antenna LED indicator** on reader
  - Should be lit (green or blue) when powered
  - If off → Antenna not being detected

- [ ] **Antenna type correct**
  - Must be UHF antenna (920-925 MHz for Malaysia)
  - Not WiFi, cellular, or other frequency band

- [ ] **Tag is genuine/compatible**
  - Test with tag that works on handheld scanner
  - Check tag EPC code is readable

### STEP 2: Try Different Antenna Ports (5 minutes)

If reader has multiple antenna ports (ports 1-8):

```
1. Power off reader completely
2. Move antenna cable to DIFFERENT PORT on reader
3. Power back on
4. Wait 30 seconds for reader to boot
5. Run diagnostic (see STEP 3)
6. If still fails, try next port
```

### STEP 3: Run Antenna Diagnostic Tool

This tool tests if reader hardware is detecting tags:

```powershell
cd "C:\Users\Bing\Documents\Work_Khairul\Fixmount Project\RFID_SDK"
python tools/antenna_diagnostics.py 192.168.1.100 8088
```

**What to watch for:**
- When it says "Reading tags for 10 seconds..."
- **Place your RFID tag VERY CLOSE to the antenna** (2-5 cm away)
- Keep it there for entire 10-second period

**Expected outputs:**

**GOOD** (antenna working):
```
Tag Detection: PASS ✓
Received 5+ tag detections
```

**BAD** (antenna not working):
```
Tag Detection: FAIL ✗
Received 0 tag detections
```

### STEP 4: If Antenna Passes - Try Factory Reset

If antenna diagnostics shows `PASS` but tags still don't appear in SDK:

The reader is detecting tags but not outputting them to the network.

**Solution: Factory Reset**

```
1. Power off reader completely
2. Wait 30 seconds
3. Power back on
4. Hold RESET button (if visible) for 10 seconds with power on
5. Wait 3 minutes for full reset
6. Re-run antenna diagnostic
```

### STEP 5: If Antenna Fails - Check Multiple Ports

If antenna diagnostics shows `FAIL`:

```
1. Move antenna to Port 2, repeat diagnostic
2. Move antenna to Port 3, repeat diagnostic  
3. Move antenna to Port 4, repeat diagnostic
4. ... up to Port 8 if available
```

**Track results:**
- Port 1: PASS / FAIL
- Port 2: PASS / FAIL
- Port 3: PASS / FAIL
- etc.

If ANY port shows PASS → Move antenna to that port permanently

### STEP 6: If All Ports Fail - Hardware Issue

If antenna diagnostic fails on ALL ports:

**Possible causes:**
1. Antenna cable damaged/broken
2. Antenna connector pin damage
3. Reader antenna port hardware failure
4. Antenna itself is broken

**Solution:**
- Try different antenna cable (borrow if needed)
- Try different antenna (borrow if needed)
- Check reader warranty (may need replacement)

---

## Alternative: Serial Configuration (If Available)

If reader has **USB or Serial connection**, you might be able to configure it that way:

```powershell
# Check for serial ports
Get-CimInstance Win32_SerialPort
```

If you see COM ports, you might be able to configure the reader via serial terminal.

---

## Quick Reference - Command Discovery Results

**Commands that received responses:**
- `A006020100FC0D` (SET_OUTPUT_CONFIG) → Success response
- `A00201F20D` (Get output mode) → Success response
- `A00501FF08F50D` (START_INVENTORY + flag 0x08) → Success response
- `A0060501FF01F80D` (EXTENDED START_INVENTORY) → Success response  
- `A0050702 08EA0D` (SET_REGION variant) → Success response

**But NONE of these outputted tag EPC data** - confirms reader is in status-only mode at hardware level.

---

## Success Criteria

Once fixed, you should see:

1. **Antenna Diagnostic** shows `Tag Detection: PASS ✓`
2. **With tag near antenna**, diagnostic detects 5+ tags
3. Run SDK: `python src/main.py`
4. **RFID Inventory table displays:**
   - EPC (tag identifier in big-endian hex format)
   - RSSI (signal strength)
   - Timestamp
   - Device ID

---

## Do This Now

Pick the most likely scenario and follow those steps:

### **Scenario A: Antenna looks fine, but diagnostics fail**
→ Follow STEP 3-5 (try different ports, factory reset)

### **Scenario B: Not sure about antenna condition**
→ Follow STEP 1 (visual inspection), then STEP 3

### **Scenario C: Want to try everything**
→ Follow STEP 1, 2, 3, 4, 5, 6 in order

---

## Need Help?

If you get stuck:
1. Run antenna diagnostic and share the output
2. Check antenna port LED - is it lit?
3. Confirm tag works with handheld scanner
4. Try different RFID tag to rule out tag issue

The **antenna diagnostic tool** is your best friend here - it will tell you exactly what's working and what's not.
