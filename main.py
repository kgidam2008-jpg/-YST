import sys
from PySide6 import QtWidgets as qw
from core.database import init_db
from ui.main_window import MainWindow
from ui.styles import set_style

def main():
    init_db()
    app = qw.QApplication(sys.argv)
    set_style(app)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
