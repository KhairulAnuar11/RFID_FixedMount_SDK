"""
Test script to identify import issues
"""

print("Testing imports...")

try:
    print("1. Testing PyQt6.QtWidgets...")
    from PyQt6.QtWidgets import QApplication
    print("   ✓ PyQt6.QtWidgets OK")
except Exception as e:
    print(f"   ✗ Error: {e}")
    exit(1)

try:
    print("2. Testing config...")
    from config import Config
    print("   ✓ config OK")
except Exception as e:
    print(f"   ✗ Error: {e}")
    exit(1)

try:
    print("3. Testing mqtt_client...")
    from mqtt_client import RFIDMQTTClient
    print("   ✓ mqtt_client OK")
except Exception as e:
    print(f"   ✗ Error: {e}")
    exit(1)

try:
    print("4. Testing database...")
    from database import RFIDDatabase
    print("   ✓ database OK")
except Exception as e:
    print(f"   ✗ Error: {e}")
    exit(1)

try:
    print("5. Testing sdk_controller...")
    from sdk_controller import SDKController
    print("   ✓ sdk_controller OK")
except Exception as e:
    print(f"   ✗ Error: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

try:
    print("6. Testing ui.main_window...")
    from ui.main_window import MainWindow
    print("   ✓ ui.main_window OK")
except Exception as e:
    print(f"   ✗ Error: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

try:
    print("7. Creating QApplication...")
    import sys
    app = QApplication(sys.argv)
    print("   ✓ QApplication created")
except Exception as e:
    print(f"   ✗ Error: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

print("\n✓ All imports successful!")
print("Issue is likely in window creation or show()")
