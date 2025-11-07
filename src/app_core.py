"""
Application Core
Main orchestrator and API layer for RFID SDK
"""

from pathlib import Path
from typing import Optional, List
from datetime import datetime
import pandas as pd

from . import utils
from .config import Config
from .mqtt_client import RFIDMQTTClient
from .database import RFIDDatabase
from .decoder import TagDecoder
from .models import TagRecord

logger = utils.Logger.get_logger()


class RFIDSdk:
    """Main SDK class providing high-level API for UI"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize RFID SDK with configuration
        
        Args:
            config_path: Optional path to config.json
        """
        # Load configuration
        self.config = Config(config_path)
        logger.info("Configuration loaded")
        
        # Initialize components
        self.database = RFIDDatabase(self.config.database_path)
        logger.info(f"Database initialized at {self.config.database_path}")
        
        # MQTT client
        self.mqtt = RFIDMQTTClient(
            broker_host=self.config.broker_host,
            broker_port=self.config.broker_port,
            client_id=self.config.client_id,
            keepalive=self.config.keepalive,
            username=self.config.username,
            password=self.config.password
        )
        self.mqtt.setup()
        
        # Register MQTT callback
        self.mqtt.on_tag_received = self._handle_tag
        
        # Tag callback for UI updates
        self.on_tag_received = None
        self.on_connection_changed = None
        
        logger.info("RFID SDK initialized successfully")
    
    def start(self) -> bool:
        """
        Start the SDK and connect to MQTT broker
        
        Returns:
            True if connection successful
        """
        try:
            # Set topics from config
            self.mqtt.topics = self.config.topics
            
            # Connect to broker
            success = self.mqtt.connect()
            
            if success:
                logger.info(f"Connected to MQTT broker at {self.config.broker_host}:{self.config.broker_port}")
            else:
                logger.error("Failed to connect to MQTT broker")
            
            # Notify UI of connection state
            if self.on_connection_changed:
                self.on_connection_changed(success)
            
            return success
            
        except Exception as e:
            logger.error(f"Error starting SDK: {e}", exc_info=True)
            return False
    
    def stop(self):
        """Stop the SDK and disconnect from MQTT broker"""
        try:
            self.mqtt.disconnect()
            logger.info("Disconnected from MQTT broker")
            
            # Notify UI
            if self.on_connection_changed:
                self.on_connection_changed(False)
                
        except Exception as e:
            logger.error(f"Error stopping SDK: {e}", exc_info=True)
    
    def _handle_tag(self, tag_data):
        """
        Internal callback for received tag data
        
        Args:
            tag_data: Raw tag data from MQTT
        """
        try:
            # Convert to TagRecord
            tag = TagRecord(
                epc=tag_data.epc,
                rssi=tag_data.rssi,
                timestamp=tag_data.timestamp,
                device_id=tag_data.device_id,
                antenna_id=tag_data.antenna_id,
                tag_type=tag_data.tag_type
            )
            
            # Save to database
            self.database.insert_tag(tag)
            
            # Log tag read
            utils.Logger.log_tag_received(tag.epc, tag.rssi, tag.device_id)
            
            # Notify UI
            if self.on_tag_received:
                self.on_tag_received(tag)
                
        except Exception as e:
            logger.error(f"Error handling tag: {e}", exc_info=True)
    
    def get_recent_tags(self, limit: int = 500) -> List[TagRecord]:
        """
        Get most recent tag readings from database
        
        Args:
            limit: Maximum number of records to retrieve
            
        Returns:
            List of TagRecord objects
        """
        try:
            records = self.database.get_recent_tags(limit)
            return [TagRecord.from_dict(dict(record)) for record in records]
        except Exception as e:
            logger.error(f"Error retrieving tags: {e}", exc_info=True)
            return []
    
    def export_csv(self, path: str) -> bool:
        """
        Export tag data to CSV file
        
        Args:
            path: Path to save CSV file
            
        Returns:
            True if successful
        """
        try:
            success = self.database.export_to_csv(path)
            if success:
                count = self.database.get_total_count()
                utils.Logger.log_export('CSV', path, count)
            return success
        except Exception as e:
            logger.error(f"CSV export error: {e}", exc_info=True)
            return False
    
    def export_excel(self, path: str) -> bool:
        """
        Export tag data to Excel file
        
        Args:
            path: Path to save Excel file
            
        Returns:
            True if successful
        """
        try:
            success = self.database.export_to_excel(path)
            if success:
                count = self.database.get_total_count()
                utils.Logger.log_export('Excel', path, count)
            return success
        except Exception as e:
            logger.error(f"Excel export error: {e}", exc_info=True)
            return False
    
    @property
    def is_connected(self) -> bool:
        """Get MQTT connection state"""
        return self.mqtt.is_connected
    
    def get_tag_statistics(self) -> dict:
        """
        Get current tag statistics
        
        Returns:
            Dictionary with total and unique counts
        """
        return {
            'total_count': self.database.get_total_count(),
            'unique_count': self.database.get_unique_epc_count()
        }