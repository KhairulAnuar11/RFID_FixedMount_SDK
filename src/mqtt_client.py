"""
MQTT Client
Handles connection to MQTT broker and message processing
"""

import paho.mqtt.client as mqtt
from typing import Callable, List, Optional
from decoder import TagDecoder, TagData


class RFIDMQTTClient:
    """MQTT client for RFID reader communication"""
    
    def __init__(self, broker_host: str, broker_port: int, 
                 client_id: str, keepalive: int = 60,
                 username: str = None, password: str = None):
        """
        Initialize MQTT client
        
        Args:
            broker_host: MQTT broker IP address
            broker_port: MQTT broker port
            client_id: Unique client identifier
            keepalive: Connection keepalive interval (seconds)
            username: Optional authentication username
            password: Optional authentication password
        """
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.client_id = client_id
        self.keepalive = keepalive
        self.username = username
        self.password = password
        
        # MQTT client instance
        self.client: Optional[mqtt.Client] = None
        
        # Callback for when tag data is received
        self.on_tag_received: Optional[Callable[[TagData], None]] = None
        
        # Connection state
        self.is_connected = False
        
        # Topics to subscribe
        self.topics: List[str] = []
    
    def setup(self) -> None:
        """Setup MQTT client with callbacks"""
        self.client = mqtt.Client(client_id=self.client_id)
        
        # Set authentication if provided
        if self.username and self.password:
            self.client.username_pw_set(self.username, self.password)
        
        # Assign callbacks
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        
        print(f"MQTT client setup complete: {self.client_id}")
    
    def connect(self) -> bool:
        """
        Connect to MQTT broker
        
        Returns:
            True if connection initiated successfully
        """
        if not self.client:
            self.setup()
        
        try:
            print(f"Connecting to MQTT broker at {self.broker_host}:{self.broker_port}...")
            self.client.connect(self.broker_host, self.broker_port, self.keepalive)
            self.client.loop_start()  # Start network loop in background thread
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            return False
    
    def disconnect(self) -> None:
        """Disconnect from MQTT broker and stop background thread"""
        if self.client:
            try:
                # Stop the network loop thread first
                self.client.loop_stop()  # Stop background thread
                # Disconnect from broker
                self.client.disconnect()
                self.is_connected = False
                print("[MQTT] Disconnected from broker and stopped background thread")
            except Exception as e:
                print(f"[MQTT] Error during disconnect: {e}")
                self.is_connected = False
    
    def subscribe(self, topics: List[str]) -> None:
        """
        Subscribe to MQTT topics
        
        Args:
            topics: List of topic strings to subscribe to
        """
        self.topics = topics
        if self.client and self.is_connected:
            for topic in topics:
                self.client.subscribe(topic)
                print(f"Subscribed to topic: {topic}")
    
    def publish(self, topic: str, payload: str) -> None:
        """
        Publish message to MQTT topic
        
        Args:
            topic: Topic to publish to
            payload: Message payload
        """
        if self.client and self.is_connected:
            result = self.client.publish(topic, payload)
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                print(f"Published to {topic}: {payload[:50]}...")
            else:
                print(f"Publish failed with code: {result.rc}")
    
    def _on_connect(self, client, userdata, flags, rc):
        """
        Callback when connection is established
        
        Args:
            client: MQTT client instance
            userdata: User data
            flags: Connection flags
            rc: Result code
        """
        if rc == 0:
            print("Successfully connected to MQTT broker")
            self.is_connected = True
            
            # Subscribe to topics
            if self.topics:
                self.subscribe(self.topics)
        else:
            print(f"Connection failed with code: {rc}")
            self.is_connected = False
    
    def _on_disconnect(self, client, userdata, rc):
        """
        Callback when disconnected from broker
        
        Args:
            client: MQTT client instance
            userdata: User data
            rc: Result code
        """
        self.is_connected = False
        if rc != 0:
            print(f"Unexpected disconnection (code: {rc})")
        else:
            print("Disconnected from MQTT broker")
    
    def _on_message(self, client, userdata, msg):
        """
        Callback when message is received
        
        Args:
            client: MQTT client instance
            userdata: User data
            msg: Message object
        """
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            
            print(f"Received message on topic '{topic}'")
            
            # Decode tag data
            tag_data = TagDecoder.decode_json(payload)
            
            if tag_data:
                # Call registered callback
                if self.on_tag_received:
                    self.on_tag_received(tag_data)
            else:
                print(f"Failed to decode message: {payload[:100]}")
                
        except Exception as e:
            print(f"Error processing message: {e}")
    
    def set_tag_callback(self, callback: Callable[[TagData], None]) -> None:
        """
        Set callback function for tag data
        
        Args:
            callback: Function to call when tag is received
        """
        self.on_tag_received = callback
        print("Tag callback registered")
