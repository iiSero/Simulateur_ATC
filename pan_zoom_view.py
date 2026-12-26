##@namespace pan_zoom_view
"""
    This module defines an interactive view that supports Pan and Zoom functions
    (PanZoomView class)
"""
##\privatesection

import math

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPainter
from PyQt5.QtWidgets import QGraphicsView
from PyQt5.QtCore import QCoreApplication, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QBrush, QColor, QKeySequence, QPainterPath, QPen
from PyQt5.QtWidgets import (QGraphicsEllipseItem, QGraphicsItemGroup,
                             QGraphicsLineItem, QGraphicsPathItem,
                             QGraphicsRectItem, QGraphicsScene, QHBoxLayout,
                             QLabel, QLineEdit, QPushButton, QShortcut,
                             QSlider, QVBoxLayout, QWidget)


class PanZoomView(QGraphicsView):
    """ An interactive view that supports Pan and Zoom functions """

    def __init__(self, scene):
        super().__init__(scene)
        self.setBackgroundBrush(QBrush(QColor("#0A1117")))
        # enable anti-aliasing
        self.setRenderHint(QPainter.Antialiasing)
        # enable drag and drop of the view
        self.setDragMode(self.ScrollHandDrag)
        self.scale(1, -1)
        #self.scene.addLine(-500, 0, 500, 0, QPen(QColor("#3B4C5A")))  # Axe X
        #self.scene.addLine(0, -500, 0, 500, QPen(QColor("#195D95")))  # Axe Y

    def fit_scene_in_view(self):
        """ Make sure the scene is displayed in its entirety by the view """
        self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)

    def zoom_view(self, factor):
        """ This slot updates the zoom factor of the view """
        self.setTransformationAnchor(self.AnchorUnderMouse)
        super().scale(factor, factor)

    def wheelEvent(self, event):
        """ Overrides method in QGraphicsView in order to zoom it when mouse scroll occurs """
        factor = math.pow(1.001, event.angleDelta().y())
        self.zoom_view(factor)

    def drawForeground(self, painter, rect):
        super().drawForeground(painter, rect)

        # 5 NM en pixels en foncton du zoom
        longueur_px = 5.0 * 5.5 * abs(self.transform().m11())

        painter.save()
        painter.resetTransform()

        # Coin inférieur gauche
        x = 20
        y = self.viewport().height() - 25
        x_fin = round(x + longueur_px)

        painter.setPen(QPen(QColor("#FFFFFF"), 2))
        painter.drawLine(x, y, x_fin, y)
        painter.drawLine(x, y - 5, x, y + 5)
        painter.drawLine(x_fin, y - 5, x_fin, y + 5)
        painter.drawText(x, y - 10, "5 nm")

        painter.restore()

##\endprivatesection