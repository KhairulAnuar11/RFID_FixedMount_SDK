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
        """Create database tables if they don't exist (v1.0.3 schema)"""
        self.connect()
        
        # Table 1: tag_readings (existing, with updated indexes)
        create_tag_readings = """
        CREATE TABLE IF NOT EXISTS tag_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            epc TEXT NOT NULL,
            rssi INTEGER,
            timestamp DATETIME NOT NULL,
            device_id TEXT,
            antenna_id INTEGER,
            tag_type TEXT,
            session_id INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES read_sessions(session_id)
        );
        """
        
        # Table 2: read_sessions (v1.0.3 new)
        create_read_sessions = """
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
        );
        """
        
        # Table 3: reader_config (v1.0.3 new)
        create_reader_config = """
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
        );
        """
        
        # Table 4: system_logs (v1.0.3 new)
        create_system_logs = """
        CREATE TABLE IF NOT EXISTS system_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            log_level TEXT NOT NULL,
            component TEXT NOT NULL,
            message TEXT NOT NULL,
            details TEXT
        );
        """
        
        # Create indexes
        create_indexes = """
        CREATE INDEX IF NOT EXISTS idx_epc ON tag_readings(epc);
        CREATE INDEX IF NOT EXISTS idx_timestamp ON tag_readings(timestamp);
        CREATE INDEX IF NOT EXISTS idx_device_id ON tag_readings(device_id);
        CREATE INDEX IF NOT EXISTS idx_session_id ON tag_readings(session_id);
        CREATE INDEX IF NOT EXISTS idx_session_start ON read_sessions(start_time);
        CREATE INDEX IF NOT EXISTS idx_session_reader ON read_sessions(reader_id);
        CREATE INDEX IF NOT EXISTS idx_log_timestamp ON system_logs(timestamp);
        CREATE INDEX IF NOT EXISTS idx_log_level ON system_logs(log_level);
        CREATE INDEX IF NOT EXISTS idx_log_component ON system_logs(component);
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(create_tag_readings)
            cursor.execute(create_read_sessions)
            cursor.execute(create_reader_config)
            cursor.execute(create_system_logs)
            cursor.executescript(create_indexes)
            self.conn.commit()
            print("[Database] v1.0.3 schema created/verified successfully")
            self._log_system_event('INFO', 'Database', 'Database initialized with v1.0.3 schema')
        except sqlite3.Error as e:
            print(f"[Database] Error creating tables: {e}")
            raise
    
    def insert_tag(self, tag: TagData, session_id: int = None) -> int:
        """
        Insert a single tag reading (v1.0.3 updated with session support)
        
        Args:
            tag: TagData object to insert
            session_id: Optional session ID to associate with this tag
            
        Returns:
            Row ID of inserted record
        """
        insert_sql = """
        INSERT INTO tag_readings (epc, rssi, timestamp, device_id, antenna_id, tag_type, session_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(insert_sql, (
                tag.epc,
                tag.rssi,
                tag.timestamp.isoformat(),
                tag.device_id,
                tag.antenna_id,
                tag.tag_type,
                session_id
            ))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            print(f"[Database] Error inserting tag: {e}")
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
    
    # ========== v1.0.3 NEW METHODS ==========
    
    # Session Management Methods
    
    def create_session(self, reader_id: str, connection_type: str) -> int:
        """
        Create a new reading session (v1.0.3)
        
        Args:
            reader_id: Unique identifier for the reader
            connection_type: 'serial', 'usb', or 'tcp'
        
        Returns:
            session_id of the created session
        """
        insert_sql = """
        INSERT INTO read_sessions (reader_id, start_time, connection_type)
        VALUES (?, datetime('now'), ?)
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(insert_sql, (reader_id, connection_type))
            self.conn.commit()
            session_id = cursor.lastrowid
            self._log_system_event('INFO', 'Session', f'Session {session_id} started for {reader_id} ({connection_type})')
            return session_id
        except sqlite3.Error as e:
            print(f"[Database] Error creating session: {e}")
            return -1
    
    def end_session(self, session_id: int, total_tags: int = 0, 
                    successful_reads: int = 0, failed_reads: int = 0) -> bool:
        """
        End a reading session (v1.0.3)
        
        Args:
            session_id: Session ID to end
            total_tags: Total tags read
            successful_reads: Number of successful reads
            failed_reads: Number of failed reads
        
        Returns:
            True if successful
        """
        update_sql = """
        UPDATE read_sessions
        SET end_time = datetime('now'),
            total_tags = ?,
            successful_reads = ?,
            failed_reads = ?
        WHERE session_id = ?
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(update_sql, (total_tags, successful_reads, failed_reads, session_id))
            self.conn.commit()
            self._log_system_event('INFO', 'Session', f'Session {session_id} ended: {total_tags} total, {successful_reads} successful, {failed_reads} failed')
            return True
        except sqlite3.Error as e:
            print(f"[Database] Error ending session: {e}")
            return False
    
    def get_active_sessions(self) -> List[Tuple]:
        """
        Get all active (not ended) sessions (v1.0.3)
        
        Returns:
            List of active session records
        """
        select_sql = """
        SELECT session_id, reader_id, start_time, connection_type, total_tags
        FROM read_sessions
        WHERE end_time IS NULL
        ORDER BY start_time DESC
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(select_sql)
            return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"[Database] Error getting active sessions: {e}")
            return []
    
    def get_session_stats(self, session_id: int) -> Optional[Tuple]:
        """
        Get statistics for a specific session (v1.0.3)
        
        Args:
            session_id: Session ID to query
        
        Returns:
            Session statistics tuple or None
        """
        select_sql = """
        SELECT session_id, reader_id, start_time, end_time, total_tags,
               successful_reads, failed_reads, connection_type
        FROM read_sessions
        WHERE session_id = ?
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(select_sql, (session_id,))
            return cursor.fetchone()
        except sqlite3.Error as e:
            print(f"[Database] Error getting session stats: {e}")
            return None
    
    def update_session_stats(self, session_id: int, increment_total: int = 0,
                            increment_success: int = 0, increment_failed: int = 0) -> bool:
        """
        Update session statistics incrementally (v1.0.3)
        
        Args:
            session_id: Session ID to update
            increment_total: Amount to increment total_tags
            increment_success: Amount to increment successful_reads
            increment_failed: Amount to increment failed_reads
        
        Returns:
            True if successful
        """
        update_sql = """
        UPDATE read_sessions
        SET total_tags = total_tags + ?,
            successful_reads = successful_reads + ?,
            failed_reads = failed_reads + ?
        WHERE session_id = ?
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(update_sql, (increment_total, increment_success, increment_failed, session_id))
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"[Database] Error updating session stats: {e}")
            return False
    
    # Reader Configuration Methods
    
    def save_reader_config(self, reader_id: str, connection_type: str, config: dict) -> bool:
        """
        Save or update reader configuration (v1.0.3)
        
        Args:
            reader_id: Unique reader identifier
            connection_type: 'serial', 'usb', or 'tcp'
            config: Dictionary containing configuration parameters
        
        Returns:
            True if successful
        """
        insert_sql = """
        INSERT OR REPLACE INTO reader_config (
            reader_id, connection_type, ip_address, port, com_port, baudrate,
            parity, stop_bits, usb_vendor_id, usb_product_id, usb_path,
            antenna_power, region, frequency_band, enabled, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(insert_sql, (
                reader_id,
                connection_type,
                config.get('ip_address'),
                config.get('port'),
                config.get('com_port'),
                config.get('baudrate'),
                config.get('parity'),
                config.get('stop_bits'),
                config.get('usb_vendor_id'),
                config.get('usb_product_id'),
                config.get('usb_path'),
                config.get('antenna_power'),
                config.get('region'),
                config.get('frequency_band'),
                config.get('enabled', True)
            ))
            self.conn.commit()
            self._log_system_event('INFO', 'ReaderConfig', f'Configuration saved for {reader_id} ({connection_type})')
            return True
        except sqlite3.Error as e:
            print(f"[Database] Error saving reader config: {e}")
            return False
    
    def get_reader_config(self, reader_id: str) -> Optional[dict]:
        """
        Get reader configuration (v1.0.3)
        
        Args:
            reader_id: Reader identifier
        
        Returns:
            Configuration dictionary or None
        """
        select_sql = "SELECT * FROM reader_config WHERE reader_id = ?"
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(select_sql, (reader_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        except sqlite3.Error as e:
            print(f"[Database] Error getting reader config: {e}")
            return None
    
    def get_all_reader_configs(self) -> List[dict]:
        """
        Get all reader configurations (v1.0.3)
        
        Returns:
            List of configuration dictionaries
        """
        select_sql = "SELECT * FROM reader_config ORDER BY created_at DESC"
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(select_sql)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"[Database] Error getting all reader configs: {e}")
            return []
    
    def delete_reader_config(self, reader_id: str) -> bool:
        """
        Delete reader configuration (v1.0.3)
        
        Args:
            reader_id: Reader identifier
        
        Returns:
            True if successful
        """
        delete_sql = "DELETE FROM reader_config WHERE reader_id = ?"
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(delete_sql, (reader_id,))
            self.conn.commit()
            self._log_system_event('INFO', 'ReaderConfig', f'Configuration deleted for {reader_id}')
            return True
        except sqlite3.Error as e:
            print(f"[Database] Error deleting reader config: {e}")
            return False
    
    # System Logging Methods
    
    def _log_system_event(self, level: str, component: str, message: str, details: str = None) -> None:
        """
        Internal method to log system events (v1.0.3)
        
        Args:
            level: Log level (INFO, WARNING, ERROR, SUCCESS)
            component: Component name (Database, SDKController, SerialClient, etc.)
            message: Log message
            details: Optional additional details
        """
        if not self.conn:
            return
        
        insert_sql = """
        INSERT INTO system_logs (timestamp, log_level, component, message, details)
        VALUES (datetime('now'), ?, ?, ?, ?)
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(insert_sql, (level, component, message, details))
            self.conn.commit()
        except sqlite3.Error as e:
            # Avoid infinite loop - just print
            print(f"[Database] Error logging system event: {e}")
    
    def log_system_event(self, level: str, component: str, message: str, details: str = None) -> bool:
        """
        Public method to log system events (v1.0.3)
        
        Args:
            level: Log level (INFO, WARNING, ERROR, SUCCESS)
            component: Component name
            message: Log message
            details: Optional additional details
        
        Returns:
            True if successful
        """
        self._log_system_event(level, component, message, details)
        return True
    
    def get_system_logs(self, limit: int = 100, level: str = None, 
                       component: str = None) -> List[Tuple]:
        """
        Get system logs with optional filtering (v1.0.3)
        
        Args:
            limit: Maximum number of logs to retrieve
            level: Optional filter by log level
            component: Optional filter by component
        
        Returns:
            List of log records
        """
        conditions = []
        params = []
        
        if level:
            conditions.append("log_level = ?")
            params.append(level)
        
        if component:
            conditions.append("component = ?")
            params.append(component)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        
        select_sql = f"""
        SELECT log_id, timestamp, log_level, component, message, details
        FROM system_logs
        WHERE {where_clause}
        ORDER BY timestamp DESC
        LIMIT ?
        """
        
        params.append(limit)
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(select_sql, params)
            return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"[Database] Error getting system logs: {e}")
            return []
    
    def clear_old_logs(self, days: int = 30) -> int:
        """
        Clear system logs older than specified days (v1.0.3)
        
        Args:
            days: Number of days to keep
        
        Returns:
            Number of logs deleted
        """
        delete_sql = """
        DELETE FROM system_logs
        WHERE timestamp < datetime('now', ? || ' days')
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(delete_sql, (f'-{days}',))
            self.conn.commit()
            deleted = cursor.rowcount
            print(f"[Database] Deleted {deleted} system logs older than {days} days")
            return deleted
        except sqlite3.Error as e:
            print(f"[Database] Error clearing old logs: {e}")
            return 0
    
    def get_database_stats(self) -> dict:
        """
        Get comprehensive database statistics (v1.0.3)
        
        Returns:
            Dictionary containing database statistics
        """
        stats = {}
        
        try:
            cursor = self.conn.cursor()
            
            # Tag counts
            cursor.execute("SELECT COUNT(*) FROM tag_readings")
            stats['total_tags'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(DISTINCT epc) FROM tag_readings")
            stats['unique_epcs'] = cursor.fetchone()[0]
            
            # Session counts
            cursor.execute("SELECT COUNT(*) FROM read_sessions")
            stats['total_sessions'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM read_sessions WHERE end_time IS NULL")
            stats['active_sessions'] = cursor.fetchone()[0]
            
            # Reader configs
            cursor.execute("SELECT COUNT(*) FROM reader_config")
            stats['configured_readers'] = cursor.fetchone()[0]
            
            # System logs
            cursor.execute("SELECT COUNT(*) FROM system_logs")
            stats['total_logs'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM system_logs WHERE log_level = 'ERROR'")
            stats['error_logs'] = cursor.fetchone()[0]
            
            return stats
        except sqlite3.Error as e:
            print(f"[Database] Error getting database stats: {e}")
            return {}
    
    def get_schema_version(self) -> str:
        """
        Get database schema version (v1.0.3)
        
        Returns:
            Schema version string
        """
        try:
            cursor = self.conn.cursor()
            # Check if v1.0.3 tables exist
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='read_sessions'")
            if cursor.fetchone():
                return '1.0.3'
            return '1.0.2'  # Legacy schema
        except sqlite3.Error:
            return 'unknown'
