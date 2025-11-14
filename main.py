from __future__ import annotations

import os
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, QSize
from PyQt6.QtGui import QFont, QIcon, QPixmap, QPainter, QColor
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

# Ensure QtWebEngine is initialized BEFORE creating the QApplication.
# Some platforms require this import order, otherwise importing WebEngine later
# (e.g., when opening the Movies & TV page) will fail with an import error.
try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: F401
except Exception:
    # Optional: we continue; Movies/TV page will show a friendly message if missing.
    QWebEngineView = None  # type: ignore

from pathlib import Path
from auth import initialize_database, create_user, verify_user, get_db_path, has_any_user
import traceback
from home import HomeWindow


class AuthWindow(QMainWindow):
    """Two-panel Sign In / Sign Up window matching the provided mockups.

    Left: form card with logo and fields.
    Right: message + toggle button and a close X.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PyTune • Sign In")
        self.resize(980, 560)
        self.setMinimumSize(820, 480)
        self.mode: str = "signin"  # or "signup"
        # Database setup
        self.db_path = str(get_db_path(Path.cwd()))
        initialize_database(self.db_path)
        # If no users exist yet, default to Sign Up to avoid confusion
        try:
            if not has_any_user(self.db_path):
                self.mode = "signup"
        except Exception:
            # Fall back to sign in if check fails
            self.mode = "signin"
        self._build_ui()
        self._apply_styles()
        self._update_mode()

    # ----------------------------- UI build ---------------------------------
    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Left panel (form)
        self.left = QFrame()
        self.left.setObjectName("LeftPanel")
        left_layout = QVBoxLayout(self.left)
        left_layout.setContentsMargins(48, 36, 48, 36)
        left_layout.setSpacing(20)

        # Centered logo image (prefer provided assets/pytune_logo.png)
        self.logo_label = QLabel()
        pix, _ = self._load_logo_pixmap()
        if not pix.isNull():
            self.setWindowIcon(QIcon(pix))
        # Increase logo size for stronger visual impact
        scaled = pix.scaledToHeight(200, Qt.TransformationMode.SmoothTransformation)
        self.logo_label.setPixmap(scaled)
        self.logo_label.setMinimumHeight(200)
        left_layout.addWidget(self.logo_label, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Headline
        self.form_title = QLabel("SIGN IN")
        self.form_title.setObjectName("FormTitle")
        self.form_title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        left_layout.addWidget(self.form_title)

        # Form fields grid
        form_grid = QGridLayout()
        form_grid.setVerticalSpacing(14)

        self.username = QLineEdit()
        self.username.setPlaceholderText("Username")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm = QLineEdit()
        self.confirm.setPlaceholderText("Confirm Password")
        self.confirm.setEchoMode(QLineEdit.EchoMode.Password)

        for i, w in enumerate([self.username, self.password, self.confirm]):
            w.setObjectName("FormInput")
            form_grid.addWidget(w, i, 0)

        left_layout.addLayout(form_grid)

        # Primary action button
        self.primary_btn = QPushButton("Log In")
        self.primary_btn.setObjectName("PrimaryBtn")
        self.primary_btn.clicked.connect(self._on_primary)
        left_layout.addWidget(self.primary_btn, alignment=Qt.AlignmentFlag.AlignHCenter)
        left_layout.addStretch(1)

        # Divider
        divider = QFrame()
        divider.setObjectName("Divider")
        divider.setFrameShape(QFrame.Shape.VLine)
        divider.setFixedWidth(2)

        # Right panel
        self.right = QFrame()
        self.right.setObjectName("RightPanel")
        right_layout = QVBoxLayout(self.right)
        right_layout.setContentsMargins(24, 18, 24, 24)
        right_layout.setSpacing(8)

        # Top bar (no extra close button to avoid duplication with system title bar)
        top_bar = QHBoxLayout()
        top_bar.addStretch(1)
        right_layout.addLayout(top_bar)

        # Greeting
        self.greeting = QLabel("HELLO WORLD!")
        self.greeting.setObjectName("Greeting")
        self.greeting.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        right_layout.addStretch(1)
        right_layout.addWidget(self.greeting)
        right_layout.addSpacing(24)

        # Small helper text
        self.helper = QLabel("New User?")
        self.helper.setObjectName("Helper")
        self.helper.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        right_layout.addWidget(self.helper)
        right_layout.addSpacing(12)

        # Toggle button
        self.toggle_btn = QPushButton("SIGN UP")
        self.toggle_btn.setObjectName("ToggleBtn")
        self.toggle_btn.setFixedSize(QSize(160, 40))
        self.toggle_btn.clicked.connect(self._toggle_mode)
        right_layout.addWidget(self.toggle_btn, alignment=Qt.AlignmentFlag.AlignHCenter)
        right_layout.addStretch(2)

        # Compose
        root.addWidget(self.left, 3)
        root.addWidget(divider)
        root.addWidget(self.right, 2)

        # Tab order sensible
        self.setTabOrder(self.username, self.password)
        self.setTabOrder(self.password, self.confirm)
        self.setTabOrder(self.confirm, self.primary_btn)

    # --------------------------- Stylesheet ---------------------------------
    def _apply_styles(self) -> None:
        self.setStyleSheet(
            """
            QWidget { font-family: Segoe UI, Arial; color: #EAEAEA; }

            #LeftPanel { background: #242A31; }
            #RightPanel { background: #3A4358; }
            #Divider { background: #2E7BFF; }

            #BrandPy { font-size: 30px; font-weight: 800; color: #2E7BFF; }
            #BrandTune { font-size: 30px; font-weight: 800; color: #F2C230; }

            #FormTitle { font-size: 24px; font-weight: 800; margin-top: 6px; margin-bottom: 4px; }

            #Greeting { font-size: 22px; font-weight: 800; }
            #Helper { font-size: 12px; color: #C9CFD8; }

            #FormInput { background: #313843; border: 1px solid #3E4652; border-radius: 6px; padding: 10px 12px; color: #E3E8EF; }
            #FormInput:focus { border: 1px solid #2E7BFF; }
            QLineEdit { selection-background-color: #2E7BFF; selection-color: white; }
            QLineEdit::placeholder { color: #9AA3AF; }

            #PrimaryBtn { background: #7F8A96; color: #14181E; border: none; border-radius: 8px; padding: 8px 26px; font-weight: 600; min-width: 120px; }
            #PrimaryBtn:hover { background: #95A1AE; }
            #PrimaryBtn:pressed { background: #6D7680; }

            #ToggleBtn { background: #8C959E; color: #1A1F26; border: none; border-radius: 10px; padding: 8px 18px; font-weight: 700; }
            #ToggleBtn:hover { background: #A1A9B1; }
            #ToggleBtn:pressed { background: #7C858E; }

            #CloseBtn { background: transparent; color: white; font-size: 18px; border: none; }
            #CloseBtn:hover { color: #F2C230; }
        """
        )

        # Left panel preferred width
        self.left.setMinimumWidth(520)

    # ----------------------------- Logic ------------------------------------
    def _toggle_mode(self) -> None:
        self.mode = "signup" if self.mode == "signin" else "signin"
        self._update_mode()

    def _update_mode(self) -> None:
        if self.mode == "signin":
            self.form_title.setText("SIGN IN")
            self.primary_btn.setText("Log In")
            self.greeting.setText("HELLO WORLD!")
            self.helper.setText("New User?")
            self.toggle_btn.setText("SIGN UP")
            self.confirm.hide()
            self.setWindowTitle("PyTune • Sign In")
        else:
            self.form_title.setText("SIGN UP")
            self.primary_btn.setText("Sign Up")
            self.greeting.setText("HELLO FRIEND!")
            self.helper.setText("Have an account?")
            self.toggle_btn.setText("SIGN IN")
            self.confirm.show()
            self.setWindowTitle("PyTune • Sign Up")

    def _on_primary(self) -> None:
        try:
            user = self.username.text().strip()
            pwd = self.password.text()
            if self.mode == "signin":
                ok = verify_user(self.db_path, user, pwd)
                if ok:
                    # Open Home page
                    self._open_home(user)
                else:
                    self._message("Login Failed", "Invalid username or password.", QMessageBox.Icon.Warning)
            else:  # signup
                confirm = self.confirm.text()
                if pwd != confirm:
                    self._message("Passwords Don't Match", "Please confirm the same password.", QMessageBox.Icon.Warning)
                    return
                try:
                    create_user(self.db_path, user, pwd)
                except ValueError as e:
                    self._message("Sign Up Error", str(e), QMessageBox.Icon.Warning)
                    return
                # Go straight to Home after successful sign up
                self._open_home(user)
        except Exception as e:
            tb = traceback.format_exc()
            self._message("Unexpected Error", f"{e}\n\nDetails:\n{tb}", QMessageBox.Icon.Critical)

    # ----------------------------- Assets ------------------------------------
    def _load_logo_pixmap(self) -> tuple[QPixmap, bool]:
        # Try to load from assets/pytune_logo.png; else draw a simple fallback
        candidates = [
            Path.cwd() / "assets" / "pytune_logo.png",
            Path.cwd() / "assets" / "pytune.png",
            Path(__file__).parent / "assets" / "pytune_logo.png",
        ]
        for p in candidates:
            if p.exists():
                pix = QPixmap(str(p))
                if not pix.isNull():
                    return pix, False
        # Fallback: colored circle with a music note
        size = 256
        pix = QPixmap(size, size)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        # outer circle
        painter.setBrush(QColor("#F2C230"))
        painter.drawEllipse(0, 0, size, size)
        # inner circle
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(10, 10, size - 20, size - 20)
        # simple note
        painter.setBrush(QColor("#2E7BFF"))
        painter.drawRoundedRect(int(size * 0.52), int(size * 0.25), int(size * 0.08), int(size * 0.45), 8, 8)
        painter.drawEllipse(int(size * 0.30), int(size * 0.60), int(size * 0.24), int(size * 0.24))
        painter.end()
        return pix, True

    # ------------------------------ Helpers ---------------------------------
    def _message(self, title: str, text: str, icon: QMessageBox.Icon = QMessageBox.Icon.NoIcon) -> None:
        box = QMessageBox(self)
        box.setIcon(icon)
        box.setWindowTitle(title)
        box.setText(text)
        box.exec()

    def _open_home(self, username: str) -> None:
        # Pass the path to the existing database so in-app pages (e.g., Music)
        # can query the same SQLite file for content.
        self.home = HomeWindow(username, db_path=self.db_path)
        self.home.show()
        self.close()


def main() -> int:
    # Optional auto-close for CI: set AUTO_CLOSE_MS env var to a number
    # Share OpenGL contexts so WebEngine can create its own context later if needed
    try:
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts, True)
    except Exception:
        pass

    app = QApplication(sys.argv)
    # Apply app-wide window icon from assets/pytune_logo.png if present
    try:
        candidates = [
            Path.cwd() / "assets" / "pytune_logo.png",
            Path.cwd() / "assets" / "pytune.png",
        ]
        for p in candidates:
            if p.exists():
                app.setWindowIcon(QIcon(str(p)))
                break
    except Exception:
        pass
    w = AuthWindow()
    w.show()

    auto_close = os.environ.get("AUTO_CLOSE_MS")
    if auto_close and auto_close.isdigit():
        QTimer.singleShot(int(auto_close), app.quit)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
