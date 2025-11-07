# RFID SDK - Setup Guide

## Quick Start for Windows 10/11

### Step 1: Verify Python Installation

Open PowerShell and check Python version:

```powershell
python --version
```

You should see Python 3.8 or higher. If not, download from [python.org](https://www.python.org/downloads/).

### Step 2: Navigate to Project Directory

```powershell
cd "C:\Users\Bing\Documents\Work_Khairul\Fixmount Project\SrDemo_ENGLISH\RFID_SDK"
```

### Step 3: Install Dependencies

```powershell
pip install -r requirements.txt
```

This will install:
- `paho-mqtt` - MQTT client library
- `PyQt6` - GUI framework
- `python-dateutil` - Date parsing utilities

### Step 4: Configure MQTT Broker

Edit `config/config.json` with your RFID reader broker details:

```json
{
  "broker_host": "192.168.1.100",  ← Change to your broker IP
  "broker_port": 1883,
  "topics": [
    "rfid/tags",                   ← Change to match your reader
    "rfid/reader/+"
  ],
  "client_id": "rfid_sdk_client",
  "keepalive": 60
}
```

**Important:** Ask your RFID reader manufacturer for the correct:
- Broker IP address
- MQTT topic structure
- Authentication credentials (if required)

### Step 5: Run the Application

```powershell
cd src
python main.py
```

The application window will open.

---

## Testing Without Physical Reader

If you want to test the application before connecting to a real reader, you can use an MQTT simulator.

### Option 1: Using MQTT Explorer (Recommended for Beginners)

1. Download **MQTT Explorer** from: https://mqtt-explorer.com/
2. Install and launch it
3. Connect to `127.0.0.1:1883` (or your local broker)
4. Publish test messages to topic `rfid/tags` with this JSON:

```json
{
  "epc": "E2801190000001234567890A",
  "rssi": -45,
  "timestamp": "2025-10-28T03:56:22Z",
  "device_id": "READER001",
  "antenna_id": 1
}
```

### Option 2: Using Mosquitto Command Line

1. Install **Mosquitto** from: https://mosquitto.org/download/
2. Add to PATH (typically `C:\Program Files\mosquitto`)
3. Publish test message:

```powershell
mosquitto_pub -h 127.0.0.1 -t "rfid/tags" -m '{\"epc\":\"E2801190000001234567890A\",\"rssi\":-45,\"timestamp\":\"2025-10-28T03:56:22Z\",\"device_id\":\"READER001\",\"antenna_id\":1}'
```

### Option 3: Run Local MQTT Broker

If you need a local broker for testing:

```powershell
# Install mosquitto broker
# Download from https://mosquitto.org/download/

# Run broker (default port 1883)
mosquitto -v
```

Then configure `config.json` to use `127.0.0.1` as broker host.

---

## Troubleshooting

### "python: command not found"

- Install Python from [python.org](https://www.python.org/downloads/)
- During installation, check "Add Python to PATH"

### "No module named 'PyQt6'"

```powershell
pip install PyQt6
```

### "No module named 'paho'"

```powershell
pip install paho-mqtt
```

### "Connection refused" when connecting to broker

- Verify broker IP and port in `config.json`
- Check if MQTT broker is running
- Verify firewall allows connection
- Try `ping <broker_ip>` to check network connectivity

### Application won't start

```powershell
# Reinstall dependencies
pip uninstall -y paho-mqtt PyQt6 python-dateutil
pip install -r requirements.txt
```

### Database errors

- Ensure `data/` directory exists
- Check write permissions
- Try deleting `data/rfid_readings.db` to recreate database

---

## Next Steps

1. ✅ **Configure Your Broker** - Edit `config/config.json`
2. ✅ **Connect to Reader** - Click "Connect" button in UI
3. ✅ **Verify Tags Appear** - Check live table for incoming data
4. ✅ **Check Database** - Verify records are saved

For support, refer to `README.md` or contact your technical team.
