# Quick Reference: TCP Tag Display Troubleshooting

## Issue Status
✅ **Connection**: Working  
✅ **Commands**: Working  
⚠️ **Tag Data**: Awaiting diagnosis  

---

## Quick Tests (Run These)

### Test 1: Network
```powershell
python .\tools\tcp_diagnose.py 192.168.1.100 8088
```
Expected: `✓ Port 8088 is OPEN`

### Test 2: Basic Connection  
```powershell
python .\tools\tcp_test.py 192.168.1.100 8088
```
Expected: `✓ Connected successfully!`

### Test 3: With Tags (Place tags near antenna first!)
```powershell
python .\tools\tcp_capture.py 192.168.1.100 8088
```
Expected: `✓ TAG #1` when tags are scanned

### Test 4: GUI (Run after Test 3 succeeds)
```powershell
python .\src\main.py
```
Then: Connect TCP → Start Read → Place tags

---

## If No Tags Appear in Tests

| Symptom | Check |
|---------|-------|
| No tags in `tcp_capture.py` | Do you have physical RFID tags? |
| Tags near antenna but not detected | Are tags UHF + Gen2 compatible? |
| Reader says "Port closed" | Check IP/port correct: 192.168.1.100:8088 |
| Connection timeout | Is reader powered on? Check WiFi/network cable |
| GUI connects but no tags | Check `config.json` has `"reading_active": true` |

---

## Config Check
```json
{
  "hardware_source": "tcp",
  "tcp_ip_address": "192.168.1.100",
  "tcp_port": 8088,
  "reading_active": true
}
```

---

## Fixes Applied
- ✅ Module imports fixed (flexible fallback)
- ✅ Protocol auto-detection added (JSON/ASCII/Binary)
- ✅ Diagnostic tools created
- ✅ Documentation provided

---

## Next Actions
1. Place RFID tag near antenna
2. Run `python .\tools\tcp_capture.py 192.168.1.100 8088`
3. If `✓ TAG #1` appears → problem solved!
4. If not → see "If No Tags Appear" table above

**Most Common Issue**: No physical tags present  
**Solution**: Get compatible UHF RFID tags (Gen2, Malaysia region preferred)
