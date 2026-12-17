from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtCore import QPointF

TRASH = "M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"
FOLDER = "M3 6h6l2 3h10v10H3z"
PLAY = "M7 4l13 8-13 8z"

def icon(path, color="#cfd1d6"):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" '
           f'fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" '
           f'stroke-linejoin="round"><path d="{path}"/></svg>')
    pix = QPixmap()
    pix.loadFromData(svg.encode())
    return QIcon(pix)

def app_pixmap():
    pix = QPixmap(256, 256)
    pix.fill(Qt.transparent)
    q = QPainter(pix)
    q.setRenderHint(QPainter.Antialiasing)
    gradient = QLinearGradient(0, 0, 256, 256)
    gradient.setColorAt(0, QColor("#5b9bf0"))
    gradient.setColorAt(1, QColor("#2450a6"))
    q.setPen(Qt.NoPen)
    q.setBrush(gradient)
    q.drawRoundedRect(6, 6, 244, 244, 58, 58)
    q.setBrush(Qt.white)
    q.drawRoundedRect(108, 48, 40, 92, 10, 10)
    q.drawPolygon(QPolygonF([QPointF(66, 118), QPointF(190, 118), QPointF(128, 180)]))
    q.setBrush(Qt.NoBrush)
    q.setPen(QPen(Qt.white, 20, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    q.drawPolyline(QPolygonF([QPointF(60, 176), QPointF(60, 204), QPointF(196, 204), QPointF(196, 176)]))
    q.end()
    return pix
