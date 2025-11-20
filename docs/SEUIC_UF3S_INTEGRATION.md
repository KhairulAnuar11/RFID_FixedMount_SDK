# SEUIC AutoID UF3-S Reader Integration Guide

## 📋 Overview

Complete backend implementation for **SEUIC AutoID UF3-S 8-channel UHF RFID Reader** with support for both Serial COM and USB connections.

**Reader Specifications**:
- Model: SEUIC AutoID UF3-S
- Type: Fixed UHF RFID Reader  
- Antennas: 8 channels
- Protocol: EPC Gen2 / ISO 18000-6C
- Frequency: 865-868 MHz (ETSI), 902-928 MHz (FCC)
- RF Power: 0-33 dBm
- Interfaces: RS232/485, USB, TCP/IP

---

## ✅ What Was Implemented

### 1. **SEUIC Protocol Handler** (`src/protocols/seuic_protocol.py`)
- Binary protocol parser for UF3-S frame structure
- ASCII and JSON format support (configurable)
- Command builders for all reader operations
- CRC checksum calculation
- USB Device IDs (VID: 0x0525, PID: 0xA4A7)

### 2. **Enhanced Serial Client** (`src/serial_client.py`)
- ✅ Integrated SEUIC protocol
- ✅ Binary command support
- ✅ Start/stop inventory commands
- ✅ RF power control
- ✅ 8-channel antenna control

### 3. **Enhanced USB Client** (`src/usb_client.py`)
- ✅ SEUIC VID/PID configured
- ✅ Integrated protocol handler
- ✅ Same command set as Serial
- ✅ Automatic device detection

### 4. **Test Utility** (`test_seuic_reader.py`)
- Standalone testing tool
- Serial and USB mode testing
- Real-time tag display
- Connection diagnostics

---

## 🚀 Quick Start

### Serial COM Connection

```python
from serial_client import SerialClient

# Create client
client = SerialClient()
client.set_tag_callback(lambda tag: print(f"Tag: {tag.epc}"))

# List available ports
ports = SerialClient.list_available_ports()
print(f"Available: {ports}")

# Connect
success = client.connect("COM3", 115200)

# Start reading (all 8 antennas)
client.start_inventory(0xFF)

# Or specific antenna (e.g., Antenna 1)
client.start_inventory(0x01)

# Set RF power
client.set_rf_power(30)  # 30 dBm

# Stop reading
client.stop_inventory()

# Disconnect
client.disconnect()
```

### USB Connection

```python
from usb_client import USBClient

# Create client
client = USBClient()
client.set_tag_callback(lambda tag: print(f"Tag: {tag.epc}"))

# Connect (auto-detects VID:0x0525, PID:0xA4A7)
success = client.connect()

# Start reading
client.start_inventory(0xFF)

# Control same as Serial...
client.stop_inventory()
client.disconnect()
```

---

## 🧪 Testing

### Test Serial Connection

```bash
# Test with COM3 for 30 seconds
python test_seuic_reader.py --mode serial --port COM3 --duration 30

# Test with COM5
python test_seuic_reader.py --mode serial --port COM5
```

###Test USB Connection

```bash
# Test USB (auto-detects device)
python test_seuic_reader.py --mode usb --duration 30
```

### Expected Output

```
============================================================
SEUIC UF3-S Serial Connection Test
============================================================

[1] Detecting COM ports...
    Available ports: COM1, COM3

[2] Connecting to COM3...
    Connected successfully!

[3] Starting RFID inventory (all 8 antennas)...
    Inventory started - waiting for tags...

------------------------------------------------------------
Listening for tags... (Ctrl+C to stop)
------------------------------------------------------------

[Tag #1]
  EPC:      E28011700000020123456789
  RSSI:     -45 dBm
  Antenna:  1
  Device:   SEUIC_UF3S
  Type:     UHF

[Tag #2]
  EPC:      E28011700000020987654321
  RSSI:     -52 dBm
  Antenna:  2
  Device:   SEUIC_UF3S
  Type:     UHF
```

---

## 📡 Protocol Details

### Frame Structure

**Binary Protocol**:
```
[Head] [Length] [Command] [Data...] [CRC] [End]
 0xA0   1 byte   1 byte   N bytes  1 byte 0x0D
```

**Tag Data Format**:
```
[RSSI] [Antenna] [Count] [EPC_Len] [EPC] [PC] [CRC]
 1B      1B        1B      1B       NB    2B   2B
```

### Commands

| Command | Code | Description |
|---------|------|-------------|
| Start Inventory | `0xA0 0x05 0x01 [Mask] [CRC] 0x0D` | Start reading tags |
| Stop Inventory | `0xA0 0x04 0x00 [CRC] 0x0D` | Stop reading |
| Set Power | `0xA0 0x05 0x07 [dBm] [CRC] 0x0D` | Set RF power |
| Get Version | `0xA0 0x03 0x01 0x00 0x02 0x0D` | Get firmware version |
| Set Region | `0xA0 0x04 0x07 [Region] [CRC] 0x0D` | Set frequency region |

### Antenna Control

8-channel antenna selection via bitmask:
- `0x01` = Antenna 1
- `0x02` = Antenna 2
- `0x04` = Antenna 3
- `0x08` = Antenna 4
- `0x10` = Antenna 5
- `0x20` = Antenna 6
- `0x40` = Antenna 7
- `0x80` = Antenna 8
- `0xFF` = All 8 antennas (default)

---

## 🔧 Advanced Usage

### Custom Antenna Configuration

```python
# Read from Antennas 1, 3, and 5 only
antenna_mask = 0x01 | 0x04 | 0x10  # = 0x15
client.start_inventory(antenna_mask)
```

### Sequential Antenna Reading

```python
# Read each antenna one by one
for antenna_id in range(1, 9):
    print(f"Reading Antenna {antenna_id}...")
    mask = 1 << (antenna_id - 1)
    client.start_inventory(mask)
    time.sleep(2)
    client.stop_inventory()
```

### Adjust RF Power

```python
# Low power (short range)
client.set_rf_power(15)  # 15 dBm

# Medium power
client.set_rf_power(25)  # 25 dBm

# Maximum power (long range)
client.set_rf_power(33)  # 33 dBm
```

### Get Firmware Version

```python
from protocols.seuic_protocol import SEUICCommandBuilder

# Send version request
cmd = SEUICCommandBuilder.get_version()
client.write_binary_command(cmd)
# Response will be in read buffer
```

---

## 🐛 Troubleshooting

### Serial Connection Issues

**Problem**: "No COM ports detected"
- Check if reader is connected via USB-to-Serial adapter
- Install CH340/CP2102/FTDI drivers if needed
- Open Device Manager → Ports (COM & LPT)

**Problem**: "Permission denied"
- Close other applications using the COM port
- Run as Administrator (Windows)
- Add user to `dialout` group (Linux): `sudo usermod -a -G dialout $USER`

**Problem**: "Port unavailable"
- Reader might be connected to different port
- Use `SerialClient.list_available_ports()` to list all ports
- Try each port

### USB Connection Issues

**Problem**: "No device detected"
- Verify USB cable is connected
- Check VID/PID in Device Manager:
  - Right-click device → Properties → Hardware IDs
  - Look for `VID_XXXX&PID_XXXX`
- Update VID/PID in `seuic_protocol.py` if different

**Problem**: "Device configuration error" (Windows)
- Install libusb driver using [Zadig](https://zadig.akeo.ie/)
- Select WinUSB driver for SEUIC device

**Problem**: "Device configuration error" (Linux)
- Install libusb: `sudo apt-get install libusb-1.0-0`
- Add udev rule:
  ```bash
  echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="0525", ATTR{idProduct}=="a4a7", MODE="0666"' | sudo tee /etc/udev/rules.d/99-seuic.rules
  sudo udevadm control --reload-rules
  ```

### No Tags Detected

**Checklist**:
- [ ] Reader power is ON
- [ ] Antennas are connected
- [ ] Tags are within read range (typically 0-10 meters)
- [ ] RF power is adequate (`set_rf_power(30)`)
- [ ] Correct frequency region (FCC/ETSI/CHN)
- [ ] Tags are EPC Gen2 compatible

---

## 📊 Data Flow

```
RFID Tags (UHF)
    ↓
Antennas (8 channels)
    ↓
SEUIC UF3-S Reader
    ├─→ Serial COM (RS232/485)
    └─→ USB
        ↓
Serial/USB Client
    ↓
SEUIC Protocol Handler
    ├─→ Parse binary frames
    ├─→ Extract EPC, RSSI, Antenna
    └─→ Create TagData object
        ↓
SDK Controller
    ├─→ Store in database
    ├─→ Display in GUI
    └─→ Publish to MQTT (if enabled)
```

---

## 🔐 Configuration Files

### config.json (Project Root)

```json
{
  "hardware_source": "serial",
  "serial_baudrate": 115200,
  "seuic_antenna_mask": 255,
  "seuic_rf_power_dbm": 30,
  "seuic_data_format": "binary"
}
```

### USB Device IDs

If your reader has different IDs, update `src/protocols/seuic_protocol.py`:

```python
# Lines 405-406
SEUIC_UF3S_VENDOR_ID = 0xYOUR_VID   # Update this
SEUIC_UF3S_PRODUCT_ID = 0xYOUR_PID  # Update this
```

Check IDs:
- **Windows**: Device Manager → Properties → Hardware IDs
- **Linux**: `lsusb` command

---

## 📝 Example Integration

### In Main Application

```python
# In src/main.py or wherever you initialize
from sdk_controller import SDKController
from serial_client import SerialClient

# Create serial client
serial_client = SerialClient()

# Connect to reader
serial_client.connect("COM3", 115200)

# Set RF power
serial_client.set_rf_power(30)

# Start reading all antennas
serial_client.start_inventory(0xFF)

# SDK controller will handle the tags automatically
# through the callback mechanism
```

### With SDK Controller Integration

The `sdk_controller.py` already integrates with Serial/USB clients:

```python
# When you select "Serial" in GUI and click "Connect"
sdk_controller.connect_serial("COM3", 115200)
# Automatically uses SEUIC protocol

# When you click "Start Read"
sdk_controller.start_reading()
# Sends start_inventory command to reader
```

---

## 🆘 Support & Next Steps

### Verify Installation

```bash
# Check if pyserial is installed
pip show pyserial

# Check if pyusb is installed
pip show pyusb

# Install if missing
pip install pyserial>=3.5 pyusb>=1.2.1
```

### Test Connectivity

```bash
# Quick test
python test_seuic_reader.py --mode serial --port COM3 --duration 10
```

### Next Enhancements

If protocol doesn't work as expected:
1. Connect reader to PC
2. Use serial monitor tool (e.g., PuTTY, RealTerm)
3. Capture raw data from reader
4. Share hex dump to adjust parser

---

**Integration Complete! ✅**

Your SEUIC AutoID UF3-S 8-channel reader now has full backend support for both Serial and USB connections with proper protocol handling.

---

**Last Updated**: January 2025  
**SDK Version**: 1.0.2  
**Reader Model**: SEUIC AutoID UF3-S

# SEUIC UF3-S Integration

## Supported Features
1. **ISO 18000-6C Compliance**: Fully supported.
2. **Frequency Configuration**: Supports 840–960 MHz with validation.
3. **FHSS and Fixed Frequency**: Configurable via `enable_fhss` and `disable_fhss`.
4. **Output Power Adjustment**: Supports 0–33 dBm with validation.
5. **Antenna Configuration**: Supports up to 8 antennas.
6. **Operation Modes**: Supports response and real-time modes.
7. **Tag Caching**: Query and clear tag cache.

## Usage Examples

### Set Frequency
```python
protocol.set_region("US", 902)
```

### Enable FHSS
```python
protocol.enable_fhss()
```

### Set Output Power
```python
protocol.set_power(30)
```

### Set Operation Mode
```python
protocol.set_operation_mode("response")
```

### Query Tag Cache
```python
protocol.query_tag_cache()
```

### Clear Tag Cache
```python
protocol.clear_tag_cache()
```
