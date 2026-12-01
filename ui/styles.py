from PySide6 import QtGui as qg
from PySide6 import QtWidgets as qw

def get_font():
    families = qg.QFontDatabase.families()
    candidates = [
        "Malgun Gothic",
        "맑은 고딕",
        "Noto Sans CJK KR",
        "Noto Sans KR",
        "NanumGothic",
        "DejaVu Sans",
    ]
    for name in candidates:
        if name in families:
            return name
    return qw.QApplication.font().family()

def set_style(app):
    font = qg.QFont(get_font())
    font.setPointSize(10)
    app.setFont(font)
    app.setStyleSheet("""
        QMainWindow {
            background: #F5F6F8;
        }

        QWidget {
            color: #1E293B;
        }

        QPushButton {
            border: none;
            padding: 12px;
            text-align: left;
            background: transparent;
        }

        QPushButton:hover {
            background: #E8EDF5;
        }

        QLineEdit, QComboBox, QSpinBox {
            background: white;
            border: 1px solid #CBD5E1;
            padding: 8px;
        }

        QTableWidget {
            background: white;
            border: 1px solid #E2E8F0;
            gridline-color: #E2E8F0;
        }
    """)
