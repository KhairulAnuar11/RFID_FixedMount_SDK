"""
Database Migration Script
Adds the missing tag_type column to existing database
"""

import sqlite3
import os
import sys

def migrate_database():
    """Add tag_type column to existing database"""
    
    db_path = "data/rfid_readings.db"
    
    print("=" * 60)
    print("RFID SDK Database Migration")
    print("=" * 60)
    
    # Check if database exists
    if not os.path.exists(db_path):
        print(f"\n❌ Database not found at: {db_path}")
        print("   No migration needed - database will be created with correct schema.")
        return True
    
    print(f"\n✅ Database found: {db_path}")
    
    # Connect to database
    print("\n[1/3] Connecting to database...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check if tag_type column already exists
    print("\n[2/3] Checking for tag_type column...")
    cursor.execute("PRAGMA table_info(tag_readings)")
    columns = [col[1] for col in cursor.fetchall()]
    
    print(f"   Current columns: {', '.join(columns)}")
    
    if 'tag_type' in columns:
        print("\n   ✅ tag_type column already exists - no migration needed!")
        conn.close()
        return True
    
    # Add tag_type column
    print("\n[3/3] Adding tag_type column...")
    
    try:
        # Add column with default value
        cursor.execute("ALTER TABLE tag_readings ADD COLUMN tag_type TEXT DEFAULT 'Unknown'")
        conn.commit()
        
        # Update existing records
        cursor.execute("UPDATE tag_readings SET tag_type = 'Unknown' WHERE tag_type IS NULL")
        conn.commit()
        
        print("   ✅ tag_type column added successfully!")
        
        # Verify
        cursor.execute("PRAGMA table_info(tag_readings)")
        columns = [col[1] for col in cursor.fetchall()]
        print(f"   New columns: {', '.join(columns)}")
        
        # Get record count
        cursor.execute("SELECT COUNT(*) FROM tag_readings")
        count = cursor.fetchone()[0]
        print(f"\n   Updated {count} existing records with default tag_type = 'Unknown'")
        
    except sqlite3.Error as e:
        print(f"\n   ❌ Error during migration: {e}")
        conn.rollback()
        conn.close()
        return False
    
    conn.close()
    
    print("\n" + "=" * 60)
    print("✅ MIGRATION COMPLETE!")
    print("=" * 60)
    print("\nYour database has been updated successfully.")
    print("You can now run the application without errors.")
    
    return True


if __name__ == "__main__":
    try:
        success = migrate_database()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
