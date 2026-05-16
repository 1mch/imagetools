import math
from PySide6.QtWidgets import (QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, 
                             QGraphicsLineItem, QGraphicsTextItem, QGraphicsEllipseItem,
                             QGraphicsItem)
from PySide6.QtCore import Qt, QPointF, Signal, QRectF
from PySide6.QtGui import QPixmap, QPen, QColor, QFont, QPainter, QBrush, QKeyEvent

class MeasurementHandle(QGraphicsEllipseItem):
    """A draggable handle at the end of a measurement line."""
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
    """A grouping of line, handles, and text for a single measurement."""
    def __init__(self, scene, p1, p2, pixel_scale, unit_name, color=QColor(255, 165, 0), is_scale=False):
        self.scene = scene
        self.pixel_scale = pixel_scale
        self.unit_name = unit_name
        self.is_scale = is_scale
        
        # Line
        self.line = QGraphicsLineItem(p1.x(), p1.y(), p2.x(), p2.y())
        pen = QPen(color, 2 if not is_scale else 3)
        if is_scale:
            pen.setStyle(Qt.DashLine)
        pen.setCosmetic(True)
        self.line.setPen(pen)
        
        self.line.setData(0, "measurement")
        self.line.setData(1, self)
        
        if not is_scale:
            self.line.setFlag(QGraphicsItem.ItemIsSelectable)
        
        scene.addItem(self.line)
        
        # Handles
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
        if self.is_scale: return
        if selected:
            self.handle_start.show()
            self.handle_end.show()
            pen = self.line.pen()
            pen.setWidth(4)
            self.line.setPen(pen)
        else:
            self.handle_start.hide()
            self.handle_end.hide()
            pen = self.line.pen()
            pen.setWidth(2)
            self.line.setPen(pen)

    def handle_moved(self, handle, new_pos):
        if handle.is_start:
            self.line.setLine(new_pos.x(), new_pos.y(), self.line.line().p2().x(), self.line.line().p2().y())
        else:
            self.line.setLine(self.line.line().p1().x(), self.line.line().p1().y(), new_pos.x(), new_pos.y())
        self.update_measurement()

    def update_measurement(self):
        line = self.line.line()
        p1, p2 = line.p1(), line.p2()
        dist_px = math.sqrt((p1.x() - p2.x())**2 + (p1.y() - p2.y())**2)
        
        if self.is_scale:
            self.text.setPlainText(f"REF")
        elif self.pixel_scale:
            real_dist = dist_px / self.pixel_scale
            self.text.setPlainText(f"{real_dist:.2f} {self.unit_name}")
        else:
            self.text.setPlainText(f"{dist_px:.1f} px")
            
        mid_x = (p1.x() + p2.x()) / 2
        mid_y = (p1.y() + p2.y()) / 2
        self.text.setPos(mid_x, mid_y)

    def remove(self):
        self.scene.removeItem(self.line)
        self.scene.removeItem(self.handle_start)
        self.scene.removeItem(self.handle_end)
        self.scene.removeItem(self.text)

class MeasurementCanvas(QGraphicsView):
    scale_defined = Signal(float)

    def __init__(self):
        super().__init__()
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        
        self.image_item = None
        self.mode = "SELECT"
        self.pixel_scale = None
        self.unit_name = "units"
        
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
        if self.scale_item: self.scale_item.remove()
        self.scale_item = None
            
        self.scene.clear()
        self.image_item = QGraphicsPixmapItem(pixmap)
        self.scene.addItem(self.image_item)
        self.setSceneRect(self.image_item.boundingRect())
        self.fitInView(self.image_item.boundingRect(), Qt.KeepAspectRatio)
        
        self.pixel_scale = None
        return True

    def set_mode(self, mode):
        self.mode = mode
        if mode == "MOVE":
            self.setDragMode(QGraphicsView.ScrollHandDrag)
        else:
            self.setDragMode(QGraphicsView.NoDrag)
            
        # Update cursor based on mode
        if mode == "SELECT":
            self.setCursor(Qt.ArrowCursor)
        elif mode in ["SET_SCALE", "MEASURE"]:
            self.setCursor(Qt.CrossCursor)

    def wheelEvent(self, event):
        zoom_in_factor = 1.25
        zoom_out_factor = 1 / zoom_in_factor
        if event.angleDelta().y() > 0: self.scale(zoom_in_factor, zoom_in_factor)
        else: self.scale(zoom_out_factor, zoom_out_factor)

    def mousePressEvent(self, event):
        item = self.itemAt(event.pos())
        
        # Panning with middle mouse or right mouse is always nice
        if event.button() in [Qt.MiddleButton, Qt.RightButton]:
            self.setDragMode(QGraphicsView.ScrollHandDrag)
            super().mousePressEvent(event)
            return

        # Handle Selection
        if self.mode == "SELECT" or isinstance(item, MeasurementHandle) or (isinstance(item, QGraphicsLineItem) and item.data(0) == "measurement"):
            if self.selected_measurement:
                self.selected_measurement.set_selected(False)
                self.selected_measurement = None

            if isinstance(item, MeasurementHandle):
                self.selected_measurement = item.parent_measurement
            elif isinstance(item, QGraphicsLineItem) and item.data(0) == "measurement":
                self.selected_measurement = item.data(1)

            if self.selected_measurement:
                self.selected_measurement.set_selected(True)
                super().mousePressEvent(event)
                return

        # Handle Drawing
        if self.mode in ["SET_SCALE", "MEASURE"] and event.button() == Qt.LeftButton:
            self.start_point = self.mapToScene(event.pos())
            color = QColor(0, 255, 0) if self.mode == "SET_SCALE" else QColor(255, 165, 0)
            pen = QPen(color, 2)
            pen.setCosmetic(True)
            
            self.temp_line = QGraphicsLineItem()
            self.temp_line.setPen(pen)
            self.scene.addItem(self.temp_line)
            
            self.temp_text = QGraphicsTextItem()
            self.temp_text.setDefaultTextColor(color)
            self.temp_text.setFont(QFont("Arial", 10))
            self.temp_text.setFlag(QGraphicsItem.ItemIgnoresTransformations)
            self.scene.addItem(self.temp_text)
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.temp_line and self.start_point:
            end_point = self.mapToScene(event.pos())
            self.temp_line.setLine(self.start_point.x(), self.start_point.y(), end_point.x(), end_point.y())
            dist_px = math.sqrt((self.start_point.x() - end_point.x())**2 + (self.start_point.y() - end_point.y())**2)
            if self.pixel_scale and self.mode == "MEASURE":
                real_dist = dist_px / self.pixel_scale
                self.temp_text.setPlainText(f"{real_dist:.2f} {self.unit_name}")
            else:
                self.temp_text.setPlainText(f"{dist_px:.1f} px")
            self.temp_text.setPos(end_point.x(), end_point.y())
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.temp_line and self.start_point:
            end_point = self.mapToScene(event.pos())
            dist_px = math.sqrt((self.start_point.x() - end_point.x())**2 + (self.start_point.y() - end_point.y())**2)
            
            if dist_px > 5:
                if self.mode == "SET_SCALE":
                    self.scale_defined.emit(dist_px)
                    if self.scale_item: self.scale_item.remove()
                    self.scale_item = MeasurementItem(self.scene, self.start_point, end_point, None, "REF", QColor(0, 255, 0), is_scale=True)
                elif self.mode == "MEASURE":
                    m_item = MeasurementItem(self.scene, self.start_point, end_point, self.pixel_scale, self.unit_name)
                    self.measurements.append(m_item)
            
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
            self.selected_measurement.remove()
            if self.selected_measurement in self.measurements:
                self.measurements.remove(self.selected_measurement)
            self.selected_measurement = None

    def clear_measurements(self):
        for m in self.measurements:
            m.remove()
        self.measurements = []
        
    def set_pixel_scale(self, px_dist, real_dist, units):
        self.pixel_scale = px_dist / real_dist
        self.unit_name = units
        if self.scale_item:
            self.scale_item.update_measurement()
        for m in self.measurements:
            m.pixel_scale = self.pixel_scale
            m.unit_name = self.unit_name
            m.update_measurement()
