# RFID Reader SDK v1.0.3 - Complete Documentation

## 🚀 What's New in v1.0.3

### Major Changes
- **✅ TCP/IP Connection Support** - Direct Ethernet/IP connectivity to RFID readers
- **✅ Clear Hardware/Network Layer Separation** - Physical layer (Serial/USB/TCP) vs Network layer (MQTT)
- **✅ MQTT Network Publishing** - Optional publishing to cloud/dashboard (disabled by default)
- **✅ Enhanced Logging** - Connection domain prefixes ([SERIAL], [USB], [TCP], [MQTT])
- **✅ Unified Connection Architecture** - Single `connect_reader()` method for all hardware types

---

## 📐 Architecture Overview

### v1.0.3 Connection Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      PHYSICAL LAYER                             │
│         (Hardware → SDK Direct Connection)                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   RFID Reader  ──→  Serial COM (RS-232/485)  ──→               │
│                                                                 │
│   RFID Reader  ──→  USB Connection           ──→               │
│                                                ↓                │
│   RFID Reader  ──→  TCP/IP (Ethernet)        ──→  RFID SDK     │
│                                                ↓                │
│                                             [Process]           │
│                                                ↓                │
│                                          [Store in DB]          │
│                                                ↓                │
│                                           [Display GUI]         │
│                                                ↓                │
└─────────────────────────────────────────────────────────────────┘
                                                 ↓
┌─────────────────────────────────────────────────────────────────┐
│                      NETWORK LAYER                              │
│         (SDK → Cloud/Dashboard Publishing)                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   MQTT Publish (Optional) ──→ MQTT Broker ──→ Dashboard/Cloud  │
│                                                                 │
│   Topic: rfid/data/tags                                         │
│   Format: JSON with EPC, RSSI, Antenna, Timestamp              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Key Principles

1. **Physical Layer** = How SDK connects to RFID reader hardware
   - Serial COM, USB, or TCP/IP
   - Only ONE active at a time
   - Direct hardware communication

2. **Network Layer** = How SDK publishes data to external systems
   - MQTT publishing (optional)
   - Disabled by default
   - Independent from physical connection

---

## 🔌 Connection Options

### 1️⃣ Serial COM Connection

**Use Case**: RS-232/RS-485 connection via USB-to-Serial adapter

```python
from sdk_controller import SDKController

# Connect via Serial
config = {
    'port': 'COM3',
    'baudrate': 115200
}
controller.connect_reader('serial', config)

# Start reading
controller.start_reading()
```

**Hardware Requirements**:
- USB-to-Serial adapter (CH340, CP2102, FTDI)
- Correct COM port (check Device Manager)
- Proper baud rate (typically 115200)

**Configuration**:
```json
{
  "hardware_source": "serial",
  "serial_port": "COM3",
  "serial_baudrate": 115200
}
```

---

### 2️⃣ USB Connection

**Use Case**: Direct USB connection to RFID reader

```python
# Connect via USB
config = {
    'vendor_id': 0x0525,    # Optional
    'product_id': 0xA4A7    # Optional
}
controller.connect_reader('usb', config)
```

**Hardware Requirements**:
- USB cable connected to reader
- libusb driver (Windows: Zadig, Linux: libusb-1.0)
- Correct VID/PID (check Device Manager or lsusb)

**Configuration**:
```json
{
  "hardware_source": "usb",
  "usb_vendor_id": "0x0525",
  "usb_product_id": "0xA4A7"
}
```

---

### 3️⃣ TCP/IP Connection (NEW in v1.0.3)

**Use Case**: Ethernet/WiFi connection to RFID reader

```python
# Connect via TCP/IP
config = {
    'ip_address': '192.168.0.100',
    'port': 5084,
    'timeout': 5
}
controller.connect_reader('tcp', config)

# Start reading
controller.start_reading()
```

**Hardware Requirements**:
- RFID reader with Ethernet/WiFi interface
- Same network as PC (or routable network)
- Reader IP address and port number
- Network firewall allows connection

**Configuration**:
```json
{
  "hardware_source": "tcp",
  "tcp_ip_address": "192.168.0.100",
  "tcp_port": 5084
}
```

**Finding Reader IP Address**:
1. Check reader's LCD display/screen
2. Use manufacturer's configuration tool
3. Check DHCP server logs (router admin panel)
4. Use network scanner: `nmap -sn 192.168.0.0/24`

**Testing Connection**:
```python
from tcp_client import TCPClient

# Test if reader is reachable
is_reachable = TCPClient.test_connection('192.168.0.100', 5084, timeout=3)
print(f"Reader reachable: {is_reachable}")
```

---

## 🌐 MQTT Network Publishing

### Purpose
Publish tag data from SDK to external MQTT broker for cloud/dashboard integration.

**Important**: MQTT is now **network layer only** - it does NOT connect to readers directly.

### Enable MQTT Publishing

```python
# Enable MQTT publishing with broker configuration
broker_config = {
    'host': '127.0.0.1',
    'port': 1883,
    'username': 'admin',      # Optional
    'password': 'admin1234'   # Optional
}

controller.enable_mqtt_publish(True, broker_config)
```

### Configuration

```json
{
  "mqtt_publish_enabled": false,
  "mqtt_publish_topic": "rfid/data/tags",
  "mqtt_broker_host": "127.0.0.1",
  "mqtt_broker_port": 1883,
  "mqtt_username": "admin",
  "mqtt_password": "admin1234"
}
```

### Published Data Format

```json
{
  "epc": "E28011700000020123456789",
  "rssi": -45,
  "antenna_id": 1,
  "device_id": "READER01",
  "timestamp": "2025-01-17T15:30:00Z",
  "tag_type": "UHF"
}
```

### MQTT Setup with Mosquitto

**Install Mosquitto**:
```bash
# Windows
choco install mosquitto

# Linux
sudo apt-get install mosquitto mosquitto-clients

# macOS
brew install mosquitto
```

**Start Broker**:
```bash
mosquitto -v
```

**Test Subscription**:
```bash
mosquitto_sub -h 127.0.0.1 -p 1883 -t "rfid/data/tags" -v
```

**Authentication** (mosquitto.conf):
```
allow_anonymous false
password_file /etc/mosquitto/passwd
```

---

## 🎛️ GUI Changes (v1.0.3)

### Hardware Connection Panel
```
┌─────────────────────────────────────────┐
│  Hardware Connection                    │
├─────────────────────────────────────────┤
│  ( ) Serial COM                         │
│      Port: [COM3 ▼]  Baud: [115200 ▼]  │
│                                         │
│  ( ) USB Connection                     │
│      Auto-detect device                 │
│                                         │
│  (•) TCP/IP Connection                  │
│      IP: [192.168.0.100]                │
│      Port: [5084]                       │
│                                         │
│  [Connect]  [Disconnect]                │
│  Status: 🟢 Connected                   │
└─────────────────────────────────────────┘
```

### Network Settings Panel (NEW)
```
┌─────────────────────────────────────────┐
│  Network Settings (MQTT Publishing)     │
├─────────────────────────────────────────┤
│  [✓] Enable MQTT Publish                │
│                                         │
│  Broker:   [127.0.0.1]                  │
│  Port:     [1883]                       │
│  Topic:    [rfid/data/tags]             │
│  Username: [admin]                      │
│  Password: [••••••••••]                 │
│                                         │
│  [Test Connection]  [Apply]             │
│  Status: 🔴 Disconnected                │
└─────────────────────────────────────────┘
```

---

## 🔍 Logging System

### Connection Domain Prefixes (v1.0.3)

All log messages now include connection domain prefixes for clarity:

```
[SERIAL] Connected to COM3 @ 115200 baud
[SERIAL] Data received on COM3
[SERIAL] Port unavailable

[USB] Connected to device
[USB] Device configuration error

[TCP] Connecting to 192.168.0.100:5084...
[TCP] Connected to 192.168.0.100:5084
[TCP] Connection timeout
[TCP] Connection lost

[MQTT] Connected to broker: 127.0.0.1:1883
[MQTT] Published 5 tags to rfid/data/tags
[MQTT] Publishing enabled
```

### Log File Location
```
logs/
├── sdk.log                          # Main rotating log
├── sdk.log.20250117                 # Daily rotation
└── connection_activity_YYYYMMDD_HHMMSS.txt
```

---

## 🧪 Testing Guide

### Test Serial Connection

```bash
# List available ports
python -c "from serial_client import SerialClient; print(SerialClient.list_available_ports())"

# Test connection
python test_seuic_reader.py --mode serial --port COM3 --duration 30
```

### Test USB Connection

```bash
# Check USB device
# Windows: Device Manager → Universal Serial Bus devices
# Linux: lsusb

# Test connection
python test_seuic_reader.py --mode usb --duration 30
```

### Test TCP/IP Connection (NEW)

```bash
# Test reachability
python -c "from tcp_client import TCPClient; print(TCPClient.test_connection('192.168.0.100', 5084))"

# Full test
python test_tcp_reader.py --ip 192.168.0.100 --port 5084 --duration 30
```

### Test MQTT Publishing

```bash
# Start MQTT broker
mosquitto -v

# Subscribe to topic
mosquitto_sub -h 127.0.0.1 -t "rfid/data/tags" -v

# Run SDK with MQTT enabled
# Tags should appear in mosquitto_sub terminal
```

---

## 🛠️ Configuration Reference

### Complete config.json Example (v1.0.3)

```json
{
  "version": "1.0.3",
  
  "_comment_hardware": "Physical layer - ONE option active",
  "hardware_source": "tcp",
  "serial_port": "COM3",
  "serial_baudrate": 115200,
  "usb_vendor_id": "0x0525",
  "usb_product_id": "0xA4A7",
  "tcp_ip_address": "192.168.0.100",
  "tcp_port": 5084,
  
  "_comment_network": "Network layer - optional MQTT publishing",
  "mqtt_publish_enabled": false,
  "mqtt_publish_topic": "rfid/data/tags",
  "mqtt_broker_host": "127.0.0.1",
  "mqtt_broker_port": 1883,
  "mqtt_username": "admin",
  "mqtt_password": "admin1234",
  
  "_comment_database": "Local storage",
  "database_path": "data/rfid_readings.db",
  
  "_comment_ui": "GUI settings",
  "reader_mode": "single",
  "reading_active": false,
  "ui_settings": {
    "refresh_rate_ms": 100,
    "max_display_rows": 1000,
    "window_title": "RFID Reader SDK v1.0.3"
  }
}
```

---

## 🐛 Troubleshooting

### TCP/IP Connection Issues

**Problem**: "Connection timeout"
- ✅ Verify reader IP address (ping 192.168.0.100)
- ✅ Check reader is powered on
- ✅ Verify same network/subnet
- ✅ Check firewall rules
- ✅ Try different port number

**Problem**: "Connection refused"
- ✅ Verify port number is correct
- ✅ Check reader TCP service is running
- ✅ Check reader configuration (Ethernet enabled?)

**Problem**: "Connection lost during operation"
- ✅ Check network stability
- ✅ Check reader hasn't rebooted
- ✅ Verify power supply is stable
- ✅ Check for IP address conflicts

### MQTT Publishing Issues

**Problem**: "MQTT not publishing"
- ✅ Verify "Enable MQTT Publish" is checked
- ✅ Check broker is running (mosquitto -v)
- ✅ Verify broker address and port
- ✅ Test with mosquitto_sub to confirm broker works
- ✅ Check username/password if authentication enabled

**Problem**: "Authentication failed"
- ✅ Verify username and password are correct
- ✅ Check mosquitto.conf allows authentication
- ✅ Ensure password file is configured correctly

---

## 📊 Usage Examples

### Example 1: Serial Reader with MQTT Publishing

```python
from sdk_controller import SDKController
from config import Config

# Initialize
config = Config()
controller = SDKController(config, mqtt_client, database)

# Connect to Serial reader
serial_config = {'port': 'COM3', 'baudrate': 115200}
controller.connect_reader('serial', serial_config)

# Enable MQTT publishing
mqtt_config = {'host': '192.168.1.100', 'port': 1883}
controller.enable_mqtt_publish(True, mqtt_config)

# Start reading
controller.start_reading()

# Tags are now:
# 1. Read from Serial COM
# 2. Stored in database
# 3. Displayed in GUI
# 4. Published to MQTT broker
```

### Example 2: TCP/IP Reader without MQTT

```python
# Connect to TCP/IP reader
tcp_config = {
    'ip_address': '192.168.0.100',
    'port': 5084,
    'timeout': 5
}
controller.connect_reader('tcp', tcp_config)

# Start reading (no MQTT, local only)
controller.start_reading()

# Tags are:
# 1. Read from TCP/IP
# 2. Stored in database
# 3. Displayed in GUI
# (MQTT publishing disabled)
```

### Example 3: Switch Between Connections

```python
# Start with Serial
controller.connect_reader('serial', {'port': 'COM3', 'baudrate': 115200})
controller.start_reading()

# ... later, switch to TCP/IP
controller.stop_reading()
controller.disconnect()

controller.connect_reader('tcp', {'ip_address': '192.168.0.100', 'port': 5084})
controller.start_reading()
```

---

## 🔄 Migration from v1.0.2 to v1.0.3

### Breaking Changes
None - fully backward compatible!

### New Features to Adopt

1. **TCP/IP Support**: Add `tcp_ip_address` and `tcp_port` to config
2. **MQTT Publishing**: Use `mqtt_publish_enabled` instead of using MQTT as hardware source
3. **Unified Connection**: Use `connect_reader(mode, config)` instead of mode-specific methods

### Updated Workflow

**OLD (v1.0.2)**:
```python
# MQTT was hardware source
controller.connect_mqtt(host, port, topics)
```

**NEW (v1.0.3)**:
```python
# Hardware connection
controller.connect_reader('tcp', {'ip_address': '192.168.0.100', 'port': 5084})

# Optional: Enable MQTT publishing (network layer)
controller.enable_mqtt_publish(True, {'host': '127.0.0.1', 'port': 1883})
```

---

## 🎯 Best Practices

### Connection Strategy

1. **Use TCP/IP when possible** - Most flexible, no cables
2. **Use Serial for legacy readers** - When TCP not available
3. **Use USB for portable readers** - Direct connection

### MQTT Publishing

- **Enable only when needed** - Reduces network traffic
- **Use authentication** - Secure your broker
- **Monitor broker health** - Check connection status
- **Use topic hierarchy** - `rfid/site1/reader1/tags`

### Error Handling

```python
# Always check connection status
if controller.connect_reader('tcp', config):
    print("✅ Connected")
    controller.start_reading()
else:
    print("❌ Connection failed")
    # Try fallback connection
```

---

## 📞 Support

### File Structure
```
RFID_SDK/
├── src/
│   ├── tcp_client.py          # NEW: TCP/IP client
│   ├── sdk_controller.py      # UPDATED: Unified connection
│   ├── config.py              # UPDATED: v1.0.3 defaults
│   ├── serial_client.py       # Existing
│   ├── usb_client.py          # Existing
│   ├── mqtt_client.py         # Existing (network layer)
│   └── utils/
│       └── logger.py          # UPDATED: Domain prefixes
├── docs/
│   ├── SEUIC_UF3S_INTEGRATION.md
│   └── README_v1.0.3.md       # This file
├── config/
│   └── config.json            # UPDATED: v1.0.3 settings
├── launch_app.bat             # UPDATED: v1.0.3
└── README_v1.0.3.md
```

### Version History

- **v1.0.3** (2025-01-17): TCP/IP support, hardware/network separation
- **v1.0.2** (2025-01-15): SEUIC protocol integration
- **v1.0.1** (2025-01-10): Initial MQTT client
- **v1.0.0** (2025-01-05): Initial release

---

**Last Updated**: January 17, 2025  
**SDK Version**: 1.0.3  
**Author**: Fixmount Project Team

**Architecture Status**: ✅ Hardware/Network layers fully separated  
**TCP/IP Support**: ✅ Complete  
**MQTT Publishing**: ✅ Network layer only  
**Backward Compatibility**: ✅ Maintained
