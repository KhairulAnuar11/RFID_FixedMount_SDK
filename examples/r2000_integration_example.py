#!/usr/bin/env python3
"""
R2000 Protocol Integration Example
Complete working example of TCP reader → R2000 decoder → UI integration
"""

import sys
import time
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTableWidget, QTableWidgetItem, QLabel, QStatusBar,
    QLineEdit, QSpinBox, QGroupBox, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSlot, QTimer
from PyQt6.QtGui import QColor, QFont

from sdk_controller_r2000 import R2000SDKController
from database import RFIDDatabase
from config import Config


class R2000ReaderUI(QMainWindow):
    """Simple PyQt6 UI for R2000 RFID reader"""
    
    def __init__(self):
        super().__init__()
        
        # Initialize backend
        self.config = Config()
        self.database = RFIDDatabase('data/rfid_readings.db')
        self.controller = R2000SDKController(self.config, self.database, debug=True)
        
        # Connect signals
        self.controller.tag_received.connect(self.on_tag_received)
        self.controller.connection_status_changed.connect(self.on_connection_changed)
        self.controller.reading_status_changed.connect(self.on_reading_changed)
        self.controller.error_occurred.connect(self.on_error)
        
        # Statistics update timer
        self.stats_timer = QTimer()
        self.stats_timer.timeout.connect(self.update_statistics)
        
        # Setup UI
        self.setup_ui()
        self.setWindowTitle("R2000 RFID Reader - Integration Example")
        self.resize(1000, 700)
        
        print("[UI] Application initialized")
    
    def setup_ui(self):
        """Setup user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout()
        
        # Connection Group
        conn_group = QGroupBox("Connection")
        conn_layout = QHBoxLayout()
        
        self.ip_input = QLineEdit("192.168.1.100")
        self.ip_input.setPlaceholderText("IP Address")
        conn_layout.addWidget(QLabel("IP:"))
        conn_layout.addWidget(self.ip_input)
        
        self.port_input = QSpinBox()
        self.port_input.setValue(8088)
        self.port_input.setMaximum(65535)
        conn_layout.addWidget(QLabel("Port:"))
        conn_layout.addWidget(self.port_input)
        
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.on_connect_clicked)
        conn_layout.addWidget(self.connect_btn)
        
        self.disconnect_btn = QPushButton("Disconnect")
        self.disconnect_btn.clicked.connect(self.on_disconnect_clicked)
        self.disconnect_btn.setEnabled(False)
        conn_layout.addWidget(self.disconnect_btn)
        
        conn_group.setLayout(conn_layout)
        main_layout.addWidget(conn_group)
        
        # Control Group
        ctrl_group = QGroupBox("Control")
        ctrl_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("Start Reading")
        self.start_btn.clicked.connect(self.on_start_clicked)
        self.start_btn.setEnabled(False)
        ctrl_layout.addWidget(self.start_btn)
        
        self.stop_btn = QPushButton("Stop Reading")
        self.stop_btn.clicked.connect(self.on_stop_clicked)
        self.stop_btn.setEnabled(False)
        ctrl_layout.addWidget(self.stop_btn)
        
        self.clear_btn = QPushButton("Clear Table")
        self.clear_btn.clicked.connect(self.on_clear_clicked)
        ctrl_layout.addWidget(self.clear_btn)
        
        self.debug_btn = QPushButton("Save Debug Log")
        self.debug_btn.clicked.connect(self.on_save_debug_clicked)
        ctrl_layout.addWidget(self.debug_btn)
        
        ctrl_group.setLayout(ctrl_layout)
        main_layout.addWidget(ctrl_group)
        
        # Tag Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "EPC", "RSSI (dBm)", "Antenna", "Timestamp", "Read Count", "Device"
        ])
        self.table.setColumnWidth(0, 250)  # EPC
        self.table.setColumnWidth(1, 100)
        self.table.setColumnWidth(2, 80)
        self.table.setColumnWidth(3, 200)
        self.table.setColumnWidth(4, 100)
        self.table.setColumnWidth(5, 150)
        main_layout.addWidget(self.table)
        
        # Status Bar
        self.statusBar().showMessage("Ready")
        
        # Statistics Label
        self.stats_label = QLabel("")
        self.stats_label.setFont(QFont("Courier", 9))
        main_layout.addWidget(self.stats_label)
        
        central_widget.setLayout(main_layout)
    
    @pyqtSlot()
    def on_connect_clicked(self):
        """Handle connect button click"""
        ip = self.ip_input.text()
        port = self.port_input.value()
        
        print(f"[UI] Connecting to {ip}:{port}...")
        
        if self.controller.connect_reader(ip, port):
            self.statusBar().showMessage(f"✅ Connected to {ip}:{port}")
            self.connect_btn.setEnabled(False)
            self.disconnect_btn.setEnabled(True)
            self.start_btn.setEnabled(True)
            
            # Start statistics update
            self.stats_timer.start(1000)  # Update every 1 second
        else:
            QMessageBox.critical(self, "Connection Failed", "Failed to connect to reader")
    
    @pyqtSlot()
    def on_disconnect_clicked(self):
        """Handle disconnect button click"""
        self.controller.disconnect_reader()
        self.stats_timer.stop()
        
        self.statusBar().showMessage("⚫ Disconnected")
        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        
        print("[UI] Disconnected")
    
    @pyqtSlot()
    def on_start_clicked(self):
        """Handle start reading button click"""
        if self.controller.start_reading():
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.statusBar().showMessage("🟢 Reading...")
            self.table.setRowCount(0)  # Clear table
            print("[UI] Reading started")
        else:
            QMessageBox.critical(self, "Start Failed", "Failed to start reading")
    
    @pyqtSlot()
    def on_stop_clicked(self):
        """Handle stop reading button click"""
        if self.controller.stop_reading():
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            self.statusBar().showMessage("🟡 Stopped")
            print("[UI] Reading stopped")
        else:
            QMessageBox.critical(self, "Stop Failed", "Failed to stop reading")
    
    @pyqtSlot()
    def on_clear_clicked(self):
        """Clear tag table"""
        self.table.setRowCount(0)
        print("[UI] Table cleared")
    
    @pyqtSlot()
    def on_save_debug_clicked(self):
        """Save debug log to file"""
        filepath = f"debug_frames_{int(time.time())}.log"
        self.controller.save_debug_log(filepath)
        QMessageBox.information(self, "Debug Log Saved", f"Saved to {filepath}")
        print(f"[UI] Debug log saved to {filepath}")
    
    @pyqtSlot(object)
    def on_tag_received(self, tag_data):
        """
        Handle tag received signal (thread-safe PyQt slot)
        
        Args:
            tag_data: TagData object from decoder
        """
        print(f"[UI] 🏷️  Tag received: EPC={tag_data.epc}, RSSI={tag_data.rssi}dBm")
        
        # Check if tag already in table
        epc = tag_data.epc
        existing_row = self.find_tag_row(epc)
        
        if existing_row >= 0:
            # Update existing row
            read_count = int(self.table.item(existing_row, 4).text()) + 1
            self.table.item(existing_row, 4).setText(str(read_count))
            
            # Update timestamp
            self.table.item(existing_row, 3).setText(tag_data.timestamp)
            
            # Highlight row
            for col in range(self.table.columnCount()):
                item = self.table.item(existing_row, col)
                if item:
                    item.setBackground(QColor(200, 255, 200))  # Light green
        else:
            # Insert new row at top
            self.table.insertRow(0)
            
            items = [
                epc,
                str(tag_data.rssi),
                str(tag_data.antenna_id),
                tag_data.timestamp,
                "1",
                tag_data.device_id
            ]
            
            for col, text in enumerate(items):
                item = QTableWidgetItem(text)
                if col == 0:  # EPC column
                    item.setFont(QFont("Courier", 10))
                self.table.setItem(0, col, item)
            
            # Highlight new row
            for col in range(self.table.columnCount()):
                item = self.table.item(0, col)
                if item:
                    item.setBackground(QColor(255, 255, 200))  # Light yellow
        
        # Scroll to top
        self.table.scrollToTop()
    
    @pyqtSlot(bool, str)
    def on_connection_changed(self, connected, conn_type):
        """Handle connection status change"""
        if connected:
            self.statusBar().showMessage(f"✅ Connected ({conn_type})")
        else:
            self.statusBar().showMessage("⚫ Disconnected")
    
    @pyqtSlot(bool)
    def on_reading_changed(self, is_reading):
        """Handle reading status change"""
        if is_reading:
            self.statusBar().showMessage("🟢 Reading...")
        else:
            self.statusBar().showMessage("🟡 Stopped")
    
    @pyqtSlot(str, str)
    def on_error(self, error_type, error_msg):
        """Handle error signal"""
        print(f"[UI] ❌ {error_type}: {error_msg}")
        QMessageBox.warning(self, error_type, error_msg)
    
    @pyqtSlot()
    def update_statistics(self):
        """Update statistics display"""
        try:
            stats = self.controller.get_statistics()
            
            stats_text = (
                f"Connection: {stats['connection_type']} | "
                f"Reading: {stats['is_reading']} | "
                f"Tags: {stats['tags_read']} | "
                f"Rate: {stats.get('tag_rate', 0):.2f} tags/sec"
            )
            
            if 'session_duration' in stats:
                stats_text += f" | Duration: {stats['session_duration']:.1f}s"
            
            # Add network stats
            tcp_stats = stats.get('tcp_stats', {})
            stats_text += (
                f" | Packets: {tcp_stats.get('packets_received', 0)} | "
                f"Frames: {tcp_stats.get('frames_received', 0)}"
            )
            
            self.stats_label.setText(stats_text)
            
        except Exception as e:
            print(f"[UI] Error updating statistics: {e}")
    
    def find_tag_row(self, epc: str) -> int:
        """Find row index for given EPC"""
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)  # EPC column
            if item and item.text() == epc:
                return row
        return -1
    
    def closeEvent(self, event):
        """Handle application close"""
        print("[UI] Closing application...")
        
        # Stop reading
        if self.controller.is_reading:
            self.controller.stop_reading()
        
        # Disconnect
        if self.controller.is_connected:
            self.controller.disconnect_reader()
        
        print("[UI] Application closed")
        event.accept()


def main():
    """Main application entry point"""
    app = QApplication(sys.argv)
    
    window = R2000ReaderUI()
    window.show()
    
    print("[MAIN] Application started")
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
