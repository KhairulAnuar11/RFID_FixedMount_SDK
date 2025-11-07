"""
MQTT Test Publisher
Simulates RFID tag readings by publishing test messages to MQTT broker
"""

import json
import time
import random
from datetime import datetime
import paho.mqtt.client as mqtt


def generate_test_tag(reader_id: str = "READER001", antenna_id: int = 1) -> dict:
    """Generate a random test tag reading"""
    # Generate random EPC (24 hex characters)
    epc = "E28011" + "".join([f"{random.randint(0, 255):02X}" for _ in range(9)])
    
    # Random RSSI between -70 and -30 dBm
    rssi = random.randint(-70, -30)
    
    # Current timestamp
    timestamp = datetime.now().isoformat()
    
    return {
        "epc": epc,
        "rssi": rssi,
        "timestamp": timestamp,
        "device_id": reader_id,
        "antenna_id": antenna_id
    }


def on_connect(client, userdata, flags, rc):
    """Callback when connected to broker"""
    if rc == 0:
        print("✓ Connected to MQTT broker")
    else:
        print(f"✗ Connection failed with code {rc}")


def on_publish(client, userdata, mid):
    """Callback when message is published"""
    print(f"  → Message published (ID: {mid})")


def main():
    """Main test publisher"""
    print("=" * 60)
    print("RFID Tag Test Publisher")
    print("=" * 60)
    
    # Configuration
    BROKER_HOST = "127.0.0.1"
    BROKER_PORT = 1883
    TOPIC = "rfid/tags"
    INTERVAL = 2  # seconds between tag publishes
    
    print(f"\nConfiguration:")
    print(f"  Broker: {BROKER_HOST}:{BROKER_PORT}")
    print(f"  Topic: {TOPIC}")
    print(f"  Interval: {INTERVAL}s")
    
    # Setup MQTT client
    client = mqtt.Client(client_id="test_publisher")
    client.on_connect = on_connect
    client.on_publish = on_publish
    
    try:
        print("\nConnecting to broker...")
        client.connect(BROKER_HOST, BROKER_PORT, 60)
        client.loop_start()
        
        # Wait for connection
        time.sleep(1)
        
        print("\nStarting tag simulation...")
        print("Press Ctrl+C to stop\n")
        
        tag_count = 0
        
        while True:
            # Generate and publish test tag
            tag = generate_test_tag(
                reader_id=f"READER{random.randint(1, 3):03d}",
                antenna_id=random.randint(1, 4)
            )
            
            payload = json.dumps(tag)
            result = client.publish(TOPIC, payload)
            
            tag_count += 1
            print(f"[{tag_count}] Published: EPC={tag['epc'][:16]}... RSSI={tag['rssi']} dBm")
            
            time.sleep(INTERVAL)
            
    except KeyboardInterrupt:
        print("\n\nStopping publisher...")
    except Exception as e:
        print(f"\nError: {e}")
    finally:
        client.loop_stop()
        client.disconnect()
        print(f"\nPublished {tag_count} test tags")
        print("Test publisher stopped")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
