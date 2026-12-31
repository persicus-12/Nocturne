import sys
from PySide6.QtWidgets import QApplication
from app.ui.main_window import MainWindow, TranslatorBus
from app.i18n.service import I18n

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Nocturne")
    app.setStyle("Fusion")
    i18n = I18n(lang="fa")  # پیش‌فرض فارسی؛ بعداً از تنظیمات کاربر می‌خوانیم
    bus = TranslatorBus()
    w = MainWindow(i18n, bus)
    w.resize(1360, 860)
    w.show()
    sys.exit(app.exec())
