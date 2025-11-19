# Hardware Antenna Troubleshooting Guide

## Problem: Tags Work with Handheld Scanner But NOT with Your Antenna/Reader Setup

**Good news:** Your tags are working! ✅
**Issue:** Reader antenna is not detecting them. This is **NOT** a software bug.

---

## Quick Diagnostics (Start Here)

### Step 1: Visual Inspection (2 minutes)

Checklist before running any tests:

- [ ] **Antenna Cable Connected?**
  - Check firm connection at reader antenna port
  - Look for any bent pins or corrosion
  - Try wiggling the connector (should not move)

- [ ] **Reader Power LED On?**
  - Green/Blue LED should be lit
  - If off → Check power supply and cable

- [ ] **Network Cable Connected?**
  - RJ45 connection to reader should be firm
  - Check LED indicators on port (should be lit)

- [ ] **Antenna Physically Present?**
  - Antenna should be firmly connected
  - Check it's not a broken/damaged antenna

- [ ] **Antenna Type Correct?**
  - SEUIC UF3-S uses **UHF (920-925 MHz for Malaysia)**
  - If antenna is for WiFi/cellular → Won't work

---

### Step 2: Run Antenna Diagnostic Tool

```powershell
cd C:\Users\Bing\Documents\Work_Khairul\Fixmount Project\RFID_SDK
python .\tools\antenna_diagnostics.py 192.168.1.100 8088
```

**What it tests:**
1. ✅ Reader responds to commands
2. ✅ RF power can be set (10, 20, 30 dBm)
3. ✅ Antenna masks work (switch antennas)
4. ✅ **Reads tags for 10 seconds** (place tag near antenna!)
5. ✅ Stop command works

**Expected output with working antenna:**
```
✓ Version Check: PASS
✓ Power Levels: PASS
✓ Antenna Mask: PASS
✓ Tag Detection: PASS ← You should see this!
✓ Stop Reading: PASS
```

**If Tag Detection shows FAIL → Continue troubleshooting below**

---

## Antenna Connection Issues

### Issue A: Antenna Cable Not Connected/Loose

**Symptoms:**
- Reader responds to commands but no tags detected
- Antenna_diagnostics test shows: `Tag Detection: FAIL`
- LED on antenna port not lit

**Solution:**
1. Power off the reader completely
2. Unplug antenna cable from reader
3. **Inspect connector:**
   - Look for bent pins on reader (use magnifying glass)
   - Look for bent metal inside antenna connector
   - Check for corrosion/oxidation

4. **Reconnect firmly:**
   - Insert antenna connector straight in
   - Turn slightly clockwise until snug
   - Should NOT rotate more than 1/8 turn

5. Check LED on antenna port → Should be lit green/blue

6. Re-run diagnostic:
   ```powershell
   python .\tools\antenna_diagnostics.py 192.168.1.100 8088
   ```

---

### Issue B: Wrong Antenna Type

**Symptoms:**
- Antenna is connected but reads nothing
- Antenna isn't labeled "UHF" or "RFID"
- Antenna is for WiFi, cellular, or other frequency

**SEUIC UF3-S Requirements:**
- **Frequency:** UHF (920-925 MHz) for Malaysia
- **Impedance:** 50 Ohm
- **Connector Type:** SMA or N-type (depends on your model)
- **Gain:** Typically 5-9 dBi

**Fix:**
1. Verify antenna label says: "920-925 MHz" or "UHF RFID"
2. If wrong frequency → Replace antenna with correct one
3. If unsure → Contact reader manufacturer for specs

---

### Issue C: Antenna Damaged

**Symptoms:**
- Antenna visibly broken/bent
- No response when RF power is set to 30 dBm
- All diagnostic tests fail

**Check for:**
- Bent antenna radiator (the stick part)
- Cracked connector
- Corroded connector pins

**Fix:**
1. Replace antenna with new one (UHF 920-925 MHz)
2. Reconnect and re-test

---

## RF Power Not Reaching Antenna

### Issue D: Power Supply Problem

**Symptoms:**
- Antenna connected but reader won't set power level
- Diagnostic test shows: `Power Levels: FAIL`
- Reader LED is dimmer than normal

**Solution:**
1. Check power supply cable connected firmly
2. Try different power outlet
3. Measure voltage (should be correct V for your reader)
4. Try power reset: Unplug 30 seconds, reconnect

---

### Issue E: Reader RF Output Disabled

**Symptoms:**
- Power setting commands accepted but tags still not detected
- All diagnostics pass EXCEPT tag detection

**Possible causes:**
1. **Reader in Sleep Mode** → Need to activate RF
2. **Regional Frequency Mismatch** → Set to Malaysia (920-925)
3. **Antenna Not Enabled** → Check reader settings

**Solution:**

Check reader manual for:
- [ ] RF output enable setting
- [ ] Region set to Malaysia (MY) or 920-925 MHz
- [ ] Check if reader needs "warm-up" time after power

**Or run enhanced configuration:**
```powershell
# This sets region + power + starts inventory
python .\tools\tcp_test_advanced.py 192.168.1.100 8088
```

---

## Tag Sensitivity/Distance Issues

### Issue F: Tags Too Far From Antenna

**Symptoms:**
- Handheld scanner reads tags from distance
- Your antenna only reads tags when very close
- Diagnostic shows occasional tag detection

**RFID Range Factors:**
- **Antenna power:** 10 dBm = ~1m, 30 dBm = ~5-8m
- **Tag quality:** Different tag brands have different sensitivities
- **Antenna gain:** Higher gain = longer range
- **Environmental:** Metal objects reduce range

**Solution:**
1. In antenna_diagnostics test → Keep tag **VERY CLOSE** to antenna (5-10 cm)
2. Try different positions around antenna
3. Try maximum power (30 dBm):
   ```python
   # In test, power is already set to 30 dBm
   ```

4. If still no detection → Tag may need different frequency

---

### Issue G: Tag Frequency Mismatch

**Symptoms:**
- Handheld scanner reads tags fine
- Your antenna never detects any tag
- All diagnostics pass except tag detection

**Possible causes:**
1. Tags created in different region (US/EU/China instead of Malaysia)
2. Handheld scanner auto-detects frequency, but your reader needs manual config
3. Reader needs frequency band change

**Solution:**

Check your tag RFID chips:
- Do they say "920-925 MHz" or "UHF"?
- Or do they say "US" / "902-928 MHz"?

**To fix:**
1. **If tags are 902-928 MHz (US):**
   - They work in Malaysia but reader must be configured
   - Run: `python .\tools\tcp_test_advanced.py 192.168.1.100 8088`
   - This sets region to Malaysia but tries auto-detect

2. **If tags are EU (865-868 MHz):**
   - They WON'T work with Malaysia reader
   - Need different tags

3. **Verify with handheld scanner:**
   - What region/frequency does it show?
   - Configure your reader to match

---

## Step-by-Step Antenna Testing Procedure

### Full Test (20 minutes)

**1. Power cycle reader:**
```powershell
# Unplug power from reader for 30 seconds, then reconnect
```

**2. Check connections:**
```powershell
# Run diagnose to verify reader responds
python .\tools\tcp_diagnose.py 192.168.1.100 8088
# Expected: Host reachable, Port OPEN
```

**3. Run full antenna diagnostics:**
```powershell
python .\tools\antenna_diagnostics.py 192.168.1.100 8088
```

**4. Place actual RFID tag near antenna:**
- When prompted "PLACE RFID TAG NEAR ANTENNA NOW"
- Hold tag 5-10 cm away from antenna
- Move around antenna slowly

**5. Check results:**
- [ ] If `Tag Detection: PASS` → Antenna is working! ✅
- [ ] If `Tag Detection: FAIL` → Check issues below

---

## Detailed Troubleshooting Matrix

| Symptom | Most Likely Cause | Test | Fix |
|---------|-------------------|------|-----|
| No response to any command | Reader not connected | Run `tcp_diagnose.py` | Check IP/port, network, power |
| Commands work but no tags | Antenna not connected | Visually inspect | Reconnect antenna cable |
| Commands work but wrong antenna | Multiple antennas present | Run antenna_diagnostics with mask test | Check which antenna is connected |
| Power can't be set | RF output disabled | Check reader manual | Enable RF/check region setting |
| Tags detected close only | Power too low | Run diagnostics with 30 dBm | Antenna working but low power |
| Tags never detected | Frequency mismatch | Check handheld scanner | Reprogram reader or get new tags |
| Intermittent tag detection | Antenna connection loose | Try wiggling connector | Reseat antenna firmly |

---

## Advanced Hardware Checks

### RF Power Measurement (Optional)

If you have RF measurement equipment:

**Expected values with antenna at 30 dBm:**
- Output power: 30 dBm (1 Watt)
- VSWR (antenna match): < 2:1 (best is ~1.2:1)
- Impedance: 50 Ohm

**If VSWR > 3:1:**
- Antenna mismatch issue
- Cable may be damaged
- Connector corroded

### Signal Strength (RSSI) Check

Handheld scanner shows RSSI (Received Signal Strength):
- **Weak (-70 dBm):** Distance tags, low antenna gain
- **Normal (-45 to -55 dBm):** Good signal
- **Strong (-30 dBm):** Tag very close

Compare:
- RSSI on handheld: ___ dBm
- RSSI on your antenna: ___ dBm
- Should be similar for same distance

---

## Quick Reference: Antenna Commands

```python
# From SDK command builder - all tested working:

# Set power 30 dBm (maximum)
build_set_power_command(30)

# Enable antenna 1 only (binary: 00000001)
build_start_inventory_command(0x01)

# Enable antenna 1 and 2 (binary: 00000011)
build_start_inventory_command(0x03)

# Enable ALL 8 antennas (binary: 11111111)
build_start_inventory_command(0xFF)

# Stop reading
stop_reading()
```

---

## When to Contact Manufacturer

Contact SEUIC support if:
- [ ] Antenna appears physically damaged
- [ ] Power supply not working
- [ ] Reader won't accept any commands
- [ ] Reader shows error messages
- [ ] Multiple antennas all fail to detect tags

**Provide them:**
1. Reader model and serial number
2. Output from `antenna_diagnostics.py`
3. Antenna model and specifications
4. Description of what handheld scanner can do

---

## Next Steps After Antenna Fixed

Once antenna is working and tags detect:

### 1. Test with GUI Application
```powershell
python .\src\main.py
# Select TCP/IP Reader
# Enter 192.168.1.100 : 8088
# Click Start Read
# Tags should appear in RFID Inventory table
```

### 2. If GUI still blank after antenna fixed
- Check "Start Read" button is clicked
- Check database file exists: `data/rfid_readings.db`
- Run with console to see debug messages:
  ```powershell
  python .\src\main.py 2>&1 | tee gui_debug.txt
  ```
- Share `gui_debug.txt` for analysis

### 3. Export and Validate Data
```powershell
# Once tags appear in GUI, export to verify:
# File → Export As → CSV
# Check tags are in the CSV file
```

---

## Support Resources

- **Antenna_diagnostics tool:** `tools/antenna_diagnostics.py`
- **TCP test tool:** `tools/tcp_test_advanced.py`
- **Network diagnostic:** `tools/tcp_diagnose.py`
- **Documentation:** `TCP_TROUBLESHOOTING.md`
- **Reader manual:** Check manufacturer docs for region/power settings

---

**Version:** 1.0  
**Date:** November 18, 2025  
**For:** RFID SDK v1.0.3 + SEUIC UF3-S reader
