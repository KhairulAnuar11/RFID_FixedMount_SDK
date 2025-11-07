# RFID Middleware Architecture Documentation

## 📋 Overview

The RFID Reader SDK now operates as a **bidirectional middleware bridge** that connects physical RFID hardware to cloud dashboards and control systems via MQTT.

### Architecture Flow

```
[RFID Hardware Reader]
      │
      ├── Serial COM Port / USB
      │
      ▼
[RFID SDK Middleware] ←────────────────┐
      ├── Decode Tag Data              │
      ├── Store in Local Database       │
      ├── Display in Local GUI          │
      └── Publish to MQTT Broker        │
            ▼                           │
      [MQTT Broker]                     │
            ├── Forward to Cloud        │
            └── Command Topic ──────────┘
                  ▼
      [Dashboard / Cloud System]
```

## 🔄 Dual Mode Operation

### Mode 1: MQTT Consumer (Original)
- **Data Source**: MQTT broker subscriptions
- **Flow**: MQTT Broker → SDK → Display/Store
- **Use Case**: Monitoring centralized tag data from existing MQTT infrastructure

### Mode 2: Hardware Middleware (NEW)
- **Data Source**: Physical RFID readers (Serial/USB)
- **Flow**: Hardware → SDK → MQTT Publish → Cloud
- **Use Case**: Bridge hardware readers to cloud systems with local monitoring

## ⚙️ Configuration

### config.json Settings

```json
{
  "hardware_source": "mqtt",
  "mqtt_publish_enabled": true,
  "mqtt_publish_topic": "rfid/data/tags",
  "mqtt_command_topic": "rfid/commands/#",
  "serial_baudrate": 115200,
  "usb_vendor_id": null,
  "usb_product_id": null
}
```

#### Key Parameters:

| Parameter | Values | Description |
|-----------|--------|-------------|
| `hardware_source` | `"mqtt"`, `"serial"`, `"usb"` | Primary data source |
| `mqtt_publish_enabled` | `true`, `false` | Enable/disable outbound MQTT publishing |
| `mqtt_publish_topic` | String | Topic for publishing hardware tag data |
| `mqtt_command_topic` | String with wildcard | Topic pattern for receiving commands |
| `serial_baudrate` | Integer | Baud rate for Serial COM port (default: 115200) |
| `usb_vendor_id` | Hex integer or `null` | USB device Vendor ID (null = auto-detect) |
| `usb_product_id` | Hex integer or `null` | USB device Product ID (null = auto-detect) |

## 🔌 Connection Options

### Option 1: MQTT Broker Connection
**Purpose**: Subscribe to existing MQTT data streams

**Steps**:
1. Select "MQTT" radio button
2. Enter broker host (e.g., `127.0.0.1`)
3. Enter broker port (e.g., `1883`)
4. Click "Connect"

**Topics**: Configured in `config.json` → `topics` array
- Example: `["rfid/+/tags"]` (wildcard pattern)
- Matches: `rfid/reader1/tags`, `rfid/reader2/tags`, etc.

### Option 2: Serial COM Port (Hardware Middleware)
**Purpose**: Connect to RFID reader via Serial-to-USB adapter

**Steps**:
1. Connect RFID reader to USB-Serial adapter
2. Select "Serial" radio button
3. Click "Connect"
4. Choose COM port from dropdown (auto-detected)
5. SDK reads data from hardware → Displays locally → Publishes to MQTT

**Requirements**:
- PySerial library (`pip install pyserial>=3.5`)
- USB-Serial driver installed
- Correct baud rate (default: 115200)

### Option 3: USB Direct (Hardware Middleware)
**Purpose**: Connect to RFID reader via native USB

**Steps**:
1. Connect RFID reader via USB
2. Configure USB IDs in `config.json` (if needed)
3. Select "USB" radio button
4. Click "Connect"
5. SDK reads data from hardware → Displays locally → Publishes to MQTT

**Requirements**:
- PyUSB library (`pip install pyusb>=1.2.1`)
- libusb driver (Windows: install via Zadig)
- Correct Vendor ID and Product ID

## 📡 MQTT Publishing (Middleware Mode)

### Enable Publishing

**GUI Method**:
1. Menu: **Settings** → **Enable MQTT Publish** (checkbox)
2. Toggle on/off during runtime

**Config Method**:
```json
{
  "mqtt_publish_enabled": true
}
```

### Published Data Format

**Topic**: `rfid/data/tags` (configurable via `mqtt_publish_topic`)

**Payload** (JSON):
```json
{
  "epc": "E28011700000020123456789",
  "rssi": -45,
  "timestamp": "2025-01-05T15:30:45",
  "device_id": "SerialReader-COM3",
  "antenna_id": 1,
  "tag_type": "UHF"
}
```

### When is Data Published?

- **Source**: Only hardware data (Serial/USB)
- **Condition**: `mqtt_publish_enabled = true`
- **Trigger**: Each tag read from physical hardware
- **Note**: MQTT-subscribed data is NOT republished (prevents loops)

## 🎮 Remote Control Commands

### Command Topic

Subscribe pattern: `rfid/commands/#` (configurable via `mqtt_command_topic`)

Matches:
- `rfid/commands/start`
- `rfid/commands/stop`
- `rfid/commands/config`
- Any subtopic under `rfid/commands/`

### Supported Commands

#### 1. Start Reading
```json
{
  "command": "start_reading"
}
```
**Effect**: Activates tag reading (same as clicking "Start Read" button)

#### 2. Stop Reading
```json
{
  "command": "stop_reading"
}
```
**Effect**: Stops tag reading (same as clicking "Stop Read" button)

#### 3. Set Reader Mode
```json
{
  "command": "set_reader_mode",
  "mode": "single"
}
```
**Parameters**:
- `mode`: `"single"` or `"multiple"`

**Effect**: Changes reader configuration mode

#### 4. Enable/Disable Publishing
```json
{
  "command": "enable_publish",
  "enabled": true
}
```
**Parameters**:
- `enabled`: `true` or `false`

**Effect**: Toggles MQTT publishing on/off

## 🧪 Testing End-to-End Flow

### Test 1: Hardware → Display → MQTT Publish

**Requirements**:
- Physical RFID reader connected (Serial or USB)
- MQTT broker running (e.g., Mosquitto on `localhost:1883`)
- MQTT Explorer or similar client

**Steps**:

1. **Configure SDK**:
   ```json
   {
     "mqtt_publish_enabled": true,
     "mqtt_publish_topic": "rfid/data/tags"
   }
   ```

2. **Start MQTT Broker**:
   ```bash
   # Linux/Mac
   mosquitto -v
   
   # Windows (if installed as service)
   net start mosquitto
   ```

3. **Connect Hardware**:
   - Select "Serial" or "USB" in SDK
   - Click "Connect"
   - Click "Start Read"

4. **Monitor Published Data**:
   - Open MQTT Explorer
   - Connect to `localhost:1883`
   - Subscribe to `rfid/data/tags`
   - Scan tags with hardware reader
   - Verify JSON payloads appear in MQTT Explorer

5. **Verify Local Display**:
   - Check "RFID Inventory" tab shows tags
   - Verify database stores tags
   - Check error log panel for status messages

**Expected Result**:
✅ Tag appears in local GUI  
✅ Tag stored in SQLite database  
✅ Tag published to MQTT topic  
✅ MQTT Explorer receives JSON payload

---

### Test 2: Remote Command Control

**Steps**:

1. **Enable Command Subscription**:
   ```json
   {
     "mqtt_command_topic": "rfid/commands/#"
   }
   ```

2. **Connect to MQTT Broker**:
   - Select "MQTT" in SDK
   - Connect to broker
   - SDK automatically subscribes to command topic

3. **Send Start Command**:
   - In MQTT Explorer, publish to `rfid/commands/start`:
     ```json
     {"command": "start_reading"}
     ```
   - Verify "Start Read" activates in SDK

4. **Send Stop Command**:
   - Publish to `rfid/commands/stop`:
     ```json
     {"command": "stop_reading"}
     ```
   - Verify reading stops in SDK

5. **Send Mode Change**:
   - Publish to `rfid/commands/config`:
     ```json
     {
       "command": "set_reader_mode",
       "mode": "multiple"
     }
     ```
   - Check error log for mode change confirmation

**Expected Result**:
✅ Commands received from MQTT  
✅ SDK responds to commands  
✅ Status messages appear in error log  
✅ GUI state changes accordingly

---

### Test 3: Dual Mode (Hardware + MQTT Control)

**Use Case**: Hardware reader controlled remotely via MQTT

**Steps**:

1. **Connect Hardware** (Serial/USB)
2. **Connect to MQTT** for command subscription
3. **Enable Publishing** (Settings menu)
4. **Send Remote Start Command** via MQTT
5. **Scan Tags** with hardware reader
6. **Monitor** both local display and MQTT publish topic
7. **Send Remote Stop Command** via MQTT

**Expected Result**:
✅ Hardware data flows to local display  
✅ Hardware data published to MQTT  
✅ Remote commands control reading state  
✅ Bidirectional communication works

## 🐛 Troubleshooting

### Issue: No Data Published to MQTT

**Checklist**:
- [ ] Is `mqtt_publish_enabled = true` in config?
- [ ] Is "Enable MQTT Publish" checked in Settings menu?
- [ ] Is connection type "Serial" or "USB"? (MQTT-subscribed data is NOT republished)
- [ ] Is reading active? (Click "Start Read")
- [ ] Is MQTT broker running and accessible?
- [ ] Check error log panel for MQTT publish errors

**Solution**:
```python
# Verify in error log:
"✅ MQTT publishing enabled"
"📤 Published tag to MQTT: rfid/data/tags"
```

---

### Issue: Commands Not Received

**Checklist**:
- [ ] Is `mqtt_command_topic` configured correctly?
- [ ] Is SDK connected to MQTT broker? (Select "MQTT" radio button)
- [ ] Does published command topic match subscription pattern?
  - Pattern: `rfid/commands/#`
  - Matches: `rfid/commands/*` (any subtopic)
- [ ] Is command JSON valid?
- [ ] Check error log for subscription confirmation

**Solution**:
```python
# Verify in error log on connect:
"ℹ️  Subscribed to commands: rfid/commands/#"

# Verify when command received:
"ℹ️  Command: start_reading"
```

---

### Issue: Serial Port Not Found

**Windows**:
1. Open Device Manager
2. Check "Ports (COM & LPT)"
3. Note COM port number (e.g., COM3)
4. Verify USB-Serial driver installed

**Linux/Mac**:
```bash
ls /dev/tty*
# Look for /dev/ttyUSB0, /dev/ttyACM0, etc.
```

**Permissions (Linux)**:
```bash
sudo usermod -a -G dialout $USER
# Logout and login again
```

---

### Issue: USB Device Not Detected

**Windows**:
1. Install libusb driver using [Zadig](https://zadig.akeo.ie/)
2. Run Zadig → Select device → Install WinUSB driver

**Linux**:
```bash
sudo apt-get install libusb-1.0-0
```

**Check Device IDs**:
```bash
# Linux/Mac
lsusb

# Look for your reader, note VID:PID
# Example: Bus 001 Device 005: ID 0403:6001
# VID = 0x0403, PID = 0x6001
```

**Update config.json**:
```json
{
  "usb_vendor_id": "0x0403",
  "usb_product_id": "0x6001"
}
```

---

### Issue: MQTT Broker Connection Failed

**Local Broker**:
```bash
# Test broker is running
mosquitto_sub -h localhost -p 1883 -t test/#

# If fails, start Mosquitto
mosquitto -v
```

**Remote Broker**:
- Verify firewall allows port 1883
- Check broker authentication (username/password)
- Verify broker host is correct (IP or domain)

**Test Connectivity**:
```bash
ping <broker_host>
telnet <broker_host> 1883
```

## 📊 Data Flow Summary

### Middleware Mode (Hardware → Cloud)
```
Hardware Reader
    ↓ (Serial/USB)
SDK Controller
    ├─→ Decode Tag Data
    ├─→ Store in Database (SQLite)
    ├─→ Display in GUI (Real-time)
    └─→ Publish to MQTT
          ↓
    MQTT Broker
          ↓
    Cloud/Dashboard (Subscribe)
```

### Control Mode (Cloud → Hardware)
```
Cloud/Dashboard
    ↓ (Publish Command)
MQTT Broker
    ↓ (Command Topic)
SDK Controller
    ├─→ Parse Command
    └─→ Execute Action
          ├─→ Start/Stop Reading
          ├─→ Change Reader Mode
          └─→ Enable/Disable Publish
```

## 🔐 Security Considerations

### MQTT Authentication
Currently the SDK uses anonymous MQTT connection. For production:

1. **Add Username/Password** (TODO):
   ```python
   client.username_pw_set(username, password)
   ```

2. **Use TLS/SSL** (TODO):
   ```python
   client.tls_set(ca_certs="ca.crt")
   ```

### Command Validation
- All commands are validated against known command types
- Invalid commands logged and ignored
- No code execution from command payloads

## 📝 Version History

### Version 1.0.2 (Current)
- ✅ Hardware Serial/USB client integration
- ✅ MQTT publish functionality (middleware mode)
- ✅ Command subscription and handler
- ✅ GUI toggle for MQTT publishing
- ✅ Bidirectional communication support

### Future Enhancements
- [ ] MQTT authentication (username/password)
- [ ] TLS/SSL support for secure communication
- [ ] Advanced command validation
- [ ] Command response acknowledgment
- [ ] Multi-broker support
- [ ] WebSocket MQTT transport

## 🆘 Support

For issues or questions:
1. Check error log panel in SDK GUI
2. Review console output for debug messages
3. Verify configuration in `config/config.json`
4. Test MQTT broker independently
5. Refer to this documentation

---

**Last Updated**: January 2025  
**SDK Version**: 1.0.2  
**Architecture Type**: Bidirectional Middleware Bridge
