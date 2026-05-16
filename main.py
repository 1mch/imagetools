import sys
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QFileDialog, 
                             QInputDialog, QFrame, QMessageBox, QSpacerItem, 
                             QSizePolicy, QToolBar, QStatusBar)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction, QIcon
from canvas import MeasurementCanvas
from styles import DARK_STYLE

class ImageMeasurementApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Image Measurement Tool")
        self.resize(1200, 800)
        
        # Central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.main_layout = QVBoxLayout(central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        # Toolbar
        self.create_toolbar()
        
        # Content area (Canvas + Sidebar)
        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        
        # Sidebar (Status and Scale Info)
        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(250)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(20, 20, 20, 20)
        sidebar_layout.setSpacing(15)
        
        header = QLabel("Information")
        header.setObjectName("Header")
        sidebar_layout.addWidget(header)
        
        self.status_label = QLabel("Mode: None")
        self.status_label.setObjectName("Status")
        sidebar_layout.addWidget(self.status_label)
        
        self.scale_info = QLabel("Scale: Not set")
        self.scale_info.setObjectName("Status")
        sidebar_layout.addWidget(self.scale_info)
        
        sidebar_layout.addSpacing(20)
        
        self.btn_open = QPushButton("Open Image")
        self.btn_open.clicked.connect(self.open_image)
        sidebar_layout.addWidget(self.btn_open)
        
        self.btn_clear = QPushButton("Clear All")
        self.btn_clear.clicked.connect(self.clear_measurements)
        sidebar_layout.addWidget(self.btn_clear)
        
        sidebar_layout.addItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))
        
        help_text = QLabel("Controls:\n- Use tools in toolbar\n- Right-click pan (always)\n- Wheel zoom")
        help_text.setObjectName("Status")
        help_text.setWordWrap(True)
        sidebar_layout.addWidget(help_text)
        
        # Canvas
        self.canvas = MeasurementCanvas()
        self.canvas.scale_defined.connect(self.on_scale_defined)
        
        content_layout.addWidget(self.sidebar)
        content_layout.addWidget(self.canvas)
        
        self.main_layout.addLayout(content_layout)
        
        # Status Bar
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Ready")
        
        self.setStyleSheet(DARK_STYLE)
        self.update_tool_states(False)

    def create_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(32, 32))
        toolbar.setStyleSheet("QToolBar { spacing: 10px; padding: 5px; background: #252525; border-bottom: 1px solid #333; }")
        self.addToolBar(toolbar)
        
        self.act_scale = QAction("Scale", self)
        self.act_scale.setCheckable(True)
        self.act_scale.triggered.connect(lambda: self.set_tool("SET_SCALE"))
        toolbar.addAction(self.act_scale)
        
        self.act_measure = QAction("Measure", self)
        self.act_measure.setCheckable(True)
        self.act_measure.triggered.connect(lambda: self.set_tool("MEASURE"))
        toolbar.addAction(self.act_measure)
        
        self.act_select = QAction("Select", self)
        self.act_select.setCheckable(True)
        self.act_select.triggered.connect(lambda: self.set_tool("SELECT"))
        toolbar.addAction(self.act_select)
        
        self.act_move = QAction("Move", self)
        self.act_move.setCheckable(True)
        self.act_move.triggered.connect(lambda: self.set_tool("MOVE"))
        toolbar.addAction(self.act_move)
        
        toolbar.addSeparator()
        
        self.act_delete = QAction("Delete", self)
        self.act_delete.triggered.connect(self.delete_selected)
        toolbar.addAction(self.act_delete)
        
        # Group actions for exclusive selection
        self.tool_actions = [self.act_scale, self.act_measure, self.act_select, self.act_move]

    def set_tool(self, tool_mode):
        # Update UI actions
        current_act = None
        if tool_mode == "SET_SCALE": current_act = self.act_scale
        elif tool_mode == "MEASURE": current_act = self.act_measure
        elif tool_mode == "SELECT": current_act = self.act_select
        elif tool_mode == "MOVE": current_act = self.act_move
        
        for act in self.tool_actions:
            act.setChecked(act == current_act)
            
        self.canvas.set_mode(tool_mode)
        self.status_label.setText(f"Mode: {tool_mode.replace('_', ' ').title()}")
        self.statusBar().showMessage(f"Active tool: {tool_mode}")

    def open_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Image", "", "Images (*.png *.jpg *.jpeg *.bmp)"
        )
        if file_path:
            if self.canvas.set_image(file_path):
                self.update_tool_states(True)
                self.scale_info.setText("Scale: Not set")
                self.set_tool("SET_SCALE")

    def update_tool_states(self, enabled):
        for act in self.tool_actions:
            act.setEnabled(enabled)
        self.act_delete.setEnabled(enabled)
        if enabled and not self.canvas.pixel_scale:
            self.act_measure.setEnabled(False)

    def on_scale_defined(self, px_dist):
        val, ok = QInputDialog.getDouble(self, "Scale Value", "Enter reálne-world length:", 1.0, 0.00001, 1000000.0, 4)
        if ok:
            unit, ok_unit = QInputDialog.getText(self, "Unit", "Enter unit (mm, cm, m):", text="mm")
            if ok_unit:
                self.canvas.set_pixel_scale(px_dist, val, unit)
                self.scale_info.setText(f"Scale: {px_dist/val:.2f} px/{unit}")
                self.act_measure.setEnabled(True)
                self.set_tool("MEASURE")

    def delete_selected(self):
        self.canvas.delete_selected()

    def clear_measurements(self):
        self.canvas.clear_measurements()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ImageMeasurementApp()
    window.show()
    sys.exit(app.exec())
