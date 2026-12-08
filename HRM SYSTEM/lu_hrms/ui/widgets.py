"""Reusable premium glass-inspired widgets."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap, QFont
from PySide6.QtWidgets import QGraphicsDropShadowEffect
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget, QSizePolicy


class GlassCard(QFrame):
    def __init__(self, parent=None, soft: bool = False):
        super().__init__(parent)
        self.setObjectName("softCard" if soft else "glassCard")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 68))
        self.setGraphicsEffect(shadow)


class StatCard(GlassCard):
    def __init__(self, label: str, value: str | int, hint: str, accent: str = "#72b7f2", parent=None):
        super().__init__(parent)
        self.setMinimumHeight(132)
        layout = QVBoxLayout(self); layout.setContentsMargins(18, 16, 18, 15); layout.setSpacing(5)
        top = QLabel("●")
        top.setStyleSheet(f"color:{accent};font-size:13pt;")
        top.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.label = QLabel(label); self.label.setObjectName("statLabel")
        self.value = QLabel(str(value)); self.value.setObjectName("statValue")
        self.hint = QLabel(hint); self.hint.setObjectName("statHint")
        layout.addWidget(top); layout.addWidget(self.label); layout.addWidget(self.value); layout.addWidget(self.hint)

    def set_value(self, value: str | int, hint: str | None = None):
        self.value.setText(str(value))
        if hint is not None: self.hint.setText(hint)


class AvatarLabel(QWidget):
    def __init__(self, name: str, photo_path: str = "", size: int = 42, parent=None):
        super().__init__(parent)
        self.name = name or "User"
        self.photo_path = photo_path or ""
        self.size = size
        self.setFixedSize(size, size)

    def set_photo(self, path: str):
        self.photo_path = path or ""
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self); painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(1, 1, self.width() - 2, self.height() - 2)
        path = QPainterPath(); path.addEllipse(rect)
        painter.setClipPath(path)
        pix = QPixmap(self.photo_path) if self.photo_path and Path(self.photo_path).exists() else QPixmap()
        if not pix.isNull():
            scaled = pix.scaled(self.size, self.size, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                Qt.TransformationMode.SmoothTransformation)
            x = (scaled.width() - self.size) // 2; y = (scaled.height() - self.size) // 2
            painter.drawPixmap(0, 0, scaled, x, y, self.size, self.size)
        else:
            palette = ["#477eaf", "#6a68a8", "#378d8a", "#a47d54", "#8b648e"]
            idx = sum(ord(c) for c in self.name) % len(palette)
            painter.fillRect(self.rect(), QColor(palette[idx]))
            initials = "".join(p[0] for p in self.name.split()[:2]).upper() or "LU"
            painter.setPen(QColor("#ffffff")); font = QFont("Segoe UI", max(9, self.size // 3), QFont.Weight.Bold)
            painter.setFont(font); painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, initials)
        painter.setClipping(False)
        painter.setPen(QColor(174, 211, 247, 125)); painter.drawEllipse(rect)


class MiniBarChart(QWidget):
    def __init__(self, values: list[dict] | None = None, parent=None):
        super().__init__(parent)
        self.values = values or []
        self.setMinimumHeight(170)

    def set_values(self, values: list[dict]):
        self.values = values
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self); painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(12, 12, -12, -28)
        if not self.values:
            painter.setPen(QColor("#a8bfd9")); painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "No attendance records yet")
            return
        max_val = max([v["count"] for v in self.values] + [1])
        n = len(self.values); gap = 14; bar_w = max(16, (rect.width() - gap * (n - 1)) / n)
        for i, v in enumerate(self.values):
            h = (rect.height() - 25) * v["count"] / max_val
            x = rect.x() + i * (bar_w + gap); y = rect.y() + rect.height() - h - 22
            color = QColor("#61b6ed") if i == n - 1 else QColor("#477fb1")
            painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(color)
            painter.drawRoundedRect(QRectF(x, y, bar_w, max(5, h)), 6, 6)
            painter.setPen(QColor("#dcecff")); painter.drawText(QRectF(x - 4, rect.y() + rect.height() - 18, bar_w + 8, 18), Qt.AlignmentFlag.AlignCenter, v["day"])
            if v["count"]:
                painter.drawText(QRectF(x - 5, y - 20, bar_w + 10, 18), Qt.AlignmentFlag.AlignCenter, str(v["count"]))
