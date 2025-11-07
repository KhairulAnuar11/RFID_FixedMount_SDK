"""
RFID Reader SDK - Main Application
Entry point for the RFID Reader MQTT client application
"""

import sys
from PyQt6.QtWidgets import QApplication
from config import Config
from mqtt_client import RFIDMQTTClient
from database import RFIDDatabase
from sdk_controller import SDKController
from ui.main_window import MainWindow


def main():
    """Main application entry point - GUI mode only"""
    # Load configuration
    config = Config()
    
    # Initialize database
    database = RFIDDatabase(config.database_path)
    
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
    
    # Initialize SDK Controller
    sdk_controller = SDKController(config, mqtt_client, database)
    
    # Initialize Qt Application
    app = QApplication(sys.argv)
    app.setApplicationName("RFID Reader SDK")
    app.setApplicationVersion(config.version)
    
    # Create and show main window
    window = MainWindow(config, sdk_controller, database)
    window.show()
    
    # Run application event loop
    exit_code = app.exec()
    
    # Ensure cleanup before exit
    print("[System] Application event loop ended")
    print(f"[System] Exiting with code {exit_code}")
    
    # Force exit to ensure no background threads remain
    sys.exit(exit_code)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # Show error dialog in GUI mode
        from PyQt6.QtWidgets import QMessageBox
        app = QApplication(sys.argv) if not QApplication.instance() else QApplication.instance()
        QMessageBox.critical(None, "Fatal Error", 
                           f"Application failed to start:\n\n{str(e)}")
        sys.exit(1)
