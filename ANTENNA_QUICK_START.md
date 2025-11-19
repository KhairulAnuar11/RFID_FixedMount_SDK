# Antenna Issue - Quick Start Troubleshooting

## Your Problem
✅ Tags work with handheld scanner  
❌ Antenna doesn't detect any tags  
⚠️ Not a software bug - it's hardware configuration

---

## 60-Second Diagnostic

```powershell
cd "c:\Users\Bing\Documents\Work_Khairul\Fixmount Project\RFID_SDK"
python .\tools\antenna_diagnostics.py 192.168.1.100 8088

# When prompted: Place RFID tag near antenna
# Wait 10 seconds
```

**If result says `Tag Detection: PASS` → Antenna is working! Skip to "Success" below**

**If result says `Tag Detection: FAIL` → Continue troubleshooting**

---

## If Antenna Fails - Test in This Order

### Test 1: Physical Antenna Check (2 min)
```
□ Antenna cable connected firmly to reader port?
□ Antenna connector has no bent pins?
□ No corrosion/discoloration on connector?
□ LED on antenna port is lit?

If ANY is NO → Reseat cable and test again
```

### Test 2: Test Each Antenna Port (10 min)
```
Reader may have multiple antenna ports: ANT1, ANT2, ANT3, ANT4

For each port:
1. Move antenna cable to that port
2. Run: python .\tools\antenna_diagnostics.py 192.168.1.100 8088
3. Place tag near antenna during 10-second test
4. Record: PASS or FAIL

Result:
- One port PASS → Use that port! ✅
- All ports FAIL → Check antenna type (see Test 3)
```

### Test 3: Antenna Type Check (2 min)
```
Check antenna label or manual:

Looking for ANY of these:
✅ GOOD: "UHF", "920-925 MHz", "RFID", "50 Ohm"
❌ WRONG: "WiFi", "2.4GHz", "Cellular", "802.11"

If label says WiFi/Cellular:
→ You have WRONG ANTENNA
→ Replace with UHF RFID antenna
```

### Test 4: Tag Compatibility Check (2 min)
```
Compare handheld scanner vs your reader:

Handheld scanner frequency: ___________ MHz
Reader frequency: 920-925 MHz (Malaysia)

If different:
- Option A: Get new RFID tags matching 920-925 MHz
- Option B: Reprogram reader to match your tags (advanced)
```

### Test 5: Cable Quality Check (2 min)
```
Check antenna cable:

□ Is cable visibly damaged/kinked?
□ Is cable too long (>5 meters)?
□ Is cable coiled tightly (creates noise)?

If YES to any:
→ Use shorter cable or replace with shielded cable
```

---

## Decision Tree

```
Does antenna_diagnostics show "Tag Detection: PASS"?
│
├─ YES → Antenna is working!
│        Jump to "Success" section below ✅
│
└─ NO → Continue
         │
         Test each antenna port individually:
         │
         ├─ One port works? → Use that port ✅
         │
         ├─ All ports fail? → Check antenna type
         │                   Is it UHF/RFID? NO → Replace antenna
         │                                   YES → Check cable quality
         │
         └─ Cable damaged? → Replace cable
                           OR try shorter cable
```

---

## Success - What to Do Next

Once `antenna_diagnostics.py` shows tags detected:

### Step 1: Verify in GUI
```powershell
# Start GUI application
python .\src\main.py

# In GUI window:
# 1. Select "TCP/IP Reader"
# 2. Enter: 192.168.1.100
# 3. Enter: 8088
# 4. Click "Connect"
# 5. Click "Start Read"
# 6. Place tags near antenna
# 7. Tags should appear in RFID Inventory table
```

### Step 2: Export & Verify
```
Menu → File → Export As → CSV

Check CSV file contains your tags
```

### Step 3: Done! 🎉
Your SDK is now fully functional with working antenna.

---

## Quick Command Reference

```powershell
# Main antenna test
python .\tools\antenna_diagnostics.py 192.168.1.100 8088

# Advanced TCP test with config
python .\tools\tcp_test_advanced.py 192.168.1.100 8088

# Network diagnostics
python .\tools\tcp_diagnose.py 192.168.1.100 8088

# GUI application
python .\src\main.py

# Debug mode (see console output)
python .\src\main.py 2>&1
```

---

## Common Issues & Fixes

| Symptom | Most Likely | Fix |
|---------|-------------|-----|
| Antenna doesn't respond | Loose cable | Reseat antenna firmly |
| One port works, others don't | Multiple ports | Use working port |
| Antenna won't accept commands | Wrong frequency | Check antenna label |
| Tags detected in test, not GUI | GUI not configured | Re-run with GUI startup |
| Cable appears damaged | Bad cable | Replace with RFID cable |
| Never shows tags on any port | Wrong antenna | Replace with UHF antenna |

---

## Support Info

**If still stuck:**

Run diagnostic and save output:
```powershell
python .\tools\antenna_diagnostics.py 192.168.1.100 8088 | tee diagnostic_$(Get-Date -Format 'yyyyMMdd').txt
```

Provide:
- Output from antenna_diagnostics.py
- Antenna model/frequency
- Reader model
- Description: "Handheld works but antenna doesn't"

---

## Key Points to Remember

✅ **Software is working** - No code changes needed  
✅ **Network is working** - Reader responds to commands  
✅ **Protocol is working** - Data parsing is correct  
❌ **Hardware is not working** - Antenna not detecting tags  

**Solution:** Fix antenna hardware, not software.

---

## Timeline

- **5 min** - Check antenna cable connection
- **10 min** - Test each antenna port
- **5 min** - Verify antenna type  
- **5 min** - Verify tag compatibility
- **5 min** - Test in GUI application

**Total: 30 minutes to identify and fix**

---

**Status:** Your issue is hardware antenna configuration.  
**Action:** Start with antenna cable check above.  
**Result:** Should see tags in diagnostic within 30 minutes.

---

**Last Updated:** November 18, 2025
