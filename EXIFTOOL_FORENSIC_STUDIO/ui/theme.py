"""Design system: dark black + neon green (default) and a light variant."""
from __future__ import annotations

from string import Template

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication

DARK = dict(
    bg="#080D0A", sidebar="#060A07", panel="#101A13", panel2="#142219",
    accent="#39FF14", accent2="#00FF88", text="#E4F5E8", muted="#91A99A",
    border="#24452B", warn="#FACC15", error="#FF4545", sel="#1E4A28",
    on_accent="#04120A", hover="#183021",
)
LIGHT = dict(
    bg="#F2F6F3", sidebar="#E3ECE6", panel="#FFFFFF", panel2="#E9F1EC",
    accent="#0A8F2D", accent2="#067A3A", text="#11201A", muted="#587064",
    border="#BFD2C5", warn="#9A6B00", error="#C62828", sel="#CFE8D6",
    on_accent="#FFFFFF", hover="#DCEBE1",
)

_current = dict(DARK)
_mode = "dark"


def mode() -> str:
    return _mode


def color(name: str) -> str:
    return _current[name]


_QSS = Template("""
QMainWindow, QDialog, QMessageBox { background: $bg; }
QWidget { color: $text; font-size: 10pt; }
QWidget#Page, QWidget#PageHost, QScrollArea, QScrollArea > QWidget > QWidget { background: $bg; }
QLabel { background: transparent; }
QLabel#PageTitle { font-size: 20pt; font-weight: 700; color: $accent; }
QLabel#PageSubtitle, QLabel#Muted { color: $muted; }
QLabel#SectionTitle { font-size: 11pt; font-weight: 600; color: $accent2; }
QLabel#StatTitle { color: $muted; font-size: 9pt; }
QLabel#StatValue { font-size: 15pt; font-weight: 700; color: $text; }
QLabel#StatValue[level="ok"] { color: $accent; }
QLabel#StatValue[level="warn"] { color: $warn; }
QLabel#StatValue[level="error"] { color: $error; }
QLabel#Brand { color: $accent; font-size: 13pt; font-weight: 800; }
QLabel#BrandSub { color: $muted; font-size: 8pt; }
QLabel#Verdict { font-size: 18pt; font-weight: 800; }
QLabel[banner="info"], QLabel[banner="warn"], QLabel[banner="error"], QLabel[banner="ok"] {
    background: $panel2; border: 1px solid $border; border-radius: 4px; padding: 8px 10px; }
QLabel[banner="info"] { border-left: 3px solid $accent2; }
QLabel[banner="ok"] { border-left: 3px solid $accent; }
QLabel[banner="warn"] { border-left: 3px solid $warn; }
QLabel[banner="error"] { border-left: 3px solid $error; }

QFrame#Sidebar { background: $sidebar; border-right: 1px solid $border; }
QPushButton#NavButton { text-align: left; padding: 10px 14px; border: none; border-left: 3px solid transparent;
    border-radius: 0; background: transparent; color: $muted; }
QPushButton#NavButton:hover { background: $panel2; color: $text; }
QPushButton#NavButton:checked { background: $panel; color: $accent; border-left: 3px solid $accent; font-weight: 600; }
QFrame[card="true"] { background: $panel; border: 1px solid $border; border-radius: 8px; }
QFrame[card="true"]:hover { border-color: $border; }
QFrame#StatusDot { border-radius: 5px; min-width: 10px; max-width: 10px; min-height: 10px; max-height: 10px; background: $muted; }
QFrame#StatusDot[level="ok"] { background: $accent; }
QFrame#StatusDot[level="warn"] { background: $warn; }
QFrame#StatusDot[level="error"] { background: $error; }

QPushButton { background: $panel2; border: 1px solid $border; border-radius: 6px; padding: 7px 14px; color: $text; }
QPushButton:hover { border-color: $accent; color: $accent; background: $hover; }
QPushButton:pressed { background: $border; }
QPushButton:disabled { color: $muted; border-color: $border; background: $panel; }
QPushButton[primary="true"] { background: $accent; color: $on_accent; border: 1px solid $accent; font-weight: 600; }
QPushButton[primary="true"]:hover { background: $accent2; border-color: $accent2; color: $on_accent; }
QPushButton[primary="true"]:disabled { background: $border; color: $muted; border-color: $border; }
QPushButton[danger="true"]:hover { border-color: $error; color: $error; }

QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox { background: $panel2; border: 1px solid $border;
    border-radius: 6px; padding: 6px 8px; selection-background-color: $sel; selection-color: $text; }
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus { border: 1px solid $accent; }
QLineEdit:read-only { color: $text; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox::down-arrow { image: none; border-left: 5px solid transparent; border-right: 5px solid transparent;
    border-top: 6px solid $accent; margin-right: 10px; width: 0px; height: 0px; }
QComboBox QAbstractItemView { background: $panel2; border: 1px solid $border; selection-background-color: $sel;
    selection-color: $text; outline: 0; }
QCheckBox, QRadioButton { spacing: 8px; background: transparent; }
QCheckBox::indicator, QRadioButton::indicator { width: 16px; height: 16px; border: 1px solid $border; background: $panel2; border-radius: 4px; }
QRadioButton::indicator { border-radius: 9px; }
QCheckBox::indicator:hover, QRadioButton::indicator:hover { border-color: $accent; }
QCheckBox::indicator:checked, QRadioButton::indicator:checked { background: $accent; border-color: $accent; }
QGroupBox { border: 1px solid $border; border-radius: 8px; margin-top: 14px; padding: 12px 10px 8px 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: $accent2; font-weight: 600; }

QTreeWidget, QTableWidget, QListWidget, QTextBrowser { background: $panel; border: 1px solid $border; border-radius: 6px;
    alternate-background-color: $panel2; gridline-color: $border; selection-background-color: $sel;
    selection-color: $text; outline: 0; }
QTreeWidget::item, QTableWidget::item, QListWidget::item { padding: 4px 2px; }
QTreeWidget::item:hover, QTableWidget::item:hover, QListWidget::item:hover { background: $hover; }
QTreeWidget::item:selected, QTableWidget::item:selected, QListWidget::item:selected { background: $sel; color: $text; }
QHeaderView::section { background: $panel2; color: $muted; padding: 6px 8px; border: none;
    border-bottom: 1px solid $border; border-right: 1px solid $border; font-weight: 600; }
QTableCornerButton::section { background: $panel2; border: none; }
QTabWidget::pane { border: 1px solid $border; border-radius: 6px; top: -1px; background: $panel; }
QTabBar::tab { background: $panel2; color: $muted; padding: 8px 16px; border: 1px solid $border; border-bottom: none;
    border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 2px; }
QTabBar::tab:selected { color: $accent; background: $panel; }
QTabBar::tab:hover { color: $text; }
QProgressBar { background: $panel2; border: 1px solid $border; border-radius: 6px; text-align: center; color: $text; min-height: 16px; }
QProgressBar::chunk { background: $accent; border-radius: 5px; }
QScrollBar:vertical { background: transparent; width: 12px; margin: 0; }
QScrollBar::handle:vertical { background: $border; min-height: 28px; border-radius: 5px; margin: 2px; }
QScrollBar::handle:vertical:hover { background: $accent; }
QScrollBar:horizontal { background: transparent; height: 12px; margin: 0; }
QScrollBar::handle:horizontal { background: $border; min-width: 28px; border-radius: 5px; margin: 2px; }
QScrollBar::handle:horizontal:hover { background: $accent; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0px; height: 0px; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QSplitter::handle { background: $border; }
QMenu { background: $panel2; border: 1px solid $border; padding: 4px; }
QMenu::item { padding: 6px 24px; border-radius: 4px; }
QMenu::item:selected { background: $sel; }
QToolTip { background: $panel2; color: $text; border: 1px solid $accent; padding: 4px 6px; }
QStatusBar { background: $sidebar; color: $muted; border-top: 1px solid $border; }
QStatusBar::item { border: none; }
""")


def build_stylesheet(name: str) -> str:
    return _QSS.safe_substitute(DARK if name == "dark" else LIGHT)


def _palette(c: dict) -> QPalette:
    p = QPalette()
    q = QColor
    p.setColor(QPalette.ColorRole.Window, q(c["bg"]))
    p.setColor(QPalette.ColorRole.WindowText, q(c["text"]))
    p.setColor(QPalette.ColorRole.Base, q(c["panel"]))
    p.setColor(QPalette.ColorRole.AlternateBase, q(c["panel2"]))
    p.setColor(QPalette.ColorRole.Text, q(c["text"]))
    p.setColor(QPalette.ColorRole.Button, q(c["panel2"]))
    p.setColor(QPalette.ColorRole.ButtonText, q(c["text"]))
    p.setColor(QPalette.ColorRole.Highlight, q(c["sel"]))
    p.setColor(QPalette.ColorRole.HighlightedText, q(c["text"]))
    p.setColor(QPalette.ColorRole.ToolTipBase, q(c["panel2"]))
    p.setColor(QPalette.ColorRole.ToolTipText, q(c["text"]))
    p.setColor(QPalette.ColorRole.PlaceholderText, q(c["muted"]))
    p.setColor(QPalette.ColorRole.Link, q(c["accent2"]))
    return p


def apply_theme(app: QApplication, name: str) -> None:
    global _current, _mode
    _mode = "light" if name == "light" else "dark"
    _current = dict(LIGHT if _mode == "light" else DARK)
    app.setStyle("Fusion")
    app.setPalette(_palette(_current))
    app.setStyleSheet(build_stylesheet(_mode))


def base_font() -> QFont:
    f = QFont()
    f.setFamilies(["Segoe UI", "Inter", "Arial"])
    f.setPointSize(10)
    return f


def mono_font(point_size: int = 10) -> QFont:
    f = QFont()
    f.setFamilies(["Cascadia Mono", "Consolas", "Courier New"])
    f.setStyleHint(QFont.StyleHint.Monospace)
    f.setPointSize(point_size)
    return f
