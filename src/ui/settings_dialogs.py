"""
Settings Dialogs
Placeholder dialogs for various settings options
"""

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPushButton, 
                              QLabel, QLineEdit, QComboBox, QSpinBox, QGroupBox,
                              QFormLayout, QCheckBox, QMessageBox, QTabWidget, QWidget,
                              QRadioButton, QApplication)
from PyQt6.QtCore import Qt


class GeneralSettingsDialog(QDialog):
    """Dialog for general parameter settings"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("General Parameter Setting")
        self.setMinimumSize(500, 400)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup dialog UI"""
        layout = QVBoxLayout(self)
        
        # Application Settings Group
        app_group = QGroupBox("Application Settings")
        app_layout = QFormLayout()
        
        self.refresh_rate = QSpinBox()
        self.refresh_rate.setRange(50, 5000)
        self.refresh_rate.setValue(100)
        self.refresh_rate.setSuffix(" ms")
        app_layout.addRow("Refresh Rate:", self.refresh_rate)
        
        self.max_display_rows = QSpinBox()
        self.max_display_rows.setRange(100, 10000)
        self.max_display_rows.setValue(1000)
        app_layout.addRow("Max Display Rows:", self.max_display_rows)
        
        self.auto_connect = QCheckBox("Auto-connect on startup")
        self.auto_connect.setChecked(True)
        app_layout.addRow("", self.auto_connect)
        
        app_group.setLayout(app_layout)
        layout.addWidget(app_group)
        
        # Database Settings Group
        db_group = QGroupBox("Database Settings")
        db_layout = QFormLayout()
        
        self.db_path = QLineEdit("data/rfid_readings.db")
        db_layout.addRow("Database Path:", self.db_path)
        
        self.auto_backup = QCheckBox("Auto backup database")
        db_layout.addRow("", self.auto_backup)
        
        db_group.setLayout(db_layout)
        layout.addWidget(db_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.btn_save = QPushButton("Save")
        self.btn_cancel = QPushButton("Cancel")
        self.btn_apply = QPushButton("Apply")
        
        self.btn_save.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_apply.clicked.connect(self.apply_settings)
        
        button_layout.addStretch()
        button_layout.addWidget(self.btn_save)
        button_layout.addWidget(self.btn_cancel)
        button_layout.addWidget(self.btn_apply)
        
        layout.addLayout(button_layout)
    
    def apply_settings(self):
        """Apply settings without closing"""
        QMessageBox.information(self, "Settings", "Settings applied successfully!")


class UHFReaderParametersDialog(QDialog):
    """Dialog for UHF Reader Parameters"""
    
    def __init__(self, channels=2, parent=None):
        super().__init__(parent)
        self.channels = channels
        self.setWindowTitle(f"UHF Reader Parameters - {channels} Channel")
        self.setMinimumSize(600, 500)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup dialog UI"""
        layout = QVBoxLayout(self)
        
        # Reader Configuration
        config_group = QGroupBox("Reader Configuration")
        config_layout = QFormLayout()
        
        self.power_level = QSpinBox()
        self.power_level.setRange(0, 30)
        self.power_level.setValue(26)
        self.power_level.setSuffix(" dBm")
        config_layout.addRow("Power Level:", self.power_level)
        
        self.frequency = QComboBox()
        self.frequency.addItems([
            "902-928 MHz (US/FCC)",
            "865-868 MHz (EU/ETSI)", 
            "920-925 MHz (CN/China)",
            "919-923 MHz (MY/Malaysia)",  # Added Malaysia
            "917-923.5 MHz (KR/Korea)",   # Added Korea (also works for Malaysia)
            "916.7-920.9 MHz (JP/Japan)"
        ])
        self.frequency.setCurrentIndex(3)  # Default to Malaysia
        config_layout.addRow("Frequency Band:", self.frequency)
        
        self.session = QComboBox()
        self.session.addItems(["Session 0", "Session 1", "Session 2", "Session 3"])
        config_layout.addRow("Session:", self.session)
        
        config_group.setLayout(config_layout)
        layout.addWidget(config_group)
        
        # Antenna Settings
        antenna_group = QGroupBox(f"Antenna Settings ({self.channels} Channels)")
        antenna_layout = QVBoxLayout()
        
        for i in range(1, self.channels + 1):
            antenna_check = QCheckBox(f"Enable Antenna {i}")
            antenna_check.setChecked(True)
            antenna_layout.addWidget(antenna_check)
        
        antenna_group.setLayout(antenna_layout)
        layout.addWidget(antenna_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.btn_save = QPushButton("Save")
        self.btn_cancel = QPushButton("Cancel")
        
        self.btn_save.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(self.btn_save)
        button_layout.addWidget(self.btn_cancel)
        
        layout.addLayout(button_layout)


class ReaderReadWriteDialog(QDialog):
    """Dialog for Reader Read/Write Function"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Reader Read/Write Function")
        self.setMinimumSize(600, 400)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup dialog UI"""
        layout = QVBoxLayout(self)
        
        # Tab Widget
        tab_widget = QTabWidget()
        
        # Read Tab
        read_tab = QWidget()
        read_layout = QVBoxLayout(read_tab)
        
        read_group = QGroupBox("Read Tag Data")
        read_form = QFormLayout()
        
        self.read_memory_bank = QComboBox()
        self.read_memory_bank.addItems(["EPC", "TID", "User", "Reserved"])
        read_form.addRow("Memory Bank:", self.read_memory_bank)
        
        self.read_start_addr = QSpinBox()
        self.read_start_addr.setRange(0, 255)
        read_form.addRow("Start Address:", self.read_start_addr)
        
        self.read_length = QSpinBox()
        self.read_length.setRange(1, 32)
        self.read_length.setValue(12)
        read_form.addRow("Length (words):", self.read_length)
        
        read_group.setLayout(read_form)
        read_layout.addWidget(read_group)
        
        btn_read = QPushButton("Read Tag")
        btn_read.clicked.connect(self.read_tag)
        read_layout.addWidget(btn_read)
        read_layout.addStretch()
        
        tab_widget.addTab(read_tab, "Read")
        
        # Write Tab
        write_tab = QWidget()
        write_layout = QVBoxLayout(write_tab)
        
        write_group = QGroupBox("Write Tag Data")
        write_form = QFormLayout()
        
        self.write_memory_bank = QComboBox()
        self.write_memory_bank.addItems(["EPC", "User", "Reserved"])
        write_form.addRow("Memory Bank:", self.write_memory_bank)
        
        self.write_start_addr = QSpinBox()
        self.write_start_addr.setRange(0, 255)
        write_form.addRow("Start Address:", self.write_start_addr)
        
        self.write_data = QLineEdit()
        self.write_data.setPlaceholderText("Enter hex data (e.g., 3008)")
        write_form.addRow("Data (hex):", self.write_data)
        
        write_group.setLayout(write_form)
        write_layout.addWidget(write_group)
        
        btn_write = QPushButton("Write Tag")
        btn_write.clicked.connect(self.write_tag)
        write_layout.addWidget(btn_write)
        write_layout.addStretch()
        
        tab_widget.addTab(write_tab, "Write")
        
        layout.addWidget(tab_widget)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        
        button_layout.addStretch()
        button_layout.addWidget(self.btn_close)
        
        layout.addLayout(button_layout)
    
    def read_tag(self):
        """Read tag data (placeholder)"""
        QMessageBox.information(self, "Read Tag", 
                              "Read function not yet implemented.\n"
                              "This feature requires hardware connection.")
    
    def write_tag(self):
        """Write tag data (placeholder)"""
        data = self.write_data.text()
        if not data:
            QMessageBox.warning(self, "Write Tag", "Please enter data to write!")
            return
        
        QMessageBox.information(self, "Write Tag", 
                              "Write function not yet implemented.\n"
                              "This feature requires hardware connection.")


class InstructionDialog(QDialog):
    """Dialog showing application instructions"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Instruction")
        self.setMinimumSize(700, 500)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup dialog UI"""
        layout = QVBoxLayout(self)
        
        instruction_text = """
        <h2>RFID Reader SDK - Instructions</h2>
        
        <h3>Getting Started</h3>
        <ol>
            <li>Select your connection type (Serial, USB, or MQTT)</li>
            <li>Enter the connection details</li>
            <li>Click "Connect" to establish connection</li>
            <li>Tags will appear in the inventory table automatically</li>
        </ol>
        
        <h3>Features</h3>
        <ul>
            <li><b>Filter Data:</b> Use the search box to filter tags by EPC</li>
            <li><b>Two Inventories:</b> Switch between RFID and 2.4G tabs</li>
            <li><b>Export:</b> File → Export to Excel/CSV/PDF</li>
            <li><b>Settings:</b> Configure reader parameters in Setting menu</li>
        </ul>
        
        <h3>Keyboard Shortcuts</h3>
        <ul>
            <li><b>Ctrl+S:</b> Save data</li>
            <li><b>Ctrl+C:</b> Copy selected data</li>
            <li><b>Alt+F4:</b> Exit application</li>
        </ul>
        
        <h3>Cumulative Display</h3>
        <p>The left panel shows:</p>
        <ul>
            <li><b>Total Counts:</b> Total number of tag reads</li>
            <li><b>Unique Tags:</b> Number of different tags detected</li>
            <li><b>Work Time:</b> Duration since reader started</li>
        </ul>
        """
        
        label = QLabel(instruction_text)
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        
        layout.addWidget(label)
        
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)


class GuidelineDialog(QDialog):
    """Dialog showing application guidelines"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Guideline")
        self.setMinimumSize(700, 500)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup dialog UI"""
        layout = QVBoxLayout(self)
        
        guideline_text = """
        <h2>RFID Reader SDK - Guidelines</h2>
        
        <h3>Best Practices</h3>
        <ul>
            <li>Always ensure stable network connection for MQTT mode</li>
            <li>Export data regularly to prevent data loss</li>
            <li>Use appropriate power levels for your environment</li>
            <li>Clean up old data periodically using database tools</li>
        </ul>
        
        <h3>Troubleshooting</h3>
        <ul>
            <li><b>Connection fails:</b> Check network settings and firewall</li>
            <li><b>No tags detected:</b> Verify reader power and antenna connections</li>
            <li><b>Slow performance:</b> Reduce refresh rate or max display rows</li>
            <li><b>Export fails:</b> Ensure write permissions and sufficient disk space</li>
        </ul>
        
        <h3>Performance Tips</h3>
        <ul>
            <li>Limit max display rows to 1000 for better performance</li>
            <li>Clear table view regularly if not needed</li>
            <li>Use filter to focus on specific tags</li>
            <li>Export large datasets to external files</li>
        </ul>
        
        <h3>Safety Warnings</h3>
        <ul>
            <li>Do not exceed recommended power levels</li>
            <li>Ensure proper grounding of equipment</li>
            <li>Keep antennas away from sensitive electronics</li>
            <li>Follow local RF regulations</li>
        </ul>
        """
        
        label = QLabel(guideline_text)
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        
        layout.addWidget(label)
        
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)


class ReaderConfigDialog(QDialog):
    """Dialog for Reader Configuration (Single/Multiple mode)"""
    
    def __init__(self, config, sdk_controller, parent=None):
        super().__init__(parent)
        self.config = config
        self.sdk_controller = sdk_controller
        self.setWindowTitle("Reader Configuration")
        self.setMinimumSize(450, 300)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup dialog UI"""
        layout = QVBoxLayout(self)
        
        # Description
        desc_label = QLabel(
            "<h3>Reader Mode Configuration</h3>"
            "<p>Select the reader operation mode based on your setup:</p>"
        )
        desc_label.setTextFormat(Qt.TextFormat.RichText)
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)
        
        # Reader Mode selection
        mode_group = QGroupBox("Reader Mode")
        mode_layout = QVBoxLayout()
        
        self.radio_single = QRadioButton("Single Reader Mode")
        self.radio_single.setToolTip("Optimized for one RFID reader")
        
        # Description for Single Reader Mode
        self.single_desc = QLabel("Use this mode when connecting one reader via any supported interface.")
        self.single_desc.setStyleSheet("color: #555; font-size: 11px; margin-left: 25px; margin-bottom: 10px;")
        self.single_desc.setWordWrap(True)
        
        self.radio_multiple = QRadioButton("Multiple Reader Mode")
        self.radio_multiple.setToolTip("Handle concurrent readers")
        
        # Description for Multiple Reader Mode
        self.multiple_desc = QLabel("Supports multiple readers concurrently through unique IDs or COM ports.")
        self.multiple_desc.setStyleSheet("color: #555; font-size: 11px; margin-left: 25px; margin-bottom: 10px;")
        self.multiple_desc.setWordWrap(True)
        
        # Set current mode
        if self.config.reader_mode == 'single':
            self.radio_single.setChecked(True)
        else:
            self.radio_multiple.setChecked(True)
        
        mode_layout.addWidget(self.radio_single)
        mode_layout.addWidget(self.single_desc)
        mode_layout.addSpacing(10)
        mode_layout.addWidget(self.radio_multiple)
        mode_layout.addWidget(self.multiple_desc)
        
        mode_group.setLayout(mode_layout)
        layout.addWidget(mode_group)
        
        layout.addStretch()
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_apply = QPushButton("Apply")
        btn_apply.clicked.connect(self.apply_settings)
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.close)
        
        btn_layout.addStretch()
        btn_layout.addWidget(btn_apply)
        btn_layout.addWidget(btn_close)
        
        layout.addLayout(btn_layout)
    
    def apply_settings(self):
        """Apply reader mode settings"""
        new_mode = 'single' if self.radio_single.isChecked() else 'multiple'
        old_mode = self.config.reader_mode
        
        if new_mode != old_mode:
            self.sdk_controller.set_reader_mode(new_mode)
            self.config.save()
            QMessageBox.information(
                self, 
                "Settings Applied", 
                f"Reader mode changed from <b>{old_mode}</b> to <b>{new_mode}</b>.\n\n"
                "The new mode is now active."
            )
        else:
            QMessageBox.information(
                self,
                "Settings",
                f"Reader mode is already set to <b>{new_mode}</b>."
            )


class NetworkSettingsDialog(QDialog):
    """Dialog for Network Settings - MQTT Publishing Configuration (v1.0.3)"""
    
    def __init__(self, parent, sdk_controller, config):
        super().__init__(parent)
        self.sdk_controller = sdk_controller
        self.config = config
        self.setWindowTitle("Network Settings - MQTT Publishing")
        self.setMinimumSize(550, 450)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup dialog UI"""
        layout = QVBoxLayout(self)
        
        # Description
        desc_label = QLabel(
            "<h3>📡 Network Layer Configuration</h3>"
            "<p><b>MQTT Publishing</b> allows the SDK to publish tag data to an MQTT broker "
            "for cloud/dashboard integration.</p>"
            "<p style='color: #666;'><i>Note: This is independent from hardware connections. "
            "Enable this to forward tag data to external systems.</i></p>"
        )
        desc_label.setTextFormat(Qt.TextFormat.RichText)
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)
        
        # Enable/Disable MQTT Publishing
        self.enable_mqtt = QCheckBox("✅ Enable MQTT Publishing")
        self.enable_mqtt.setChecked(self.sdk_controller.mqtt_publish_enabled)
        self.enable_mqtt.setStyleSheet("font-weight: bold; font-size: 12px; margin: 10px 0;")
        self.enable_mqtt.toggled.connect(self._on_mqtt_toggle)
        layout.addWidget(self.enable_mqtt)
        
        # MQTT Broker Settings
        broker_group = QGroupBox("MQTT Broker Configuration")
        broker_layout = QFormLayout()
        
        self.broker_host = QLineEdit()
        self.broker_host.setText(self.config.get('broker_host', '127.0.0.1'))
        self.broker_host.setPlaceholderText("127.0.0.1 or mqtt.example.com")
        broker_layout.addRow("Broker Host:", self.broker_host)
        
        self.broker_port = QSpinBox()
        self.broker_port.setRange(1, 65535)
        self.broker_port.setValue(self.config.get('broker_port', 1883))
        broker_layout.addRow("Broker Port:", self.broker_port)
        
        self.publish_topic = QLineEdit()
        self.publish_topic.setText(self.config.get('mqtt_publish_topic', 'rfid/data/tags'))
        self.publish_topic.setPlaceholderText("rfid/data/tags")
        broker_layout.addRow("Publish Topic:", self.publish_topic)
        
        broker_group.setLayout(broker_layout)
        layout.addWidget(broker_group)
        
        # Authentication Settings
        auth_group = QGroupBox("Authentication (Optional)")
        auth_layout = QFormLayout()
        
        self.username = QLineEdit()
        self.username.setText(self.config.get('username', ''))
        self.username.setPlaceholderText("Leave blank if not required")
        auth_layout.addRow("Username:", self.username)
        
        self.password = QLineEdit()
        self.password.setText(self.config.get('password', ''))
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText("Leave blank if not required")
        auth_layout.addRow("Password:", self.password)
        
        auth_group.setLayout(auth_layout)
        layout.addWidget(auth_group)
        
        # Connection Test
        test_layout = QHBoxLayout()
        self.btn_test = QPushButton("🔍 Test Connection")
        self.btn_test.clicked.connect(self._test_connection)
        self.connection_status = QLabel("⚫ Not Connected")
        self.connection_status.setStyleSheet("padding: 5px; background: #f0f0f0; border-radius: 3px;")
        test_layout.addWidget(self.btn_test)
        test_layout.addWidget(self.connection_status)
        test_layout.addStretch()
        layout.addLayout(test_layout)
        
        layout.addStretch()
        
        # Buttons
        button_layout = QHBoxLayout()
        btn_apply = QPushButton("Apply")
        btn_apply.clicked.connect(self._apply_settings)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("Save & Close")
        btn_save.clicked.connect(self._save_and_close)
        
        button_layout.addStretch()
        button_layout.addWidget(btn_apply)
        button_layout.addWidget(btn_cancel)
        button_layout.addWidget(btn_save)
        
        layout.addLayout(button_layout)
        
        # Set initial state
        self._update_fields_state()
    
    def _on_mqtt_toggle(self, checked):
        """Handle MQTT enable/disable toggle"""
        self._update_fields_state()
    
    def _update_fields_state(self):
        """Enable/disable fields based on MQTT enabled state"""
        enabled = self.enable_mqtt.isChecked()
        self.broker_host.setEnabled(enabled)
        self.broker_port.setEnabled(enabled)
        self.publish_topic.setEnabled(enabled)
        self.username.setEnabled(enabled)
        self.password.setEnabled(enabled)
        self.btn_test.setEnabled(enabled)
    
    def _test_connection(self):
        """Test MQTT broker connection"""
        broker_host = self.broker_host.text().strip()
        broker_port = self.broker_port.value()
        
        if not broker_host:
            QMessageBox.warning(self, "Invalid Input", "Please enter a broker host.")
            return
        
        self.connection_status.setText("🔄 Testing...")
        self.connection_status.setStyleSheet("padding: 5px; background: #FFF9C4; border-radius: 3px;")
        QApplication.processEvents()
        
        # Test connection using SDK controller's MQTT client
        try:
            from mqtt_client import RFIDMQTTClient
            test_client = RFIDMQTTClient(
                broker_host=broker_host,
                broker_port=broker_port,
                client_id='test_client',
                keepalive=10,
                username=self.username.text() if self.username.text() else None,
                password=self.password.text() if self.password.text() else None
            )
            test_client.setup()
            success = test_client.connect()
            
            if success:
                # Wait briefly for connection
                import time
                time.sleep(0.5)
                test_client.disconnect()
                
                self.connection_status.setText("✅ Connected")
                self.connection_status.setStyleSheet("padding: 5px; background: #C8E6C9; border-radius: 3px;")
                QMessageBox.information(
                    self,
                    "Connection Successful",
                    f"Successfully connected to MQTT broker at {broker_host}:{broker_port}"
                )
            else:
                self.connection_status.setText("❌ Failed")
                self.connection_status.setStyleSheet("padding: 5px; background: #FFCDD2; border-radius: 3px;")
                QMessageBox.warning(
                    self,
                    "Connection Failed",
                    f"Could not connect to MQTT broker at {broker_host}:{broker_port}\n\n"
                    "Please check:\n"
                    "  • Broker is running\n"
                    "  • Host and port are correct\n"
                    "  • Network firewall allows connection\n"
                    "  • Authentication credentials (if required)"
                )
        except Exception as e:
            self.connection_status.setText("❌ Error")
            self.connection_status.setStyleSheet("padding: 5px; background: #FFCDD2; border-radius: 3px;")
            QMessageBox.critical(
                self,
                "Connection Error",
                f"Error testing connection:\n\n{str(e)}"
            )
    
    def _apply_settings(self):
        """Apply settings without closing"""
        # Update configuration
        self.config.set('mqtt_publish_enabled', self.enable_mqtt.isChecked())
        self.config.set('mqtt_publish_topic', self.publish_topic.text())
        self.config.set('broker_host', self.broker_host.text())
        self.config.set('broker_port', self.broker_port.value())
        self.config.set('username', self.username.text())
        self.config.set('password', self.password.text())
        
        # Apply to SDK controller
        if self.enable_mqtt.isChecked():
            broker_config = {
                'host': self.broker_host.text(),
                'port': self.broker_port.value(),
                'username': self.username.text() if self.username.text() else None,
                'password': self.password.text() if self.password.text() else None
            }
            self.sdk_controller.enable_mqtt_publish(True, broker_config)
            
            QMessageBox.information(
                self,
                "Settings Applied",
                "✅ MQTT publishing enabled!\n\n"
                f"Broker: {self.broker_host.text()}:{self.broker_port.value()}\n"
                f"Topic: {self.publish_topic.text()}\n\n"
                "Tag data will now be published to the MQTT broker."
            )
        else:
            self.sdk_controller.enable_mqtt_publish(False)
            
            QMessageBox.information(
                self,
                "Settings Applied",
                "⚫ MQTT publishing disabled.\n\n"
                "Tag data will only be stored locally."
            )
    
    def _save_and_close(self):
        """Save settings and close dialog"""
        self._apply_settings()
        self.config.save()
        self.accept()
