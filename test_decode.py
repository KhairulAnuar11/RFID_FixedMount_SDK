import sys
sys.path.insert(0, "src")
from decoder import decode_tag_data

payload ={"epc":"E2801190000001234567890A",
 "rssi":-45,
 "timestamp":"2025-11-18T10:00:00Z",
 "antenna_id":1,
 "device_id":"Reader001",
 "tag_type":"GEN2",}

print(decode_tag_data(payload))
# or for JSON string:
# import json
# print(decode_tag_data(json.dumps(payload)))