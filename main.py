import sys
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QFileDialog, 
                             QInputDialog, QFrame, QMessageBox, QSpacerItem, QSizePolicy)
from PySide6.QtCore import Qt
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
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(20, 20, 20, 20)
        sidebar_layout.setSpacing(15)
        
        header = QLabel("Image Tools")
        header.setObjectName("Header")
        sidebar_layout.addWidget(header)
        
        self.status_label = QLabel("Mode: None")
        self.status_label.setObjectName("Status")
        sidebar_layout.addWidget(self.status_label)
        
        self.scale_info = QLabel("Scale: Not set")
        self.scale_info.setObjectName("Status")
        sidebar_layout.addWidget(self.scale_info)
        
        sidebar_layout.addSpacing(20)
        
        # Buttons
        self.btn_open = QPushButton("Open Image")
        self.btn_open.clicked.connect(self.open_image)
        sidebar_layout.addWidget(self.btn_open)
        
        self.btn_set_scale = QPushButton("Define Scale")
        self.btn_set_scale.clicked.connect(self.toggle_set_scale)
        self.btn_set_scale.setEnabled(False)
        sidebar_layout.addWidget(self.btn_set_scale)
        
        self.btn_measure = QPushButton("Measure")
        self.btn_measure.clicked.connect(self.toggle_measure)
        self.btn_measure.setEnabled(False)
        sidebar_layout.addWidget(self.btn_measure)
        
        sidebar_layout.addSpacing(20)
        
        self.btn_clear = QPushButton("Clear Measurements")
        self.btn_clear.clicked.connect(self.clear_measurements)
        sidebar_layout.addWidget(self.btn_clear)
        
        sidebar_layout.addSpacing(20)
        sidebar_layout.addItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))
        
        help_text = QLabel("Controls:\n- Drag to measure\n- Mouse wheel to zoom\n- Right-click drag to pan")
        help_text.setObjectName("Status")
        help_text.setWordWrap(True)
        sidebar_layout.addWidget(help_text)
        
        main_layout.addWidget(sidebar)
        
        # Canvas
        self.canvas = MeasurementCanvas()
        self.canvas.scale_defined.connect(self.on_scale_defined)
        main_layout.addWidget(self.canvas)
        
        # State
        self.last_px_dist = 0
        
        self.setStyleSheet(DARK_STYLE)

    def open_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Image", "", "Images (*.png *.jpg *.jpeg *.bmp)"
        )
        if file_path:
            if self.canvas.set_image(file_path):
                self.btn_set_scale.setEnabled(True)
                self.btn_measure.setEnabled(False)
                self.scale_info.setText("Scale: Not set")
                self.status_label.setText("Mode: Image Loaded")
                self.reset_button_styles()

    def toggle_set_scale(self):
        self.canvas.set_mode("SET_SCALE")
        self.status_label.setText("Mode: Drawing Scale Reference")
        self.update_button_active(self.btn_set_scale)
        QMessageBox.information(self, "Define Scale", "Draw a line over an object with a known length.")

    def toggle_measure(self):
        if not self.canvas.pixel_scale:
            QMessageBox.warning(self, "Warning", "Please define a scale first.")
            return
        self.canvas.set_mode("MEASURE")
        self.status_label.setText("Mode: Measuring")
        self.update_button_active(self.btn_measure)

    def on_scale_defined(self, px_dist):
        self.last_px_dist = px_dist
        val, ok = QInputDialog.getDouble(self, "Scale Value", "Enter the real-world length of this line:", 1.0, 0.00001, 1000000.0, 4)
        if ok:
            unit, ok_unit = QInputDialog.getText(self, "Unit", "Enter unit name (e.g., mm, cm, m, inch):", text="mm")
            if ok_unit:
                self.canvas.set_pixel_scale(px_dist, val, unit)
                self.scale_info.setText(f"Scale: {px_dist/val:.2f} px/{unit}")
                self.btn_measure.setEnabled(True)
                self.toggle_measure() # Switch to measurement mode automatically
            else:
                self.status_label.setText("Mode: Scale cancelled")
        else:
            self.status_label.setText("Mode: Scale cancelled")

    def clear_measurements(self):
        self.canvas.clear_measurements()

    def update_button_active(self, active_btn):
        self.reset_button_styles()
        active_btn.setObjectName("activeButton")
        self.setStyleSheet(DARK_STYLE) # Force re-apply styles

    def reset_button_styles(self):
        for btn in [self.btn_set_scale, self.btn_measure]:
            btn.setObjectName("")
        self.setStyleSheet(DARK_STYLE)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ImageMeasurementApp()
    window.show()
    sys.exit(app.exec())
