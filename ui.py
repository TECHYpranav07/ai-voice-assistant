import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton, QScrollArea, QFrame, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QRectF
from PyQt6.QtGui import QFont, QColor, QPainter, QPen, QBrush, QLinearGradient, QRadialGradient, QPainterPath

# ─── Import existing modules ───────────────────────────────────────────
from stt import listen
from tts import speak
from llm import ask_llm
from command_router import route_command
from wake_words import listen_for_wake_word


# ─── Worker thread ──────────────────────────────────
class AssistantWorker(QThread):
    status_changed   = pyqtSignal(str)   
    transcript_ready = pyqtSignal(str, str)  

    def __init__(self):
        super().__init__()
        self._running = True

    def stop(self):
        self._running = False

    def run(self):
        self.status_changed.emit("wake")
        self.transcript_ready.emit("system", "Say  \"Hello\"  to begin…")

        is_awake = False

        while self._running:
            if not is_awake:
                self.status_changed.emit("wake")
                if not listen_for_wake_word():
                    continue
                is_awake = True
                self.transcript_ready.emit("jarvis", "I'm listening…")

            self.status_changed.emit("listening")

            user_input = listen()
            if not user_input:
                continue

            self.transcript_ready.emit("user", user_input)

            if "exit" in user_input or "quit" in user_input:
                self.status_changed.emit("idle")
                self.transcript_ready.emit("jarvis", "Goodbye!")
                speak("Goodbye!")
                self._running = False
                break
                
            if "sleep" in user_input or "stop listening" in user_input:
                is_awake = False
                self.transcript_ready.emit("jarvis", "Going to sleep. Say 'Hello' to wake me up.")
                speak("Going to sleep.")
                continue

            self.status_changed.emit("thinking")
            cmd_response = route_command(user_input)

            if cmd_response:
                response = cmd_response
            else:
                response = ask_llm("Answer shortly: " + user_input)

            self.transcript_ready.emit("jarvis", response)
            self.status_changed.emit("speaking")
            speak(response)

        self.status_changed.emit("idle")


# ─── Premium Animated orb widget ───────────────────────────────────────────────
class OrbWidget(QWidget):
    STATE_COLORS = {
        "idle":      ("#1e1e2f", "#11111a", "#0a0a0f"),
        "wake":      ("#2b5876", "#4e4376", "#1a1a2e"),
        "listening": ("#00f2fe", "#4facfe", "#002244"),
        "thinking":  ("#f6d365", "#fda085", "#331100"),
        "speaking":  ("#43e97b", "#38f9d7", "#003311"),
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(220, 220)
        self._state   = "idle"
        self._radius  = 60
        self._pulse   = 0.0
        self._dir     = 1

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(30)

    def set_state(self, state: str):
        self._state = state
        self.update()

    def _animate(self):
        speed = {"idle": 0.2, "wake": 0.4, "listening": 1.2,
                 "thinking": 2.5, "speaking": 1.0}.get(self._state, 0.5)
        self._pulse += speed * self._dir
        if self._pulse >= 18 or self._pulse <= 0:
            self._dir *= -1
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        c1, c2, c3 = self.STATE_COLORS.get(self._state, self.STATE_COLORS["idle"])
        cx, cy = self.width() // 2, self.height() // 2
        r = int(self._radius + self._pulse)

        # Draw outer subtle glow rings
        for i in range(4, 0, -1):
            alpha = int(40 / i)
            c = QColor(c2)
            c.setAlpha(alpha)
            painter.setPen(QPen(c, i * 4))
            painter.drawEllipse(cx - r - i * 8, cy - r - i * 8,
                                (r + i * 8) * 2, (r + i * 8) * 2)

        # Draw radial gradient core
        grad = QRadialGradient(cx, cy, r)
        grad.setColorAt(0, QColor(c1))
        grad.setColorAt(0.7, QColor(c2))
        grad.setColorAt(1, QColor(c3))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(grad))
        painter.drawEllipse(cx - r, cy - r, r * 2, r * 2)

        # Draw inner highlight (glass reflection)
        hi_path = QPainterPath()
        hi_path.addEllipse(cx - r + 10, cy - r + 5, r * 2 - 20, r - 10)
        hi_grad = QLinearGradient(0, cy - r, 0, cy)
        hi_grad.setColorAt(0, QColor(255, 255, 255, 60))
        hi_grad.setColorAt(1, QColor(255, 255, 255, 0))
        painter.setBrush(QBrush(hi_grad))
        painter.drawPath(hi_path)


# ─── Modern Transcript bubble ────────────────────────────────────────────────
class BubbleWidget(QFrame):
    def __init__(self, role: str, text: str, parent=None):
        super().__init__(parent)
        self.setObjectName("bubble")

        is_user = role == "user"
        is_sys  = role == "system"

        lbl = QLabel(text)
        lbl.setWordWrap(True)
        lbl.setFont(QFont("Segoe UI", 11))

        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 10)

        if is_sys:
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("color: #777799; font-style: italic;")
            layout.addWidget(lbl)
        elif is_user:
            layout.addStretch()
            lbl.setStyleSheet(
                "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #005c97, stop:1 #363795);"
                "color: white; border-radius: 14px; padding: 10px 16px;"
            )
            layout.addWidget(lbl)
        else:
            lbl.setStyleSheet(
                "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1e1e2f, stop:1 #2a2a40);"
                "color: #00f2fe; border-radius: 14px; padding: 10px 16px; border: 1px solid #3a3a5a;"
            )
            layout.addWidget(lbl)
            layout.addStretch()


# ─── Custom Frameless Main Window ─────────────────────────────────────────────
class JarvisWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("J.A.R.V.I.S")
        self.setMinimumSize(480, 750)
        
        # Premium Frameless & Transparent settings
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self._worker = None
        self._drag_pos = None

        self._build_ui()
        self._apply_styles()

        # Auto start immediately
        QTimer.singleShot(500, self._start)

    def _build_ui(self):
        # We need a central widget that will draw the rounded background
        self.root = QWidget()
        self.root.setObjectName("rootWidget")
        self.setCentralWidget(self.root)
        
        root_layout = QVBoxLayout(self.root)
        root_layout.setContentsMargins(15, 15, 15, 15) # Leave space for drop shadow
        root_layout.setSpacing(0)

        # Drop shadow for the whole window
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 150))
        shadow.setOffset(0, 5)
        self.root.setGraphicsEffect(shadow)

        # Custom header (draggable)
        header = QWidget()
        header.setFixedHeight(50)
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(20, 0, 15, 0)
        
        title = QLabel("J.A.R.V.I.S")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00f2fe; letter-spacing: 2px;")
        
        # Minimalist Close Button
        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(30, 30)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setObjectName("btnClose")
        self.btn_close.clicked.connect(self.close)

        h_lay.addWidget(title)
        h_lay.addStretch()
        h_lay.addWidget(self.btn_close)

        # Orb area
        orb_area = QWidget()
        orb_lay = QVBoxLayout(orb_area)
        orb_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        orb_lay.setContentsMargins(0, 20, 0, 10)
        self._orb = OrbWidget()
        orb_lay.addWidget(self._orb, alignment=Qt.AlignmentFlag.AlignCenter)

        self._status_lbl = QLabel("INITIALIZING...")
        self._status_lbl.setObjectName("statusLbl")
        self._status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        orb_lay.addWidget(self._status_lbl)

        # Transcript area
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setObjectName("transcript")
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._transcript_container = QWidget()
        self._transcript_container.setStyleSheet("background: transparent;")
        self._transcript_layout = QVBoxLayout(self._transcript_container)
        self._transcript_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._transcript_layout.setSpacing(8)
        self._transcript_layout.setContentsMargins(10, 10, 10, 10)
        self._scroll.setWidget(self._transcript_container)
        
        # Clear Button (Optional subtle control)
        ctrl_area = QWidget()
        ctrl_area.setFixedHeight(40)
        c_lay = QHBoxLayout(ctrl_area)
        c_lay.setContentsMargins(0, 0, 10, 0)
        self.btn_clear = QPushButton("Clear Chat")
        self.btn_clear.setObjectName("btnClear")
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.clicked.connect(self._clear_transcript)
        c_lay.addStretch()
        c_lay.addWidget(self.btn_clear)

        # Assemble
        root_layout.addWidget(header)
        root_layout.addWidget(orb_area)
        root_layout.addWidget(self._scroll, stretch=1)
        root_layout.addWidget(ctrl_area)

    def paintEvent(self, event):
        # Draw the sleek dark glass background for the frameless window
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        path = QPainterPath()
        # Draw background inside the margins (due to drop shadow)
        rect = QRectF(self.rect().adjusted(10, 10, -10, -10))
        path.addRoundedRect(rect, 20, 20)
        
        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0, QColor("#11111a"))
        grad.setColorAt(1, QColor("#09090e"))
        
        painter.fillPath(path, grad)
        
        # Subtle border
        painter.setPen(QPen(QColor("#2a2a3a"), 1))
        painter.drawPath(path)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def _apply_styles(self):
        self.setStyleSheet("""
            #rootWidget {
                background: transparent;
            }
            #statusLbl {
                color: #8888aa;
                letter-spacing: 3px;
                margin-top: 10px;
            }
            #transcript {
                background: transparent;
                border: none;
                border-top: 1px solid #1a1a2a;
            }
            #btnClose {
                background: transparent;
                color: #555577;
                border: none;
                font-weight: bold;
                font-size: 14px;
            }
            #btnClose:hover {
                color: #ff4c4c;
            }
            #btnClear {
                background: transparent;
                color: #555577;
                border: none;
                font-size: 11px;
            }
            #btnClear:hover {
                color: #00f2fe;
            }
        """)

    def _start(self):
        self._status_lbl.setText("WAKING UP...")
        self._worker = AssistantWorker()
        self._worker.status_changed.connect(self._on_status)
        self._worker.transcript_ready.connect(self._on_transcript)
        self._worker.start()

    def _stop(self):
        if self._worker:
            self._worker.stop()
            self._worker.wait()

    def _clear_transcript(self):
        while self._transcript_layout.count():
            item = self._transcript_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _on_status(self, state: str):
        labels = {
            "idle":      "OFFLINE",
            "wake":      "WAITING FOR 'HELLO'",
            "listening": "LISTENING...",
            "thinking":  "THINKING...",
            "speaking":  "SPEAKING...",
        }
        self._status_lbl.setText(labels.get(state, state.upper()))
        self._orb.set_state(state)

    def _on_transcript(self, role: str, text: str):
        bubble = BubbleWidget(role, text)
        self._transcript_layout.addWidget(bubble)
        # Auto-scroll
        QTimer.singleShot(50, lambda: self._scroll.verticalScrollBar().setValue(
            self._scroll.verticalScrollBar().maximum()
        ))

    def closeEvent(self, event):
        self._stop()
        event.accept()


# ─── Entry point (Called from main.py) ───────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = JarvisWindow()
    win.show()
    sys.exit(app.exec())