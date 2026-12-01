
import sys
from PySide6.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout
from PySide6.QtCore import Qt


app = QApplication(sys.argv)

window = QWidget()
window.setWindowTitle("YST")
window.resize(500, 300)

layout = QVBoxLayout(window)

title = QLabel("YST")
title.setAlignment(Qt.AlignmentFlag.AlignCenter)
title.setStyleSheet("font-size: 28px; font-weight: bold;")

layout.addWidget(title)

window.show()

sys.exit(app.exec())
