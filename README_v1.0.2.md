# RFID Reader SDK v1.0.2

Complete Windows Desktop Application for RFID Reader Management

---

## 🚀 What's New in v1.0.2

### Enhanced Logging
- **Daily Rotating Log Files**: Automatic log rotation at midnight, keeps 30 days of history
- **Save Log Feature**: Export current session logs with timestamp (`Ctrl+L`)
- **Color-Coded Messages**: Visual distinction between INFO, SUCCESS, WARNING, and ERROR
- **Simultaneous Logging**: Writes to both GUI panel and rotating log files

### Reader Configuration
- **Single Reader Mode**: Optimized for one reader via any interface
  - "Use this mode when connecting one reader via any supported interface."
- **Multiple Reader Mode**: Supports concurrent readers through unique IDs or COM ports
  - "Supports multiple readers concurrently through unique IDs or COM ports."
- Dynamic mode switching with backend synchronization

### Hardware Connections
- **USB Client (Hardware-Only)**: `src/usb_client.py`
  - Detects USB RFID readers via vendor/product ID
  - Background thread for continuous tag reading
  - Error messages for connection failures
  - Status: 🟢 Connected (USB) / 🔴 Disconnected (USB)

- **Serial COM Client**: `src/serial_client.py`
  - Auto-detection of available COM ports
  - Configurable baud rate and port settings
  - Permission and timeout error handling
  - Status: 🟢 Connected (Serial) / 🔴 Disconnected (Serial)

### User Interface Improvements
- **Enhanced Error Log Panel**: 
  - New "Save Log" button
  - Keyboard shortcut support (`Ctrl+L`)
  - Full-width layout at bottom of window
- **Scrollable Inventory Tabs**: Smooth scrolling for large tag datasets
- **Improved Export**: Nested File → Export As submenu (CSV/XLSX/PDF)

### Keyboard Shortcuts
| Shortcut | Action | Description |
|----------|--------|-------------|
| `Ctrl+S` | Save Data | Confirms data is saved to database |
| `Ctrl+E` | Export As | Opens export format submenu |
| `Ctrl+C` | Copy Data | Copies selected table rows |
| `Ctrl+V` | Paste Data | (Not applicable for this app) |
| `Ctrl+R` | Start Read | Starts tag reading |
| `Ctrl+T` | Stop Read | Stops tag reading |
| `Ctrl+L` | Save Log | Saves session log to file |
| `Ctrl+Q` | Quit App | Exits application safely |

---

## 📦 Installation

### Requirements
```txt
PyQt6>=6.4.0
paho-mqtt>=1.6.1
pandas>=1.5.0
openpyxl>=3.0.10
reportlab>=3.6.12
pyserial>=3.5        # For Serial COM support
pyusb>=1.2.1         # For USB support
```

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Optional Hardware Libraries
For **Serial COM** connections:
```bash
pip install pyserial
```

For **USB** connections:
```bash
pip install pyusb
# Windows users may need libusb driver (see USB Setup below)
```

---

## 🎯 Quick Start

### Launch Application
**Double-click:**
```
launch_app.bat
```

**Or run directly:**
```bash
cd src
python main.py
```

---

## ⚙️ Connection Setup

### 1. MQTT Connection (Default)
- **Host**: `127.0.0.1` (localhost) or broker IP
- **Port**: `1883` (default MQTT port)
- **Topics**: Configured in `config/config.json`
- Click **Connect** to establish connection
- Auto-connects on startup if enabled

### 2. Serial COM Connection
**Requirements:**
- Install `pyserial`: `pip install pyserial`
- Connect RFID reader to COM port

**Setup:**
1. Go to Connection Options panel (left side)
2. Select **Serial COM**
3. Detect available ports automatically
4. Select COM port from dropdown
5. Set baud rate (default: 115200)
6. Click **Connect**

**Error Messages:**
- ⚠️ Serial connection failed — Invalid port
- ⚠️ Serial connection failed — Permission denied for port COM3
- ⚠️ Serial connection failed — Port COM3 is already in use or unavailable
- ⚠️ Serial connection lost

**Troubleshooting:**
- **Permission denied**: Run application as Administrator
- **Port in use**: Close other applications using the COM port
- **No ports detected**: Check Device Manager for COM port drivers

### 3. USB Connection
**Requirements:**
- Install `pyusb`: `pip install pyusb`
- Install libusb driver (Windows)

**Windows libusb Setup:**
1. Download Zadig: [https://zadig.akeo.ie/](https://zadig.akeo.ie/)
2. Run Zadig
3. Options → List All Devices
4. Select your RFID reader
5. Install WinUSB driver

**Configuration:**
Edit `src/usb_client.py` to set your reader's identifiers:
```python
self.vendor_id = 0x1234  # Replace with actual vendor ID
self.product_id = 0x5678  # Replace with actual product ID
```

**Usage:**
1. Connect USB RFID reader
2. Select **USB** in Connection Options
3. Click **Connect**

**Error Messages:**
- ⚠️ USB connection failed — No device detected or unavailable port
- ⚠️ USB connection failed — pyusb library not installed
- ⚠️ USB connection failed — Device configuration error

**Finding Vendor/Product ID (Windows):**
1. Open Device Manager
2. Find your USB device
3. Right-click → Properties → Details
4. Select "Hardware IDs"
5. Look for `VID_XXXX` and `PID_XXXX`

---

## 📊 Features

### Tag Inventory Management
- **Dual Tabs**: RFID Inventory and 2.4G Inventory
- **Real-time Updates**: Tags appear as they're read
- **Sortable Columns**: Click column headers to sort
- **Filter Search**: Search tags by EPC
- **Auto-scroll**: Latest tags appear at top

### Data Export
**File → Export As...**
- **CSV**: Comma-separated values
- **Excel (XLSX)**: Microsoft Excel format
- **PDF**: Formatted document with data table

Export includes:
- Timestamp
- EPC (Tag ID)
- RSSI (Signal strength)
- Device ID
- Antenna ID
- Tag Type
- Read Count

### Cumulative Display
Left panel shows:
- **Total Counts**: Total number of tag reads
- **Unique Tags**: Number of distinct EPCs
- **Work Time**: Session duration in seconds

### Read Control
- **Start Read** button (🟢): Begin reading tags (`Ctrl+R`)
- **Stop Read** button (🔴): Pause reading (`Ctrl+T`)
- **Status Indicator**: Shows reading state

### Log Management
**Error Log / System Messages Panel:**
- Color-coded log entries
- Auto-scroll to latest message
- **Clear Log** button
- **Save Log** button (`Ctrl+L`)

**Saved Log Format:**
```
================================================================================
RFID Reader SDK - Session Log
Generated: 2025-01-05 15:30:45
================================================================================

[2025-01-05 15:28:12] [SUCCESS] Connected to MQTT broker: 127.0.0.1:1883
[2025-01-05 15:28:15] [INFO] Reading started (single reader mode)
[2025-01-05 15:29:30] [ERROR] USB connection failed — No device detected
...

================================================================================
Total log entries: 42
================================================================================
```

**Log Files Location:**
```
RFID_SDK/logs/
├── RFID_Log_20250105_153045.txt   (Session logs)
├── sdk.log                         (Current daily log)
├── sdk.log.20250104                (Previous days)
└── sdk.log.20250103
```

---

## ⌨️ Keyboard Shortcuts Reference

### File Operations
- `Ctrl+S` - Show save confirmation
- `Ctrl+E` - Open export menu
- `Ctrl+Q` - Exit application

### Data Operations
- `Ctrl+C` - Copy selected table rows
- `Ctrl+V` - (Not applicable)

### Reader Control
- `Ctrl+R` - Start reading tags
- `Ctrl+T` - Stop reading tags

### System
- `Ctrl+L` - Save session log to file

---

## 🗂️ Project Structure

```
RFID_SDK/
├── config/
│   └── config.json              # Application settings
├── data/
│   └── rfid_readings.db         # SQLite database
├── logs/
│   ├── sdk.log                  # Daily rotating logs
│   ├── sdk.log.YYYYMMDD         # Archived logs
│   └── RFID_Log_*.txt           # Session exports
├── src/
│   ├── main.py                  # Application entry point
│   ├── config.py                # Config manager
│   ├── database.py              # Database operations
│   ├── decoder.py               # Tag data decoder
│   ├── mqtt_client.py           # MQTT connection
│   ├── serial_client.py         # Serial COM connection (NEW)
│   ├── usb_client.py            # USB connection (NEW)
│   ├── sdk_controller.py        # Centralized controller
│   ├── ui/
│   │   ├── main_window.py       # Main GUI
│   │   ├── main_window.ui       # Qt Designer file
│   │   ├── ui_main_window.py    # Compiled UI
│   │   ├── custom_widgets.py    # Read control & error log
│   │   └── settings_dialogs.py  # Settings windows
│   └── utils/
│       ├── logger.py            # Enhanced logger (UPDATED)
│       ├── export_utils.py      # Export functions
│       ├── cleanup_manager.py   # Resource cleanup
│       └── time_utils.py        # Time utilities
├── launch_app.bat               # Windows launcher
├── launch_app_silent.vbs        # Silent launcher
├── requirements.txt             # Python dependencies
└── README_v1.0.2.md             # This file
```

---

## 🔧 Configuration

### config.json
```json
{
  "version": "1.0.2",
  "broker_host": "127.0.0.1",
  "broker_port": 1883,
  "topics": ["rfid/tags"],
  "reader_mode": "single",
  "auto_connect": true,
  "ui_settings": {
    "window_title": "RFID Reader SDK v1.0.2",
    "refresh_rate_ms": 100,
    "max_display_rows": 1000
  }
}
```

### Reader Modes
**Settings → Reader Configuration**

**Single Reader Mode:**
- Use for one reader via any interface
- Lower resource usage
- Simplified data flow

**Multiple Reader Mode:**
- Supports concurrent readers
- Unique device identification
- Enhanced synchronization

---

## 🐛 Troubleshooting

### Serial COM Issues
**Problem**: No COM ports detected  
**Solution**: 
- Check Device Manager for COM port presence
- Install appropriate USB-to-Serial drivers
- Verify cable connections

**Problem**: Access denied error  
**Solution**:
- Run application as Administrator
- Close other programs using the port
- Check Windows permissions

### USB Connection Issues
**Problem**: No device detected  
**Solution**:
- Verify USB cable and port
- Check Device Manager for device presence
- Install libusb driver using Zadig

**Problem**: Device configuration error  
**Solution**:
- Update device firmware
- Try different USB port
- Reinstall WinUSB driver

### MQTT Connection Issues
**Problem**: Connection timeout  
**Solution**:
- Check broker is running: `netstat -an | findstr 1883`
- Verify firewall settings
- Test with `mosquitto_pub/sub`

### Log File Issues
**Problem**: Permission denied when saving log  
**Solution**:
- Run as Administrator
- Check `logs/` directory permissions
- Ensure sufficient disk space

### Export Failures
**Problem**: Export to Excel fails  
**Solution**:
- Install openpyxl: `pip install openpyxl`
- Check file permissions
- Close Excel if file is open

---

## 📝 Known Issues

1. **USB Parser**: USB data parsing in `usb_client.py` requires customization for specific reader protocols
2. **Serial Parser**: Serial data parsing assumes JSON or CSV format, may need adjustment
3. **Scrollable Tabs**: Tables already support scrolling natively via QTableWidget
4. **Export Nested Menu**: Currently accessible via `Ctrl+E`, can be added to menu bar if needed

---

## 🔄 Version History

### v1.0.2 (2025-01-05)
- ✅ Enhanced logger with daily rotating files
- ✅ Save log functionality with `Ctrl+L` shortcut
- ✅ USB client module for hardware readers
- ✅ Serial COM client with port detection
- ✅ Reader configuration with mode descriptions
- ✅ Enhanced error log panel with save button
- ✅ Complete keyboard shortcut implementation
- ✅ Improved connection error messages

### v1.0.1 (2024-12-XX)
- SDK controller architecture
- Read control widget
- Auto-cleanup manager
- Resizable left panel
- Full-width error log

### v1.0.0 (2024-11-XX)
- Initial release
- MQTT connection
- Tag inventory management
- Database storage
- Export functionality

---

## 🛠️ Development

### Requirements for Development
```bash
pip install PyQt6-tools
pyuic6 -o ui_main_window.py main_window.ui
```

### Testing Serial Connection
```python
from serial_client import SerialClient

client = SerialClient()
ports = client.list_available_ports()
print(ports)

success = client.connect('COM3', 115200)
```

### Testing USB Connection
```python
from usb_client import USBClient

client = USBClient()
client.vendor_id = 0x1234  # Your device
client.product_id = 0x5678
success = client.connect()
```

---

## 📞 Support

For issues, questions, or contributions:
- Check logs in `logs/` directory
- Review error messages in Error Log panel
- Consult this README for common issues
- Check device documentation for protocol details

---

## 📄 License

Copyright (C) 2025 Fixmount Project  
All rights reserved.

---

## 🙏 Credits

**Developed by**: Fixmount Project Team  
**Version**: 1.0.2  
**Date**: January 2025  
**Framework**: PyQt6  
**Hardware Support**: USB (pyusb) & Serial (pyserial)

---

**End of README v1.0.2**
