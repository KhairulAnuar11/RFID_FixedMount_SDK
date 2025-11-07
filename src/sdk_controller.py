"""
SDK Controller
Centralized controller for all RFID reader data flow and device communication
"""

from PyQt6.QtCore import QObject, pyqtSignal
from typing import Optional, List
from decoder import TagData
from utils.logger import Logger, LogLevel


class SDKController(QObject):
    """
    Central controller for RFID SDK operations
    Manages data flow between MQTT/Serial/USB and the GUI
    """
    
    # Signals
    tag_received = pyqtSignal(object)  # TagData object
    connection_status_changed = pyqtSignal(bool, str)  # connected, connection_type
    reading_status_changed = pyqtSignal(bool)  # is_reading
    error_occurred = pyqtSignal(str, str)  # error_type, error_message
    
    def __init__(self, config, mqtt_client, database):
        """
        Initialize SDK Controller
        
        Args:
            config: Configuration object
            mqtt_client: MQTT client instance
            database: Database handler
        """
        super().__init__()
        
        self.config = config
        self.mqtt_client = mqtt_client
        self.database = database
        # Logger will be initialized later when QApplication exists
        self.logger = None
        
        # State
        self.is_reading = False
        self.is_connected = False
        self.connection_type = None  # 'mqtt', 'serial', 'usb'
        self.reader_mode = config.reader_mode  # 'single' or 'multiple'
        
        # Hardware clients (initialized when needed)
        self.serial_client = None
        self.usb_client = None
        
        # MQTT publish settings
        self.mqtt_publish_enabled = config.get('mqtt_publish_enabled', False)
        self.mqtt_publish_topic = config.get('mqtt_publish_topic', 'rfid/data/tags')
        self.mqtt_command_topic = config.get('mqtt_command_topic', 'rfid/commands/#')
        
        # Register MQTT callback for incoming data
        self.mqtt_client.set_tag_callback(self._on_tag_from_mqtt)
        
        print("[SDK] SDK Controller initialized")
    
    def start_reading(self):
        """Start reading tag data"""
        if not self.is_connected:
            print("[SDK] Cannot start reading: Not connected")
            if self.logger:
                self.logger.error_gui("Cannot start reading: Not connected to any device")
            self.error_occurred.emit("Connection Error", "No active connection")
            return False
        
        if self.is_reading:
            if self.logger:
                self.logger.warning_gui("Reading already active")
            return True
        
        self.is_reading = True
        self.config.reading_active = True
        self.reading_status_changed.emit(True)
        print(f"[SDK] Reading started ({self.reader_mode} reader mode)")
        if self.logger:
            self.logger.success_gui(f"Reading started ({self.reader_mode} reader mode)")
        
        return True
    
    def stop_reading(self):
        """Stop reading tag data"""
        if not self.is_reading:
            if self.logger:
                self.logger.warning_gui("Reading already stopped")
            return True
        
        self.is_reading = False
        self.config.reading_active = False
        self.reading_status_changed.emit(False)
        print("[SDK] Reading stopped")
        if self.logger:
            self.logger.info_gui("Reading stopped")
        
        return True
    
    def set_reader_mode(self, mode: str):
        """
        Set reader mode
        
        Args:
            mode: 'single' or 'multiple'
        """
        if mode not in ['single', 'multiple']:
            print(f"[SDK] Invalid reader mode: {mode}")
            if self.logger:
                self.logger.error_gui(f"Invalid reader mode: {mode}")
            return False
        
        old_mode = self.reader_mode
        self.reader_mode = mode
        self.config.reader_mode = mode
        
        print(f"[SDK] Reader mode changed: {old_mode} → {mode}")
        if self.logger:
            self.logger.info_gui(f"Reader mode changed: {old_mode} → {mode}")
        
        return True
    
    def connect_mqtt(self, host: str, port: int, topics: List[str]) -> bool:
        """
        Connect to MQTT broker
        
        Args:
            host: Broker hostname
            port: Broker port
            topics: List of topics to subscribe
        
        Returns:
            True if connection successful
        """
        try:
            self.mqtt_client.broker_host = host
            self.mqtt_client.broker_port = port
            self.mqtt_client.topics = topics
            
            success = self.mqtt_client.connect()
            
            if success:
                self.is_connected = True
                self.connection_type = 'mqtt'
                self.connection_status_changed.emit(True, 'mqtt')
                print(f"[SDK] Connected to MQTT broker: {host}:{port}")
                if self.logger:
                    self.logger.success_gui(f"Connected to MQTT broker: {host}:{port}")
                
                # Subscribe to command topic if specified (for middleware control)
                if self.mqtt_command_topic and self.mqtt_command_topic != 'rfid/commands/#':
                    self._subscribe_to_commands()
            else:
                print(f"[SDK] Failed to connect to MQTT broker: {host}:{port}")
                if self.logger:
                    self.logger.error_gui(f"Failed to connect to MQTT broker: {host}:{port}")
                self.error_occurred.emit("MQTT Error", "Connection failed")
            
            return success
            
        except Exception as e:
            print(f"[SDK] MQTT connection error: {str(e)}")
            if self.logger:
                self.logger.error_gui(f"MQTT connection error: {str(e)}")
            self.error_occurred.emit("MQTT Error", str(e))
            return False
    
    def disconnect(self):
        """Disconnect from current connection"""
        if not self.is_connected:
            return
        
        # Stop reading first
        if self.is_reading:
            self.stop_reading()
        
        # Disconnect based on connection type
        if self.connection_type == 'mqtt':
            self.mqtt_client.disconnect()
        elif self.connection_type == 'serial':
            if self.serial_client:
                self.serial_client.disconnect()
                self.serial_client = None
        elif self.connection_type == 'usb':
            if self.usb_client:
                self.usb_client.disconnect()
                self.usb_client = None
        
        self.is_connected = False
        old_type = self.connection_type
        self.connection_type = None
        self.connection_status_changed.emit(False, old_type)
        print(f"[SDK] Disconnected from {old_type}")
        if self.logger:
            self.logger.info_gui(f"Disconnected from {old_type}")
    
    def _on_tag_from_mqtt(self, tag_data: TagData):
        """
        Handle tag data received from MQTT subscription
        (When app is used as MQTT consumer)
        
        Args:
            tag_data: TagData object
        """
        # Only process if reading is active
        if not self.is_reading:
            return
        
        # Process through common handler
        self._process_tag_data(tag_data, source='mqtt_subscribe')
    
    def _on_tag_from_hardware(self, tag_data: TagData):
        """
        Handle tag data received from hardware (Serial/USB)
        (Middleware mode - data from physical readers)
        
        Args:
            tag_data: TagData object
        """
        # Only process if reading is active
        if not self.is_reading:
            return
        
        # Process through common handler
        self._process_tag_data(tag_data, source='hardware')
        
        # Publish to MQTT if enabled (middleware mode)
        if self.mqtt_publish_enabled:
            self._publish_to_mqtt(tag_data)
    
    def _process_tag_data(self, tag_data: TagData, source: str = 'unknown'):
        """
        Common tag processing logic
        
        Args:
            tag_data: TagData object
            source: Data source ('mqtt_subscribe', 'hardware', etc.)
        """
        # Save to database
        try:
            self.database.insert_tag(tag_data)
        except Exception as e:
            print(f"[SDK] Database error: {str(e)}")
            if self.logger:
                self.logger.error_gui(f"Database error: {str(e)}")
            self.error_occurred.emit("Database Error", str(e))
        
        # Emit signal for GUI update
        self.tag_received.emit(tag_data)
    
    def _publish_to_mqtt(self, tag_data: TagData):
        """
        Publish tag data to MQTT broker (middleware mode)
        Forwards hardware data to cloud/dashboard
        
        Args:
            tag_data: TagData object to publish
        """
        if not self.mqtt_client.is_connected:
            return
        
        try:
            import json
            payload = json.dumps(tag_data.to_dict())
            self.mqtt_client.publish(self.mqtt_publish_topic, payload)
            
            if self.logger:
                self.logger.info_gui(f"Published to MQTT: {tag_data.epc[:16]}...")
            
            print(f"[SDK] Published tag to {self.mqtt_publish_topic}")
            
        except Exception as e:
            print(f"[SDK] MQTT publish error: {str(e)}")
            if self.logger:
                self.logger.error_gui(f"MQTT publish error: {str(e)}")
    def connect_serial(self, port: str, baudrate: int = 115200) -> bool:
        """
        Connect to Serial COM port (Middleware mode)
        
        Args:
            port: COM port (e.g., 'COM3')
            baudrate: Baud rate
        
        Returns:
            True if connection successful
        """
        try:
            from serial_client import SerialClient
            
            # Initialize serial client
            self.serial_client = SerialClient()
            self.serial_client.set_tag_callback(self._on_tag_from_hardware)
            
            # Connect signals
            self.serial_client.connection_status_changed.connect(
                lambda connected, msg: self._on_hardware_status(connected, msg, 'serial')
            )
            self.serial_client.error_occurred.connect(
                lambda error_type, error_msg: self.error_occurred.emit(error_type, error_msg)
            )
            
            # Attempt connection
            success = self.serial_client.connect(port, baudrate)
            
            if success:
                self.is_connected = True
                self.connection_type = 'serial'
                self.connection_status_changed.emit(True, 'serial')
                print(f"[SDK] Connected to Serial port: {port}")
                if self.logger:
                    self.logger.success_gui(f"Connected to Serial: {port} @ {baudrate} baud")
            
            return success
            
        except Exception as e:
            print(f"[SDK] Serial connection error: {str(e)}")
            if self.logger:
                self.logger.error_gui(f"Serial connection error: {str(e)}")
            self.error_occurred.emit("Serial Error", str(e))
            return False
    
    def connect_usb(self, vendor_id: int = None, product_id: int = None) -> bool:
        """
        Connect to USB device (Middleware mode)
        
        Args:
            vendor_id: USB vendor ID
            product_id: USB product ID
        
        Returns:
            True if connection successful
        """
        try:
            from usb_client import USBClient
            
            # Initialize USB client
            self.usb_client = USBClient()
            
            # Set device IDs if provided
            if vendor_id:
                self.usb_client.vendor_id = vendor_id
            if product_id:
                self.usb_client.product_id = product_id
            
            self.usb_client.set_tag_callback(self._on_tag_from_hardware)
            
            # Connect signals
            self.usb_client.connection_status_changed.connect(
                lambda connected, msg: self._on_hardware_status(connected, msg, 'usb')
            )
            self.usb_client.error_occurred.connect(
                lambda error_type, error_msg: self.error_occurred.emit(error_type, error_msg)
            )
            
            # Attempt connection
            success = self.usb_client.connect()
            
            if success:
                self.is_connected = True
                self.connection_type = 'usb'
                self.connection_status_changed.emit(True, 'usb')
                print("[SDK] Connected to USB device")
                if self.logger:
                    self.logger.success_gui("Connected to USB device")
            
            return success
            
        except Exception as e:
            print(f"[SDK] USB connection error: {str(e)}")
            if self.logger:
                self.logger.error_gui(f"USB connection error: {str(e)}")
            self.error_occurred.emit("USB Error", str(e))
            return False
    
    def _on_hardware_status(self, connected: bool, message: str, hw_type: str):
        """Handle hardware connection status changes"""
        if self.logger:
            if connected:
                self.logger.success_gui(message)
            else:
                self.logger.info_gui(message)
    
    def toggle_mqtt_publish(self, enabled: bool):
        """
        Enable/disable MQTT publishing
        
        Args:
            enabled: True to enable publishing, False to disable
        """
        old_state = self.mqtt_publish_enabled
        self.mqtt_publish_enabled = enabled
        self.config.set('mqtt_publish_enabled', enabled)
        
        print(f"[SDK] MQTT publish: {old_state} → {enabled}")
        if self.logger:
            status = "enabled" if enabled else "disabled"
            self.logger.info_gui(f"MQTT publishing {status}")
    
    def _subscribe_to_commands(self):
        """
        Subscribe to MQTT command topic for remote control
        (Middleware mode - receive commands from cloud/dashboard)
        """
        try:
            if not self.mqtt_client or not self.mqtt_client.client:
                return
            
            # Subscribe to command topic
            self.mqtt_client.client.subscribe(self.mqtt_command_topic)
            print(f"[SDK] Subscribed to command topic: {self.mqtt_command_topic}")
            if self.logger:
                self.logger.info_gui(f"Subscribed to commands: {self.mqtt_command_topic}")
            
            # Set up command message handler
            self.mqtt_client.client.message_callback_add(
                self.mqtt_command_topic.replace('#', '+'),  # Convert wildcard
                self._on_command_received
            )
            
        except Exception as e:
            print(f"[SDK] Command subscription error: {str(e)}")
            if self.logger:
                self.logger.error_gui(f"Command subscription error: {str(e)}")
    
    def _on_command_received(self, client, userdata, message):
        """
        Handle incoming MQTT command messages
        Commands from cloud/dashboard to control the middleware
        
        Supported commands:
        - {"command": "start_reading"}
        - {"command": "stop_reading"}
        - {"command": "set_reader_mode", "mode": "single"|"multiple"}
        - {"command": "enable_publish", "enabled": true|false}
        """
        try:
            import json
            
            payload = message.payload.decode('utf-8')
            command_data = json.loads(payload)
            
            command = command_data.get('command')
            
            print(f"[SDK] Command received: {command} from {message.topic}")
            if self.logger:
                self.logger.info_gui(f"Command: {command}")
            
            # Process command
            if command == 'start_reading':
                self.start_reading()
                
            elif command == 'stop_reading':
                self.stop_reading()
                
            elif command == 'set_reader_mode':
                mode = command_data.get('mode', 'single')
                self.set_reader_mode(mode)
                
            elif command == 'enable_publish':
                enabled = command_data.get('enabled', True)
                self.toggle_mqtt_publish(enabled)
                
            else:
                print(f"[SDK] Unknown command: {command}")
                if self.logger:
                    self.logger.warning_gui(f"Unknown command: {command}")
        
        except json.JSONDecodeError as e:
            print(f"[SDK] Invalid command JSON: {str(e)}")
            if self.logger:
                self.logger.error_gui(f"Invalid command format: {str(e)}")
                
        except Exception as e:
            print(f"[SDK] Command processing error: {str(e)}")
            if self.logger:
                self.logger.error_gui(f"Command error: {str(e)}")
            self.error_occurred.emit("Command Error", str(e))
    
    def get_status(self) -> dict:
        """
        Get current controller status
        
        Returns:
            Dictionary with status information
        """
        return {
            'is_reading': self.is_reading,
            'is_connected': self.is_connected,
            'connection_type': self.connection_type,
            'reader_mode': self.reader_mode
        }
