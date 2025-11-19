#!/usr/bin/env python3
try:
    import serial
    print("Serial import successful")
    print(f"Serial version: {serial.VERSION}")
except ImportError as e:
    print(f"Import error: {e}")
except Exception as e:
    print(f"Other error: {e}")