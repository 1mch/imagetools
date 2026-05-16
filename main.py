import sys
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QFileDialog, 
                             QInputDialog, QFrame, QMessageBox, QSpacerItem, 
                             QSizePolicy, QToolBar, QStatusBar, QListWidget, QListWidgetItem)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction, QIcon, QColor
from canvas import MeasurementCanvas
from styles import DARK_STYLE

class ImageMeasurementApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Nástroj na meranie z obrázkov")
        self.resize(1280, 850)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.main_layout = QVBoxLayout(central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        self.create_toolbar()
        
        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        
        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(280)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(15, 15, 15, 15)
        sidebar_layout.setSpacing(12)
        
        header = QLabel("Informácie")
        header.setObjectName("Header")
        sidebar_layout.addWidget(header)
        
        self.status_label = QLabel("Režim: Žiadny")
        self.status_label.setObjectName("Status")
        sidebar_layout.addWidget(self.status_label)
        
        self.scale_info = QLabel("Mierka: Nenastavená")
        self.scale_info.setObjectName("Status")
        sidebar_layout.addWidget(self.scale_info)
        
        sidebar_layout.addSpacing(10)
        
        list_header = QLabel("Zoznam meraní")
        list_header.setStyleSheet("font-weight: bold; color: #888;")
        sidebar_layout.addWidget(list_header)
        
        self.measure_list = QListWidget()
        self.measure_list.itemClicked.connect(self.on_list_item_clicked)
        sidebar_layout.addWidget(self.measure_list)
        
        sidebar_layout.addSpacing(10)
        
        self.btn_open = QPushButton("Otvoriť obrázok")
        self.btn_open.setObjectName("primaryButton")
        self.btn_open.clicked.connect(self.open_image)
        sidebar_layout.addWidget(self.btn_open)
        
        self.btn_clear = QPushButton("Vymazať všetko")
        self.btn_clear.clicked.connect(self.clear_measurements)
        sidebar_layout.addWidget(self.btn_clear)
        
        sidebar_layout.addItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))
        
        help_text = QLabel("Nápoveda:\n- Shift: prichytávanie k osiam\n- Delete: zmazať výber\n- Koliesko: zoom\n- Pravé tl.: posun")
        help_text.setObjectName("Status")
        help_text.setWordWrap(True)
        sidebar_layout.addWidget(help_text)
        
        self.canvas = MeasurementCanvas()
        self.canvas.scale_defined.connect(self.on_scale_defined)
        self.canvas.measurements_changed.connect(self.refresh_measure_list)
        self.canvas.selection_changed.connect(self.on_canvas_selection_changed)
        
        content_layout.addWidget(self.sidebar)
        content_layout.addWidget(self.canvas)
        
        self.main_layout.addLayout(content_layout)
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Pripravený")
        
        self.setStyleSheet(DARK_STYLE)
        self.update_tool_states(False)

    def create_toolbar(self):
        toolbar = QToolBar("Hlavný Toolbar")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(32, 32))
        toolbar.setStyleSheet("QToolBar { spacing: 10px; padding: 5px; background: #252525; border-bottom: 1px solid #333; }")
        self.addToolBar(toolbar)
        
        def add_act(name, mode):
            act = QAction(name, self)
            act.setCheckable(True)
            act.triggered.connect(lambda: self.set_tool(mode))
            toolbar.addAction(act)
            return act

        self.act_select = add_act("Výber", "SELECT")
        self.act_scale = add_act("Mierka", "SET_SCALE")
        self.act_measure = add_act("Merať", "MEASURE")
        self.act_move = add_act("Posun", "MOVE")
        
        toolbar.addSeparator()
        
        self.act_delete = QAction("Vymazať", self)
        self.act_delete.triggered.connect(self.delete_selected)
        toolbar.addAction(self.act_delete)
        
        self.tool_actions = [self.act_select, self.act_scale, self.act_measure, self.act_move]

    def set_tool(self, tool_mode):
        mapping = {"SET_SCALE": self.act_scale, "MEASURE": self.act_measure, 
                   "SELECT": self.act_select, "MOVE": self.act_move}
        
        current_act = mapping.get(tool_mode)
        for act in self.tool_actions:
            if act: act.setChecked(act == current_act)
            
        self.canvas.set_mode(tool_mode)
        self.status_label.setText(f"Režim: {tool_mode.replace('_', ' ').title()}")

    def open_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Otvoriť obrázok", "", "Obrázky (*.png *.jpg *.jpeg *.bmp)"
        )
        if file_path:
            if self.canvas.set_image(file_path):
                self.scale_info.setText("Mierka: Nenastavená")
                self.update_tool_states(True)
                self.set_tool("SET_SCALE")

    def update_tool_states(self, enabled):
        for act in self.tool_actions:
            act.setEnabled(enabled)
        self.act_delete.setEnabled(enabled)
        
        if enabled and not self.canvas.pixel_scale:
            self.act_measure.setEnabled(False)

    def on_scale_defined(self, px_dist):
        val, ok = QInputDialog.getDouble(self, "Kalibrácia", "Zadajte reálnu dĺžku čiary:", 10.0, 0.0001, 1000000.0, 4)
        if ok:
            unit, ok_unit = QInputDialog.getText(self, "Jednotka", "Zadajte jednotky (mm, cm, m):", text="mm")
            if ok_unit:
                self.canvas.set_pixel_scale(px_dist, val, unit)
                self.scale_info.setText(f"Mierka: {px_dist/val:.2f} px/{unit}")
                self.update_tool_states(True)
                self.set_tool("MEASURE")
        else:
            if self.canvas.scale_item:
                self.canvas.scale_item.remove()
                self.canvas.scale_item = None
            self.refresh_measure_list()

    def refresh_measure_list(self):
        self.measure_list.clear()
        
        if self.canvas.scale_item:
            item = QListWidgetItem(f"Ref: {self.canvas.scale_item.get_value_string()}")
            item.setData(Qt.UserRole, id(self.canvas.scale_item))
            item.setForeground(QColor("#4CAF50"))
            self.measure_list.addItem(item)

        for i, m in enumerate(self.canvas.measurements):
            item = QListWidgetItem(f"Meranie {i+1}: {m.get_value_string()}")
            item.setData(Qt.UserRole, id(m))
            self.measure_list.addItem(item)
            
        if not self.canvas.pixel_scale:
            self.scale_info.setText("Mierka: Nenastavená")
            self.act_measure.setEnabled(False)

    def on_list_item_clicked(self, item):
        item_id = item.data(Qt.UserRole)
        self.canvas.select_measurement_by_id(item_id)

    def on_canvas_selection_changed(self, measurement):
        self.measure_list.clearSelection()
        if measurement:
            m_id = id(measurement)
            for i in range(self.measure_list.count()):
                li = self.measure_list.item(i)
                if li.data(Qt.UserRole) == m_id:
                    li.setSelected(True)
                    break

    def delete_selected(self):
        self.canvas.delete_selected()

    def clear_measurements(self):
        self.canvas.clear_measurements()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ImageMeasurementApp()
    window.show()
    sys.exit(app.exec())