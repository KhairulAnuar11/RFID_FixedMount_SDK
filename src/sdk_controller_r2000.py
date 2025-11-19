"""
SDK Controller Enhancement for R2000 Protocol
Manages data flow from TCP → R2000Decoder → Database → UI with thread-safe operations
"""

from PyQt6.QtCore import QObject, pyqtSignal, QThread, QMutex, QMutexLocker
from typing import Optional
from datetime import datetime
import traceback

try:
    from decoder import TagData
    from tcp_client_enhanced import EnhancedTCPClient
except ModuleNotFoundError:
    from src.decoder import TagData
    from src.tcp_client_enhanced import EnhancedTCPClient


class R2000SDKController(QObject):
    """
    Enhanced SDK Controller with R2000 protocol support
    Thread-safe data flow from TCP → Decoder → Database → UI
    """
    
    # Signals for UI updates (thread-safe)
    tag_received = pyqtSignal(object)  # TagData object
    connection_status_changed = pyqtSignal(bool, str)  # connected, connection_type
    reading_status_changed = pyqtSignal(bool)  # is_reading
    error_occurred = pyqtSignal(str, str)  # error_type, error_message
    statistics_updated = pyqtSignal(dict)  # Statistics dict
    frame_received = pyqtSignal(dict)  # Debug: raw frame info
    
    def __init__(self, config, database, mqtt_client=None, debug: bool = False):
        """
        Initialize R2000 SDK Controller
        
        Args:
            config: Configuration object
            database: Database handler
            mqtt_client: Optional MQTT client for publishing
            debug: Enable debug logging
        """
        super().__init__()
        
        self.config = config
        self.database = database
        self.mqtt_client = mqtt_client
        self.debug = debug
        
        # State
        self.is_reading = False
        self.is_connected = False
        self.connection_type = 'tcp'
        self.reader_device_id = "R2000_Reader"
        
        # TCP Client with R2000 decoder
        self.tcp_client = EnhancedTCPClient(debug=debug)
        self.tcp_client.set_tag_callback(self._on_tag_from_reader)
        self.tcp_client.set_error_callback(self._on_reader_error)
        self.tcp_client.set_connection_lost_callback(self._on_connection_lost)
        self.tcp_client.set_reconnected_callback(self._on_reconnected)
        
        # Thread synchronization
        self._mutex = QMutex()
        
        # Statistics
        self.tag_count = 0
        self.session_start = None
        
        print("[SDK-R2000] R2000 SDK Controller initialized")
    
    def connect_reader(self, ip_address: str, port: int) -> bool:
        """
        Connect to R2000 reader via TCP/IP
        
        Args:
            ip_address: Reader IP address
            port: Reader TCP port
            
        Returns:
            True if connection successful
        """
        try:
            success = self.tcp_client.connect(ip_address, port, timeout=5)
            
            if success:
                self.is_connected = True
                self.connection_type = 'tcp'
                self.connection_status_changed.emit(True, 'tcp')
                
                print(f"[SDK-R2000] Connected to reader at {ip_address}:{port}")
                
                return True
            else:
                self.error_occurred.emit("Connection Error", f"Failed to connect to {ip_address}:{port}")
                return False
                
        except Exception as e:
            error_msg = f"Connection error: {str(e)}"
            print(f"[SDK-R2000] {error_msg}")
            print(traceback.format_exc())
            self.error_occurred.emit("Connection Error", error_msg)
            return False
    
    def disconnect_reader(self) -> None:
        """Disconnect from reader"""
        try:
            self.stop_reading()
            self.tcp_client.disconnect()
            self.is_connected = False
            self.connection_status_changed.emit(False, 'tcp')
            print("[SDK-R2000] Disconnected from reader")
        except Exception as e:
            print(f"[SDK-R2000] Error disconnecting: {e}")
    
    def start_reading(self) -> bool:
        """
        Start reading tags from reader
        
        Returns:
            True if reading started successfully
        """
        if not self.is_connected:
            self.error_occurred.emit("Connection Error", "Not connected to reader")
            return False
        
        if self.is_reading:
            print("[SDK-R2000] Reading already active")
            return True
        
        try:
            # Start inventory on reader
            success = self.tcp_client.start_inventory(antenna_mask=0xFF)
            
            if success:
                self.is_reading = True
                self.tag_count = 0
                self.session_start = datetime.now()
                self.reading_status_changed.emit(True)
                
                print(f"[SDK-R2000] Reading started - {self.session_start}")
                
                return True
            else:
                self.error_occurred.emit("Reader Error", "Failed to start inventory")
                return False
                
        except Exception as e:
            error_msg = f"Start reading error: {str(e)}"
            print(f"[SDK-R2000] {error_msg}")
            self.error_occurred.emit("Reading Error", error_msg)
            return False
    
    def stop_reading(self) -> bool:
        """
        Stop reading tags from reader
        
        Returns:
            True if reading stopped successfully
        """
        if not self.is_reading:
            return True
        
        try:
            success = self.tcp_client.stop_inventory()
            
            if success:
                self.is_reading = False
                self.reading_status_changed.emit(False)
                
                # Calculate session statistics
                if self.session_start:
                    duration = (datetime.now() - self.session_start).total_seconds()
                    tag_rate = self.tag_count / duration if duration > 0 else 0
                    print(f"[SDK-R2000] Reading stopped - {self.tag_count} tags in {duration:.1f}s "
                          f"({tag_rate:.1f} tags/s)")
                
                return True
            else:
                self.error_occurred.emit("Reader Error", "Failed to stop inventory")
                return False
                
        except Exception as e:
            error_msg = f"Stop reading error: {str(e)}"
            print(f"[SDK-R2000] {error_msg}")
            self.error_occurred.emit("Reading Error", error_msg)
            return False
    
    def _on_tag_from_reader(self, tag_data: TagData):
        """
        Callback when tag received from reader
        Thread-safe processing and database insertion
        
        Args:
            tag_data: TagData object from decoder
        """
        if not self.is_reading:
            return
        
        try:
            # Thread-safe access
            with QMutexLocker(self._mutex):
                self.tag_count += 1
                
                if self.debug:
                    print(f"[SDK-R2000] Tag #{self.tag_count}: EPC={tag_data.epc}, "
                          f"RSSI={tag_data.rssi}dBm, ANT={tag_data.antenna_id}")
                
                # Insert into database
                self._insert_tag_to_database(tag_data)
                
                # Emit signal for UI update (thread-safe from main thread)
                self.tag_received.emit(tag_data)
                
                # Publish to MQTT if enabled
                if self.mqtt_client and self.config.get('mqtt_publish_enabled', False):
                    self._publish_to_mqtt(tag_data)
            
        except Exception as e:
            error_msg = f"Error processing tag: {str(e)}"
            print(f"[SDK-R2000] {error_msg}")
            print(traceback.format_exc())
            self.error_occurred.emit("Processing Error", error_msg)
    
    def _insert_tag_to_database(self, tag_data: TagData):
        """
        Insert tag data into database (thread-safe)
        
        Args:
            tag_data: TagData object
        """
        try:
            self.database.insert_tag(tag_data)
            
            if self.debug:
                print(f"[SDK-R2000] Tag saved to database: {tag_data.epc}")
                
        except Exception as e:
            error_msg = f"Database error: {str(e)}"
            print(f"[SDK-R2000] {error_msg}")
            self.error_occurred.emit("Database Error", error_msg)
    
    def _publish_to_mqtt(self, tag_data: TagData):
        """
        Publish tag data to MQTT broker
        
        Args:
            tag_data: TagData object
        """
        try:
            if not self.mqtt_client.is_connected:
                return
            
            import json
            
            topic = self.config.get('mqtt_publish_topic', 'rfid/tags')
            payload = json.dumps(tag_data.to_dict())
            
            self.mqtt_client.publish(topic, payload)
            
        except Exception as e:
            if self.debug:
                print(f"[SDK-R2000] MQTT publish error: {e}")
    
    def _on_reader_error(self, error_msg: str):
        """Handle reader errors"""
        print(f"[SDK-R2000] Reader error: {error_msg}")
        self.error_occurred.emit("Reader Error", error_msg)
    
    def _on_connection_lost(self):
        """Handle connection loss"""
        print("[SDK-R2000] Connection lost")
        self.is_connected = False
        self.is_reading = False
        self.connection_status_changed.emit(False, 'tcp')
        self.reading_status_changed.emit(False)
        self.error_occurred.emit("Connection Error", "Connection lost to reader")
    
    def _on_reconnected(self):
        """Handle reconnection"""
        print("[SDK-R2000] Reconnected to reader")
        self.is_connected = True
        self.connection_status_changed.emit(True, 'tcp')
    
    def get_statistics(self) -> dict:
        """Get current session statistics"""
        stats = {
            'is_connected': self.is_connected,
            'is_reading': self.is_reading,
            'tags_read': self.tag_count,
            'connection_type': self.connection_type,
        }
        
        if self.session_start:
            duration = (datetime.now() - self.session_start).total_seconds()
            stats['session_duration'] = duration
            stats['tag_rate'] = self.tag_count / duration if duration > 0 else 0
        
        # Add TCP client statistics
        tcp_stats = self.tcp_client.get_statistics()
        stats['tcp_stats'] = tcp_stats
        
        return stats
    
    def get_raw_frame_log(self, limit: int = 100) -> list:
        """Get raw frame log for debugging"""
        return self.tcp_client.get_raw_frame_log(limit)
    
    def save_debug_log(self, filepath: str):
        """Save raw frame log to file"""
        self.tcp_client.save_raw_log_to_file(filepath)
