import sys
from pathlib import Path
import pytest

# ensure src is importable
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / 'src'))

from decoding.protocol_detector import ProtocolDetector


def test_detect_seuic_json():
    data = b'{"epc":"E200001","rssi":-40}'
    assert ProtocolDetector.detect_protocol(data) == 'SEUIC'


def test_detect_r2000_frame():
    data = b'$EPC:E200002 RSSI:-50 ANT:2\n'
    assert ProtocolDetector.detect_protocol(data) == 'R2000'


def test_detect_unknown():
    data = b'garbage data 1234'
    assert ProtocolDetector.detect_protocol(data) == 'UNKNOWN'
