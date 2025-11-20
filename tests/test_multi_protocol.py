import sys
from pathlib import Path
import time

# ensure src is importable
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / 'src'))

from decoding.multi_protocol_handler import MultiProtocolHandler


def test_seuic_message_parsing():
    handler = MultiProtocolHandler()
    records = []

    def cb(rec):
        records.append(rec)

    handler.on_record = cb
    # single JSON message
    msg = b'{"epc":"E200001","rssi":-45,"antenna":1,"reader_id":"SEUIC1"}'
    handler.feed(msg)
    # allow potential async processing (handler is synchronous here)
    time.sleep(0.01)
    assert len(records) == 1
    r = records[0]
    assert r.epc == 'E200001'
    assert r.rssi == -45
    assert r.antenna == 1
    assert r.protocol == 'SEUIC'


def test_r2000_message_parsing():
    handler = MultiProtocolHandler()
    records = []

    def cb(rec):
        records.append(rec)

    handler.on_record = cb
    msg = b'$EPC:E200002 RSSI:-50 ANT:2\n'
    handler.feed(msg)
    time.sleep(0.01)
    assert len(records) == 1
    r = records[0]
    assert r.epc == 'E200002'
    assert int(r.rssi) == -50
    assert r.antenna == 2
    assert r.protocol == 'R2000'
