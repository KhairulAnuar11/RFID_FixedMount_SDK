"""
Custom Widgets for RFID SDK v1.0.1
Includes Start/Stop Read controls and Error Log panel
"""

from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QPushButton, 
                              QLabel, QTextEdit, QFrame, QGroupBox)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QTextCursor


class ReadControlWidget(QWidget):
    """
    Widget for Start/Stop Read controls with status indicator
    """
    
    start_clicked = pyqtSignal()
    stop_clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._is_reading = False
    
    def _setup_ui(self):
        """Setup UI components"""
        # Main layout with GroupBox
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Group box for consistency with other left panel sections
        group = QGroupBox("Read Control")
        layout = QVBoxLayout()
        layout.setSpacing(8)
        
        # Start Read button
        self.btn_start = QPushButton("▶ Start Read")
        self.btn_start.setToolTip("Start reading tag data (Ctrl+R)")
        self.btn_start.setStyleSheet("""
            QPushButton {
                background: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background: #43a047;
            }
            QPushButton:disabled {
                background: #bdbdbd;
            }
        """)
        self.btn_start.clicked.connect(self._on_start_clicked)
        
        # Stop Read button
        self.btn_stop = QPushButton("⏸ Stop Read")
        self.btn_stop.setToolTip("Stop reading tag data (Ctrl+T)")
        self.btn_stop.setEnabled(False)
        self.btn_stop.setStyleSheet("""
            QPushButton {
                background: #f44336;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background: #d32f2f;
            }
            QPushButton:disabled {
                background: #bdbdbd;
            }
        """)
        self.btn_stop.clicked.connect(self._on_stop_clicked)
        
        # Status indicator with horizontal layout
        status_layout = QHBoxLayout()
        status_label = QLabel("Status:")
        self.lbl_status = QLabel("● Stopped")
        self.lbl_status.setStyleSheet("""
            QLabel {
                color: red;
                font-weight: bold;
                font-size: 13px;
            }
        """)
        status_layout.addWidget(status_label)
        status_layout.addWidget(self.lbl_status)
        status_layout.addStretch()
        
        # Add to layout
        layout.addWidget(self.btn_start)
        layout.addWidget(self.btn_stop)
        layout.addLayout(status_layout)
        
        group.setLayout(layout)
        main_layout.addWidget(group)
    
    def _on_start_clicked(self):
        """Handle start button click"""
        self.start_clicked.emit()
    
    def _on_stop_clicked(self):
        """Handle stop button click"""
        self.stop_clicked.emit()
    
    def set_reading_state(self, is_reading: bool):
        """Update UI based on reading state"""
        self._is_reading = is_reading
        
        if is_reading:
            self.btn_start.setEnabled(False)
            self.btn_stop.setEnabled(True)
            self.lbl_status.setText("● Reading Active")
            self.lbl_status.setStyleSheet("""
                QLabel {
                    color: green;
                    font-weight: bold;
                    font-size: 14px;
                    padding: 5px;
                }
            """)
        else:
            self.btn_start.setEnabled(True)
            self.btn_stop.setEnabled(False)
            self.lbl_status.setText("● Stopped")
            self.lbl_status.setStyleSheet("""
                QLabel {
                    color: red;
                    font-weight: bold;
                    font-size: 14px;
                    padding: 5px;
                }
            """)


class ErrorLogPanel(QWidget):
    """
    Error Log Panel with color-coded messages and auto-scroll
    """
    
    clear_clicked = pyqtSignal()
    save_clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._max_lines = 500
    
    def _setup_ui(self):
        """Setup UI components"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Group box
        group = QGroupBox("Error Log / System Messages")
        group_layout = QVBoxLayout()
        
        # Text edit for log messages
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background: white;
                color: #333;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 5px;
            }
        """)
        
        # Button layout
        button_layout = QHBoxLayout()
        
        # Save Log button
        self.btn_save = QPushButton("Save Log")
        self.btn_save.setMaximumWidth(100)
        self.btn_save.setToolTip("Save log to file (Ctrl+L)")
        self.btn_save.clicked.connect(self._on_save_clicked)
        self.btn_save.setStyleSheet("""
            QPushButton {
                background: #2196F3;
                color: white;
                border: none;
                padding: 5px 10px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background: #1976D2;
            }
        """)
        
        # Clear button
        self.btn_clear = QPushButton("Clear Log")
        self.btn_clear.setMaximumWidth(100)
        self.btn_clear.clicked.connect(self._on_clear_clicked)
        self.btn_clear.setStyleSheet("""
            QPushButton {
                background: #555;
                color: white;
                border: none;
                padding: 5px 10px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background: #666;
            }
        """)
        
        button_layout.addStretch()
        button_layout.addWidget(self.btn_save)
        button_layout.addWidget(self.btn_clear)
        
        # Add to layout
        group_layout.addWidget(self.log_text)
        group_layout.addLayout(button_layout)
        group.setLayout(group_layout)
        
        layout.addWidget(group)
    
    def _on_clear_clicked(self):
        """Handle clear button click"""
        self.log_text.clear()
        self.clear_clicked.emit()
        self.add_message("System", "info", "green", "Log cleared")
    
    def _on_save_clicked(self):
        """Handle save log button click"""
        self.save_clicked.emit()
    
    def add_message(self, timestamp: str, level: str, color: str, message: str):
        """
        Add a log message with color coding
        
        Args:
            timestamp: Message timestamp
            level: Log level (INFO, WARNING, ERROR, SUCCESS)
            color: Color name for the level
            message: Message text
        """
        # Map colors to HTML colors (adjusted for white background)
        color_map = {
            'red': '#dc3545',      # Error
            'orange': '#ff8800',   # Warning
            'green': '#28a745',    # Success
            'gray': '#6c757d'      # Info
        }
        
        html_color = color_map.get(color, '#333333')
        
        # Format message with color
        html_message = f'<span style="color: {html_color};">[{timestamp}] [{level}] {message}</span>'
        
        # Append to text edit
        self.log_text.append(html_message)
        
        # Auto-scroll to bottom
        cursor = self.log_text.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.log_text.setTextCursor(cursor)
        
        # Limit number of lines
        self._trim_log()
    
    def _trim_log(self):
        """Trim log to max lines"""
        document = self.log_text.document()
        if document.blockCount() > self._max_lines:
            cursor = QTextCursor(document.firstBlock())
            cursor.movePosition(QTextCursor.MoveOperation.Down, 
                              QTextCursor.MoveMode.KeepAnchor,
                              document.blockCount() - self._max_lines)
            cursor.removeSelectedText()
