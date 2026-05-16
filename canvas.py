import math
from PySide6.QtWidgets import (QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, 
                             QGraphicsLineItem, QGraphicsTextItem, QGraphicsEllipseItem,
                             QGraphicsItem, QApplication)
from PySide6.QtCore import Qt, QPointF, Signal, QRectF
from PySide6.QtGui import QPixmap, QPen, QColor, QFont, QPainter, QBrush, QKeyEvent

class MeasurementHandle(QGraphicsEllipseItem):
    """Držadlo na konci meracej čiary, ktoré sa dá posúvať."""
    def __init__(self, parent_item, point, is_start=True):
        self.radius = 6
        super().__init__(-self.radius, -self.radius, self.radius*2, self.radius*2)
        
        self.parent_measurement = parent_item
        self.is_start = is_start
        
        self.setPos(point)
        self.setBrush(QBrush(QColor(255, 255, 255)))
        self.setPen(QPen(QColor(0, 0, 0), 1))
        
        self.setFlag(QGraphicsItem.ItemIgnoresTransformations)
        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges)
        self.setZValue(10)
        self.hide()

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange and self.parent_measurement:
            self.parent_measurement.handle_moved(self, value)
        return super().itemChange(change, value)

class MeasurementItem:
    """Zoskupenie čiary, držadiel a textu pre jedno meranie."""
    def __init__(self, scene, p1, p2, pixel_scale, unit_name, color=QColor(255, 165, 0), is_scale=False):
        self.scene = scene
        self.pixel_scale = pixel_scale
        self.unit_name = unit_name
        self.is_scale = is_scale
        
        # Čiara
        self.line = QGraphicsLineItem(p1.x(), p1.y(), p2.x(), p2.y())
        pen = QPen(color, 2 if not is_scale else 3)
        if is_scale:
            pen.setStyle(Qt.DashLine)
        pen.setCosmetic(True)
        self.line.setPen(pen)
        
        self.line.setData(0, "measurement")
        self.line.setData(1, self)
        self.line.setFlag(QGraphicsItem.ItemIsSelectable)
        
        scene.addItem(self.line)
        
        # Držadlá
        self.handle_start = MeasurementHandle(self, p1, is_start=True)
        self.handle_end = MeasurementHandle(self, p2, is_start=False)
        scene.addItem(self.handle_start)
        scene.addItem(self.handle_end)
        
        # Text
        self.text = QGraphicsTextItem()
        self.text.setDefaultTextColor(color)
        self.text.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.text.setFlag(QGraphicsItem.ItemIgnoresTransformations)
        scene.addItem(self.text)
        
        self.update_measurement()

    def set_selected(self, selected):
        if selected:
            self.handle_start.show()
            self.handle_end.show()
            pen = self.line.pen()
            pen.setWidth(4 if not self.is_scale else 5)
            self.line.setPen(pen)
        else:
            self.handle_start.hide()
            self.handle_end.hide()
            pen = self.line.pen()
            pen.setWidth(2 if not self.is_scale else 3)
            self.line.setPen(pen)

    def handle_moved(self, handle, new_pos):
        if handle.is_start:
            self.line.setLine(new_pos.x(), new_pos.y(), self.line.line().p2().x(), self.line.line().p2().y())
        else:
            self.line.setLine(self.line.line().p1().x(), self.line.line().p1().y(), new_pos.x(), new_pos.y())
        self.update_measurement()

    def get_value_string(self):
        line = self.line.line()
        dist_px = math.sqrt((line.p1().x() - line.p2().x())**2 + (line.p1().y() - line.p2().y())**2)
        
        if self.is_scale:
            return "REFERENCIA"
        elif self.pixel_scale:
            real_dist = dist_px / self.pixel_scale
            return f"{real_dist:.2f} {self.unit_name}"
        else:
            return f"{dist_px:.1f} px"

    def update_measurement(self):
        self.text.setPlainText(self.get_value_string())
        line = self.line.line()
        mid_x = (line.p1().x() + line.p2().x()) / 2
        mid_y = (line.p1().y() + line.p2().y()) / 2
        self.text.setPos(mid_x, mid_y)

    def remove(self):
        try:
            self.scene.removeItem(self.line)
            self.scene.removeItem(self.handle_start)
            self.scene.removeItem(self.handle_end)
            self.scene.removeItem(self.text)
        except:
            pass

class MeasurementCanvas(QGraphicsView):
    scale_defined = Signal(float)
    measurements_changed = Signal()
    selection_changed = Signal(object)

    def __init__(self):
        super().__init__()
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        
        self.image_item = None
        self.mode = "SELECT"
        self.pixel_scale = None
        self.unit_name = "jednotiek"
        
        self.measurements = []
        self.scale_item = None
        self.selected_measurement = None
        
        self.temp_line = None
        self.temp_text = None
        self.start_point = None
        
        self.setRenderHint(QPainter.Antialiasing)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setFocusPolicy(Qt.StrongFocus)

    def set_image(self, file_path):
        pixmap = QPixmap(file_path)
        if pixmap.isNull(): return False
        
        self.clear_measurements()
        if self.scale_item: 
            self.scale_item.remove()
            self.scale_item = None
            
        self.scene.clear()
        self.image_item = QGraphicsPixmapItem(pixmap)
        self.scene.addItem(self.image_item)
        self.setSceneRect(self.image_item.boundingRect())
        self.fitInView(self.image_item.boundingRect(), Qt.KeepAspectRatio)
        
        self.pixel_scale = None
        self.measurements_changed.emit()
        return True

    def set_mode(self, mode):
        self.mode = mode
        if mode == "MOVE":
            self.setDragMode(QGraphicsView.ScrollHandDrag)
        else:
            self.setDragMode(QGraphicsView.NoDrag)
            
        if mode == "SELECT":
            self.setCursor(Qt.ArrowCursor)
        elif mode in ["SET_SCALE", "MEASURE"]:
            self.setCursor(Qt.CrossCursor)

    def wheelEvent(self, event):
        zoom_in_factor = 1.25
        zoom_out_factor = 1 / zoom_in_factor
        if event.angleDelta().y() > 0: self.scale(zoom_in_factor, zoom_in_factor)
        else: self.scale(zoom_out_factor, zoom_out_factor)

    def get_snapped_point(self, current_point, start_point):
        if QApplication.keyboardModifiers() & Qt.ShiftModifier:
            dx = abs(current_point.x() - start_point.x())
            dy = abs(current_point.y() - start_point.y())
            if dx > dy:
                return QPointF(current_point.x(), start_point.y())
            else:
                return QPointF(start_point.x(), current_point.y())
        return current_point

    def mousePressEvent(self, event):
        # Ak klikneme pravým alebo stredným, riešime posun (panning)
        if event.button() in [Qt.MiddleButton, Qt.RightButton]:
            self.setDragMode(QGraphicsView.ScrollHandDrag)
            super().mousePressEvent(event)
            return

        scene_pos = self.mapToScene(event.pos())
        item = self.scene.itemAt(scene_pos, self.transform())
        
        is_measurement = isinstance(item, QGraphicsLineItem) and item.data(0) == "measurement"
        is_handle = isinstance(item, MeasurementHandle)

        # Logika pre výber existujúceho objektu
        if self.mode == "SELECT" or is_handle or is_measurement:
            new_selection = None
            if is_handle:
                new_selection = item.parent_measurement
            elif is_measurement:
                new_selection = item.data(1)

            if self.selected_measurement != new_selection:
                if self.selected_measurement:
                    self.selected_measurement.set_selected(False)
                self.selected_measurement = new_selection
                if self.selected_measurement:
                    self.selected_measurement.set_selected(True)
                self.selection_changed.emit(self.selected_measurement)

            # Ak sme niečo vybrali alebo ťaháme držadlo, necháme Qt spracovať event
            if is_handle or is_measurement:
                super().mousePressEvent(event)
                return

        # Logika pre začatie kreslenia novej čiary (Mierka alebo Meranie)
        if self.mode in ["SET_SCALE", "MEASURE"] and event.button() == Qt.LeftButton:
            self.start_point = scene_pos
            color = QColor(0, 255, 0) if self.mode == "SET_SCALE" else QColor(255, 165, 0)
            
            # Inicializácia dočasnej čiary
            self.temp_line = QGraphicsLineItem(scene_pos.x(), scene_pos.y(), scene_pos.x(), scene_pos.y())
            pen = QPen(color, 2)
            pen.setCosmetic(True)
            self.temp_line.setPen(pen)
            self.scene.addItem(self.temp_line)
            
            # Inicializácia dočasného textu
            self.temp_text = QGraphicsTextItem("")
            self.temp_text.setDefaultTextColor(color)
            self.temp_text.setFont(QFont("Segoe UI", 10, QFont.Bold))
            self.temp_text.setFlag(QGraphicsItem.ItemIgnoresTransformations)
            self.temp_text.setPos(scene_pos)
            self.scene.addItem(self.temp_text)
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.temp_line and self.start_point:
            raw_end = self.mapToScene(event.pos())
            end_point = self.get_snapped_point(raw_end, self.start_point)
            
            # Aktualizácia čiary
            self.temp_line.setLine(self.start_point.x(), self.start_point.y(), end_point.x(), end_point.y())
            
            # Výpočet a zobrazenie dočasnej hodnoty
            dist_px = math.sqrt((self.start_point.x() - end_point.x())**2 + (self.start_point.y() - end_point.y())**2)
            if self.pixel_scale and self.mode == "MEASURE":
                real_dist = dist_px / self.pixel_scale
                self.temp_text.setPlainText(f"{real_dist:.2f} {self.unit_name}")
            else:
                self.temp_text.setPlainText(f"{dist_px:.1f} px")
            
            # Pozícia textu
            mid_x = (self.start_point.x() + end_point.x()) / 2
            mid_y = (self.start_point.y() + end_point.y()) / 2
            self.temp_text.setPos(mid_x, mid_y)
            
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.temp_line and self.start_point:
            raw_end = self.mapToScene(event.pos())
            end_point = self.get_snapped_point(raw_end, self.start_point)
            dist_px = math.sqrt((self.start_point.x() - end_point.x())**2 + (self.start_point.y() - end_point.y())**2)
            
            # Uložíme meranie len ak je čiara dostatočne dlhá
            if dist_px > 5:
                if self.mode == "SET_SCALE":
                    if self.scale_item: self.scale_item.remove()
                    self.scale_item = MeasurementItem(self.scene, self.start_point, end_point, None, "REF", QColor(0, 255, 0), is_scale=True)
                    self.scale_defined.emit(dist_px)
                elif self.mode == "MEASURE":
                    m_item = MeasurementItem(self.scene, self.start_point, end_point, self.pixel_scale, self.unit_name)
                    self.measurements.append(m_item)
                    self.measurements_changed.emit()
            
            # Vymazanie dočasných prvkov
            self.scene.removeItem(self.temp_line)
            self.scene.removeItem(self.temp_text)
            self.temp_line = None
            self.temp_text = None
            self.start_point = None
            
        if event.button() in [Qt.MiddleButton, Qt.RightButton]:
            if self.mode != "MOVE":
                self.setDragMode(QGraphicsView.NoDrag)
                
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key_Delete:
            self.delete_selected()
        super().keyPressEvent(event)

    def delete_selected(self):
        if self.selected_measurement:
            target = self.selected_measurement
            target.remove()
            if target == self.scale_item:
                self.scale_item = None
                self.pixel_scale = None
            if target in self.measurements:
                self.measurements.remove(target)
            
            self.selected_measurement = None
            self.measurements_changed.emit()
            self.selection_changed.emit(None)

    def clear_measurements(self):
        for m in self.measurements:
            m.remove()
        self.measurements = []
        self.measurements_changed.emit()
        
    def set_pixel_scale(self, px_dist, real_dist, units):
        self.pixel_scale = px_dist / real_dist
        self.unit_name = units
        if self.scale_item:
            self.scale_item.update_measurement()
        for m in self.measurements:
            m.pixel_scale = self.pixel_scale
            m.unit_name = self.unit_name
            m.update_measurement()
        self.measurements_changed.emit()

    def select_measurement_by_id(self, item_id):
        target = None
        if self.scale_item and id(self.scale_item) == item_id:
            target = self.scale_item
        else:
            for m in self.measurements:
                if id(m) == item_id:
                    target = m
                    break
        
        if self.selected_measurement:
            self.selected_measurement.set_selected(False)
        self.selected_measurement = target
        if self.selected_measurement:
            self.selected_measurement.set_selected(True)