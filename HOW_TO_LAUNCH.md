# How to Launch the RFID SDK Application

## Method 1: Double-Click BAT File (Recommended for Testing)

**File:** `launch_app.bat`

**Advantages:**
- Shows console window with error messages
- Useful for debugging
- Easy to see what's happening

**How to use:**
1. Double-click `launch_app.bat` in the project root
2. Application will start with console window visible
3. Console shows connection status and any errors

---

## Method 2: Silent Launch (Recommended for Production)

**File:** `launch_app_silent.vbs`

**Advantages:**
- No console window (cleaner experience)
- Runs in background
- Professional appearance

**How to use:**
1. Double-click `launch_app_silent.vbs` in the project root
2. Application starts silently without CMD window

---

## Method 3: Create Desktop Shortcut

### For BAT Launcher (with console):

1. **Right-click** on `launch_app.bat`
2. Select **"Send to" → "Desktop (create shortcut)"**
3. (Optional) Right-click the shortcut → Properties → Change Icon
4. Double-click desktop shortcut to launch

### For VBS Launcher (silent):

1. **Right-click** on `launch_app_silent.vbs`
2. Select **"Send to" → "Desktop (create shortcut)"**
3. Right-click the shortcut → Properties
4. Change icon (optional) and click OK
5. Double-click desktop shortcut to launch

---

## Method 4: Command Line (Original Method)

```cmd
cd "C:\Users\Bing\Documents\Work_Khairul\Fixmount Project\SrDemo_ENGLISH\RFID_SDK\src"
python main.py
```

---

## Troubleshooting

### Issue: "Python is not recognized"

**Solution:**
- Add Python to PATH environment variable
- Or use full path: `C:\Python312\python.exe main.py`

### Issue: "ModuleNotFoundError"

**Solution:**
```cmd
cd "C:\Users\Bing\Documents\Work_Khairul\Fixmount Project\SrDemo_ENGLISH\RFID_SDK"
pip install -r requirements.txt
```

### Issue: Double-clicking Python file doesn't work

**Reason:** 
- By default, Windows may open `.py` files in IDLE editor, not execute them
- The application requires CMD/Terminal to show output

**Solution:**
- Use one of the launcher files (BAT or VBS) instead

### Issue: Application starts but crashes immediately

**Solution:**
1. Use `launch_app.bat` to see error message
2. Check that `config.json` exists in `src/` directory
3. Verify all dependencies installed: `pip list`
4. Check console output for specific error

---

## Production Deployment

For end-user deployment, you can:

### Option 1: Create EXE with PyInstaller

```cmd
pip install pyinstaller
cd "C:\Users\Bing\Documents\Work_Khairul\Fixmount Project\SrDemo_ENGLISH\RFID_SDK\src"
pyinstaller --onefile --windowed --name "RFID_SDK" --icon=icon.ico main.py
```

This creates a standalone `.exe` file that doesn't require Python installation.

### Option 2: Distribute with Launchers

1. Zip the entire `RFID_SDK` folder
2. Include `launch_app.bat` and `launch_app_silent.vbs`
3. Include this `HOW_TO_LAUNCH.md` file
4. Users extract and double-click launcher

---

## Quick Start Checklist

- [ ] Python 3.8+ installed
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] `config.json` exists in `src/` folder
- [ ] MQTT broker accessible (if using MQTT)
- [ ] Double-click `launch_app.bat` to test
- [ ] If works, use `launch_app_silent.vbs` for cleaner experience

---

## Recommended Setup

**For Developers:**
- Use `launch_app.bat` (shows console for debugging)

**For End Users:**
- Use `launch_app_silent.vbs` (professional, no console)
- Create desktop shortcut for easy access

**For Distribution:**
- Create EXE with PyInstaller (no Python required on target machine)

---

## Current Working Directory

When using launchers, the working directory is automatically set to:
```
C:\Users\Bing\Documents\Work_Khairul\Fixmount Project\SrDemo_ENGLISH\RFID_SDK\src
```

This ensures all relative paths work correctly.
