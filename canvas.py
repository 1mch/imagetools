import math
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, QGraphicsLineItem, QGraphicsTextItem
from PySide6.QtCore import Qt, QPointF, Signal
from PySide6.QtGui import QPixmap, QPen, QColor, QFont, QPainter

class MeasurementCanvas(QGraphicsView):
    # Signals for communicating with the main window
    scale_defined = Signal(float)  # pixel distance
    measurement_made = Signal(float)  # real distance (if scale exists)

    def __init__(self):
        super().__init__()
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        
        self.image_item = None
        self.current_line = None
        self.temp_text = None
        self.mode = "NONE" # NONE, SET_SCALE, MEASURE
        
        self.pixel_scale = None # pixels per unit
        self.unit_name = "units"
        
        self.measurements = []
        
        self.setRenderHint(QPainter.Antialiasing)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setDragMode(QGraphicsView.NoDrag)
        
        self.start_point = None

    def set_image(self, file_path):
        pixmap = QPixmap(file_path)
        if pixmap.isNull():
            return False
        
        self.scene.clear()
        self.image_item = QGraphicsPixmapItem(pixmap)
        self.scene.addItem(self.image_item)
        self.setSceneRect(self.image_item.boundingRect())
        self.fitInView(self.image_item.boundingRect(), Qt.KeepAspectRatio)
        
        self.measurements = []
        self.pixel_scale = None
        return True

    def set_mode(self, mode):
        self.mode = mode
        if mode == "NONE":
            self.setDragMode(QGraphicsView.ScrollHandDrag)
        else:
            self.setDragMode(QGraphicsView.NoDrag)

    def wheelEvent(self, event):
        zoom_in_factor = 1.25
        zoom_out_factor = 1 / zoom_in_factor
        
        if event.angleDelta().y() > 0:
            self.scale(zoom_in_factor, zoom_in_factor)
        else:
            self.scale(zoom_out_factor, zoom_out_factor)

    def mousePressEvent(self, event):
        if self.mode in ["SET_SCALE", "MEASURE"] and event.button() == Qt.LeftButton:
            self.start_point = self.mapToScene(event.pos())
            
            pen = QPen(QColor(0, 255, 0) if self.mode == "SET_SCALE" else QColor(255, 165, 0))
            pen.setWidth(2)
            pen.setCosmetic(True) # Keeps thickness constant regardless of zoom
            
            self.current_line = QGraphicsLineItem()
            self.current_line.setPen(pen)
            self.scene.addItem(self.current_line)
            
            self.temp_text = QGraphicsTextItem()
            self.temp_text.setDefaultTextColor(pen.color())
            self.temp_text.setFont(QFont("Arial", 10))
            self.scene.addItem(self.temp_text)
            
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.current_line and self.start_point:
            end_point = self.mapToScene(event.pos())
            self.current_line.setLine(self.start_point.x(), self.start_point.y(), end_point.x(), end_point.y())
            
            # Show live distance
            dist_px = self._calculate_dist(self.start_point, end_point)
            if self.pixel_scale and self.mode == "MEASURE":
                real_dist = dist_px / self.pixel_scale
                self.temp_text.setPlainText(f"{real_dist:.2f} {self.unit_name}")
            else:
                self.temp_text.setPlainText(f"{dist_px:.1f} px")
            
            self.temp_text.setPos(end_point.x() + 5, end_point.y() + 5)
            
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.current_line and self.start_point:
            end_point = self.mapToScene(event.pos())
            dist_px = self._calculate_dist(self.start_point, end_point)
            
            if dist_px > 1: # Ignore accidental clicks
                if self.mode == "SET_SCALE":
                    self.scale_defined.emit(dist_px)
                    # We keep the line temporarily until confirmed or replaced
                elif self.mode == "MEASURE":
                    if self.pixel_scale:
                        real_dist = dist_px / self.pixel_scale
                        self.measurement_made.emit(real_dist)
                        # Keep the measurement on screen
                        self.measurements.append((self.current_line, self.temp_text))
                    else:
                        self.scene.removeItem(self.current_line)
                        self.scene.removeItem(self.temp_text)
            else:
                self.scene.removeItem(self.current_line)
                self.scene.removeItem(self.temp_text)
                
            self.current_line = None
            self.temp_text = None
            self.start_point = None
            
        super().mouseReleaseEvent(event)

    def _calculate_dist(self, p1, p2):
        return math.sqrt((p1.x() - p2.x())**2 + (p1.y() - p2.y())**2)

    def clear_measurements(self):
        for line, text in self.measurements:
            self.scene.removeItem(line)
            self.scene.removeItem(text)
        self.measurements = []
        
    def set_pixel_scale(self, px_dist, real_dist, units):
        self.pixel_scale = px_dist / real_dist
        self.unit_name = units
        # Clear any previous scale reference lines if needed
        # (For now, we just let the user see their last action)
