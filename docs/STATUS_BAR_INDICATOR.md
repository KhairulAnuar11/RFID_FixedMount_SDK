# Status Bar Connection Indicator

## 📊 Overview

The application now includes a **persistent connection status indicator** in the status bar that always shows which connection type is active.

## 🎨 Visual Design

### Location
The connection indicator appears as a **permanent widget on the right side** of the status bar.

```
┌─────────────────────────────────────────────────────────────────┐
│ [Temporary messages here...]          🌐 Connected: MQTT (...) │
└─────────────────────────────────────────────────────────────────┘
```

### Connection States

#### 1. Disconnected (Default)
```
⚫ Disconnected
```
- **Background**: Light gray (`#f0f0f0`)
- **Text Color**: Dark gray (`#666`)
- **Icon**: Black circle (`⚫`)

---

#### 2. MQTT Connection
```
🌐 Connected: MQTT (127.0.0.1:1883)
```
- **Background**: Green (`#4CAF50`)
- **Text Color**: White
- **Icon**: Globe (`🌐`)
- **Details**: Shows `host:port`

**Example**:
- `🌐 Connected: MQTT (192.168.1.100:1883)`
- `🌐 Connected: MQTT (broker.hivemq.com:1883)`

---

#### 3. Serial COM Connection
```
🔌 Connected: SERIAL (COM3)
```
- **Background**: Blue (`#2196F3`)
- **Text Color**: White
- **Icon**: Plug (`🔌`)
- **Details**: Shows COM port number

**Example**:
- `🔌 Connected: SERIAL (COM3)`
- `🔌 Connected: SERIAL (COM5)`
- `🔌 Connected: SERIAL (/dev/ttyUSB0)` (Linux)

---

#### 4. USB Connection
```
🔗 Connected: USB (VID:0x0403/PID:0x6001)
```
- **Background**: Orange (`#FF9800`)
- **Text Color**: White
- **Icon**: Link (`🔗`)
- **Details**: Shows Vendor ID and Product ID

**Example**:
- `🔗 Connected: USB (VID:0x0403/PID:0x6001)`
- `🔗 Connected: USB (VID:any/PID:any)` (auto-detect mode)

---

## 🔄 Behavior

### Startup
- Shows `⚫ Disconnected` on application launch
- Updates automatically if auto-connect is enabled

### Connection
- Updates **immediately** when connection is established
- Shows connection type with color coding
- Displays relevant connection details

### Disconnection
- Returns to `⚫ Disconnected` state
- Remains visible (permanent widget)

### During Operation
- **Always visible** - does not disappear
- Independent of temporary status bar messages
- Updates in real-time on connection changes

---

## 🎯 Benefits

### For Users
1. **Always Know Connection Status** - No need to check connection panel
2. **Quick Identification** - Color coding makes connection type obvious
3. **Connection Details** - Shows important info (port, host, etc.)
4. **No Timeout** - Status is permanent, doesn't disappear after 3 seconds

### For Troubleshooting
1. **Verify Connection Type** - Confirm you're using the right connection
2. **Check Connection Details** - Verify correct port/host
3. **Monitor Connection State** - See disconnections immediately

---

## 💻 Technical Implementation

### Code Location
`src/ui/main_window.py`

### Key Methods

#### Setup (Lines 158-178)
```python
def _setup_status_bar(self):
    """Setup permanent status bar widgets"""
    self.status_bar_label = QLabel("⚫ Disconnected")
    # ... styling ...
    self.ui.statusbar.addPermanentWidget(self.status_bar_label)
```

#### Update (Lines 180-234)
```python
def _update_status_bar_connection(self, connected: bool, conn_type: str = None, details: str = None):
    """Update persistent status bar connection indicator"""
    # Icons: mqtt='🌐', serial='🔌', usb='🔗'
    # Colors: mqtt='#4CAF50', serial='#2196F3', usb='#FF9800'
```

#### Connection Calls
```python
# MQTT
self._update_status_bar_connection(True, 'mqtt', f"{host}:{port}")

# Serial
self._update_status_bar_connection(True, 'serial', port)

# USB
self._update_status_bar_connection(True, 'usb', f"{vid_str}/{pid_str}")

# Disconnect
self._update_status_bar_connection(False)
```

---

## 📸 Screenshots (Expected)

### Before (Old Behavior)
```
┌─────────────────────────────────────────────────────────────────┐
│ Connected to MQTT broker                                        │
└─────────────────────────────────────────────────────────────────┘
```
❌ Message disappears after 3 seconds  
❌ No indication of connection type after timeout  
❌ Hard to tell if still connected

### After (New Behavior)
```
┌─────────────────────────────────────────────────────────────────┐
│ Connected to MQTT broker          🌐 Connected: MQTT (127...:1883) │
└─────────────────────────────────────────────────────────────────┘
```
✅ Temporary message on left (3 seconds)  
✅ Permanent indicator on right (always visible)  
✅ Clear connection type with color  
✅ Connection details shown

---

## 🧪 Testing

### Test 1: MQTT Connection
1. Launch application
2. Select "MQTT" radio button
3. Enter host: `127.0.0.1`, port: `1883`
4. Click "Connect"
5. **Verify**: Status bar shows `🌐 Connected: MQTT (127.0.0.1:1883)` in **green**
6. Wait 5 seconds
7. **Verify**: Indicator still visible (permanent)

### Test 2: Serial Connection
1. Connect USB-Serial adapter
2. Select "Serial" radio button
3. Click "Connect"
4. Choose COM port (e.g., COM3)
5. **Verify**: Status bar shows `🔌 Connected: SERIAL (COM3)` in **blue**

### Test 3: USB Connection
1. Connect USB RFID reader
2. Select "USB" radio button
3. Click "Connect"
4. **Verify**: Status bar shows `🔗 Connected: USB (VID:0x.../PID:0x...)` in **orange**

### Test 4: Disconnection
1. From any connected state
2. Click "Disconnect"
3. **Verify**: Status bar shows `⚫ Disconnected` in **gray**

### Test 5: Reconnection
1. Disconnect (if connected)
2. Connect via different type (e.g., MQTT → Serial)
3. **Verify**: Status bar updates to new connection type with correct color
4. **Verify**: Details show new connection info

---

## 🐛 Troubleshooting

### Issue: Emojis Not Displaying
**Cause**: Font doesn't support emojis  
**Solution**: Fallback to plain text icons (`●` for all types)

### Issue: Status Bar Too Narrow
**Cause**: Long connection details  
**Solution**: Status bar auto-expands, or abbreviate details

### Issue: Status Not Updating
**Cause**: Method not called in connection handler  
**Solution**: Check connection methods call `_update_status_bar_connection()`

---

## 📝 Future Enhancements

### Priority 1
- [ ] Add tooltip on hover with full connection details
- [ ] Add click action to show connection info dialog
- [ ] Add connection quality indicator (signal strength)

### Priority 2
- [ ] Add connection duration timer
- [ ] Add data rate indicator (tags/sec)
- [ ] Add publish status indicator (middleware mode)

### Priority 3
- [ ] Animation on connection state change
- [ ] Customizable status bar layout
- [ ] User-configurable colors

---

**Last Updated**: January 2025  
**Version**: 1.0.2  
**Feature**: Persistent Connection Status Indicator
