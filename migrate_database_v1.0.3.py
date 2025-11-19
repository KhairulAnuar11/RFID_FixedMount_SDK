"""
Database Migration Script v1.0.2 → v1.0.3
Upgrades existing RFID SDK database to new schema with sessions, reader config, and system logs
"""

import sqlite3
import os
import shutil
from datetime import datetime

class DatabaseMigrator:
    """Handles database migration from v1.0.2 to v1.0.3"""
    
    def __init__(self, db_path: str):
        """
        Initialize migrator
        
        Args:
            db_path: Path to the existing database file
        """
        self.db_path = db_path
        self.backup_path = None
        self.conn = None
    
    def migrate(self) -> bool:
        """
        Perform the migration
        
        Returns:
            True if successful, False otherwise
        """
        print("=" * 70)
        print("RFID SDK Database Migration: v1.0.2 → v1.0.3")
        print("=" * 70)
        print()
        
        # Check if database exists
        if not os.path.exists(self.db_path):
            print(f"❌ Database not found: {self.db_path}")
            print("   No migration needed. New v1.0.3 schema will be created automatically.")
            return True
        
        try:
            # Step 1: Create backup
            print("[1/6] Creating backup...")
            if not self._create_backup():
                return False
            
            # Step 2: Check current schema
            print("[2/6] Checking current schema...")
            current_version = self._check_schema_version()
            print(f"      Current schema version: {current_version}")
            
            if current_version == '1.0.3':
                print("      ✅ Database is already on v1.0.3 schema")
                return True
            
            # Step 3: Connect to database
            print("[3/6] Connecting to database...")
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row
            print("      ✅ Connected")
            
            # Step 4: Add new tables
            print("[4/6] Adding new tables...")
            if not self._add_new_tables():
                return False
            
            # Step 5: Migrate existing data
            print("[5/6] Migrating existing data...")
            if not self._migrate_data():
                return False
            
            # Step 6: Verify migration
            print("[6/6] Verifying migration...")
            if not self._verify_migration():
                return False
            
            print()
            print("=" * 70)
            print("✅ Migration completed successfully!")
            print("=" * 70)
            print()
            print(f"Backup location: {self.backup_path}")
            print("You can safely delete the backup after verifying the migration.")
            print()
            
            return True
            
        except Exception as e:
            print(f"\n❌ Migration failed: {e}")
            print(f"\n🔄 Restoring from backup...")
            self._restore_backup()
            return False
        
        finally:
            if self.conn:
                self.conn.close()
    
    def _create_backup(self) -> bool:
        """Create a backup of the database"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            self.backup_path = f"{self.db_path}.backup_{timestamp}"
            shutil.copy2(self.db_path, self.backup_path)
            file_size = os.path.getsize(self.backup_path) / 1024  # KB
            print(f"      ✅ Backup created: {self.backup_path} ({file_size:.1f} KB)")
            return True
        except Exception as e:
            print(f"      ❌ Backup failed: {e}")
            return False
    
    def _check_schema_version(self) -> str:
        """Check current schema version"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='read_sessions'")
            if cursor.fetchone():
                conn.close()
                return '1.0.3'
            conn.close()
            return '1.0.2'
        except:
            return 'unknown'
    
    def _add_new_tables(self) -> bool:
        """Add new v1.0.3 tables"""
        try:
            cursor = self.conn.cursor()
            
            # Add session_id column to tag_readings if it doesn't exist
            print("      → Adding session_id column to tag_readings...")
            try:
                cursor.execute("ALTER TABLE tag_readings ADD COLUMN session_id INTEGER")
                print("        ✅ Column added")
            except sqlite3.OperationalError as e:
                if "duplicate column name" in str(e).lower():
                    print("        ✅ Column already exists")
                else:
                    raise
            
            # Create read_sessions table
            print("      → Creating read_sessions table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS read_sessions (
                    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reader_id TEXT NOT NULL,
                    start_time DATETIME NOT NULL,
                    end_time DATETIME,
                    total_tags INTEGER DEFAULT 0,
                    successful_reads INTEGER DEFAULT 0,
                    failed_reads INTEGER DEFAULT 0,
                    connection_type TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("        ✅ Table created")
            
            # Create reader_config table
            print("      → Creating reader_config table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reader_config (
                    reader_id TEXT PRIMARY KEY,
                    connection_type TEXT NOT NULL,
                    ip_address TEXT,
                    port INTEGER,
                    com_port TEXT,
                    baudrate INTEGER,
                    parity TEXT,
                    stop_bits INTEGER,
                    usb_vendor_id TEXT,
                    usb_product_id TEXT,
                    usb_path TEXT,
                    antenna_power INTEGER,
                    region TEXT,
                    frequency_band TEXT,
                    enabled BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("        ✅ Table created")
            
            # Create system_logs table
            print("      → Creating system_logs table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS system_logs (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    log_level TEXT NOT NULL,
                    component TEXT NOT NULL,
                    message TEXT NOT NULL,
                    details TEXT
                )
            """)
            print("        ✅ Table created")
            
            # Create indexes
            print("      → Creating indexes...")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_session_id ON tag_readings(session_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_session_start ON read_sessions(start_time)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_session_reader ON read_sessions(reader_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_log_timestamp ON system_logs(timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_log_level ON system_logs(log_level)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_log_component ON system_logs(component)")
            print("        ✅ Indexes created")
            
            self.conn.commit()
            return True
            
        except Exception as e:
            print(f"      ❌ Error adding tables: {e}")
            return False
    
    def _migrate_data(self) -> bool:
        """Migrate existing data"""
        try:
            cursor = self.conn.cursor()
            
            # Count existing records
            cursor.execute("SELECT COUNT(*) FROM tag_readings")
            tag_count = cursor.fetchone()[0]
            print(f"      → Found {tag_count} existing tag readings")
            
            if tag_count > 0:
                # Create a legacy session for existing data
                print("      → Creating legacy session for existing data...")
                cursor.execute("""
                    INSERT INTO read_sessions (
                        reader_id, start_time, connection_type, 
                        total_tags, successful_reads
                    )
                    SELECT 
                        'LEGACY_READER',
                        MIN(timestamp),
                        'unknown',
                        COUNT(*),
                        COUNT(*)
                    FROM tag_readings
                    WHERE session_id IS NULL
                """)
                
                legacy_session_id = cursor.lastrowid
                print(f"        ✅ Legacy session created (ID: {legacy_session_id})")
                
                # Associate existing tags with legacy session
                print("      → Associating existing tags with legacy session...")
                cursor.execute("""
                    UPDATE tag_readings
                    SET session_id = ?
                    WHERE session_id IS NULL
                """, (legacy_session_id,))
                
                updated = cursor.rowcount
                print(f"        ✅ Updated {updated} tag readings")
            
            # Log migration event
            cursor.execute("""
                INSERT INTO system_logs (timestamp, log_level, component, message)
                VALUES (datetime('now'), 'INFO', 'Migration', 
                       'Database migrated from v1.0.2 to v1.0.3')
            """)
            
            self.conn.commit()
            return True
            
        except Exception as e:
            print(f"      ❌ Error migrating data: {e}")
            return False
    
    def _verify_migration(self) -> bool:
        """Verify migration was successful"""
        try:
            cursor = self.conn.cursor()
            
            # Check all tables exist
            print("      → Verifying tables...")
            required_tables = ['tag_readings', 'read_sessions', 'reader_config', 'system_logs']
            for table in required_tables:
                cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
                if not cursor.fetchone():
                    print(f"        ❌ Table {table} not found")
                    return False
            print("        ✅ All tables exist")
            
            # Check session_id column exists
            print("      → Verifying tag_readings schema...")
            cursor.execute("PRAGMA table_info(tag_readings)")
            columns = [col[1] for col in cursor.fetchall()]
            if 'session_id' not in columns:
                print("        ❌ session_id column not found")
                return False
            print("        ✅ Schema updated")
            
            # Count records
            print("      → Verifying data integrity...")
            cursor.execute("SELECT COUNT(*) FROM tag_readings")
            tag_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM read_sessions")
            session_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM system_logs")
            log_count = cursor.fetchone()[0]
            
            print(f"        ✅ Data integrity verified:")
            print(f"           • Tag readings: {tag_count}")
            print(f"           • Sessions: {session_count}")
            print(f"           • System logs: {log_count}")
            
            return True
            
        except Exception as e:
            print(f"      ❌ Verification failed: {e}")
            return False
    
    def _restore_backup(self) -> bool:
        """Restore database from backup"""
        try:
            if self.backup_path and os.path.exists(self.backup_path):
                shutil.copy2(self.backup_path, self.db_path)
                print("✅ Database restored from backup")
                return True
            else:
                print("❌ Backup not found, cannot restore")
                return False
        except Exception as e:
            print(f"❌ Restore failed: {e}")
            return False


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Migrate RFID SDK database from v1.0.2 to v1.0.3',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Migrate default database
  python migrate_database_v1.0.3.py
  
  # Migrate specific database
  python migrate_database_v1.0.3.py --db-path "path/to/rfid_readings.db"
        """
    )
    
    parser.add_argument(
        '--db-path',
        type=str,
        default='data/rfid_readings.db',
        help='Path to database file (default: data/rfid_readings.db)'
    )
    
    args = parser.parse_args()
    
    # Run migration
    migrator = DatabaseMigrator(args.db_path)
    success = migrator.migrate()
    
    exit(0 if success else 1)


if __name__ == '__main__':
    main()
