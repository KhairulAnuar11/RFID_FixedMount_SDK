"""
Test window creation
"""
import sys
from PyQt6.QtWidgets import QApplication
from config import Config
from mqtt_client import RFIDMQTTClient
from database import RFIDDatabase
from sdk_controller import SDKController

print("Creating components...")

# Load configuration
config = Config()
print("✓ Config created")

# Initialize database
database = RFIDDatabase(config.database_path)
print("✓ Database created")

# Initialize MQTT client
mqtt_client = RFIDMQTTClient(
    broker_host=config.broker_host,
    broker_port=config.broker_port,
    client_id=config.client_id,
    keepalive=config.keepalive,
    username=config.username,
    password=config.password
)
mqtt_client.setup()
print("✓ MQTT client created")

# Initialize SDK Controller
sdk_controller = SDKController(config, mqtt_client, database)
print("✓ SDK Controller created")

# Initialize Qt Application
app = QApplication(sys.argv)
app.setApplicationName("RFID Reader SDK")
app.setApplicationVersion(config.version)
print("✓ QApplication created")

# Create main window
print("Creating MainWindow...")
try:
    from ui.main_window import MainWindow
    window = MainWindow(config, sdk_controller, database)
    print("✓ MainWindow created")
    
    print("Showing window...")
    window.show()
    print("✓ Window shown")
    
    print("\n✓✓✓ Success! Window is displayed.")
    print("Closing in 3 seconds for test...")
    
    from PyQt6.QtCore import QTimer
    QTimer.singleShot(3000, app.quit)
    
    sys.exit(app.exec())
    
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
