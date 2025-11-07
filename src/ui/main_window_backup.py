"""
Main Window UI
Full-featured PyQt6 GUI for RFID Reader SDK with modern styling and features
"""

from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                           QPushButton, QTableWidget, QTableWidgetItem, 
                           QLabel, QLineEdit, QGroupBox, QStatusBar,
                           QHeaderView, QMessageBox, QFileDialog, QToolBar)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt6.QtGui import QColor, QAction
from typing import Optional
from datetime import datetime
import os

from ..app_core import RFIDSdk
from ..models import TagRecord
from ..utils import Logger, format_timestamp

logger = Logger.get_logger()


class TagSignal(QObject):
    """Signal object for thread-safe tag updates"""
    tag_received = pyqtSignal(object)  # TagRecord object
    connection_changed = pyqtSignal(bool)  # Connection status


class MainWindow(QMainWindow):
    """Main application window with full GUI features"""
    
    def __init__(self, sdk: RFIDSdk):
        """Initialize main window with SDK instance"""
        super().__init__()
        
        self.sdk = sdk
        
        # Signal for thread-safe UI updates
        self.tag_signal = TagSignal()
        self.tag_signal.tag_received.connect(self._add_tag_to_table)
        self.tag_signal.connection_changed.connect(self._update_connection_status)
        
        # Register SDK callbacks
        self.sdk.on_tag_received = self._on_tag_received
        self.sdk.on_connection_changed = self._on_connection_changed
        
        # Setup UI
        self._init_ui()
        
        # Status update timer
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self._update_statistics)
        self.status_timer.start(1000)  # Update every second
    
    def _init_ui(self):
        """Initialize user interface with all components"""
        self.setWindowTitle("RFID Reader SDK")
        self.setGeometry(100, 100, 1400, 800)
        
        # Apply light theme
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QTableWidget {
                background-color: white;
                alternate-background-color: #f9f9f9;
                selection-background-color: #4CAF50;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
            QLineEdit {
                padding: 5px;
                border: 1px solid #cccccc;
                border-radius: 3px;
            }
            QStatusBar {
                background-color: #f0f0f0;
            }
        """)
        
        # Create toolbar
        self._create_toolbar()
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Connection controls
        conn_group = self._create_connection_group()
        main_layout.addWidget(conn_group)
        
        # Tag table
        self.tag_table = self._create_tag_table()
        main_layout.addWidget(self.tag_table)
        
        # Status bar
        self._create_status_bar()
    
    def _create_toolbar(self):
        """Create toolbar with export and control buttons"""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        
        # Export CSV action
        export_csv_action = QAction("Export CSV", self)
        export_csv_action.triggered.connect(self._export_csv)
        toolbar.addAction(export_csv_action)
        
        # Export Excel action
        export_excel_action = QAction("Export Excel", self)
        export_excel_action.triggered.connect(self._export_excel)
        toolbar.addAction(export_excel_action)
        
        toolbar.addSeparator()
        
        # Clear table action
        clear_table_action = QAction("Clear Table", self)
        clear_table_action.triggered.connect(self._clear_table)
        toolbar.addAction(clear_table_action)
        
        # Clear database action
        clear_db_action = QAction("Clear Database", self)
        clear_db_action.triggered.connect(self._clear_database)
        toolbar.addAction(clear_db_action)
        
        toolbar.addSeparator()
        
        # About action
        about_action = QAction("About", self)
        about_action.triggered.connect(self._show_about)
        toolbar.addAction(about_action)
    
    def _create_connection_group(self) -> QGroupBox:
        """Create connection control group"""
        group = QGroupBox("MQTT Connection")
        layout = QHBoxLayout()
        
        # Broker host input
        layout.addWidget(QLabel("Broker:"))
        self.host_input = QLineEdit(self.config.broker_host)
        self.host_input.setMaximumWidth(150)
        layout.addWidget(self.host_input)
        
        # Broker port input
        layout.addWidget(QLabel("Port:"))
        self.port_input = QLineEdit(str(self.config.broker_port))
        self.port_input.setMaximumWidth(80)
        layout.addWidget(self.port_input)
        
        # Connect button
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.setMaximumWidth(120)
        self.connect_btn.clicked.connect(self._toggle_connection)
        layout.addWidget(self.connect_btn)
        
        # Connection status indicator
        self.status_indicator = QLabel("●")
        self.status_indicator.setStyleSheet("color: red; font-size: 24px; font-weight: bold;")
        layout.addWidget(self.status_indicator)
        
        self.status_label = QLabel("Disconnected")
        self.status_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(self.status_label)
        
        layout.addStretch()
        
        group.setLayout(layout)
        return group
    
    def _create_tag_table(self) -> QTableWidget:
        """Create sortable tag data table with Tag Type column"""
        table = QTableWidget()
        table.setColumnCount(7)
        table.setHorizontalHeaderLabels([
            "Timestamp", "EPC", "RSSI (dBm)", "Device ID", "Antenna ID", "Tag Type", "Count"
        ])
        
        # Configure table appearance
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSortingEnabled(True)  # Enable sorting
        
        # Resize columns
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        
        return table
    
    def _create_status_bar(self):
        """Create status bar with connection and statistics"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # Tag statistics label
        self.stats_label = QLabel("Tags: 0 (Unique: 0)")
        self.stats_label.setStyleSheet("font-weight: bold; padding: 5px;")
        self.status_bar.addPermanentWidget(self.stats_label)
        
        # Connection info
        self.conn_info_label = QLabel("Disconnected")
        self.status_bar.addPermanentWidget(self.conn_info_label)
        
        self.status_bar.showMessage("Ready", 3000)
    
    def _auto_connect(self):
        """Auto-connect to MQTT broker on startup"""
        if not self.mqtt_client.is_connected:
            self.status_bar.showMessage("Auto-connecting to MQTT broker...", 2000)
            self._connect()
    
    def _toggle_connection(self):
        """Toggle MQTT connection"""
        if self.sdk.is_connected:
            self._disconnect()
        else:
            self._connect()
    
    def _connect(self):
        """Connect to MQTT broker"""
        try:
            # Update config with current input values
            self.sdk.config.broker_host = self.host_input.text()
            self.sdk.config.broker_port = int(self.port_input.text())
            
            # Connect using SDK
            success = self.sdk.start()
            
            if success:
                self.connect_btn.setText("Disconnect")
                self.connect_btn.setStyleSheet("background-color: #f44336;")  # Red
                self.host_input.setEnabled(False)
                self.port_input.setEnabled(False)
                self.status_bar.showMessage("Connected to broker", 3000)
            else:
                QMessageBox.critical(self, "Connection Failed", 
                                   "Failed to connect to MQTT broker")
                
        except ValueError:
            QMessageBox.warning(self, "Invalid Port", 
                              "Please enter a valid port number")
    
    def _disconnect(self):
        """Disconnect from MQTT broker"""
        self.sdk.stop()
        self.connect_btn.setText("Connect")
        self.connect_btn.setStyleSheet("")  # Reset to default green
        self.host_input.setEnabled(True)
        self.port_input.setEnabled(True)
        self.status_bar.showMessage("Disconnected", 3000)
    
    def _update_connection_status(self, connected: bool):
        """Update UI based on connection status"""
        if connected:
            self.status_indicator.setStyleSheet("color: green; font-size: 24px; font-weight: bold;")
            self.status_label.setText("Connected")
            self.conn_info_label.setText(f"Connected to {self.config.broker_host}:{self.config.broker_port}")
        else:
            self.status_indicator.setStyleSheet("color: red; font-size: 24px; font-weight: bold;")
            self.status_label.setText("Disconnected")
            self.conn_info_label.setText("Disconnected")
    
    def _on_tag_received(self, tag: TagRecord):
        """SDK callback when tag is received"""
        self.tag_signal.tag_received.emit(tag)
    
    def _add_tag_to_table(self, tag: TagRecord):
        """Add or update tag in table"""
        # Disable sorting temporarily
        self.tag_table.setSortingEnabled(False)
        
        # Check if EPC already exists
        existing_row = self._find_tag_row(tag.epc)
        
        if existing_row >= 0:
            # Update existing row
            self._update_tag_row(existing_row, tag)
        else:
            # Insert new row at top
            self._insert_tag_row(tag)
        
        # Re-enable sorting
        self.tag_table.setSortingEnabled(True)
        
        # Auto-scroll to newest
        self.tag_table.scrollToTop()
        
        # Update statistics
        self._update_statistics()
    
    def _find_tag_row(self, epc: str) -> int:
        """
        Find row index for given EPC
        
        Args:
            epc: EPC to search for
            
        Returns:
            Row index or -1 if not found
        """
        for row in range(self.tag_table.rowCount()):
            item = self.tag_table.item(row, 1)  # EPC column
            if item and item.text() == epc:
                return row
        return -1
    
    def _insert_tag_row(self, tag: TagRecord):
        """Insert new tag row at top of table"""
        self.tag_table.insertRow(0)
        
        # Format timestamp
        timestamp_str = format_timestamp(tag.timestamp)
        
        # Create items
        items = [
            QTableWidgetItem(timestamp_str),
            QTableWidgetItem(tag.epc),
            QTableWidgetItem(str(tag.rssi)),
            QTableWidgetItem(tag.device_id),
            QTableWidgetItem(str(tag.antenna_id or "N/A")),
            QTableWidgetItem(tag.tag_type),
            QTableWidgetItem("1")
        ]
        
        # Add items to row
        for col, item in enumerate(items):
            self.tag_table.setItem(0, col, item)
            item.setBackground(QColor(200, 255, 200))  # Light green
    
    def _update_tag_row(self, row: int, tag: TagRecord):
        """Update existing tag row"""
        # Update timestamp
        self.tag_table.item(row, 0).setText(format_timestamp(tag.timestamp))
        
        # Update RSSI
        self.tag_table.item(row, 2).setText(str(tag.rssi))
        
        # Increment count
        count_item = self.tag_table.item(row, 6)
        current_count = int(count_item.text())
        count_item.setText(str(current_count + 1))
        
        # Highlight updated row
        for col in range(self.tag_table.columnCount()):
            self.tag_table.item(row, col).setBackground(QColor(255, 255, 200))  # Light yellow
    
    def _clear_table(self):
        """Clear all rows from table"""
        reply = QMessageBox.question(
            self, 'Clear Table',
            'Clear the display table? (Database will not be affected)',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.tag_table.setRowCount(0)
            self.status_bar.showMessage("Display table cleared", 2000)
    
    def _clear_database(self):
        """Clear all records from database"""
        reply = QMessageBox.question(
            self, "Clear Database",
            "Are you sure you want to delete ALL tag records from the database?\n\nThis action cannot be undone!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            success = self.database.clear_all_records()
            if success:
                self.tag_table.setRowCount(0)
                self.status_bar.showMessage("Database cleared successfully", 3000)
                QMessageBox.information(self, "Success", "Database cleared successfully")
            else:
                QMessageBox.warning(self, "Error", "Failed to clear database")
    
    def _export_csv(self):
        """Export data to CSV file"""
        # Generate default filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        default_filename = f"RFID_Export_{timestamp}.csv"
        
        filepath, _ = QFileDialog.getSaveFileName(
            self, 'Export to CSV', default_filename, 'CSV Files (*.csv)'
        )
        
        if filepath:
            try:
                success = self.sdk.export_csv(filepath)
                if success:
                    stats = self.sdk.get_tag_statistics()
                    self.status_bar.showMessage(
                        f"Exported {stats['total_count']} records to CSV", 5000
                    )
                    QMessageBox.information(
                        self, "Export Complete", 
                        f"Successfully exported {stats['total_count']} records to:\n{filepath}"
                    )
                else:
                    QMessageBox.warning(self, "Export Failed", 
                                      "Failed to export data to CSV")
            except Exception as e:
                QMessageBox.critical(
                    self, "Export Error",
                    f"An error occurred during CSV export:\n\n{str(e)}"
                )
    
    def _export_excel(self):
        """Export data to Excel file"""
        # Generate default filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        default_filename = f"RFID_Export_{timestamp}.xlsx"
        
        filepath, _ = QFileDialog.getSaveFileName(
            self, 'Export to Excel', default_filename, 'Excel Files (*.xlsx)'
        )
        
        if filepath:
            try:
                success = self.sdk.export_excel(filepath)
                if success:
                    stats = self.sdk.get_tag_statistics()
                    self.status_bar.showMessage(
                        f"Exported {stats['total_count']} records to Excel", 5000
                    )
                    QMessageBox.information(
                        self, "Export Complete",
                        f"Successfully exported {stats['total_count']} records to:\n{filepath}"
                    )
                else:
                    QMessageBox.warning(self, "Export Failed",
                                      "Failed to export data to Excel")
            except Exception as e:
                QMessageBox.critical(
                    self, "Export Error",
                    f"An error occurred during Excel export:\n\n{str(e)}"
                )
    
    def _update_statistics(self):
        """Update statistics in status bar"""
        stats = self.sdk.get_tag_statistics()
        self.stats_label.setText(
            f"Tags: {stats['total_count']} (Unique: {stats['unique_count']}"
        )
    
    def _show_about(self):
        """Show about dialog"""
        QMessageBox.about(
            self,
            'About RFID SDK',
            '<h2>RFID Reader SDK - MQTT Client</h2>'
            '<p><b>Version 2.0.0</b></p>'
            '<p>A full-featured Windows desktop application for monitoring RFID tags via MQTT</p>'
            '<hr>'
            '<p><b>Features:</b></p>'
            '<ul>'
            '<li>Real-time tag monitoring with auto-connect</li>'
            '<li>Sortable table with Tag Type support</li>'
            '<li>SQLite database with automatic storage</li>'
            '<li>Export to CSV and Excel formats</li>'
            '<li>Multi-reader support via MQTT topics</li>'
            '</ul>'
            '<hr>'
            '<p><b>Powered by:</b> Python, PyQt6, MQTT, SQLite</p>'
        )
    
    def closeEvent(self, event):
        """Handle window close event"""
        # Disconnect MQTT
        if self.sdk.is_connected:
            self.sdk.stop()
        
        event.accept()
