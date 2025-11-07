"""
SQLite Database Handler
Manages persistent storage of RFID tag readings
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Optional, Tuple
from decoder import TagData


class RFIDDatabase:
    """Database handler for RFID tag readings"""
    
    def __init__(self, db_path: str):
        """
        Initialize database connection
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._ensure_db_directory()
        self.conn: Optional[sqlite3.Connection] = None
        self._create_tables()
    
    def _ensure_db_directory(self) -> None:
        """Ensure database directory exists"""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
            print(f"Created database directory: {db_dir}")
    
    def connect(self) -> None:
        """Establish database connection"""
        try:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row  # Enable column access by name
            print(f"Connected to database: {self.db_path}")
        except sqlite3.Error as e:
            print(f"Database connection error: {e}")
            raise
    
    def close(self) -> None:
        """Close database connection"""
        if self.conn:
            self.conn.close()
            print("Database connection closed")
    
    def _create_tables(self) -> None:
        """Create database tables if they don't exist"""
        self.connect()
        
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS tag_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            epc TEXT NOT NULL,
            rssi INTEGER,
            timestamp DATETIME NOT NULL,
            device_id TEXT,
            antenna_id INTEGER,
            tag_type TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        create_index_sql = """
        CREATE INDEX IF NOT EXISTS idx_epc ON tag_readings(epc);
        CREATE INDEX IF NOT EXISTS idx_timestamp ON tag_readings(timestamp);
        CREATE INDEX IF NOT EXISTS idx_device_id ON tag_readings(device_id);
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(create_table_sql)
            cursor.executescript(create_index_sql)
            self.conn.commit()
            print("Database tables created/verified")
        except sqlite3.Error as e:
            print(f"Error creating tables: {e}")
            raise
    
    def insert_tag(self, tag: TagData) -> int:
        """
        Insert a single tag reading
        
        Args:
            tag: TagData object to insert
            
        Returns:
            Row ID of inserted record
        """
        insert_sql = """
        INSERT INTO tag_readings (epc, rssi, timestamp, device_id, antenna_id, tag_type)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(insert_sql, (
                tag.epc,
                tag.rssi,
                tag.timestamp.isoformat(),
                tag.device_id,
                tag.antenna_id,
                tag.tag_type
            ))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            print(f"Error inserting tag: {e}")
            return -1
    
    def insert_tags_batch(self, tags: List[TagData]) -> int:
        """
        Insert multiple tag readings in a batch
        
        Args:
            tags: List of TagData objects
            
        Returns:
            Number of records inserted
        """
        insert_sql = """
        INSERT INTO tag_readings (epc, rssi, timestamp, device_id, antenna_id, tag_type)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        
        try:
            cursor = self.conn.cursor()
            data = [
                (tag.epc, tag.rssi, tag.timestamp.isoformat(), 
                 tag.device_id, tag.antenna_id, tag.tag_type)
                for tag in tags
            ]
            cursor.executemany(insert_sql, data)
            self.conn.commit()
            return len(tags)
        except sqlite3.Error as e:
            print(f"Error batch inserting tags: {e}")
            return 0
    
    def get_recent_tags(self, limit: int = 100) -> List[Tuple]:
        """
        Retrieve most recent tag readings
        
        Args:
            limit: Maximum number of records to retrieve
            
        Returns:
            List of tuples containing tag data
        """
        select_sql = """
        SELECT id, epc, rssi, timestamp, device_id, antenna_id, tag_type, created_at
        FROM tag_readings
        ORDER BY timestamp DESC
        LIMIT ?
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(select_sql, (limit,))
            return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"Error retrieving tags: {e}")
            return []
    
    def get_tags_by_epc(self, epc: str, limit: int = 100) -> List[Tuple]:
        """
        Retrieve tag readings for a specific EPC
        
        Args:
            epc: EPC to search for
            limit: Maximum number of records to retrieve
            
        Returns:
            List of tuples containing tag data
        """
        select_sql = """
        SELECT id, epc, rssi, timestamp, device_id, antenna_id, tag_type, created_at
        FROM tag_readings
        WHERE epc = ?
        ORDER BY timestamp DESC
        LIMIT ?
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(select_sql, (epc, limit))
            return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"Error retrieving tags by EPC: {e}")
            return []
    
    def get_tags_by_date_range(self, start_date: datetime, 
                                end_date: datetime) -> List[Tuple]:
        """
        Retrieve tags within a date range
        
        Args:
            start_date: Start of date range
            end_date: End of date range
            
        Returns:
            List of tuples containing tag data
        """
        select_sql = """
        SELECT id, epc, rssi, timestamp, device_id, antenna_id, tag_type, created_at
        FROM tag_readings
        WHERE timestamp BETWEEN ? AND ?
        ORDER BY timestamp DESC
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(select_sql, (
                start_date.isoformat(),
                end_date.isoformat()
            ))
            return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"Error retrieving tags by date range: {e}")
            return []
    
    def get_total_count(self) -> int:
        """
        Get total number of tag readings in database
        
        Returns:
            Total record count
        """
        count_sql = "SELECT COUNT(*) FROM tag_readings"
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(count_sql)
            result = cursor.fetchone()
            return result[0] if result else 0
        except sqlite3.Error as e:
            print(f"Error getting count: {e}")
            return 0
    
    def delete_old_records(self, days: int = 30) -> int:
        """
        Delete records older than specified days
        
        Args:
            days: Number of days to keep
            
        Returns:
            Number of records deleted
        """
        delete_sql = """
        DELETE FROM tag_readings
        WHERE timestamp < datetime('now', ? || ' days')
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(delete_sql, (f'-{days}',))
            self.conn.commit()
            deleted = cursor.rowcount
            print(f"Deleted {deleted} records older than {days} days")
            return deleted
        except sqlite3.Error as e:
            print(f"Error deleting old records: {e}")
            return 0
    
    def clear_all_records(self) -> bool:
        """
        Clear all tag readings from database
        
        Returns:
            True if successful
        """
        delete_sql = "DELETE FROM tag_readings"
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(delete_sql)
            self.conn.commit()
            print("All records cleared from database")
            return True
        except sqlite3.Error as e:
            print(f"Error clearing records: {e}")
            return False
    
    def get_unique_epc_count(self) -> int:
        """
        Get count of unique EPCs in database
        
        Returns:
            Unique EPC count
        """
        count_sql = "SELECT COUNT(DISTINCT epc) FROM tag_readings"
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(count_sql)
            result = cursor.fetchone()
            return result[0] if result else 0
        except sqlite3.Error as e:
            print(f"Error getting unique count: {e}")
            return 0
    
    def export_to_csv(self, filepath: str, limit: int = None) -> bool:
        """
        Export tag data to CSV file
        
        Args:
            filepath: Path to output CSV file
            limit: Maximum number of records (None = all)
            
        Returns:
            True if successful
        """
        try:
            import pandas as pd
            
            # Verify connection
            if not self.conn:
                print("Database not connected")
                return False
            
            # Get data
            if limit:
                select_sql = f"""
                SELECT epc, rssi, timestamp, device_id, antenna_id, tag_type
                FROM tag_readings
                ORDER BY timestamp DESC
                LIMIT {limit}
                """
            else:
                select_sql = """
                SELECT epc, rssi, timestamp, device_id, antenna_id, tag_type
                FROM tag_readings
                ORDER BY timestamp DESC
                """
            
            cursor = self.conn.cursor()
            cursor.execute(select_sql)
            rows = cursor.fetchall()
            
            print(f"Export: Found {len(rows)} records in database")
            
            if not rows:
                print("No data to export")
                return False
            
            # Create DataFrame
            df = pd.DataFrame(rows, columns=['EPC', 'RSSI', 'Timestamp', 'Device ID', 'Antenna ID', 'Tag Type'])
            
            # Export to CSV
            df.to_csv(filepath, index=False)
            print(f"Successfully exported {len(rows)} records to {filepath}")
            return True
            
        except ImportError as e:
            print(f"Import error: {e}. Make sure pandas is installed.")
            return False
        except Exception as e:
            print(f"Error exporting to CSV: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def export_to_excel(self, filepath: str, limit: int = None) -> bool:
        """
        Export tag data to Excel file
        
        Args:
            filepath: Path to output Excel file
            limit: Maximum number of records (None = all)
            
        Returns:
            True if successful
        """
        try:
            import pandas as pd
            
            # Verify connection
            if not self.conn:
                print("Database not connected")
                return False
            
            # Get data
            if limit:
                select_sql = f"""
                SELECT epc, rssi, timestamp, device_id, antenna_id, tag_type
                FROM tag_readings
                ORDER BY timestamp DESC
                LIMIT {limit}
                """
            else:
                select_sql = """
                SELECT epc, rssi, timestamp, device_id, antenna_id, tag_type
                FROM tag_readings
                ORDER BY timestamp DESC
                """
            
            cursor = self.conn.cursor()
            cursor.execute(select_sql)
            rows = cursor.fetchall()
            
            print(f"Export: Found {len(rows)} records in database")
            
            if not rows:
                print("No data to export")
                return False
            
            # Create DataFrame
            df = pd.DataFrame(rows, columns=['EPC', 'RSSI', 'Timestamp', 'Device ID', 'Antenna ID', 'Tag Type'])
            
            # Export to Excel
            df.to_excel(filepath, index=False, engine='openpyxl')
            print(f"Successfully exported {len(rows)} records to {filepath}")
            return True
            
        except ImportError as e:
            print(f"Import error: {e}. Make sure pandas and openpyxl are installed.")
            return False
        except Exception as e:
            print(f"Error exporting to Excel: {e}")
            import traceback
            traceback.print_exc()
            return False
