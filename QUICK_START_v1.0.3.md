# RFID SDK v1.0.3 - Quick Start Guide

## 🚀 30-Second Overview

**v1.0.3 adds TCP/IP support and separates hardware from network layers:**

- **Physical Layer** (Hardware → SDK): Serial COM, USB, or TCP/IP
- **Network Layer** (SDK → Cloud): Optional MQTT publishing

---

## 📦 Installation

```bash
# No new dependencies required
# TCP/IP uses built-in socket library
# Existing dependencies: pyserial, pyusb, paho-mqtt
```

---

## 🔧 Quick Configuration

### Option 1: TCP/IP Connection (NEW)

```json
{
  "hardware_source": "tcp",
  "tcp_ip_address": "192.168.0.100",
  "tcp_port": 5084
}
```

### Option 2: Serial COM

```json
{
  "hardware_source": "serial",
  "serial_port": "COM3",
  "serial_baudrate": 115200
}
```

### Option 3: USB

```json
{
  "hardware_source": "usb",
  "usb_vendor_id": "0x0525",
  "usb_product_id": "0xA4A7"
}
```

### Optional: Enable MQTT Publishing

```json
{
  "mqtt_publish_enabled": false,
  "mqtt_publish_topic": "rfid/data/tags",
  "broker_host": "127.0.0.1",
  "broker_port": 1883
}
```

---

## 🎯 Usage Examples

### Connect via TCP/IP

```python
from sdk_controller import SDKController

# TCP/IP connection
config = {
    'ip_address': '192.168.0.100',
    'port': 5084
}
controller.connect_reader('tcp', config)
controller.start_reading()
```

### Connect with MQTT Publishing

```python
# 1. Connect hardware
controller.connect_reader('tcp', {'ip_address': '192.168.0.100', 'port': 5084})

# 2. Enable MQTT publishing (optional)
mqtt_config = {'host': '127.0.0.1', 'port': 1883}
controller.enable_mqtt_publish(True, mqtt_config)

# 3. Start reading
controller.start_reading()
```

---

## 🧪 Testing

### Test TCP/IP Connection

```bash
# Quick test
python test_tcp_reader.py --ip 192.168.0.100 --port 5084 --duration 30
```

### Test Serial/USB

```bash
# Serial
python test_seuic_reader.py --mode serial --port COM3 --duration 30

# USB
python test_seuic_reader.py --mode usb --duration 30
```

### Test MQTT Publishing

```bash
# Terminal 1: Start broker
mosquitto -v

# Terminal 2: Subscribe
mosquitto_sub -h 127.0.0.1 -t "rfid/data/tags" -v

# Terminal 3: Run SDK with MQTT enabled
```

---

## 📊 Architecture Diagram

```
┌──────────────────────────────────────┐
│      PHYSICAL LAYER (Hardware)       │
├──────────────────────────────────────┤
│  Serial / USB / TCP/IP → SDK → DB    │
└──────────────────────────────────────┘
                ↓
┌──────────────────────────────────────┐
│      NETWORK LAYER (Optional)        │
├──────────────────────────────────────┤
│  MQTT Publish → Broker → Cloud       │
└──────────────────────────────────────┘
```

---

## 🔑 Key Changes from v1.0.2

| What Changed | How to Use |
|--------------|------------|
| ✅ TCP/IP Support | Set `hardware_source: "tcp"` in config |
| ✅ MQTT = Network Layer Only | Set `mqtt_publish_enabled: true` for publishing |
| ✅ Unified Connection API | Use `connect_reader(mode, config)` |
| ✅ Domain Logging | Logs show `[TCP]`, `[SERIAL]`, `[USB]`, `[MQTT]` |

---

## 🐛 Troubleshooting

### TCP/IP Connection Failed

```bash
# 1. Test reachability
ping 192.168.0.100

# 2. Test port
python -c "from src.tcp_client import TCPClient; print(TCPClient.test_connection('192.168.0.100', 5084))"

# 3. Check firewall
# Windows: Allow TCP port 5084 in Firewall settings
```

### MQTT Not Publishing

```bash
# Verify MQTT is enabled
# Check config.json: "mqtt_publish_enabled": true

# Test broker connection
mosquitto_sub -h 127.0.0.1 -t "rfid/data/tags" -v
```

---

## 📞 Need Help?

- **Full Documentation**: `README_v1.0.3.md`
- **Upgrade Guide**: `V1.0.3_UPGRADE_COMPLETE.md`
- **SEUIC Reader Guide**: `docs/SEUIC_UF3S_INTEGRATION.md`

---

## 🎉 Quick Summary

**RFID SDK v1.0.3 is ready!**

✅ Connect via TCP/IP, Serial, or USB  
✅ Optional MQTT publishing to cloud  
✅ Enhanced logging with domain prefixes  
✅ Backward compatible with v1.0.2  

**Launch the app**: `launch_app.bat`

---

**Version**: 1.0.3  
**Date**: January 17, 2025  
**Status**: ✅ Production Ready
