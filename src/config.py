"""
Configuration Manager
Handles loading and accessing application settings from config.json
"""

import json
import os
from typing import Dict, Any, List


class Config:
    """Configuration manager for RFID SDK application"""
    
    def __init__(self, config_path: str = None):
        """
        Initialize configuration manager
        
        Args:
            config_path: Path to config.json file. If None, uses default location.
        """
        if config_path is None:
            # Get path relative to this file
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(base_dir, 'config', 'config.json')
        
        self.config_path = config_path
        self.config_data: Dict[str, Any] = {}
        self.load()
    
    def load(self) -> None:
        """Load configuration from JSON file"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config_data = json.load(f)
            print(f"Configuration loaded from {self.config_path}")
        except FileNotFoundError:
            print(f"Warning: Config file not found at {self.config_path}")
            print("Using default configuration")
            self._load_defaults()
        except json.JSONDecodeError as e:
            print(f"Error parsing config file: {e}")
            print("Using default configuration")
            self._load_defaults()
    
    def _load_defaults(self) -> None:
        """Load default configuration values"""
        self.config_data = {
            'version': '1.0.3',
            'broker_host': '127.0.0.1',
            'broker_port': 1883,
            'topics': ['rfid/tags'],
            'client_id': 'rfid_sdk_client',
            'keepalive': 60,
            'username': '',
            'password': '',
            'database_path': 'data/rfid_readings.db',
            'reader_mode': 'single',  # 'single' or 'multiple'
            'reading_active': False,
            'mqtt_publish_enabled': False,  # Network layer - disabled by default
            'mqtt_publish_topic': 'rfid/data/tags',
            'hardware_source': 'serial',  # 'serial', 'usb', 'tcp'
            'tcp_ip_address': '192.168.1.100',  # SEUIC UF3-S default
            'tcp_port': 8088,  # SEUIC UF3-S default port
            'ui_settings': {
                'refresh_rate_ms': 100,
                'max_display_rows': 1000,
                'window_title': 'RFID Reader SDK v1.0.3'
            }
        }
    
    def save(self) -> None:
        """Save current configuration to JSON file"""
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config_data, f, indent=2)
            print(f"Configuration saved to {self.config_path}")
        except Exception as e:
            print(f"Error saving configuration: {e}")
    
    # MQTT Settings
    @property
    def broker_host(self) -> str:
        return self.config_data.get('broker_host', '127.0.0.1')
    
    @broker_host.setter
    def broker_host(self, value: str):
        self.config_data['broker_host'] = value
    
    @property
    def broker_port(self) -> int:
        return self.config_data.get('broker_port', 1883)
    
    @broker_port.setter
    def broker_port(self, value: int):
        self.config_data['broker_port'] = value
    
    @property
    def topics(self) -> List[str]:
        return self.config_data.get('topics', ['rfid/tags'])
    
    @topics.setter
    def topics(self, value: List[str]):
        self.config_data['topics'] = value
    
    @property
    def client_id(self) -> str:
        return self.config_data.get('client_id', 'rfid_sdk_client')
    
    @property
    def keepalive(self) -> int:
        return self.config_data.get('keepalive', 60)
    
    @property
    def username(self) -> str:
        return self.config_data.get('username', '')
    
    @property
    def password(self) -> str:
        return self.config_data.get('password', '')
    
    # Database Settings
    @property
    def database_path(self) -> str:
        path = self.config_data.get('database_path', 'data/rfid_readings.db')
        # Convert to absolute path
        if not os.path.isabs(path):
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            path = os.path.join(base_dir, path)
        return path
    
    # UI Settings
    @property
    def refresh_rate_ms(self) -> int:
        return self.config_data.get('ui_settings', {}).get('refresh_rate_ms', 100)
    
    @property
    def max_display_rows(self) -> int:
        return self.config_data.get('ui_settings', {}).get('max_display_rows', 1000)
    
    @property
    def window_title(self) -> str:
        return self.config_data.get('ui_settings', {}).get('window_title', 'RFID Reader SDK v1.0.3')
    
    @property
    def version(self) -> str:
        return self.config_data.get('version', '1.0.3')
    
    @property
    def reader_mode(self) -> str:
        return self.config_data.get('reader_mode', 'single')
    
    @reader_mode.setter
    def reader_mode(self, value: str):
        self.config_data['reader_mode'] = value
    
    @property
    def reading_active(self) -> bool:
        return self.config_data.get('reading_active', False)
    
    @reading_active.setter
    def reading_active(self, value: bool):
        self.config_data['reading_active'] = value
    
    @property
    def auto_connect(self) -> bool:
        return self.config_data.get('auto_connect', True)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key"""
        return self.config_data.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """Set configuration value by key"""
        self.config_data[key] = value
