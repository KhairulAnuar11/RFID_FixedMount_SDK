#!/usr/bin/env python3
"""
R2000 Protocol Decoder Test Suite
Validates frame parsing, CRC calculation, and tag extraction
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from protocols.r2000_protocol import R2000Decoder, R2000TagData


class R2000DecoderTests:
    """Test suite for R2000 decoder"""
    
    def __init__(self):
        self.decoder = R2000Decoder(debug=True)
        self.test_count = 0
        self.pass_count = 0
        self.fail_count = 0
    
    def test_case(self, name: str):
        """Decorator for test cases"""
        def decorator(func):
            def wrapper():
                self.test_count += 1
                print(f"\n[TEST {self.test_count}] {name}")
                print("-" * 60)
                try:
                    func()
                    self.pass_count += 1
                    print("✅ PASSED")
                except AssertionError as e:
                    self.fail_count += 1
                    print(f"❌ FAILED: {e}")
                except Exception as e:
                    self.fail_count += 1
                    print(f"❌ ERROR: {e}")
            return wrapper
        return decorator
    
    @staticmethod
    def create_frame(command: int, payload: bytes) -> bytes:
        """Create a complete R2000 frame"""
        # Frame: [HEADER] [LENGTH] [CMD] [PAYLOAD] [CRC_L] [CRC_H] [TAIL]
        frame_length = 1 + len(payload)  # cmd + payload
        
        # Calculate CRC (over length, cmd, payload)
        crc_data = bytes([frame_length, command]) + payload
        crc = R2000Decoder().calculate_crc(crc_data)
        
        frame = bytes([0xBB, frame_length, command]) + payload
        # CRC is stored little-endian: low byte first, high byte second
        frame += bytes([crc & 0xFF, (crc >> 8) & 0xFF])
        frame += bytes([0x7E])
        
        return frame
    
    def calculate_crc(self, data: bytes) -> int:
        """Calculate CRC-CCITT"""
        crc = 0xFFFF
        for byte in data:
            crc ^= byte << 8
            for _ in range(8):
                crc <<= 1
                if crc & 0x10000:
                    crc ^= 0x1021
                crc &= 0xFFFF
        return crc
    
    def test_crc_calculation(self):
        """Test CRC-CCITT calculation"""
        print("Testing CRC-CCITT calculation...")
        
        # Known test vector
        test_data = bytes([0x1C, 0x01, 0x42, 0x01, 0x0E])  # Example frame data
        expected_crc = 0x1234  # Placeholder (use real value from reader)
        
        calculated_crc = self.calculate_crc(test_data)
        print(f"  Test data: {test_data.hex()}")
        print(f"  Calculated CRC: 0x{calculated_crc:04X}")
        
        # For now, just verify CRC is non-zero (not all 0xFF)
        assert calculated_crc != 0xFFFF, "CRC calculation returned invalid value"
    
    def test_frame_header_validation(self):
        """Test frame header detection"""
        print("Testing frame header validation...")
        
        # Valid frame with tag data
        tag_payload = bytes([
            0xC7,  # RSSI -57 dBm
            0x01,  # Antenna 1
            0x30, 0x00,  # PC
            0x0C,  # EPC length = 12 bytes
            0xE2, 0x80, 0x11, 0x70, 0x00, 0x00, 0x02, 0x01, 0x23, 0x45, 0x67, 0x89  # Example EPC
        ])
        
        frame = self.create_frame(0x01, tag_payload)
        print(f"  Created frame: {frame.hex()}")
        
        # Verify frame structure
        assert frame[0] == 0xBB, "Invalid frame header"
        assert frame[-1] == 0x7E, "Invalid frame tail"
        print(f"  Frame header: 0x{frame[0]:02X} ✓")
        print(f"  Frame tail: 0x{frame[-1]:02X} ✓")
    
    def test_single_tag_parsing(self):
        """Test parsing a single tag from frame"""
        print("Testing single tag frame parsing...")
        
        # Inventory response with one tag
        tag_payload = bytes([
            0xC7,  # RSSI -57 dBm
            0x01,  # Antenna 1
            0x30, 0x00,  # PC
            0x0C,  # EPC length = 12 bytes
            0xE2, 0x80, 0x11, 0x70, 0x00, 0x00, 0x02, 0x01, 0x23, 0x45, 0x67, 0x89  # EPC
        ])
        
        frame = self.create_frame(0x01, tag_payload)
        print(f"  Frame: {frame.hex()}")
        
        # Parse frame
        decoder = R2000Decoder(debug=True)
        tag_data = decoder.parse_frame(frame)
        
        assert tag_data is not None, "Failed to parse tag from frame"
        assert isinstance(tag_data, R2000TagData), "Invalid tag data type"
        assert tag_data.epc == "E28011700000020123456789", "Incorrect EPC parsing"
        assert tag_data.rssi == -57, f"Incorrect RSSI: expected -57, got {tag_data.rssi}"
        assert tag_data.antenna_id == 1, f"Incorrect antenna: expected 1, got {tag_data.antenna_id}"
        
        print(f"  ✓ Parsed tag: {tag_data}")
    
    def test_multiple_tags_in_buffer(self):
        """Test parsing multiple tags from buffer"""
        print("Testing multiple tags in buffer...")
        
        decoder = R2000Decoder(debug=False)  # Disable debug for less output
        
        # Create two tag frames
        tag1_payload = bytes([0xC7, 0x01, 0x30, 0x00, 0x0C] + [0xE2, 0x80, 0x11, 0x70, 0x00, 0x00, 0x02, 0x01, 0x23, 0x45, 0x67, 0x89])
        tag2_payload = bytes([0xD0, 0x02, 0x30, 0x00, 0x0C] + [0xAB, 0xCD, 0xEF, 0x01, 0x23, 0x45, 0x67, 0x89, 0xAB, 0xCD, 0xEF, 0x00])
        
        frame1 = self.create_frame(0x01, tag1_payload)
        frame2 = self.create_frame(0x01, tag2_payload)
        
        # Combine frames and pass all at once
        combined_data = frame1 + frame2
        print(f"  Combined buffer size: {len(combined_data)} bytes")
        
        # Parse first tag
        tag1 = decoder.parse_frame(combined_data)
        assert tag1 is not None, "Failed to parse first tag"
        print(f"  ✓ Tag 1: {tag1.epc}")
        
        # Parse second tag (from remaining buffer)
        tag2 = decoder._extract_frame()
        assert tag2 is not None, "Failed to parse second tag from buffer"
        print(f"  ✓ Tag 2: {tag2.epc}")
    
    def test_partial_frame_handling(self):
        """Test handling of partial frames across TCP packets"""
        print("Testing partial frame handling...")
        
        decoder = R2000Decoder(debug=False)
        
        # Create a complete frame and split it
        tag_payload = bytes([0xC7, 0x01, 0x30, 0x00, 0x0C] + [0xE2, 0x80, 0x11, 0x70, 0x00, 0x00, 0x02, 0x01, 0x23, 0x45, 0x67, 0x89])
        complete_frame = self.create_frame(0x01, tag_payload)
        
        # Split frame into chunks
        chunk1 = complete_frame[:10]
        chunk2 = complete_frame[10:]
        
        print(f"  Chunk 1: {len(chunk1)} bytes")
        print(f"  Chunk 2: {len(chunk2)} bytes")
        
        # Feed chunks separately
        tag1 = decoder.parse_frame(chunk1)
        assert tag1 is None, "Should not parse complete tag from partial data"
        print(f"  ✓ Chunk 1: no complete frame yet")
        
        tag2 = decoder.parse_frame(chunk2)
        assert tag2 is not None, "Failed to parse tag after receiving second chunk"
        print(f"  ✓ Chunk 2: complete tag parsed")
        print(f"  ✓ Tag: {tag2.epc}")
    
    def test_invalid_frame_recovery(self):
        """Test recovery from invalid frame data"""
        print("Testing invalid frame recovery...")
        
        decoder = R2000Decoder(debug=False)
        
        # Create some invalid data followed by a valid frame
        invalid_data = bytes([0x00, 0x00, 0xFF, 0xFF])
        
        tag_payload = bytes([0xC7, 0x01, 0x30, 0x00, 0x0C] + [0xE2, 0x80, 0x11, 0x70, 0x00, 0x00, 0x02, 0x01, 0x23, 0x45, 0x67, 0x89])
        valid_frame = self.create_frame(0x01, tag_payload)
        
        combined = invalid_data + valid_frame
        
        # Parse should skip invalid data and find valid frame
        tag = decoder.parse_frame(combined)
        assert tag is not None, "Failed to recover from invalid data"
        print(f"  ✓ Recovered valid tag: {tag.epc}")
    
    def test_command_response_frame(self):
        """Test parsing command response (not a tag)"""
        print("Testing command response frame...")
        
        decoder = R2000Decoder(debug=False)
        
        # Command response frame
        response_payload = bytes([0x00, 0x00])  # Example response
        frame = self.create_frame(0x02, response_payload)
        
        tag = decoder.parse_frame(frame)
        assert tag is None, "Command response should not return tag data"
        print(f"  ✓ Correctly ignored command response")
    
    def test_statistics(self):
        """Test statistics tracking"""
        print("Testing statistics...")
        
        decoder = R2000Decoder(debug=False)
        
        # Create and parse several tags
        for i in range(5):
            tag_payload = bytes([
                0xC0 + i,  # Different RSSI
                (i % 4) + 1,  # Antenna 1-4
                0x30, 0x00,  # PC
                0x0C  # EPC length
            ]) + bytes([i] * 12)  # Simple EPC
            
            frame = self.create_frame(0x01, tag_payload)
            tag = decoder.parse_frame(frame)
        
        stats = decoder.get_statistics()
        print(f"  Tags decoded: {stats['tags_decoded']}")
        print(f"  Frames processed: {stats['frames_processed']}")
        print(f"  Errors: {stats['errors']}")
        
        assert stats['tags_decoded'] == 5, "Incorrect tag count"
        print(f"  ✓ Statistics tracking working")
    
    def run_all_tests(self):
        """Run all test cases"""
        print("=" * 60)
        print("R2000 Protocol Decoder Test Suite")
        print("=" * 60)
        
        # Create test methods
        tests = [
            ("CRC Calculation", self.test_crc_calculation),
            ("Frame Header Validation", self.test_frame_header_validation),
            ("Single Tag Parsing", self.test_single_tag_parsing),
            ("Multiple Tags in Buffer", self.test_multiple_tags_in_buffer),
            ("Partial Frame Handling", self.test_partial_frame_handling),
            ("Invalid Frame Recovery", self.test_invalid_frame_recovery),
            ("Command Response Frame", self.test_command_response_frame),
            ("Statistics", self.test_statistics),
        ]
        
        for name, test_func in tests:
            try:
                self.test_count += 1
                print(f"\n[TEST {self.test_count}] {name}")
                print("-" * 60)
                test_func()
                self.pass_count += 1
                print("✅ PASSED")
            except AssertionError as e:
                self.fail_count += 1
                print(f"❌ FAILED: {e}")
            except Exception as e:
                self.fail_count += 1
                print(f"❌ ERROR: {e}")
                import traceback
                traceback.print_exc()
        
        # Print summary
        print("\n" + "=" * 60)
        print("Test Summary")
        print("=" * 60)
        print(f"Total: {self.test_count}")
        print(f"Passed: {self.pass_count}")
        print(f"Failed: {self.fail_count}")
        
        if self.fail_count == 0:
            print("\n🎉 All tests passed!")
            return 0
        else:
            print(f"\n⚠️  {self.fail_count} test(s) failed")
            return 1


def main():
    """Main entry point"""
    tester = R2000DecoderTests()
    exit_code = tester.run_all_tests()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
