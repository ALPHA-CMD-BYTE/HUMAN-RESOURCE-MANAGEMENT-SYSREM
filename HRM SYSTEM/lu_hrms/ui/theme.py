"""Visual theme for LU-HRMS glass-inspired desktop interface."""
from PySide6.QtGui import QColor, QPalette, QFont
from PySide6.QtWidgets import QApplication


APP_QSS = r"""
* { font-family: 'Segoe UI', 'Aptos', sans-serif; font-size: 10pt; }
QMainWindow, QWidget#appRoot { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #08172d, stop:0.55 #102b4a, stop:1 #142f55); color: #edf4ff; }
QWidget { color: #edf4ff; }
QFrame#sidebar { background: rgba(7, 20, 39, 225); border: 1px solid rgba(185,211,242,45); border-radius: 20px; }
QFrame#topbar { background: rgba(255,255,255,17); border: 1px solid rgba(205,225,248,48); border-radius: 16px; }
QFrame.glassCard { background: rgba(255,255,255,20); border: 1px solid rgba(210,230,255,55); border-radius: 18px; }
QFrame.softCard { background: rgba(17,43,70,190); border: 1px solid rgba(185,211,242,38); border-radius: 16px; }
QLabel#brandTitle { font-size: 19pt; font-weight: 800; color: #ffffff; letter-spacing: 1px; }
QLabel#brandSub { font-size: 8pt; color: #9fb8d5; letter-spacing: 2px; }
QLabel#pageTitle { font-size: 22pt; font-weight: 750; color: #ffffff; }
QLabel#pageSubtitle { color: #9fb4d0; font-size: 9pt; }
QLabel#muted { color: #9fb4d0; }
QLabel#statValue { font-size: 25pt; font-weight: 800; color: #ffffff; }
QLabel#statLabel { font-size: 9pt; color: #b8cce3; }
QLabel#statHint { font-size: 8pt; color: #91a9c6; }
QLabel#sectionTitle { font-size: 12pt; font-weight: 700; color: #f7fbff; }
QLabel#roleChip { background: rgba(104,163,224,40); border: 1px solid rgba(124,180,235,80); border-radius: 10px; padding: 5px 10px; color: #d9ecff; font-weight: 600; }
QPushButton { background: rgba(255,255,255,20); border: 1px solid rgba(206,226,250,55); border-radius: 10px; padding: 9px 14px; color: #eef6ff; font-weight: 600; }
QPushButton:hover { background: rgba(105,166,228,75); border-color: rgba(151,201,255,160); }
QPushButton:pressed { background: rgba(64,125,190,135); }
QPushButton:disabled { color: #7186a0; background: rgba(255,255,255,8); }
QPushButton#primaryButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #3c8fe8, stop:1 #5b75e7); border: 1px solid #81b7f3; color: white; }
QPushButton#primaryButton:hover { background: #599ff0; }
QPushButton#dangerButton { background: rgba(197,82,102,45); border: 1px solid rgba(239,133,150,120); color: #ffdce2; }
QPushButton#navButton { text-align: left; background: transparent; border: 1px solid transparent; border-radius: 11px; padding: 11px 13px; color: #b7c9df; }
QPushButton#navButton:hover { background: rgba(255,255,255,18); color: #ffffff; }
QPushButton#navButton:checked { background: rgba(91,145,208,72); border: 1px solid rgba(145,192,240,95); color: #ffffff; }
QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox, QTextEdit, QPlainTextEdit { background: rgba(7,22,41,190); border: 1px solid rgba(182,209,240,62); border-radius: 9px; padding: 9px 10px; color: #f3f8ff; selection-background-color: #477fba; }
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus, QPlainTextEdit:focus { border: 1px solid #82bbf4; background: rgba(9,29,53,225); }
QComboBox QAbstractItemView { background: #193553; color: #f4f8ff; selection-background-color: #3e79b8; border: 1px solid #6387ac; }
QTableWidget, QTreeWidget, QListWidget { background: rgba(8,24,43,145); alternate-background-color: rgba(255,255,255,10); border: 1px solid rgba(190,215,244,48); border-radius: 12px; gridline-color: rgba(177,205,237,28); color: #edf4ff; selection-background-color: rgba(70,131,194,130); selection-color: #ffffff; }
QHeaderView::section { background: rgba(67,103,143,170); color: #dbeaff; border: none; border-bottom: 1px solid rgba(193,217,245,55); padding: 10px; font-weight: 700; }
QTableWidget::item { padding: 7px; border-bottom: 1px solid rgba(200,220,245,16); }
QScrollBar:vertical { background: rgba(255,255,255,7); width: 9px; margin: 2px; border-radius: 4px; }
QScrollBar::handle:vertical { background: rgba(155,190,228,110); min-height: 22px; border-radius: 4px; }
QScrollBar:horizontal { background: rgba(255,255,255,7); height: 9px; margin: 2px; border-radius: 4px; }
QScrollBar::handle:horizontal { background: rgba(155,190,228,110); min-width: 22px; border-radius: 4px; }
QProgressBar { background: rgba(0,0,0,60); border: 1px solid rgba(190,215,244,40); border-radius: 6px; height: 10px; text-align: center; }
QProgressBar::chunk { background: #66b6ed; border-radius: 5px; }
QToolTip { background: #203d5c; color: #ffffff; border: 1px solid #7da8d4; padding: 5px; }
QDialog { background: #102945; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 16px; height: 16px; }
"""


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(APP_QSS)
    palette = app.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#0d2038"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#edf4ff"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#102945"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#193553"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#edf4ff"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#294c70"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#ffffff"))
    app.setPalette(palette)
