import sys
from PyQt6.QtWidgets import QApplication
from ui import JarvisWindow

def main():
    app = QApplication(sys.argv)
    
    # We use Fusion style for sleekness, but all drawing is handled directly in ui.py now
    app.setStyle("Fusion")

    win = JarvisWindow()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()