"""
Logging Helper
Provides structured logging functionality for the RFID SDK with GUI support
"""

import logging
import os
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler
from typing import Optional
from PyQt6.QtCore import QObject, pyqtSignal
from enum import Enum


class LogLevel(Enum):
    """Log severity levels with GUI color codes"""
    INFO = ("INFO", "green", "🟢")
    WARNING = ("WARNING", "orange", "🟠")
    ERROR = ("ERROR", "red", "🔴")
    SUCCESS = ("SUCCESS", "green", "✅")
    DEBUG = ("DEBUG", "gray", "🔍")


class Logger:
    """Logging helper class for RFID SDK with GUI signal support"""
    
    _instance: Optional['Logger'] = None
    _initialized = False
    
    def __new__(cls):
        """Singleton pattern to ensure only one logger instance"""
        if cls._instance is None:
            cls._instance = super(Logger, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize logger if not already initialized"""
        # Do NOT call super().__init__() - we're not inheriting from QObject anymore
        if not Logger._initialized:
            # Signal will be created later when Qt is ready
            self.log_signal = None
            self._signal_callbacks = []
            # Create logs directory if it doesn't exist
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            self.logs_dir = os.path.join(base_dir, 'logs')
            os.makedirs(self.logs_dir, exist_ok=True)
            
            # Configure logging
            log_file = os.path.join(self.logs_dir, 'sdk.log')
            
            # Create logger
            self.logger = logging.getLogger('RFID_SDK')
            self.logger.setLevel(logging.INFO)
            
            # Daily rotating file handler
            # Rotates at midnight, keeps 30 days of logs
            file_handler = TimedRotatingFileHandler(
                log_file,
                when='midnight',
                interval=1,
                backupCount=30,
                encoding='utf-8'
            )
            file_handler.setLevel(logging.INFO)
            file_handler.suffix = '%Y%m%d'
            
            # Console handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            
            # Create formatters and add it to the handlers
            log_format = '%(asctime)s [%(levelname)s] %(message)s'
            formatter = logging.Formatter(log_format, datefmt='%Y-%m-%d %H:%M:%S')
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            
            # Add handlers to the logger
            self.logger.addHandler(file_handler)
            self.logger.addHandler(console_handler)
            
            Logger._initialized = True
            self.log_history = []
            self.max_history = 1000
            self.logger.info("Logger initialized")
    
    @classmethod
    def get_logger(cls) -> logging.Logger:
        """Get logger instance"""
        if not cls._instance:
            cls()
        return cls._instance.logger
    
    @staticmethod
    def log_tag_received(epc: str, rssi: int, device_id: str):
        """Log tag read event"""
        Logger.get_logger().info(
            f"Tag Read: EPC={epc}, RSSI={rssi}dBm, Device={device_id}"
        )
    
    @staticmethod
    def log_mqtt_connection(broker: str, port: int, connected: bool):
        """Log MQTT connection status change"""
        status = "Connected" if connected else "Disconnected"
        Logger.get_logger().info(
            f"[MQTT] {status} - Broker: {broker}:{port}"
        )
    
    @staticmethod
    def log_database_operation(operation: str, details: str):
        """Log database operations"""
        Logger.get_logger().info(
            f"Database {operation}: {details}"
        )
    
    @staticmethod
    def log_export(export_type: str, filepath: str, record_count: int):
        """Log export operations"""
        Logger.get_logger().info(
            f"Export {export_type}: {record_count} records to {filepath}"
        )
    
    @staticmethod
    def log_error(error_type: str, error: Exception):
        """Log error events"""
        Logger.get_logger().error(
            f"{error_type} Error: {str(error)}",
            exc_info=True  # Include stack trace
        )
    
    def add_gui_callback(self, callback):
        """Add a callback function for GUI logging"""
        if callback not in self._signal_callbacks:
            self._signal_callbacks.append(callback)
    
    def log_to_gui(self, message: str, level: LogLevel = LogLevel.INFO):
        """Log message with GUI callback"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        level_name, color, emoji = level.value
        gui_msg = f"{emoji} {message}"
        
        # Call all registered callbacks
        for callback in self._signal_callbacks:
            try:
                callback(timestamp, level_name, color, gui_msg)
            except Exception as e:
                print(f"[Logger] Callback error: {e}")
        
        # Store in history
        self.log_history.append({
            'timestamp': timestamp,
            'level': level_name,
            'color': color,
            'message': message
        })
        
        # Trim history
        if len(self.log_history) > self.max_history:
            self.log_history = self.log_history[-self.max_history:]
        
        # Also log to standard logger
        if level == LogLevel.ERROR:
            self.logger.error(message)
        elif level == LogLevel.WARNING:
            self.logger.warning(message)
        else:
            self.logger.info(message)
    
    def info_gui(self, message: str):
        """Log info message to GUI"""
        self.log_to_gui(message, LogLevel.INFO)
    
    def warning_gui(self, message: str):
        """Log warning message to GUI"""
        self.log_to_gui(message, LogLevel.WARNING)
    
    def error_gui(self, message: str):
        """Log error message to GUI"""
        self.log_to_gui(message, LogLevel.ERROR)
    
    def success_gui(self, message: str):
        """Log success message to GUI"""
        self.log_to_gui(message, LogLevel.SUCCESS)
    
    # Connection domain-specific logging methods (v1.0.3)
    def log_serial(self, message: str, level: LogLevel = LogLevel.INFO):
        """Log message for Serial COM connection"""
        self.log_to_gui(f"[SERIAL] {message}", level)
    
    def log_usb(self, message: str, level: LogLevel = LogLevel.INFO):
        """Log message for USB connection"""
        self.log_to_gui(f"[USB] {message}", level)
    
    def log_tcp(self, message: str, level: LogLevel = LogLevel.INFO):
        """Log message for TCP/IP connection"""
        self.log_to_gui(f"[TCP] {message}", level)
    
    def log_mqtt(self, message: str, level: LogLevel = LogLevel.INFO):
        """Log message for MQTT network operations"""
        self.log_to_gui(f"[MQTT] {message}", level)
    
    def clear_history(self):
        """Clear log history"""
        self.log_history.clear()
    
    def save_session_log(self, filename: str = None) -> str:
        """
        Save current session log history to a text file
        
        Args:
            filename: Optional custom filename. If None, generates timestamp-based name
        
        Returns:
            Full path to saved log file
        """
        try:
            # Generate filename if not provided
            if not filename:
                timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f'RFID_Log_{timestamp_str}.txt'
            
            # Ensure logs directory exists
            os.makedirs(self.logs_dir, exist_ok=True)
            
            # Full path
            filepath = os.path.join(self.logs_dir, filename)
            
            # Write log history to file
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write(f"RFID Reader SDK - Session Log\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 80 + "\n\n")
                
                for entry in self.log_history:
                    timestamp = entry['timestamp']
                    level = entry['level']
                    message = entry['message']
                    f.write(f"[{timestamp}] [{level}] {message}\n")
                
                f.write("\n" + "=" * 80 + "\n")
                f.write(f"Total log entries: {len(self.log_history)}\n")
                f.write("=" * 80 + "\n")
            
            print(f"[Logger] Session log saved to: {filepath}")
            return filepath
            
        except Exception as e:
            print(f"[Logger] Error saving session log: {e}")
            raise
