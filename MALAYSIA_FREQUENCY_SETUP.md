# Malaysia RFID Frequency Configuration

## ⚠️ CRITICAL: Frequency Band Issue

**Problem**: Your RFID reader may be configured for the wrong frequency band, preventing it from reading Malaysian tags.

**Malaysia RFID Frequency**: **919-923 MHz**

Common reader default frequencies:
- 🇺🇸 FCC (USA): 902-928 MHz ❌ (Too wide, includes Malaysia but may not work)
- 🇪🇺 ETSI (Europe): 865-868 MHz ❌ (Wrong band entirely)
- 🇨🇳 China: 920.5-924.5 MHz ⚠️ (Close but not exact)
- 🇰🇷 Korea: 917-923.5 MHz ✅ (Closest match)
- 🇲🇾 Malaysia: 919-923 MHz ✅ (Exact)

---

## Solution 1: Web Interface (Recommended)

### Step 1: Access Reader Web Interface
```
http://192.168.1.100
```

### Step 2: Login
- **Username**: admin (or check reader manual)
- **Password**: admin / admin1234 (common defaults)

### Step 3: Navigate to Settings
Look for:
- "Region Settings"
- "Frequency Configuration"
- "RF Settings"
- "System Configuration"

### Step 4: Change Region
Set to:
1. **First choice**: Malaysia (919-923 MHz)
2. **Second choice**: Korea (917-923.5 MHz)
3. **Third choice**: Custom → Min: 919 MHz, Max: 923 MHz

### Step 5: Save and Restart
- Click "Save" or "Apply"
- Restart the reader (power cycle)
- Wait 30 seconds for initialization

---

## Solution 2: Configuration Script

Run the configuration script:

```bash
python configure_malaysia_region.py
```

This will:
1. Connect to reader
2. Try multiple region configuration commands
3. Set RF power to 30 dBm
4. Report results

**Note**: Script may not work if reader requires web interface configuration.

---

## Solution 3: SEUIC Reader App

If your reader came with SEUIC software:

1. Install SEUIC Reader Configuration Tool
2. Connect to reader (192.168.1.100:8088)
3. Go to "Region Settings"
4. Select "Malaysia" or "Korea"
5. Click "Write to Reader"
6. Restart reader

---

## Verification

### Check Current Frequency

**Via Web Interface:**
1. Open http://192.168.1.100
2. Look for current region/frequency display
3. Should show: 919-923 MHz

**Via Reader Display:**
- Some readers show frequency on LCD/LED display
- Check for "Region: MY" or "Freq: 919-923"

### Test After Configuration

1. **Restart Reader**: Power cycle completely
2. **Launch SDK**: `.\launch_app.bat`
3. **Connect**: TCP/IP 192.168.1.100:8088
4. **Start Read**: Click "Start Read" button
5. **Scan Tag**: Hold tag (EPC: BBF9416ABCDD35) near antenna
6. **Verify**: Tag should appear in table

---

## Why This Matters

### Frequency Mismatch Effects:
- ❌ **Tags not detected** - Reader operating outside tag's frequency
- ❌ **Weak signal** - Tags respond but signal too weak
- ❌ **Interference** - Operating on illegal frequency in Malaysia

### Correct Frequency Benefits:
- ✅ **Maximum range** - Tags respond at full strength
- ✅ **Legal operation** - Compliant with Malaysian regulations
- ✅ **Reliable reading** - Consistent performance

---

## Malaysian RFID Regulations

**MCMC (Malaysian Communications and Multimedia Commission)**:
- **Frequency Band**: 919-923 MHz
- **Max Power**: 2W ERP (Effective Radiated Power)
- **Bandwidth**: 4 MHz
- **Standard**: EN 302 208 / ETSI

**Important**: Operating outside this band is **illegal** in Malaysia.

---

## RF Power Settings

For Malaysia:
- **Recommended**: 27-30 dBm (500mW - 1W)
- **Maximum**: 33 dBm (2W) - check local regulations
- **Indoor**: 27 dBm is usually sufficient
- **Outdoor**: 30 dBm for longer range

---

## Troubleshooting

### Problem: Can't Change Frequency via Web Interface

**Solution**:
1. Check if your account has admin privileges
2. Try factory reset (consult manual)
3. Contact SEUIC support with serial number
4. Reader may be locked to specific region (hardware)

### Problem: Frequency Changes but Tags Still Not Read

**Check**:
1. ✅ Antenna properly connected
2. ✅ Antenna matches frequency (919-923 MHz antenna)
3. ✅ Tags are UHF tags for 919-923 MHz
4. ✅ RF power is enabled (not set to 0)
5. ✅ Reader restarted after frequency change

### Problem: Reader Shows "Invalid Region"

**Solution**:
- Your reader model may not support Malaysia region
- Use "Korea" region as closest alternative
- Use "Custom" mode with manual frequency entry

---

## Alternative: Check Reader Documentation

Your SEUIC UF3-S manual should have:
- Section on "Regional Settings"
- List of supported regions
- Frequency configuration procedure
- Factory reset instructions

Common manual sections:
- Chapter 3: Configuration
- Section 5.2: RF Parameters
- Appendix A: Region Codes

---

## Quick Reference

| Region | Frequency | Use for Malaysia |
|--------|-----------|------------------|
| FCC (USA) | 902-928 MHz | ⚠️ May work but not optimal |
| ETSI (EU) | 865-868 MHz | ❌ Wrong band |
| China | 920.5-924.5 MHz | ⚠️ Close but high side |
| Korea | 917-923.5 MHz | ✅ **Use This** |
| Malaysia | 919-923 MHz | ✅ **Best Choice** |
| Japan | 916.7-920.9 MHz | ⚠️ Acceptable |

---

## Next Steps

1. ✅ **Check Web Interface**: http://192.168.1.100
2. ✅ **Verify Current Frequency**: Look for region settings
3. ✅ **Change to Malaysia/Korea**: Save and restart
4. ✅ **Test with SDK**: Launch app and scan tag
5. ✅ **Monitor Results**: Check if tags now appear

---

**If frequency is already correct (919-923 MHz)**, the issue is something else:
- Protocol format (we know it's JSON)
- Tag data parsing
- Antenna configuration
- Tag orientation/distance

Let me know the current frequency setting and we'll continue debugging!

---

*For SEUIC technical support: support@seuic.com*
