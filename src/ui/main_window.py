"""
Main Window - Complete RFID Reader GUI
Full-featured application with menu bar, tabs, filters, and all requested functionality
"""

import sys
import os
from datetime import datetime
import time
from PyQt6.QtWidgets import (QMainWindow, QTableWidgetItem, QMessageBox, 
                              QFileDialog, QHeaderView, QApplication)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QClipboard, QAction
from .ui_main_window import Ui_MainWindow
from .settings_dialogs import (GeneralSettingsDialog, UHFReaderParametersDialog,
                               ReaderReadWriteDialog, InstructionDialog, GuidelineDialog,
                               ReaderConfigDialog)
from utils.export_utils import ExportUtils
from utils.cleanup_manager import AutoCleanupManager
from utils.logger import Logger, LogLevel
from decoder import TagData


class MainWindow(QMainWindow):
    """Main application window with complete UI"""
    
    def __init__(self, config, sdk_controller, database):
        """
        Initialize main window
        
        Args:
            config: Configuration object
            sdk_controller: SDK Controller instance
            database: Database handler instance
        """
        super().__init__()
        
        # Setup UI from designer file
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        
        # Store references
        self.config = config
        self.sdk_controller = sdk_controller
        self.database = database
        
        # Initialize logger (QApplication must exist before this)
        try:
            self.logger = Logger()
            # Connect logger to SDK controller
            self.sdk_controller.logger = self.logger
        except Exception as e:
            print(f"[Warning] Logger initialization failed: {e}")
            self.logger = None
        
        # Initialize cleanup manager
        self.cleanup_manager = AutoCleanupManager()
        
        # State variables
        self.is_connected = False
        self.is_reading = False
        self.max_rows = 1000
        self.start_time = None
        self.work_time_seconds = 0
        
        # Cached counts to avoid excessive DB queries
        self._cached_total_count = 0
        self._cached_unique_count = 0
        
        # Tag queues for batch processing (anti-freeze mechanism)
        self._pending_rfid_tags = []
        self._pending_24g_tags = []
        
        # Setup components
        self._setup_window_properties()
        self._setup_status_bar()
        self._setup_tables()
        self._connect_signals()
        self._setup_timers()
        self._add_custom_widgets()
        self._connect_sdk_signals()
        
        # Auto-connect if configured
        if self.config.get('auto_connect', True):
            QTimer.singleShot(1000, self._auto_connect)
    
    def _setup_window_properties(self):
        """Configure window properties and styling"""
        # Set window properties
        self.setWindowTitle(self.config.window_title)
        
        # Light theme styling
        self.setStyleSheet("""
            QMainWindow {
                background: #f5f5f7;
            }
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ddd;
                border-radius: 6px;
                margin-top: 8px;
                padding: 10px;
                background: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
                color: #333;
            }
            QPushButton {
                background: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
                min-width: 80px;
            }
            QPushButton:hover {
                background: #43a047;
            }
            QPushButton:pressed {
                background: #388e3c;
            }
            QPushButton:disabled {
                background: #bdbdbd;
            }
            QTableWidget {
                background: white;
                alternate-background-color: #fafafa;
                gridline-color: #e0e0e0;
                selection-background-color: #b3d9ff;
            }
            QTableWidget::item {
                padding: 5px;
            }
            QLineEdit {
                padding: 5px;
                border: 1px solid #ddd;
                border-radius: 3px;
            }
            QLineEdit:focus {
                border: 1px solid #4CAF50;
            }
        """)
        
        # Set initial connection values (these will be hidden/removed)
        if hasattr(self.ui, 'mqttHostInput'):
            self.ui.mqttHostInput.setText(self.config.broker_host)
        if hasattr(self.ui, 'mqttPortInput'):
            self.ui.mqttPortInput.setText(str(self.config.broker_port))
        
        # Add TCP/IP UI elements dynamically
        self._setup_tcp_ui()
        
        # Hide MQTT controls from connection group (will be moved to Network Settings)
        self._reorganize_connection_panel()
    
    def _setup_tcp_ui(self):
        """Setup TCP/IP UI elements dynamically (v1.0.3)"""
        from PyQt6.QtWidgets import QRadioButton, QLineEdit, QHBoxLayout, QLabel
        
        try:
            # Create TCP/IP radio button
            self.ui.radioTCP = QRadioButton("TCP/IP Connection", self.ui.connectionGroup)
            
            # Add after USB radio button
            self.ui.verticalLayout_connection.insertWidget(2, self.ui.radioTCP)
            
            # Create IP address input layout
            tcp_layout = QHBoxLayout()
            
            # IP Address
            ip_label = QLabel("IP:", self.ui.connectionGroup)
            self.ui.tcpIPInput = QLineEdit(self.ui.connectionGroup)
            self.ui.tcpIPInput.setPlaceholderText("192.168.0.100")
            self.ui.tcpIPInput.setText(self.config.get('tcp_ip_address', '192.168.0.100'))
            self.ui.tcpIPInput.setMinimumWidth(120)
            
            # Port
            port_label = QLabel("Port:", self.ui.connectionGroup)
            self.ui.tcpPortInput = QLineEdit(self.ui.connectionGroup)
            self.ui.tcpPortInput.setPlaceholderText("5084")
            self.ui.tcpPortInput.setText(str(self.config.get('tcp_port', 5084)))
            self.ui.tcpPortInput.setMaximumWidth(60)
            
            tcp_layout.addWidget(ip_label)
            tcp_layout.addWidget(self.ui.tcpIPInput)
            tcp_layout.addWidget(port_label)
            tcp_layout.addWidget(self.ui.tcpPortInput)
            
            self.ui.verticalLayout_connection.insertLayout(3, tcp_layout)
            
            # Connect radio button toggle to enable/disable inputs
            self.ui.radioTCP.toggled.connect(self._on_tcp_radio_toggled)
            
            # Set initial state
            hardware_source = self.config.get('hardware_source', 'serial')
            if hardware_source == 'tcp':
                self.ui.radioTCP.setChecked(True)
            
            print("[Debug] TCP/IP UI elements added successfully")
            
        except Exception as e:
            print(f"[Error] Failed to setup TCP/IP UI: {e}")
            import traceback
            traceback.print_exc()
    
    def _reorganize_connection_panel(self):
        """Hide MQTT controls from hardware connection panel (v1.0.3)"""
        try:
            # Remove MQTT radio button and inputs from connection panel
            # MQTT is now network layer only - accessible via Settings menu
            if hasattr(self.ui, 'radioMQTT'):
                self.ui.radioMQTT.setVisible(False)
            if hasattr(self.ui, 'mqttHostInput'):
                self.ui.mqttHostInput.setVisible(False)
            if hasattr(self.ui, 'mqttPortInput'):
                self.ui.mqttPortInput.setVisible(False)
            
            # Update connection group title
            self.ui.connectionGroup.setTitle("Hardware Connection")
            
            print("[Debug] Connection panel reorganized - MQTT moved to network settings")
            
        except Exception as e:
            print(f"[Warning] Could not reorganize connection panel: {e}")
    
    def _on_tcp_radio_toggled(self, checked: bool):
        """Enable/disable TCP/IP inputs when radio button is toggled"""
        if hasattr(self.ui, 'tcpIPInput'):
            self.ui.tcpIPInput.setEnabled(checked)
        if hasattr(self.ui, 'tcpPortInput'):
            self.ui.tcpPortInput.setEnabled(checked)
    
    def _setup_status_bar(self):
        """Setup permanent status bar widgets"""
        from PyQt6.QtWidgets import QLabel
        
        # Create permanent connection status label
        self.status_bar_label = QLabel("⚫ Disconnected")
        self.status_bar_label.setStyleSheet("""
            QLabel {
                color: #666;
                font-weight: bold;
                padding: 2px 10px;
                background: #f0f0f0;
                border-radius: 3px;
                margin: 2px;
            }
        """)
        
        # Add to status bar (permanent widget on the right)
        self.ui.statusbar.addPermanentWidget(self.status_bar_label)
        
        print("[Debug] Status bar connection indicator added")
    
    def _update_status_bar_connection(self, connected: bool, conn_type: str = None, details: str = None):
        """
        Update persistent status bar connection indicator
        
        Args:
            connected: Connection state
            conn_type: 'mqtt', 'serial', 'usb'
            details: Additional info (e.g., port name, host:port)
        """
        if connected and conn_type:
            # Connection type icons and colors
            icons = {
                'mqtt': '🌐',
                'serial': '🔌',
                'usb': '🔗',
                'tcp': '🌐'
            }
            colors = {
                'mqtt': '#4CAF50',
                'serial': '#2196F3',
                'usb': '#FF9800',
                'tcp': '#9C27B0'
            }
            
            icon = icons.get(conn_type.lower(), '●')
            color = colors.get(conn_type.lower(), '#4CAF50')
            
            # Format display text
            if details:
                text = f"{icon} Connected: {conn_type.upper()} ({details})"
            else:
                text = f"{icon} Connected: {conn_type.upper()}"
            
            self.status_bar_label.setText(text)
            self.status_bar_label.setStyleSheet(f"""
                QLabel {{
                    color: white;
                    font-weight: bold;
                    padding: 2px 10px;
                    background: {color};
                    border-radius: 3px;
                    margin: 2px;
                }}
            """)
        else:
            # Disconnected state
            self.status_bar_label.setText("⚫ Disconnected")
            self.status_bar_label.setStyleSheet("""
                QLabel {
                    color: #666;
                    font-weight: bold;
                    padding: 2px 10px;
                    background: #f0f0f0;
                    border-radius: 3px;
                    margin: 2px;
                }
            """)
    
    def _setup_tables(self):
        """Configure both table widgets"""
        for table in [self.ui.tableRFID, self.ui.table24G]:
            # Configure table appearance
            table.setEditTriggers(table.EditTrigger.NoEditTriggers)
            table.setSelectionBehavior(table.SelectionBehavior.SelectRows)
            table.setSelectionMode(table.SelectionMode.ExtendedSelection)
            
            # Resize columns
            header = table.horizontalHeader()
            header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)  # Timestamp
            header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)  # EPC
            header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)  # RSSI
            header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)  # Device ID
            header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)  # Antenna ID
            header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)  # Tag Type
            header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)  # Count
    
    def _connect_signals(self):
        """Connect all signals and slots"""
        # Connection button
        self.ui.btnConnect.clicked.connect(self._toggle_connection)
        
        # Filter search
        self.ui.filterSearchInput.textChanged.connect(self._filter_table)
        
        # Menu actions - File
        self.ui.actionSaveData.triggered.connect(self._save_data)
        
        # Create nested Export As submenu
        self._setup_export_menu()
        
        self.ui.actionExit.triggered.connect(self.close)
        
        # Menu actions - Edit
        self.ui.actionCopy.triggered.connect(self._copy_data)
        self.ui.actionPaste.triggered.connect(self._paste_data)
        self.ui.actionClearTable.triggered.connect(self._clear_current_table)
        
        # Menu actions - Settings
        self.ui.actionGeneralSettings.triggered.connect(self._show_general_settings)
        
        # Add Network Settings menu item (v1.0.3 - MQTT publishing)
        if hasattr(self.ui, 'menuSetting'):
            action_network_settings = QAction("Network Settings (MQTT Publishing)", self)
            action_network_settings.triggered.connect(self._show_network_settings)
            actions = self.ui.menuSetting.actions()
            if len(actions) > 0:
                self.ui.menuSetting.insertAction(actions[0], action_network_settings)
                self.ui.menuSetting.insertSeparator(actions[0])
            else:
                self.ui.menuSetting.addAction(action_network_settings)
        
        # Add Reader Configuration menu item if not exists
        if hasattr(self.ui, 'menuSetting'):
            # Find the Settings menu and add Reader Configuration action
            action_reader_config = QAction("Reader Configuration", self)
            action_reader_config.triggered.connect(self._show_reader_config)
            # Insert after General Settings
            actions = self.ui.menuSetting.actions()
            if len(actions) > 2:
                self.ui.menuSetting.insertAction(actions[2], action_reader_config)
            else:
                self.ui.menuSetting.addAction(action_reader_config)
        
        self.ui.action2Channel.triggered.connect(lambda: self._show_uhf_settings(2))
        self.ui.action4Channel.triggered.connect(lambda: self._show_uhf_settings(4))
        self.ui.action8Channel.triggered.connect(lambda: self._show_uhf_settings(8))
        self.ui.action16Channel.triggered.connect(lambda: self._show_uhf_settings(16))
        self.ui.actionReaderReadWrite.triggered.connect(self._show_reader_rw)
        
        # Menu actions - Help
        self.ui.actionInstruction.triggered.connect(self._show_instruction)
        self.ui.actionGuideline.triggered.connect(self._show_guideline)
        
        # Menu actions - About
        self.ui.actionAbout.triggered.connect(self._show_about)
        
        # Keyboard shortcuts
        self._setup_keyboard_shortcuts()
    
    def _setup_timers(self):
        """Setup periodic timers"""
        # UI update timer (process queued tags)
        self.ui_update_timer = QTimer()
        self.ui_update_timer.timeout.connect(self._process_pending_tags)
        self.ui_update_timer.start(100)  # Every 100ms
        self.cleanup_manager.register(self.ui_update_timer, "stop")
        
        # Status update timer (counts, work time)
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self._update_status)
        self.status_timer.start(2000)  # Every 2 seconds
        self.cleanup_manager.register(self.status_timer, "stop")
        
        # Work time timer
        self.work_time_timer = QTimer()
        self.work_time_timer.timeout.connect(self._update_work_time)
        self.cleanup_manager.register(self.work_time_timer, "stop")
    
    def _setup_keyboard_shortcuts(self):
        """Setup all keyboard shortcuts"""
        # File menu shortcuts
        self.ui.actionSaveData.setShortcut("Ctrl+S")
        self.ui.actionExit.setShortcut("Ctrl+Q")
        
        # Edit menu shortcuts
        self.ui.actionCopy.setShortcut("Ctrl+C")
        self.ui.actionPaste.setShortcut("Ctrl+V")
        
        # Export shortcut (Ctrl+E)
        action_export = QAction("Export As...", self)
        action_export.setShortcut("Ctrl+E")
        action_export.triggered.connect(self._show_export_menu)
        self.addAction(action_export)
        
        # Start Read shortcut (Ctrl+R)
        self.action_start_read = QAction("Start Read", self)
        self.action_start_read.setShortcut("Ctrl+R")
        self.action_start_read.triggered.connect(self._start_reading)
        self.addAction(self.action_start_read)
        
        # Stop Read shortcut (Ctrl+T)
        self.action_stop_read = QAction("Stop Read", self)
        self.action_stop_read.setShortcut("Ctrl+T")
        self.action_stop_read.triggered.connect(self._stop_reading)
        self.addAction(self.action_stop_read)
        
        # Save Log shortcut (Ctrl+L)
        self.action_save_log = QAction("Save Log", self)
        self.action_save_log.setShortcut("Ctrl+L")
        self.action_save_log.triggered.connect(self._save_log)
        self.addAction(self.action_save_log)
    
    def _setup_export_menu(self):
        """Create nested Export As submenu in File menu"""
        from PyQt6.QtWidgets import QMenu
        
        # Find File menu
        if not hasattr(self.ui, 'menuFile'):
            return
        
        # Check if Export As menu already exists
        for action in self.ui.menuFile.actions():
            if action.text() == "Export As":
                return  # Already exists
        
        # Create Export As submenu
        export_menu = QMenu("Export As", self)
        export_menu.setToolTip("Export current inventory table to file")
        
        # Add export format actions
        action_csv = QAction("CSV (.csv)", self)
        action_csv.setToolTip("Export to Comma-Separated Values format")
        action_csv.triggered.connect(self._export_csv)
        export_menu.addAction(action_csv)
        
        action_excel = QAction("Excel (.xlsx)", self)
        action_excel.setToolTip("Export to Microsoft Excel format")
        action_excel.triggered.connect(self._export_excel)
        export_menu.addAction(action_excel)
        
        action_pdf = QAction("PDF (.pdf)", self)
        action_pdf.setToolTip("Export to PDF document format")
        action_pdf.triggered.connect(self._export_pdf)
        export_menu.addAction(action_pdf)
        
        # Add submenu to File menu (before Exit action)
        exit_action = None
        for action in self.ui.menuFile.actions():
            if action.text() == "Exit" or "exit" in action.text().lower():
                exit_action = action
                break
        
        if exit_action:
            # Insert before Exit action
            self.ui.menuFile.insertMenu(exit_action, export_menu)
            # Add separator before Exit
            separator = self.ui.menuFile.insertSeparator(exit_action)
        else:
            # Add at end
            self.ui.menuFile.addMenu(export_menu)
    
    def _show_export_menu(self):
        """Show export format selection (triggered by Ctrl+E)"""
        from PyQt6.QtWidgets import QMenu
        menu = QMenu(self)
        menu.addAction("CSV (.csv)", self._export_csv)
        menu.addAction("Excel (.xlsx)", self._export_excel)
        menu.addAction("PDF (.pdf)", self._export_pdf)
        menu.exec(self.mapToGlobal(self.rect().center()))
    
    def _add_custom_widgets(self):
        """Add custom widgets (Read controls, Error log)"""
        try:
            from .custom_widgets import ReadControlWidget, ErrorLogPanel
            from PyQt6.QtWidgets import QVBoxLayout, QHBoxLayout, QWidget, QSplitter
            from PyQt6.QtCore import Qt
            
            # Read control widget (add to left panel under cumulative display)
            self.read_control = ReadControlWidget(self)
            self.read_control.start_clicked.connect(self._start_reading)
            self.read_control.stop_clicked.connect(self._stop_reading)
            
            # Add to left panel's vertical layout (after cumulative group)
            if hasattr(self.ui, 'verticalLayout_left'):
                # Insert after cumulative group box
                self.ui.verticalLayout_left.insertWidget(3, self.read_control)
            else:
                print("[Warning] Could not find left panel layout")
            
            # Error log panel (full width at bottom)
            self.error_log = ErrorLogPanel(self)
            self.error_log.clear_clicked.connect(self._on_error_log_cleared)
            self.error_log.save_clicked.connect(self._save_log)
            
            # Completely restructure layout for full-width error log
            central_widget = self.centralWidget()
            if central_widget:
                # Get the existing layout and widgets
                old_layout = central_widget.layout()  # horizontalLayout_main
                left_panel = self.ui.leftPanel
                tab_widget = self.ui.tabWidget
                
                if old_layout:
                    # Remove widgets from old layout
                    old_layout.removeWidget(left_panel)
                    old_layout.removeWidget(tab_widget)
                    
                    # Delete old layout and create new vertical layout
                    QWidget().setLayout(old_layout)  # Take ownership to delete
                    
                    # Create new main vertical layout
                    main_v_layout = QVBoxLayout(central_widget)
                    main_v_layout.setContentsMargins(0, 0, 0, 0)
                    main_v_layout.setSpacing(0)
                    
                    # Create horizontal splitter for left panel + tabs
                    splitter = QSplitter(Qt.Orientation.Horizontal)
                    splitter.setHandleWidth(3)
                    splitter.setChildrenCollapsible(False)
                    
                    # Style the splitter handle
                    splitter.setStyleSheet("""
                        QSplitter::handle {
                            background: #ccc;
                        }
                        QSplitter::handle:hover {
                            background: #999;
                        }
                    """)
                    
                    # Remove size constraints from left panel to allow resizing
                    left_panel.setMinimumWidth(200)
                    left_panel.setMaximumWidth(16777215)
                    
                    # Add left panel and tab widget to splitter
                    splitter.addWidget(left_panel)
                    splitter.addWidget(tab_widget)
                    
                    # Set initial sizes (left panel: 280px, right: rest)
                    splitter.setSizes([280, 1000])
                    
                    # Add splitter and error log to main vertical layout
                    main_v_layout.addWidget(splitter)  # Top: splitter (expands)
                    main_v_layout.addWidget(self.error_log)  # Bottom: error log (fixed height)
                    
                    print("[Debug] Full-width error log layout created successfully")
                else:
                    print("[Warning] No layout found")
            
            # Connect logger callback to error log
            if self.logger:
                try:
                    self.logger.add_gui_callback(self.error_log.add_message)
                    print("[Debug] Logger callback connected to error log")
                except Exception as e:
                    print(f"[Warning] Could not connect logger callback: {e}")
            
        except Exception as e:
            print(f"[Error] Failed to add custom widgets: {e}")
            import traceback
            traceback.print_exc()
    
    def _connect_sdk_signals(self):
        """Connect SDK controller signals"""
        self.sdk_controller.tag_received.connect(self._on_tag_received)
        self.sdk_controller.connection_status_changed.connect(self._on_connection_changed)
        self.sdk_controller.reading_status_changed.connect(self._on_reading_changed)
        self.sdk_controller.error_occurred.connect(self._on_sdk_error)
    
    # ========== CONNECTION METHODS ==========
    
    def _auto_connect(self):
        """Auto-connect on startup based on hardware_source config"""
        # v1.0.3: MQTT is network layer only, not hardware connection
        # Auto-connect disabled - user must manually connect
        pass
    
    def _toggle_connection(self):
        """Toggle connection based on selected type (v1.0.3 updated)"""
        if self.is_connected:
            self._disconnect()
        else:
            if self.ui.radioSerial.isChecked():
                self._connect_serial()
            elif self.ui.radioUSB.isChecked():
                self._connect_usb()
            elif hasattr(self.ui, 'radioTCP') and self.ui.radioTCP.isChecked():
                self._connect_tcp()
    
    def _connect_mqtt(self):
        """Connect to MQTT broker"""
        host = self.ui.mqttHostInput.text()
        try:
            port = int(self.ui.mqttPortInput.text())
        except ValueError:
            QMessageBox.warning(self, "Invalid Port", "Please enter a valid port number")
            return
        
        # Use SDK controller for connection
        success = self.sdk_controller.connect_mqtt(host, port, self.config.topics)
        
        if success:
            self.is_connected = True
            self.start_time = time.time()
            self.work_time_timer.start(1000)  # Update every second
            
            self.ui.btnConnect.setText("Disconnect")
            self.ui.btnConnect.setStyleSheet("QPushButton { background: #f44336; }")
            self.ui.mqttHostInput.setEnabled(False)
            self.ui.mqttPortInput.setEnabled(False)
            self.ui.statusbar.showMessage("Connected to MQTT broker", 3000)
            
            # Update persistent status bar
            self._update_status_bar_connection(True, 'mqtt', f"{host}:{port}")
            
            # Auto-start reading if configured
            if self.config.reading_active:
                self._start_reading()
        else:
            QMessageBox.critical(self, "Connection Failed", 
                               "Failed to connect to MQTT broker.\nCheck host, port, and network settings.")
    
    def _connect_serial(self):
        """Connect via Serial COM port (Hardware Middleware Mode)"""
        from PyQt6.QtWidgets import QInputDialog, QMessageBox
        
        # Get available COM ports
        try:
            import serial.tools.list_ports
            ports = [p.device for p in serial.tools.list_ports.comports()]
        except:
            ports = []
        
        if not ports:
            QMessageBox.warning(self, "No Ports Found", 
                              "No Serial COM ports detected.\n"
                              "Please connect your RFID reader via USB-Serial adapter.")
            return
        
        # Let user select port
        port, ok = QInputDialog.getItem(self, "Select COM Port", 
                                       "Available COM ports:", ports, 0, False)
        if not ok:
            return
        
        # Get baud rate from config or user
        baudrate = self.config.get('serial_baudrate', 115200)
        
        # Connect via SDK controller
        success = self.sdk_controller.connect_serial(port, baudrate)
        
        if success:
            self.is_connected = True
            self.start_time = time.time()
            self.work_time_timer.start(1000)
            
            self.ui.btnConnect.setText("Disconnect")
            self.ui.btnConnect.setStyleSheet("QPushButton { background: #f44336; }")
            self.ui.statusbar.showMessage(f"Connected to Serial port {port}", 3000)
            
            # Update persistent status bar
            self._update_status_bar_connection(True, 'serial', port)
            
            # Auto-start reading
            if self.config.reading_active:
                self._start_reading()
        else:
            QMessageBox.critical(self, "Connection Failed", 
                               f"Failed to connect to Serial port {port}.\n"
                               "Check connection and permissions.")
    
    def _connect_usb(self):
        """Connect via USB device (Hardware Middleware Mode)"""
        from PyQt6.QtWidgets import QMessageBox
        
        # Get USB vendor/product IDs from config
        vendor_id = self.config.get('usb_vendor_id', None)
        product_id = self.config.get('usb_product_id', None)
        
        # Connect via SDK controller
        success = self.sdk_controller.connect_usb(vendor_id, product_id)
        
        if success:
            self.is_connected = True
            self.start_time = time.time()
            self.work_time_timer.start(1000)
            
            self.ui.btnConnect.setText("Disconnect")
            self.ui.btnConnect.setStyleSheet("QPushButton { background: #f44336; }")
            self.ui.statusbar.showMessage("Connected to USB device", 3000)
            
            # Update persistent status bar
            vid_str = f"VID:{hex(vendor_id)}" if vendor_id else "any"
            pid_str = f"PID:{hex(product_id)}" if product_id else "any"
            self._update_status_bar_connection(True, 'usb', f"{vid_str}/{pid_str}")
            
            # Auto-start reading
            if self.config.reading_active:
                self._start_reading()
        else:
            QMessageBox.critical(self, "Connection Failed", 
                               "Failed to connect to USB device.\n"
                               "Check device connection and driver installation.\n\n"
                               f"Looking for: VID={hex(vendor_id) if vendor_id else 'any'}, "
                               f"PID={hex(product_id) if product_id else 'any'}")
    
    def _connect_tcp(self):
        """Connect via TCP/IP (Hardware Middleware Mode) - v1.0.3"""
        from PyQt6.QtWidgets import QMessageBox
        
        # Get IP and port from inputs
        ip_address = self.ui.tcpIPInput.text().strip()
        port_text = self.ui.tcpPortInput.text().strip()
        
        # Validate inputs
        if not ip_address:
            QMessageBox.warning(self, "Invalid Input", "Please enter an IP address.")
            return
        
        try:
            port = int(port_text)
            if port < 1 or port > 65535:
                raise ValueError("Port out of range")
        except ValueError:
            QMessageBox.warning(self, "Invalid Port", "Please enter a valid port number (1-65535).")
            return
        
        # Connect via SDK controller with SEUIC JSON protocol (SeUIC UF3-S uses JSON/ASCII, not R2000 binary)
        success = self.sdk_controller.connect_tcp(ip_address, port, protocol='seuic')
        
        if success:
            self.is_connected = True
            self.start_time = time.time()
            self.work_time_timer.start(1000)
            
            self.ui.btnConnect.setText("Disconnect")
            self.ui.btnConnect.setStyleSheet("QPushButton { background: #f44336; }")
            self.ui.tcpIPInput.setEnabled(False)
            self.ui.tcpPortInput.setEnabled(False)
            self.ui.statusbar.showMessage(f"Connected to TCP/IP {ip_address}:{port}", 3000)
            
            # Update persistent status bar
            self._update_status_bar_connection(True, 'tcp', f"{ip_address}:{port}")
            
            # Auto-start reading
            if self.config.reading_active:
                self._start_reading()
        else:
            QMessageBox.critical(self, "Connection Failed", 
                               f"Failed to connect to reader at {ip_address}:{port}.\n\n"
                               "Please check:\n"
                               "  • Reader is powered on\n"
                               "  • IP address and port are correct\n"
                               "  • Reader and PC are on same network\n"
                               "  • Firewall allows connection")
    
    def _disconnect(self):
        """Disconnect from current connection"""
        # Use SDK controller for disconnection
        self.sdk_controller.disconnect()
        
        self.is_connected = False
        self.work_time_timer.stop()
        
        self.ui.btnConnect.setText("Connect")
        self.ui.btnConnect.setStyleSheet("")  # Reset to default style
        
        # Re-enable connection inputs based on current selection
        if hasattr(self.ui, 'mqttHostInput'):
            self.ui.mqttHostInput.setEnabled(True)
        if hasattr(self.ui, 'mqttPortInput'):
            self.ui.mqttPortInput.setEnabled(True)
        if hasattr(self.ui, 'tcpIPInput'):
            self.ui.tcpIPInput.setEnabled(True)
        if hasattr(self.ui, 'tcpPortInput'):
            self.ui.tcpPortInput.setEnabled(True)
        
        self.ui.statusbar.showMessage("Disconnected", 3000)
        
        # Update persistent status bar
        self._update_status_bar_connection(False)
    
    # ========== READ CONTROL METHODS ==========
    
    def _start_reading(self):
        """Start reading tag data"""
        if self.sdk_controller.start_reading():
            self.read_control.set_reading_state(True)
            if self.logger:
                self.logger.success_gui("Reading started")
            self.ui.statusbar.showMessage("Reading started", 2000)
    
    def _stop_reading(self):
        """Stop reading tag data"""
        if self.sdk_controller.stop_reading():
            self.read_control.set_reading_state(False)
            if self.logger:
                self.logger.info_gui("Reading stopped")
            self.ui.statusbar.showMessage("Reading stopped", 2000)
    
    def _on_reading_changed(self, is_reading: bool):
        """Handle reading status change from SDK"""
        self.is_reading = is_reading
        self.read_control.set_reading_state(is_reading)
    
    def _on_connection_changed(self, connected: bool, conn_type: str):
        """Handle connection status change from SDK"""
        self.is_connected = connected
        if self.logger:
            if connected:
                self.logger.success_gui(f"Connected via {conn_type.upper()}")
            else:
                self.logger.info_gui(f"Disconnected from {conn_type}")
    
    def _on_sdk_error(self, error_type: str, error_msg: str):
        """Handle SDK errors"""
        if self.logger:
            self.logger.error_gui(f"{error_type}: {error_msg}")
    
    def _on_error_log_cleared(self):
        """Handle error log clear"""
        if self.logger:
            self.logger.clear_history()
    
    def _save_log(self):
        """Save current session log to file"""
        try:
            if not self.logger:
                QMessageBox.warning(self, "Save Log", "Logger is not initialized.")
                return
            
            # Save log
            filepath = self.logger.save_session_log()
            
            # Show success message
            QMessageBox.information(
                self,
                "Log Saved",
                f"Session log successfully saved to:\n{filepath}"
            )
            
            if self.logger:
                self.logger.success_gui(f"Log saved to file")
            
            self.ui.statusbar.showMessage("Log saved successfully", 3000)
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "Save Log Failed",
                f"Failed to save log file:\n{str(e)}"
            )
            print(f"Error saving log: {e}")
    
    # ========== TAG HANDLING ==========
    
    def _on_tag_received(self, tag_data: TagData):
        """
        Callback when tag is received from MQTT
        Queue tag for batch processing to avoid UI freeze
        """
        # Determine which tab based on tag_type or frequency
        # For now, RFID tags go to RFID tab, 2.4G tags go to 2.4G tab
        # You can customize this logic based on your tag classification
        
        if hasattr(tag_data, 'tag_type') and '2.4G' in tag_data.tag_type:
            self._pending_24g_tags.append(tag_data)
            # Limit queue size
            if len(self._pending_24g_tags) > 100:
                self._pending_24g_tags = self._pending_24g_tags[-100:]
        else:
            self._pending_rfid_tags.append(tag_data)
            # Limit queue size
            if len(self._pending_rfid_tags) > 100:
                self._pending_rfid_tags = self._pending_rfid_tags[-100:]
        
        # Save to database
        try:
            self.database.insert_tag(tag_data)
        except Exception as e:
            print(f"Error saving tag to database: {e}")
    
    def _process_pending_tags(self):
        """Process queued tags in batches"""
        # Process RFID tags
        if self._pending_rfid_tags:
            tags_to_process = self._pending_rfid_tags[:10]
            self._pending_rfid_tags = self._pending_rfid_tags[10:]
            
            for tag_data in tags_to_process:
                self._add_tag_to_table(self.ui.tableRFID, tag_data)
        
        # Process 2.4G tags
        if self._pending_24g_tags:
            tags_to_process = self._pending_24g_tags[:10]
            self._pending_24g_tags = self._pending_24g_tags[10:]
            
            for tag_data in tags_to_process:
                self._add_tag_to_table(self.ui.table24G, tag_data)
    
    def _add_tag_to_table(self, table, tag_data: TagData):
        """Add tag to specified table"""
        # Temporarily disable sorting
        was_sorting = table.isSortingEnabled()
        if was_sorting:
            table.setSortingEnabled(False)
        
        # Check if EPC already exists
        existing_row = self._find_tag_row(table, tag_data.epc)
        
        if existing_row >= 0:
            self._update_tag_row(table, existing_row, tag_data)
        else:
            self._insert_tag_row(table, tag_data)
        
        # Re-enable sorting
        if was_sorting:
            table.setSortingEnabled(True)
        
        # Scroll to top
        table.scrollToTop()
    
    def _find_tag_row(self, table, epc: str) -> int:
        """Find row index for given EPC in table"""
        for row in range(table.rowCount()):
            item = table.item(row, 1)  # EPC column
            if item and item.text() == epc:
                return row
        return -1
    
    def _insert_tag_row(self, table, tag_data: TagData):
        """Insert new tag row at top of table"""
        table.insertRow(0)
        
        # Format data
        timestamp_str = tag_data.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        antenna_str = str(tag_data.antenna_id) if tag_data.antenna_id else "N/A"
        
        # Create items
        table.setItem(0, 0, QTableWidgetItem(timestamp_str))
        table.setItem(0, 1, QTableWidgetItem(tag_data.epc))
        table.setItem(0, 2, QTableWidgetItem(str(tag_data.rssi)))
        table.setItem(0, 3, QTableWidgetItem(tag_data.device_id))
        table.setItem(0, 4, QTableWidgetItem(antenna_str))
        table.setItem(0, 5, QTableWidgetItem(tag_data.tag_type))
        table.setItem(0, 6, QTableWidgetItem("1"))
        
        # Highlight new row
        for col in range(table.columnCount()):
            item = table.item(0, col)
            if item:
                item.setBackground(QColor(200, 255, 200))  # Light green
        
        # Limit table size
        if table.rowCount() > self.max_rows:
            table.removeRow(self.max_rows)
    
    def _update_tag_row(self, table, row: int, tag_data: TagData):
        """Update existing tag row"""
        # Update timestamp and RSSI
        timestamp_str = tag_data.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        table.item(row, 0).setText(timestamp_str)
        table.item(row, 2).setText(str(tag_data.rssi))
        
        # Increment count
        count_item = table.item(row, 6)
        current_count = int(count_item.text())
        count_item.setText(str(current_count + 1))
        
        # Highlight updated row
        for col in range(table.columnCount()):
            item = table.item(row, col)
            if item:
                item.setBackground(QColor(255, 255, 200))  # Light yellow
    
    # ========== FILTER FUNCTIONALITY ==========
    
    def _filter_table(self, search_text: str):
        """Filter current active table by search text"""
        current_index = self.ui.tabWidget.currentIndex()
        table = self.ui.tableRFID if current_index == 0 else self.ui.table24G
        
        search_text = search_text.lower()
        
        for row in range(table.rowCount()):
            epc_item = table.item(row, 1)  # EPC column
            if epc_item:
                should_show = search_text in epc_item.text().lower()
                table.setRowHidden(row, not should_show)
    
    # ========== STATUS UPDATES ==========
    
    def _update_status(self):
        """Update status displays (counts)"""
        try:
            self._cached_total_count = self.database.get_total_count()
            self._cached_unique_count = self.database.get_unique_epc_count()
            
            self.ui.valueTotalCount.setText(str(self._cached_total_count))
            self.ui.valueUniqueCount.setText(str(self._cached_unique_count))
        except Exception as e:
            print(f"Error updating counts: {e}")
    
    def _update_work_time(self):
        """Update work time display"""
        if self.start_time:
            elapsed = int(time.time() - self.start_time)
            self.work_time_seconds = elapsed
            self.ui.valueWorkTime.setText(str(elapsed))
    
    # ========== MENU ACTIONS - FILE ==========
    
    def _save_data(self):
        """Save current data"""
        QMessageBox.information(self, "Save Data",
                              "Data is automatically saved to database.\n"
                              "Use Export functions to save to external files.")
    
    def _export_csv(self):
        """Export data to CSV"""
        self._export_data('csv')
    
    def _export_excel(self):
        """Export data to Excel"""
        self._export_data('excel')
    
    def _export_pdf(self):
        """Export data to PDF"""
        self._export_data('pdf')
    
    def _export_data(self, format_type: str):
        """Generic export function - exports current visible table only"""
        # Determine which table is currently active
        current_index = self.ui.tabWidget.currentIndex()
        table = self.ui.tableRFID if current_index == 0 else self.ui.table24G
        tab_name = "RFID" if current_index == 0 else "2.4G"
        
        # Check if table has data
        if table.rowCount() == 0:
            QMessageBox.warning(self, "No Data", 
                              f"No data in {tab_name} Inventory table to export.\n"
                              "Please ensure tags are being read.")
            return
        
        # Get file extension and filter
        if format_type == 'csv':
            extension = 'csv'
            file_filter = 'CSV Files (*.csv)'
            format_name = 'CSV'
        elif format_type == 'excel':
            extension = 'xlsx'
            file_filter = 'Excel Files (*.xlsx)'
            format_name = 'Excel'
        elif format_type == 'pdf':
            extension = 'pdf'
            file_filter = 'PDF Files (*.pdf)'
            format_name = 'PDF'
        else:
            return
        
        # Generate filename with timestamp and row count
        timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        row_count = table.rowCount()
        default_filename = f"{tab_name}_Inventory_{row_count}rows_{timestamp_str}.{extension}"
        
        # Open file dialog
        filepath, _ = QFileDialog.getSaveFileName(
            self, f'Export {tab_name} Inventory to {format_name}', 
            default_filename, 
            file_filter
        )
        
        if not filepath:
            return
        
        # Extract data from current table
        try:
            data_tuples = []
            headers = ['Timestamp', 'EPC', 'RSSI', 'Device ID', 'Antenna ID', 'Tag Type', 'Count']
            
            # Read all rows from table
            for row in range(table.rowCount()):
                # Skip hidden rows (filtered out)
                if table.isRowHidden(row):
                    continue
                
                row_data = []
                for col in range(table.columnCount()):
                    item = table.item(row, col)
                    row_data.append(item.text() if item else "")
                data_tuples.append(tuple(row_data))
            
            if not data_tuples:
                QMessageBox.warning(self, "No Data", 
                                  "No visible rows to export (all rows may be filtered).")
                return
            
            # Export
            success = False
            if format_type == 'csv':
                success = ExportUtils.export_to_csv(filepath, data_tuples, headers)
            elif format_type == 'excel':
                success = ExportUtils.export_to_excel(filepath, data_tuples, headers)
            elif format_type == 'pdf':
                success = ExportUtils.export_to_pdf(filepath, data_tuples, headers)
            
            if success:
                # Get file size
                import os
                file_size = os.path.getsize(filepath)
                size_kb = file_size / 1024
                
                # Show enhanced completion dialog
                QMessageBox.information(
                    self, 
                    "Export Successful",
                    f"✅ Export completed successfully!\n\n"
                    f"📊 Table: {tab_name} Inventory\n"
                    f"📝 Records: {len(data_tuples)} rows\n"
                    f"📁 Format: {format_name}\n"
                    f"💾 Size: {size_kb:.1f} KB\n\n"
                    f"📂 File saved to:\n{filepath}"
                )
                
                # Log the export
                if self.logger:
                    self.logger.success_gui(
                        f"Exported {len(data_tuples)} {tab_name} records to {format_name}"
                    )
                
                self.ui.statusbar.showMessage(
                    f"✓ Exported {len(data_tuples)} rows to {format_name}", 
                    5000
                )
            else:
                QMessageBox.warning(
                    self, 
                    "Export Failed",
                    f"❌ Failed to export data to {format_name}.\n\n"
                    "Please check:\n"
                    "• File permissions\n"
                    "• Disk space\n"
                    "• File is not open in another program\n\n"
                    "Check console for detailed error messages."
                )
                
                if self.logger:
                    self.logger.error_gui(f"Failed to export to {format_name}")
        
        except Exception as e:
            QMessageBox.critical(
                self, 
                "Export Error", 
                f"❌ An error occurred during export:\n\n{str(e)}\n\n"
                "Please check the console for more details."
            )
            print(f"[Export Error] {e}")
            import traceback
            traceback.print_exc()
            
            if self.logger:
                self.logger.error_gui(f"Export error: {str(e)}")
    
    # ========== MENU ACTIONS - EDIT ==========
    
    def _copy_data(self):
        """Copy selected table data to clipboard"""
        current_index = self.ui.tabWidget.currentIndex()
        table = self.ui.tableRFID if current_index == 0 else self.ui.table24G
        
        selected_ranges = table.selectedRanges()
        if not selected_ranges:
            QMessageBox.information(self, "Copy Data", "No data selected.")
            return
        
        # Build clipboard text
        clipboard_text = []
        for selected_range in selected_ranges:
            for row in range(selected_range.topRow(), selected_range.bottomRow() + 1):
                row_data = []
                for col in range(selected_range.leftColumn(), selected_range.rightColumn() + 1):
                    item = table.item(row, col)
                    row_data.append(item.text() if item else "")
                clipboard_text.append("\t".join(row_data))
        
        # Copy to clipboard
        clipboard = QApplication.clipboard()
        clipboard.setText("\n".join(clipboard_text))
        
        self.ui.statusbar.showMessage(f"Copied {len(clipboard_text)} rows", 2000)
    
    def _paste_data(self):
        """Paste data from clipboard (placeholder)"""
        QMessageBox.information(self, "Paste Data",
                              "Paste function is not applicable for this application.\n"
                              "Data is automatically populated from RFID readers.")
    
    def _clear_current_table(self):
        """Clear the currently active table"""
        current_index = self.ui.tabWidget.currentIndex()
        table = self.ui.tableRFID if current_index == 0 else self.ui.table24G
        tab_name = "RFID Inventory" if current_index == 0 else "2.4G Inventory"
        
        reply = QMessageBox.question(
            self, 'Clear Table',
            f'Clear all data from {tab_name} table?\n(Database will not be affected)',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            table.setRowCount(0)
            self.ui.statusbar.showMessage(f"{tab_name} table cleared", 2000)
    
    # ========== MENU ACTIONS - SETTINGS ==========
    
    def _show_network_settings(self):
        """Show Network Settings dialog for MQTT publishing (v1.0.3)"""
        from .settings_dialogs import NetworkSettingsDialog
        
        dialog = NetworkSettingsDialog(self, self.sdk_controller, self.config)
        if dialog.exec():
            # Settings applied successfully
            if self.logger:
                self.logger.success_gui("Network settings updated")
    
    def _show_general_settings(self):
        """Show general settings dialog"""
        dialog = GeneralSettingsDialog(self)
        dialog.exec()
    
    def _show_uhf_settings(self, channels: int):
        """Show UHF reader parameters dialog"""
        dialog = UHFReaderParametersDialog(channels, self)
        dialog.exec()
    
    def _show_reader_rw(self):
        """Show reader read/write dialog"""
        dialog = ReaderReadWriteDialog(self)
        dialog.exec()
    
    def _show_reader_config(self):
        """Show reader configuration dialog"""
        dialog = ReaderConfigDialog(self.config, self.sdk_controller, self)
        dialog.exec()
    
    def _toggle_mqtt_publish(self, checked: bool):
        """Toggle MQTT publishing (Middleware Mode)"""
        self.sdk_controller.toggle_mqtt_publish(checked)
        
        status = "enabled" if checked else "disabled"
        self.ui.statusbar.showMessage(f"MQTT publishing {status}", 3000)
        
        if self.logger:
            if checked:
                self.logger.success_gui("MQTT publishing enabled")
            else:
                self.logger.info_gui("MQTT publishing disabled")
    
    # ========== MENU ACTIONS - HELP ==========
    
    def _show_instruction(self):
        """Show instruction dialog"""
        dialog = InstructionDialog(self)
        dialog.exec()
    
    def _show_guideline(self):
        """Show guideline dialog"""
        dialog = GuidelineDialog(self)
        dialog.exec()
    
    # ========== MENU ACTIONS - ABOUT ==========
    
    def _show_about(self):
        """Show about dialog with scrollable version history"""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton
        from PyQt6.QtCore import Qt
        
        # Create custom dialog
        dialog = QDialog(self)
        dialog.setWindowTitle("About RFID Reader SDK")
        dialog.setMinimumSize(600, 500)
        
        layout = QVBoxLayout(dialog)
        
        # Scrollable text area
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setStyleSheet("""
            QTextEdit {
                background: white;
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 10px;
            }
        """)
        
        about_html = f"""
        <div style="font-family: Arial, sans-serif;">
            <h1 style="color: #4CAF50;">RFID Reader SDK</h1>
            <p style="font-size: 16px;"><b>Current Version: {self.config.version}</b></p>
            <p>Full-featured Windows desktop application for RFID tag monitoring</p>
            
            <hr style="border: 1px solid #ddd; margin: 20px 0;">
            
            <h2 style="color: #333;">📋 Version History</h2>
            
            <h3 style="color: #4CAF50; margin-top: 20px;">🎆 Version 1.0.3 (Current)</h3>
            <p><i>Release Date: January 2025</i></p>
            <h4 style="color: #555; margin-top: 15px;">🌐 Network & Connectivity</h4>
            <ul style="line-height: 1.8;">
                <li><b>TCP/IP Connection Module</b> - Direct Ethernet connection to RFID readers via IP address</li>
                <li><b>Configurable Serial COM</b> - Baud rate, parity, and stop bits configuration</li>
                <li><b>Auto-Reconnection Logic</b> - Automatic reconnection for Serial COM and TCP/IP</li>
                <li><b>Enhanced USB Detection</b> - Improved device detection and validation</li>
                <li><b>TCP Keep-Alive</b> - Persistent TCP connections with keep-alive packets</li>
                <li><b>MQTT Network Settings</b> - MQTT moved to Network Settings panel (publish-only mode)</li>
            </ul>
            
            <h4 style="color: #555; margin-top: 15px;">📦 Database & Session Management</h4>
            <ul style="line-height: 1.8;">
                <li><b>Session Tracking</b> - New read_sessions table for session management</li>
                <li><b>Reader Configuration Storage</b> - Store connection details and reader settings</li>
                <li><b>System Logging</b> - Database-backed system event logging</li>
                <li><b>Database Migration Script</b> - Safe upgrade from v1.0.2 with data preservation</li>
                <li><b>Session Statistics</b> - Track successful/failed reads per session</li>
                <li><b>Multi-Reader Support</b> - Database schema for multiple reader configurations</li>
            </ul>
            
            <h4 style="color: #555; margin-top: 15px;">🛠️ Architecture & Performance</h4>
            <ul style="line-height: 1.8;">
                <li><b>Unified Tag Routing</b> - Centralized tag processing through SDKController</li>
                <li><b>Enhanced Protocol Support</b> - Improved SEUIC UF3-S reader integration</li>
                <li><b>Persistent Connections</b> - Connection state management and recovery</li>
                <li><b>Domain-Specific Logging</b> - Component-specific log methods (Serial, USB, TCP, MQTT)</li>
                <li><b>Connection Callbacks</b> - Event callbacks for connection loss and recovery</li>
                <li><b>Hardware/Network Layer Separation</b> - Clear separation between physical and network layers</li>
            </ul>
            
            <h3 style="color: #2196F3; margin-top: 20px;">📦 Version 1.0.2</h3>
            <p><i>Release Date: January 2025</i></p>
            <ul style="line-height: 1.8;">
                <li><b>Enhanced Logging System</b> - Daily rotating log files with 30-day retention</li>
                <li><b>Save Log Functionality</b> - Export session logs with Ctrl+L shortcut</li>
                <li><b>USB Hardware Connection</b> - Direct USB RFID reader support with pyusb</li>
                <li><b>Serial COM Connection</b> - Full Serial port support with auto-detection and pyserial</li>
                <li><b>Reader Mode Descriptions</b> - Clear descriptions for Single/Multiple reader modes</li>
                <li><b>Enhanced Error Log Panel</b> - Added "Save Log" button with visual feedback</li>
                <li><b>Complete Keyboard Shortcuts</b> - Added Ctrl+L (Save Log), full shortcut suite</li>
                <li><b>Connection Error Messages</b> - Detailed error feedback for USB/Serial failures</li>
                <li><b>Hardware-Only Operation</b> - No simulation modes, real hardware connections only</li>
                <li><b>Improved Export Menu</b> - Quick access via Ctrl+E with CSV/Excel/PDF options</li>
            </ul>
            
            <h3 style="color: #FF9800; margin-top: 20px;">📦 Version 1.0.1</h3>
            <p><i>Release Date: January 2025</i></p>
            <ul style="line-height: 1.8;">
                <li><b>Start/Stop Read Controls</b> - Manual control over tag reading with visual status indicators</li>
                <li><b>Reader Configuration Dialog</b> - Configure single or multiple reader modes</li>
                <li><b>Error Log Panel</b> - System message panel with color-coded logs (Error, Warning, Success, Info)</li>
                <li><b>Enhanced Keyboard Shortcuts</b> - Added Ctrl+R (Start Read) and Ctrl+T (Stop Read)</li>
                <li><b>SDK Controller Architecture</b> - Centralized data flow and signal management</li>
                <li><b>Improved Version Display</b> - Updated version info in launch banner and About dialog</li>
                <li><b>Enhanced Error Handling</b> - Better error reporting and user feedback</li>
            </ul>
            
            <h3 style="color: #9C27B0; margin-top: 20px;">📦 Version 1.0.0 (Initial Release)</h3>
            <p><i>Release Date: December 2024</i></p>
            <ul style="line-height: 1.8;">
                <li><b>Multi-Connection Support</b> - MQTT, Serial COM, and USB connection options</li>
                <li><b>Dual Inventory System</b> - Separate tabs for RFID and 2.4G tag inventories</li>
                <li><b>Real-time Tag Monitoring</b> - Live tag detection with timestamp tracking</li>
                <li><b>Tag Filtering</b> - Search and filter by EPC codes</li>
                <li><b>Export Functionality</b> - Export data to Excel (.xlsx), CSV, and PDF formats</li>
                <li><b>Database Integration</b> - SQLite database for persistent tag storage</li>
                <li><b>Cumulative Statistics</b> - Display total counts and unique tag counts</li>
                <li><b>Work Time Tracking</b> - Monitor connection duration</li>
                <li><b>Tag Highlighting</b> - Visual indication for new and updated tags</li>
                <li><b>UHF Reader Parameters</b> - Configuration for 2/4/8/16 channel readers</li>
                <li><b>Reader Read/Write</b> - Basic tag read/write capabilities</li>
                <li><b>Keyboard Shortcuts</b> - Ctrl+S (Save), Ctrl+E (Export), Ctrl+C (Copy), Ctrl+Q (Quit)</li>
                <li><b>Auto-Connect</b> - Automatic MQTT connection on startup</li>
                <li><b>Table Management</b> - Clear tables, copy/paste operations</li>
                <li><b>Clean Shutdown</b> - Proper resource cleanup on exit</li>
            </ul>
            
            <hr style="border: 1px solid #ddd; margin: 20px 0;">
            
            <h2 style="color: #333;">🛠️ Technologies</h2>
            <p style="font-size: 14px; line-height: 2.0;">
                <b>Python 3.x</b> • <b>PyQt6</b> • <b>MQTT Protocol</b> • <b>SQLite</b> • 
                <b>Pandas</b> • <b>OpenPyXL</b> • <b>ReportLab</b> • <b>PySerial</b> • <b>PyUSB</b>
            </p>
            
            <hr style="border: 1px solid #ddd; margin: 20px 0;">
            
            <h2 style="color: #333;">📄 License & Copyright</h2>
            <p>© 2024-2025 <b>Fixmount Project</b></p>
            <p>All rights reserved.</p>
            
            <hr style="border: 1px solid #ddd; margin: 20px 0;">
            
            <p style="text-align: center; color: #888; margin-top: 30px;">
                <i>Thank you for using RFID Reader SDK!</i>
            </p>
        </div>
        """
        
        text_edit.setHtml(about_html)
        
        # Close button
        btn_close = QPushButton("Close")
        btn_close.setMaximumWidth(100)
        btn_close.setStyleSheet("""
            QPushButton {
                background: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #43a047;
            }
        """)
        btn_close.clicked.connect(dialog.accept)
        
        # Add to layout
        layout.addWidget(text_edit)
        layout.addWidget(btn_close, alignment=Qt.AlignmentFlag.AlignRight)
        
        # Show dialog
        dialog.exec()
    
    # ========== WINDOW EVENTS ==========
    
    def closeEvent(self, event):
        """Handle window close event - ensure complete cleanup"""
        print("[App] Application closing - starting cleanup...")
        
        try:
            # Stop all timers first
            if hasattr(self, 'ui_update_timer'):
                self.ui_update_timer.stop()
            if hasattr(self, 'stats_timer'):
                self.stats_timer.stop()
            if hasattr(self, 'work_timer'):
                self.work_timer.stop()
            
            # Disconnect MQTT if connected
            if self.is_connected:
                print("[App] Disconnecting MQTT...")
                self._disconnect()
            
            # Execute all registered cleanup tasks
            if hasattr(self, 'cleanup_manager'):
                self.cleanup_manager.cleanup()
            
            # Close database connection
            if hasattr(self, 'database'):
                self.database.close()
                print("[App] Database closed")
            
            print("[App] Application closed cleanly")
            
        except Exception as e:
            print(f"[App] Error during cleanup: {e}")
        
        # Accept the close event
        event.accept()
