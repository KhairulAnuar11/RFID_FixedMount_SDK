# SEUIC UF3-S TCP/IP Connection Guide

## Reader Configuration
- **IP Address**: 192.168.1.100
- **Port**: 8088
- **Connection**: Ethernet (TCP/IP)

---

## Step-by-Step Connection Process

### Step 1: Configure Your PC Network

Your PC needs to be on the same network subnet as the reader.

#### Option A: Automatic Configuration (Recommended)

**Run PowerShell as Administrator:**
1. Right-click on **PowerShell**
2. Select **"Run as Administrator"**
3. Navigate to SDK directory:
   ```powershell
   cd "C:\Users\Bing\Documents\Work_Khairul\Fixmount Project\RFID_SDK"
   ```
4. Run the configuration script:
   ```powershell
   .\configure_network_192_168_1.ps1
   ```
5. Press **Y** to confirm

This will configure your Ethernet adapter to:
- IP Address: **192.168.1.10**
- Subnet Mask: **255.255.255.0**
- Gateway: **192.168.1.1**

#### Option B: Manual Configuration

1. Open **Control Panel** → **Network and Internet** → **Network and Sharing Center**
2. Click on your **Ethernet** adapter
3. Click **Properties**
4. Select **Internet Protocol Version 4 (TCP/IPv4)**
5. Click **Properties**
6. Select **"Use the following IP address"**
7. Enter:
   - **IP address**: `192.168.1.10`
   - **Subnet mask**: `255.255.255.0`
   - **Default gateway**: `192.168.1.1`
8. Click **OK**

### Step 2: Verify Connection

Run this in PowerShell:
```powershell
Test-NetConnection -ComputerName 192.168.1.100 -Port 8088
```

You should see:
- **PingSucceeded**: True
- **TcpTestSucceeded**: True

### Step 3: Connect via RFID SDK

1. **Launch the application**:
   ```bash
   .\launch_app.bat
   ```

2. **In the Hardware Connection panel**:
   - Select **TCP/IP** radio button
   - Enter **IP Address**: `192.168.1.100`
   - Enter **Port**: `8088`
   - Click **Connect**

3. **Connection Status**:
   - Status bar will show: 🌐 Connected (TCP: 192.168.1.100:8088)
   - Connection indicator will turn green

---

## Troubleshooting

### Problem: Cannot Reach Reader (Ping Failed)

**Check:**
1. ✅ Reader is powered on
2. ✅ Ethernet cable is properly connected (both ends)
3. ✅ PC network is configured correctly (192.168.1.x subnet)
4. ✅ No firewall blocking connection

**Solution:**
- Restart the reader
- Check cable connection
- Run network configuration script again

### Problem: Ping OK but Port 8088 Not Responding

**Check:**
1. ✅ Reader's TCP/IP mode is enabled
2. ✅ Port is correctly configured as 8088
3. ✅ Reader firmware is up to date

**Solution:**
- Access reader's web interface (if available)
- Enable TCP/IP communication mode
- Verify port configuration
- Restart reader

### Problem: Connection Drops Frequently

**Check:**
1. ✅ Cable quality (try different cable)
2. ✅ Network switch/router (if using one)
3. ✅ Power supply to reader

**Solution:**
- Enable TCP keep-alive in SDK settings
- Check for loose connections
- Use direct connection (no switches)

### Problem: SDK Shows "Connection Timeout"

**Possible Causes:**
- Reader is busy or not responding
- Network latency too high
- Firewall blocking

**Solution:**
- Increase timeout in SDK settings (default: 5 seconds)
- Disable Windows Firewall temporarily to test
- Check reader status

---

## Network Configuration Details

### Current PC Network
- **Subnet**: 172.19.1.x (before configuration)
- **Target Subnet**: 192.168.1.x (after configuration)

### Reader Network
- **IP**: 192.168.1.100
- **Port**: 8088
- **Subnet**: 192.168.1.0/24
- **Protocol**: TCP/IP (SEUIC proprietary over TCP)

### Required PC Configuration
- **IP**: 192.168.1.10 (or any IP from .2 to .254, except .100)
- **Subnet**: 255.255.255.0
- **Gateway**: 192.168.1.1

---

## Alternative Connection Methods

If TCP/IP connection fails, you can use:

### Serial COM Connection
1. Connect reader via Serial cable
2. In SDK: Select **Serial COM**
3. Choose **COM1** (or detected port)
4. Set **Baud Rate**: 115200
5. Click **Connect**

### USB Connection
1. Connect reader via USB cable
2. In SDK: Select **USB**
3. Click **Connect**
4. SDK will auto-detect reader

---

## SDK Configuration File

The SDK configuration has been updated to match your reader:

**File**: `config/config.json`

```json
{
  "version": "1.0.3",
  "hardware_source": "tcp",
  "tcp_ip_address": "192.168.1.100",
  "tcp_port": 8088
}
```

---

## Quick Commands Reference

### Test Reader Connectivity
```powershell
# Ping test
ping 192.168.1.100

# Port test
Test-NetConnection -ComputerName 192.168.1.100 -Port 8088

# Full connection test
python test_reader_connection.py
```

### Network Configuration
```powershell
# View current IP
ipconfig

# Configure for reader (as Admin)
.\configure_network_192_168_1.ps1

# Reset to DHCP (as Admin)
netsh interface ip set address "Ethernet" dhcp
```

---

## Success Indicators

When properly connected, you should see:

1. ✅ **Network**: Ping successful, Port 8088 open
2. ✅ **SDK Status Bar**: 🌐 Connected (TCP: 192.168.1.100:8088)
3. ✅ **Error Log**: "Connected to TCP/IP reader"
4. ✅ **Tags**: Real-time tag data appearing in table

---

## Important Notes

⚠️ **Network Change Warning**:
- Changing your PC's IP to 192.168.1.x will temporarily disconnect you from your current network (172.19.1.x)
- Internet access may be affected
- To restore original settings, use DHCP or reconfigure manually

💡 **Best Practice**:
- Use a dedicated network adapter for the RFID reader
- Or create a separate VLAN for RFID equipment
- Document your network configuration

🔒 **Security**:
- SEUIC readers typically use unencrypted TCP
- Use on trusted networks only
- Consider VPN if connecting remotely

---

## Contact & Support

For technical issues:
1. Check reader manual for specific commands
2. Verify firmware version
3. Contact SEUIC support if needed

**Reader Model**: SEUIC UF3-S (8 Channel)  
**SDK Version**: v1.0.3  
**Protocol**: SEUIC proprietary over TCP/IP

---

*Document Updated: January 2025*
