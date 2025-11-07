"""
Test Export Functionality
Quick test to verify CSV and Excel export are working
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from database import RFIDDatabase
from decoder import TagData
from datetime import datetime

def test_export():
    """Test export functionality"""
    
    print("=" * 60)
    print("RFID SDK Export Test")
    print("=" * 60)
    
    # Test database path
    db_path = "data/rfid_readings.db"
    
    # Check if database exists
    if not os.path.exists(db_path):
        print(f"\n❌ Database not found at: {db_path}")
        print("   Please run the main application first to create the database.")
        return False
    
    print(f"\n✅ Database found: {db_path}")
    
    # Initialize database
    print("\n[1/5] Connecting to database...")
    db = RFIDDatabase(db_path)
    
    # Check record count
    print("\n[2/5] Checking record count...")
    total_count = db.get_total_count()
    unique_count = db.get_unique_epc_count()
    
    print(f"   Total records: {total_count}")
    print(f"   Unique EPCs: {unique_count}")
    
    if total_count == 0:
        print("\n❌ No records in database. Add some tags first!")
        return False
    
    # Test CSV export
    print("\n[3/5] Testing CSV export...")
    csv_file = "test_export.csv"
    
    try:
        success = db.export_to_csv(csv_file)
        if success and os.path.exists(csv_file):
            file_size = os.path.getsize(csv_file)
            print(f"   ✅ CSV export successful: {csv_file} ({file_size} bytes)")
            os.remove(csv_file)  # Clean up
        else:
            print(f"   ❌ CSV export failed")
            return False
    except Exception as e:
        print(f"   ❌ CSV export error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test Excel export
    print("\n[4/5] Testing Excel export...")
    excel_file = "test_export.xlsx"
    
    try:
        success = db.export_to_excel(excel_file)
        if success and os.path.exists(excel_file):
            file_size = os.path.getsize(excel_file)
            print(f"   ✅ Excel export successful: {excel_file} ({file_size} bytes)")
            os.remove(excel_file)  # Clean up
        else:
            print(f"   ❌ Excel export failed")
            return False
    except Exception as e:
        print(f"   ❌ Excel export error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n[5/5] Closing database...")
    db.close()
    
    print("\n" + "=" * 60)
    print("✅ ALL TESTS PASSED!")
    print("=" * 60)
    print("\nExport functionality is working correctly.")
    print("If exports fail in the GUI, check:")
    print("  1. File permissions in the export directory")
    print("  2. pandas and openpyxl are installed: pip list")
    print("  3. The GUI console output for error messages")
    
    return True


if __name__ == "__main__":
    try:
        success = test_export()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
