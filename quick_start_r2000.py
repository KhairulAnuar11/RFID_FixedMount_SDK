#!/usr/bin/env python3
"""
Quick Start - R2000 Protocol Integration
Demonstrates how to connect to SeUIC UF3-S reader with R2000 binary protocol
"""

import sys
import os

# Add project to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QTableWidget, QTableWidgetItem, QPushButton, QLabel, QLineEdit, QHBoxLayout
from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from src.sdk_controller import SDKController
from src.database import RFIDDatabase
from src.config import Config
from src.mqtt_client import RFIDMQTTClient


class QuickStartDemo(QMainWindow):
    """Simple demo window for R2000 protocol testing"""
    
    def __init__(self):
        super().__init__()
        
        # Initialize backend
        self.config = Config()
        # Database expects a file path
        self.database = RFIDDatabase(self.config.database_path)
        # MQTT client initialization (not required to connect for demo)
        self.mqtt_client = RFIDMQTTClient(
            broker_host=self.config.broker_host,
            broker_port=self.config.broker_port,
            client_id=self.config.client_id,
            keepalive=self.config.keepalive,
        )
        # Setup MQTT client internals (won't connect automatically)
        try:
            self.mqtt_client.setup()
        except Exception:
            pass

        self.sdk_controller = SDKController(self.config, self.mqtt_client, self.database)
        
        # Connect signals
        self.sdk_controller.tag_received.connect(self.on_tag_received)
        self.sdk_controller.connection_status_changed.connect(self.on_connection_changed)
        self.sdk_controller.error_occurred.connect(self.on_error)
        
        # Setup UI
        self.setWindowTitle("R2000 Quick Start Demo")
        self.setGeometry(100, 100, 1000, 600)
        
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        # Connection panel
        conn_layout = QHBoxLayout()
        
        self.ip_input = QLineEdit("192.168.1.100")
        self.ip_input.setPlaceholderText("Reader IP")
        self.ip_input.setMaximumWidth(150)
        conn_layout.addWidget(QLabel("IP:"))
        conn_layout.addWidget(self.ip_input)
        
        self.port_input = QLineEdit("8088")
        self.port_input.setPlaceholderText("Port")
        self.port_input.setMaximumWidth(80)
        conn_layout.addWidget(QLabel("Port:"))
        conn_layout.addWidget(self.port_input)
        
        self.connect_btn = QPushButton("Connect (R2000)")
        self.connect_btn.clicked.connect(self.on_connect_clicked)
        conn_layout.addWidget(self.connect_btn)
        
        self.start_btn = QPushButton("Start Reading")
        self.start_btn.clicked.connect(self.on_start_clicked)
        self.start_btn.setEnabled(False)
        conn_layout.addWidget(self.start_btn)
        
        self.status_label = QLabel("Status: Disconnected")
        conn_layout.addWidget(self.status_label)
        
        conn_layout.addStretch()
        layout.addLayout(conn_layout)
        
        # Table widget
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["EPC", "RSSI", "Antenna", "Timestamp", "Count"])
        self.table.setMaximumHeight(400)
        layout.addWidget(self.table)
        
        # Info label
        self.info_label = QLabel("Ready to connect. Enter reader IP and port, then click 'Connect (R2000)'")
        layout.addWidget(self.info_label)
        
        # Timer for stats
        self.stats_timer = QTimer()
        self.stats_timer.timeout.connect(self.update_stats)
        self.stats_timer.start(1000)
        
        # Tag tracking
        self.tags = {}  # epc -> {rssi, antenna, timestamp, count}
    
    @pyqtSlot()
    def on_connect_clicked(self):
        """Handle connect button"""
        ip = self.ip_input.text()
        port = int(self.port_input.text())
        
        # Connect with R2000 protocol
        success = self.sdk_controller.connect_tcp(ip, port, protocol='r2000')
        
        if success:
            print("[Quick Start] ✅ Connected! Now click 'Start Reading' to begin scanning")
            self.connect_btn.setEnabled(False)
            self.start_btn.setEnabled(True)
        else:
            print("[Quick Start] ❌ Connection failed")
    
    @pyqtSlot()
    def on_start_clicked(self):
        """Handle start reading button"""
        self.sdk_controller.start_reading()
        self.info_label.setText("📡 Scanning... Place RFID tag near antenna to see results")
    
    @pyqtSlot(object)
    def on_tag_received(self, tag_data):
        """Handle tag received from reader"""
        epc = tag_data.epc
        rssi = tag_data.rssi
        antenna = getattr(tag_data, 'antenna_id', 0)
        timestamp = getattr(tag_data, 'timestamp', '')
        
        # Check if tag already exists in table
        row = -1
        for i in range(self.table.rowCount()):
            if self.table.item(i, 0).text() == epc:
                row = i
                break
        
        if row == -1:
            # New tag - insert at top
            self.table.insertRow(0)
            self.table.setItem(0, 0, QTableWidgetItem(epc))
            self.table.setItem(0, 1, QTableWidgetItem(str(rssi)))
            self.table.setItem(0, 2, QTableWidgetItem(str(antenna)))
            self.table.setItem(0, 3, QTableWidgetItem(str(timestamp)))
            self.table.setItem(0, 4, QTableWidgetItem("1"))
            
            # Highlight new tag
            for col in range(5):
                self.table.item(0, col).setBackground(Qt._GlobalColor.green)
            
            print(f"[Quick Start] ✅ NEW TAG: {epc} RSSI={rssi} ANT={antenna}")
        else:
            # Existing tag - update count
            count = int(self.table.item(row, 4).text()) + 1
            self.table.setItem(row, 4, QTableWidgetItem(str(count)))
            self.table.setItem(row, 1, QTableWidgetItem(str(rssi)))  # Update RSSI
            print(f"[Quick Start] TAG UPDATE: {epc} (read #{count})")
    
    @pyqtSlot(bool, str)
    def on_connection_changed(self, connected, conn_type):
        """Handle connection status change"""
        if connected:
            self.status_label.setText(f"✅ Connected: {conn_type}")
            print("[Quick Start] ✅ Connected!")
        else:
            self.status_label.setText("❌ Disconnected")
            self.connect_btn.setEnabled(True)
            self.start_btn.setEnabled(False)
            print("[Quick Start] ❌ Disconnected")
    
    @pyqtSlot(str, str)
    def on_error(self, error_type, message):
        """Handle errors"""
        print(f"[Quick Start] ❌ Error ({error_type}): {message}")
        self.info_label.setText(f"Error: {message}")
    
    def update_stats(self):
        """Update statistics"""
        try:
            stats = self.sdk_controller.get_statistics()
            if stats:
                tag_count = stats.get('total_tags_read', 0)
                reading = stats.get('is_reading', False)
                self.info_label.setText(f"📊 Tags read: {tag_count} | Status: {'Reading' if reading else 'Idle'}")
        except:
            pass


if __name__ == '__main__':
    print("""
    ╔════════════════════════════════════════════════════════════════╗
    ║           R2000 QUICK START DEMO                              ║
    ║                                                                ║
    ║  This demonstrates how to use the R2000 binary protocol       ║
    ║  decoder with your SeUIC UF3-S reader                         ║
    ║                                                                ║
    ║  Steps:                                                        ║
    ║  1. Enter reader IP (default: 192.168.1.100)                  ║
    ║  2. Enter port (default: 8088)                                ║
    ║  3. Click "Connect (R2000)"                                   ║
    ║  4. Click "Start Reading"                                     ║
    ║  5. Place tag near antenna                                    ║
    ║  6. Watch tags appear in table!                               ║
    ║                                                                ║
    ║  Expected: Tag EPC appears in < 1 second                      ║
    ║                                                                ║
    ╚════════════════════════════════════════════════════════════════╝
    """)
    
    app = QApplication(sys.argv)
    window = QuickStartDemo()
    window.show()
    sys.exit(app.exec())
