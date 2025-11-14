from __future__ import annotations

import sys
import subprocess
from pathlib import Path
from typing import List, Optional

from PyQt6.QtCore import Qt, QSize, QUrl
from PyQt6.QtGui import QIcon, QPixmap, QColor, QPainter
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
import random
from PyQt6.QtCore import QPoint
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
    QSpacerItem,
    QSizePolicy,
    QSlider,
)

# Ensure QtWebEngine can be imported when this module is run directly.
# Importing before creating QApplication avoids runtime errors when the
# Movies/TV page (which uses QWebEngineView) is opened from the sidebar.
try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: F401
except Exception:
    QWebEngineView = None  # type: ignore



def load_logo_pixmap() -> QPixmap:
    # Mirror logic from AuthWindow._load_logo_pixmap simplified
    candidates = [
        Path.cwd() / "assets" / "pytune_logo.png",
        Path.cwd() / "assets" / "pytune.png",
    ]
    for p in candidates:
        if p.exists():
            pm = QPixmap(str(p))
            if not pm.isNull():
                return pm
    # fallback minimal
    size = 128
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#F2C230"))
    painter.drawEllipse(0, 0, size, size)
    painter.setBrush(QColor("#FFFFFF"))
    painter.drawEllipse(8, 8, size - 16, size - 16)
    painter.setBrush(QColor("#2E7BFF"))
    painter.drawRoundedRect(int(size*0.5), int(size*0.2), int(size*0.07), int(size*0.45), 6, 6)
    painter.drawEllipse(int(size*0.28), int(size*0.58), int(size*0.22), int(size*0.22))
    painter.end()
    return pm


def load_nav_icon(name: str, size: int = 20) -> QIcon:
    """Load an icon image (png/jpg) from assets/icons/<name>.(png|jpg).
    Provides painted fallback glyphs for sidebar & player controls if file missing.
    Supported names: home, games, video, music, prev, play, pause, next, shuffle, shuffle_on, repeat, repeat_all, repeat_one, volume, mute, search.
    """
    for ext in ("png", "jpg", "jpeg"):
        p = Path.cwd() / "assets" / "icons" / f"{name}.{ext}"
        if p.exists():
            pm = QPixmap(str(p))
            if not pm.isNull():
                pm = pm.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                return QIcon(pm)

    # Fallback drawing per icon name
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    base_color = QColor("#2E7BFF")
    accent = QColor("#F2C230")
    painter.setPen(Qt.PenStyle.NoPen)
    if name == "home":
        painter.setBrush(base_color)
        painter.drawRect(int(size*0.18), int(size*0.38), int(size*0.64), int(size*0.44))
        painter.drawPolygon(
            [
                QPoint(int(size*0.5), int(size*0.08)),
                QPoint(int(size*0.1), int(size*0.4)),
                QPoint(int(size*0.9), int(size*0.4)),
            ]
        )
    elif name == "games":
        painter.setBrush(base_color)
        painter.drawRoundedRect(int(size*0.1), int(size*0.1), int(size*0.8), int(size*0.6), 4, 4)
        painter.setBrush(accent)
        painter.drawEllipse(int(size*0.22), int(size*0.3), int(size*0.16), int(size*0.16))
        painter.drawEllipse(int(size*0.62), int(size*0.3), int(size*0.16), int(size*0.16))
    elif name == "video":
        painter.setBrush(base_color)
        painter.drawRoundedRect(int(size*0.08), int(size*0.14), int(size*0.84), int(size*0.56), 6, 6)
        painter.setBrush(accent)
        painter.drawPolygon([
            QPoint(int(size*0.42), int(size*0.26)),
            QPoint(int(size*0.42), int(size*0.58)),
            QPoint(int(size*0.70), int(size*0.42)),
        ])
    elif name == "music":
        painter.setBrush(base_color)
        painter.drawRect(int(size*0.42), int(size*0.14), int(size*0.16), int(size*0.52))
        painter.setBrush(accent)
        painter.drawEllipse(int(size*0.18), int(size*0.56), int(size*0.22), int(size*0.22))
        painter.drawEllipse(int(size*0.54), int(size*0.56), int(size*0.22), int(size*0.22))
    elif name == "prev":
        painter.setBrush(base_color)
        # Two triangles pointing left
        painter.drawPolygon([
            QPoint(int(size*0.70), int(size*0.20)),
            QPoint(int(size*0.38), int(size*0.50)),
            QPoint(int(size*0.70), int(size*0.80)),
        ])
        painter.drawPolygon([
            QPoint(int(size*0.55), int(size*0.20)),
            QPoint(int(size*0.23), int(size*0.50)),
            QPoint(int(size*0.55), int(size*0.80)),
        ])
    elif name == "play":
        painter.setBrush(base_color)
        painter.drawPolygon([
            QPoint(int(size*0.28), int(size*0.18)),
            QPoint(int(size*0.28), int(size*0.82)),
            QPoint(int(size*0.78), int(size*0.50)),
        ])
    elif name == "pause":
        painter.setBrush(base_color)
        bar_w = int(size * 0.24)
        gap = int(size * 0.10)
        # Left bar
        painter.drawRoundedRect(int(size*0.18), int(size*0.18), bar_w//2, int(size*0.64), 3, 3)
        # Right bar
        painter.drawRoundedRect(int(size*0.18) + bar_w + gap//2, int(size*0.18), bar_w//2, int(size*0.64), 3, 3)
    elif name == "next":
        painter.setBrush(base_color)
        # Two triangles pointing right
        painter.drawPolygon([
            QPoint(int(size*0.30), int(size*0.20)),
            QPoint(int(size*0.62), int(size*0.50)),
            QPoint(int(size*0.30), int(size*0.80)),
        ])
        painter.drawPolygon([
            QPoint(int(size*0.45), int(size*0.20)),
            QPoint(int(size*0.77), int(size*0.50)),
            QPoint(int(size*0.45), int(size*0.80)),
        ])
    elif name in ("shuffle", "shuffle_on"):
        painter.setBrush(base_color)
        painter.drawRoundedRect(int(size*0.18), int(size*0.30), int(size*0.64), int(size*0.16), 6,6)
        painter.drawRoundedRect(int(size*0.18), int(size*0.54), int(size*0.30), int(size*0.16), 6,6)
        painter.setBrush(accent if name == "shuffle_on" else QColor("#8892A0"))
        painter.drawPolygon([
            QPoint(int(size*0.82), int(size*0.26)),
            QPoint(int(size*0.82), int(size*0.50)),
            QPoint(int(size*0.96), int(size*0.38)),
        ])
        painter.drawPolygon([
            QPoint(int(size*0.52), int(size*0.50)),
            QPoint(int(size*0.52), int(size*0.74)),
            QPoint(int(size*0.66), int(size*0.62)),
        ])
    elif name in ("repeat", "repeat_all", "repeat_one"):
        # Base repeat arrow
        painter.setBrush(base_color)
        painter.drawRoundedRect(int(size*0.20), int(size*0.36), int(size*0.42), int(size*0.28), 8,8)
        painter.setBrush(accent)
        painter.drawPolygon([
            QPoint(int(size*0.66), int(size*0.32)),
            QPoint(int(size*0.66), int(size*0.58)),
            QPoint(int(size*0.84), int(size*0.45)),
        ])
        if name == "repeat_one":
            # Overlay a small '1'
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawRoundedRect(int(size*0.28), int(size*0.20), int(size*0.22), int(size*0.18), 4,4)
            painter.setPen(QColor("#2E7BFF"))
            painter.drawText(int(size*0.28), int(size*0.20), int(size*0.22), int(size*0.18), Qt.AlignmentFlag.AlignCenter, "1")
        elif name == "repeat_all":
            # Overlay an 'A'
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawRoundedRect(int(size*0.28), int(size*0.20), int(size*0.22), int(size*0.18), 4,4)
            painter.setPen(QColor("#2E7BFF"))
            painter.drawText(int(size*0.28), int(size*0.20), int(size*0.22), int(size*0.18), Qt.AlignmentFlag.AlignCenter, "A")
    elif name == "volume":
        painter.setBrush(base_color)
        painter.drawRect(int(size*0.12), int(size*0.30), int(size*0.28), int(size*0.40))
        painter.drawPolygon([
            QPoint(int(size*0.40), int(size*0.30)),
            QPoint(int(size*0.70), int(size*0.12)),
            QPoint(int(size*0.70), int(size*0.88)),
            QPoint(int(size*0.40), int(size*0.70)),
        ])
    elif name == "mute":
        # Speaker with an X overlay
        painter.setBrush(base_color)
        painter.drawRect(int(size*0.12), int(size*0.30), int(size*0.28), int(size*0.40))
        painter.drawPolygon([
            QPoint(int(size*0.40), int(size*0.30)),
            QPoint(int(size*0.64), int(size*0.16)),
            QPoint(int(size*0.64), int(size*0.84)),
            QPoint(int(size*0.40), int(size*0.70)),
        ])
        # X overlay
        painter.setBrush(QColor("#F25555"))
        bar_w = int(size*0.10)
        # draw two crossing bars roughly centered right side
        painter.save()
        painter.translate(int(size*0.66), int(size*0.50))
        painter.rotate(45)
        painter.drawRoundedRect(-bar_w//2, -int(size*0.24), bar_w, int(size*0.48), 3, 3)
        painter.rotate(90)
        painter.drawRoundedRect(-bar_w//2, -int(size*0.24), bar_w, int(size*0.48), 3, 3)
        painter.restore()
    elif name == "search":
        # Magnifying glass
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(base_color)
        thickness = max(2, size//8)
        painter.setPen(QColor("#2E7BFF"))
        # circle
        radius = int(size*0.35)
        center = int(size*0.45)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        pen = painter.pen()
        pen.setWidth(thickness)
        painter.setPen(pen)
        painter.drawEllipse(center - radius, center - radius, radius*2, radius*2)
        # handle
        x1 = int(center + radius*0.6)
        y1 = int(center + radius*0.6)
        x2 = int(size*0.92)
        y2 = int(size*0.92)
        painter.drawLine(x1, y1, x2, y2)
    else:
        painter.setBrush(base_color)
        painter.drawEllipse(0,0,size,size)
    painter.end()
    return QIcon(pm)


class Section(QWidget):
    def __init__(self, title: str, item_count: int = 4, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(6)
        title_label = QLabel(title)
        title_label.setObjectName("SectionTitle")
        layout.addWidget(title_label)
        row = QHBoxLayout()
        row.setSpacing(22)
        for _ in range(item_count):
            tile = QFrame()
            tile.setObjectName("MediaTile")
            tile.setFixedSize(120, 120)
            row.addWidget(tile)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addSpacing(10)


class HomeWindow(QMainWindow):
    def __init__(self, username: str, db_path: Optional[str] = None) -> None:
        super().__init__()
        self.username = username
        # database path is used by Music page
        self.db_path = db_path or str((Path.cwd() / "app.db").resolve())
        self.setWindowTitle("PyTune • Home")
        # Apply logo to the title bar
        try:
            _pm_icon = load_logo_pixmap()
            if not _pm_icon.isNull():
                self.setWindowIcon(QIcon(_pm_icon))
        except Exception:
            pass
        self.resize(1180, 720)
        # External game process handle (Pixel Crosser)
        self._pixel_crosser_proc = None  # type: Optional[subprocess.Popen]
        self._build_ui()
        self._apply_styles()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0,0,0,0)
        root.setSpacing(0)

        # Top bar
        top = QFrame()
        top.setObjectName("TopBar")
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(18,10,18,10)
        top_layout.setSpacing(24)

        logo_label = QLabel()
        pm = load_logo_pixmap().scaledToHeight(100, Qt.TransformationMode.SmoothTransformation)
        logo_label.setPixmap(pm)
        top_layout.addWidget(logo_label)

        welcome = QLabel(f"Welcome Back, {self.username}!")
        welcome.setObjectName("WelcomeText")
        top_layout.addWidget(welcome)

        top_layout.addStretch(2)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search...")
        self.search_box.setObjectName("SearchBox")
        self.search_box.setFixedWidth(260)
        # Add leading search icon action (uses PNG if available, fallback otherwise)
        self.search_box.addAction(load_nav_icon("search", size=16), QLineEdit.ActionPosition.LeadingPosition)
        self.search_box.returnPressed.connect(self._on_search_submit)
        # Live search: when on Games page, filter tiles as user types
        self.search_box.textChanged.connect(self._on_search_changed)
        top_layout.addWidget(self.search_box)

        profile_btn = QPushButton("◕")
        profile_btn.setObjectName("ProfileBtn")
        profile_btn.setFixedSize(40,40)
        top_layout.addWidget(profile_btn)

        root.addWidget(top)

    # Middle area: sidebar + stacked content
        middle = QHBoxLayout()
        middle.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("SideBar")
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0,0,0,0)
        side_layout.setSpacing(8)

        def add_nav(text: str, icon_name: str) -> QPushButton:
            icon = load_nav_icon(icon_name, size=20)
            btn = QPushButton(text)
            btn.setObjectName("NavBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(44)
            btn.setIcon(icon)
            btn.setIconSize(QSize(20, 20))
            side_layout.addWidget(btn)
            return btn

        self.home_btn = add_nav("Home", "home")
        self.games_btn = add_nav("Games", "games")
        self.video_btn = add_nav("Video", "video")
        self.music_btn = add_nav("Music", "music")
        side_layout.addStretch(1)

        # Logout button row centered like the mock
        logout_btn = QPushButton("Log out")
        logout_btn.setObjectName("LogoutBtn")
        logout_btn.setFixedHeight(40)
        logout_btn.setFixedWidth(140)
        logout_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        logout_row = QHBoxLayout()
        logout_row.setContentsMargins(10, 0, 10, 14)
        logout_row.addStretch(1)
        logout_row.addWidget(logout_btn)
        logout_row.addStretch(1)
        side_layout.addLayout(logout_row)
        logout_btn.clicked.connect(self._logout)

        middle.addWidget(sidebar, 0)

        # Stacked content (Home dashboard + Music page)
        self.stack = QStackedWidget()

        # Home Page inside a scroll area
        home_scroll = QScrollArea()
        home_scroll.setWidgetResizable(True)
        self.home_container = QWidget()
        home_layout = QVBoxLayout(self.home_container)
        home_layout.setContentsMargins(22,16,22,90)  # leave room for bottom player
        home_layout.setSpacing(24)
        # Dynamic previews for Games, Music, and Movies
        try:
            home_layout.addWidget(self._make_games_preview())
        except Exception as e:
            msg = QLabel(f"Games preview failed: {e}")
            msg.setStyleSheet("color:#C9CFD8")
            home_layout.addWidget(msg)
        try:
            home_layout.addWidget(self._make_music_preview())
        except Exception as e:
            msg = QLabel(f"Music preview failed: {e}")
            msg.setStyleSheet("color:#C9CFD8")
            home_layout.addWidget(msg)
        try:
            home_layout.addWidget(self._make_movies_preview())
        except Exception as e:
            msg = QLabel(f"Movies preview failed: {e}")
            msg.setStyleSheet("color:#C9CFD8")
            home_layout.addWidget(msg)
        home_layout.addStretch(1)
        home_scroll.setWidget(self.home_container)

        self.stack.addWidget(home_scroll)  # index 0

        # Music / Search / Detail / Video / Games placeholders (real widgets created lazily)
        self._music_scroll = None  # type: Optional[QScrollArea]
        self.stack.addWidget(QWidget())  # placeholder at index 1 (Music)
        self._search_scroll = None  # type: Optional[QScrollArea]
        self.stack.addWidget(QWidget())  # placeholder at index 2 (Search)
        self._detail_widget = None  # Song detail view
        self.stack.addWidget(QWidget())  # placeholder at index 3 (Detail)
        self._video_widget = None  # type: Optional[QWidget]
        self.stack.addWidget(QWidget())  # placeholder at index 4 (Video)
        self._games_widget = None  # type: Optional[QWidget]
        self.stack.addWidget(QWidget())  # placeholder at index 5 (Games)

        middle.addWidget(self.stack, 1)

        root.addLayout(middle)

        # Connect navigation
        self.home_btn.clicked.connect(self._show_home)
        self.music_btn.clicked.connect(self._show_music)
        self.video_btn.clicked.connect(self._show_video)
        self.games_btn.clicked.connect(self._show_games)

        # Bottom player area: progress slider + controls bar
        player_container = QVBoxLayout()
        player_container.setContentsMargins(0,0,0,0)
        player_container.setSpacing(0)

        # Progress bar (thin slider)
        self.progress = QSlider(Qt.Orientation.Horizontal)
        self.progress.setObjectName("ProgressSlider")
        self.progress.setRange(0, 0)  # updated when duration known
        self.progress.setFixedHeight(14)
        self.progress.setCursor(Qt.CursorShape.PointingHandCursor)
        # Avoid jumpy updates while dragging
        self._is_seeking = False
        self.progress.sliderPressed.connect(lambda: setattr(self, "_is_seeking", True))
        self.progress.sliderReleased.connect(self._on_seek_released)
        player_container.addWidget(self.progress)

        player = QFrame()
        player.setObjectName("PlayerBar")
        player_layout = QHBoxLayout(player)
        player_layout.setContentsMargins(16,8,16,8)
        player_layout.setSpacing(20)

        self.now_playing = QLabel("Midnight Drive\nSynthwave Collective")
        self.now_playing.setObjectName("NowPlaying")
        self.now_playing.setWordWrap(True)
        left_info_width = 320
        self.now_playing.setFixedWidth(left_info_width)
        self.now_playing.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        player_layout.addWidget(self.now_playing)

        def control(icon_name: str, tooltip: str, w: int = 40) -> QPushButton:
            b = QPushButton()
            b.setObjectName("PlayerBtn")
            b.setFixedSize(w,40)
            b.setIcon(load_nav_icon(icon_name, size=22))
            b.setIconSize(QSize(22,22))
            b.setToolTip(tooltip)
            return b

        # Centered controls group
        controls_box = QWidget()
        controls_lo = QHBoxLayout(controls_box)
        controls_lo.setContentsMargins(0,0,0,0)
        controls_lo.setSpacing(20)
        self.prev_btn = control("prev", "Previous")
        controls_lo.addWidget(self.prev_btn)
        self.play_btn = control("play", "Play/Pause", 56)
        controls_lo.addWidget(self.play_btn)
        self.next_btn = control("next", "Next")
        controls_lo.addWidget(self.next_btn)
        self.repeat_btn = control("repeat", "Repeat mode")
        self.repeat_btn.setCheckable(True)
        controls_lo.addWidget(self.repeat_btn)
        self.shuffle_btn = control("shuffle", "Shuffle queue")
        self.shuffle_btn.setCheckable(True)
        controls_lo.addWidget(self.shuffle_btn)
        # Add the controls group centered between left and right fixed areas
        player_layout.addWidget(controls_box, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Right area with fixed width equal to left info area to balance and center the controls
        right_box = QWidget()
        right_box.setFixedWidth(left_info_width)
        right_lo = QHBoxLayout(right_box)
        right_lo.setContentsMargins(0,0,0,0)
        right_lo.addStretch(1)
        self.volume_btn = control("volume", "Volume")
        self.volume_btn.clicked.connect(self._toggle_mute)
        right_lo.addWidget(self.volume_btn)
        player_layout.addWidget(right_box)

        player_container.addWidget(player)
        root.addLayout(player_container)

        # --------- Playback backend ---------
        self.audio = QAudioOutput(self)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio)
        # Set a sensible default volume and ensure not muted
        self.audio.setVolume(0.7)
        self.audio.setMuted(False)
        self._update_volume_icon()
        # Keep play button icon in sync with playback state and update progress
        try:
            self.player.playbackStateChanged.connect(self._on_playback_state_changed)
            self.player.positionChanged.connect(self._on_position_changed)
            self.player.durationChanged.connect(self._on_duration_changed)
        except Exception:
            pass
        # Playback state & playlist (set BEFORE icon updates)
        self.current_playlist = []  # list of dicts: {id, title, artist, path}
        self.current_index = -1
        self.shuffle_enabled = False
        # Repeat modes limited to two states as requested: 'all' and 'one'
        self.repeat_mode = 'all'  # 'all' | 'one'
        self.shuffle_history = []  # stack of indices for prev when shuffling
        self.played_indices = set()  # track played tracks in shuffle mode when repeat is off

        # Initialize dynamic icons (safe now that state is initialized)
        self._update_play_icon()
        self._update_repeat_icon()
        self._update_shuffle_icon()

        # Wire play controls
        self.play_btn.clicked.connect(self._toggle_play)
        self.prev_btn.clicked.connect(self._prev)
        self.next_btn.clicked.connect(self._next)
        self.shuffle_btn.clicked.connect(self._toggle_shuffle)
        self.repeat_btn.clicked.connect(self._cycle_repeat)
        # Auto advance on end
        self.player.mediaStatusChanged.connect(self._on_media_status)

    # --------------------------- Home previews -----------------------------
    def _make_games_preview(self) -> QWidget:
        from games import GamesPage, default_game_cards
        container = QWidget()
        v = QVBoxLayout(container)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        title = QLabel("Games")
        title.setObjectName("SectionTitle")
        header.addWidget(title)
        header.addStretch(1)
        see_all = QPushButton("See all")
        see_all.setObjectName("SeeAllBtn")
        see_all.clicked.connect(self._show_games)
        header.addWidget(see_all)
        v.addLayout(header)

        # Horizontal scroller
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        row = QWidget()
        hl = QHBoxLayout(row)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(16)
        scroll.setFixedHeight(200)
        scroll.setWidget(row)

        # Reuse GamesPage tile factory to get covers + click handling
        self._games_preview_page = GamesPage(self)
        self._games_preview_page.tileClicked.connect(self._launch_game_card)  # type: ignore[arg-type]
        for card in default_game_cards():
            tile = self._games_preview_page._make_tile(card)  # type: ignore[attr-defined]
            hl.addWidget(tile)
        hl.addStretch(1)
        v.addWidget(scroll)
        return container

    def _make_music_preview(self) -> QWidget:
        from music import list_songs, SongTile, insert_demo_songs
        container = QWidget()
        v = QVBoxLayout(container)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        title = QLabel("Music")
        title.setObjectName("SectionTitle")
        header.addWidget(title)
        header.addStretch(1)
        see_all = QPushButton("See all")
        see_all.setObjectName("SeeAllBtn")
        see_all.clicked.connect(self._show_music)
        header.addWidget(see_all)
        v.addLayout(header)

        songs = list_songs(self.db_path)
        if not songs:
            box = QFrame()
            lo = QHBoxLayout(box)
            lo.setContentsMargins(0, 0, 0, 0)
            lo.addStretch(1)
            msg = QLabel("No songs yet.")
            msg.setStyleSheet("color:#C9CFD8")
            lo.addWidget(msg)
            btn = QPushButton("Add Demo Songs")
            def add_and_refresh():
                try:
                    insert_demo_songs(self.db_path, 12)
                except Exception:
                    pass
                self._rebuild_home_music_row()
            btn.clicked.connect(add_and_refresh)
            lo.addWidget(btn)
            lo.addStretch(1)
            v.addWidget(box)
            return container

        # Horizontal scroller for tiles
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        row = QWidget()
        hl = QHBoxLayout(row)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(16)
        scroll.setFixedHeight(180)
        scroll.setWidget(row)
        for s in songs[:12]:
            tile = SongTile(s)
            tile.clicked.connect(self._play_song_from_tile)
            hl.addWidget(tile)
        hl.addStretch(1)
        v.addWidget(scroll)
        return container

    def _rebuild_home_music_row(self) -> None:
        # Simple rebuild by re-creating the entire home container sections
        try:
            layout = self.home_container.layout()
            if layout is None:
                return
            # Remove all children
            while layout.count():
                item = layout.takeAt(0)
                w = item.widget()
                if w:
                    w.setParent(None)
            # Re-add previews
            layout.addWidget(self._make_games_preview())
            layout.addWidget(self._make_music_preview())
            layout.addWidget(self._make_movies_preview())
            layout.addStretch(1)
        except Exception:
            pass

    def _make_movies_preview(self) -> QWidget:
        from movies_tv import get_movies_sections, MoviesTVWindow
        container = QWidget()
        v = QVBoxLayout(container)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        title = QLabel("Movies & TV")
        title.setObjectName("SectionTitle")
        header.addWidget(title)
        header.addStretch(1)
        see_all = QPushButton("See all")
        see_all.setObjectName("SeeAllBtn")
        see_all.clicked.connect(self._show_video)
        header.addWidget(see_all)
        v.addLayout(header)

        # Horizontal scroller of video thumbnails (Trending)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        row = QWidget()
        hl = QHBoxLayout(row)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(12)
        scroll.setFixedHeight(180)
        scroll.setWidget(row)

        sections = get_movies_sections()
        trending = sections.get("Trending", {})

        # Helper window to fetch thumbnails (handles caching); parented for lifetime
        self._movies_helper = MoviesTVWindow(self)

        for pos in sorted(trending.keys()):
            meta = trending[pos]
            vid = meta.get("id", "")
            btn = QPushButton(f"Item {pos}")
            btn.setFixedSize(120, 160)
            btn.clicked.connect(self._show_video)  # Navigate to full page on click
            try:
                self._movies_helper._set_button_thumbnail(btn, vid)  # type: ignore[attr-defined]
            except Exception:
                pass
            hl.addWidget(btn)
        hl.addStretch(1)
        v.addWidget(scroll)
        return container

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            """
            QWidget { font-family: Segoe UI, Arial; color: #EAEAEA; }
            #TopBar { background: #1E2328; border-bottom: 2px solid #2E7BFF; }
            #SideBar { background: #242A31; min-width: 190px; }
            #PlayerBar { background: #1E2328; }
            #NavBtn { text-align: left; padding-left: 18px; font-weight: 600; background: transparent; border: none; color: #C9CFD8; }
            #NavBtn:hover { background: #2E333B; color: #FFFFFF; }
            #LogoutBtn { background: #8E8E8E; border: none; border-radius: 14px; color: #FFFFFF; font-weight:600; padding: 8px 22px; }
            #LogoutBtn:hover { background: #9A9A9A; }
            #LogoutBtn:pressed { background: #7A7A7A; }
            #SearchBox { background: #2C323A; border: 1px solid #3E4652; border-radius: 18px; padding: 8px 14px; }
            #SearchBox:focus { border: 1px solid #2E7BFF; }
            #ProfileBtn { background: #2C323A; border: 1px solid #3E4652; border-radius: 20px; font-weight:600; }
            #ProfileBtn:hover { border-color: #2E7BFF; }
            #SectionTitle { font-size: 15px; font-weight: 600; margin-left:4px; }
            #MediaTile { background: #D5D5D5; border-radius: 4px; }
            #WelcomeText { font-size: 16px; font-weight:700; }
            #NowPlaying { font-size: 12px; font-weight:500; }
            #PlayerBtn { background: #2C323A; border: none; border-radius: 8px; }
            #PlayerBtn:hover { background: #404854; }
            #SeeAllBtn { background: transparent; border: none; color: #2E7BFF; font-weight: 600; padding: 4px 8px; }
            #SeeAllBtn:hover { color: #66A3FF; text-decoration: underline; }
            """
        )

    def _logout(self) -> None:
        # Close the home window; login window can be shown by the caller if needed
        self.close()

    # --------------------------- Navigation ---------------------------------
    def _show_home(self) -> None:
        self.stack.setCurrentIndex(0)

    def _show_music(self) -> None:
        # Lazy-create Music page and wrap it in a scroll area
        if self._music_scroll is None:
            from music import MusicPage, ensure_music_tables

            ensure_music_tables(self.db_path)
            music_widget = MusicPage(self.db_path)
            # When a song tile is clicked, start playback
            music_widget.songSelected.connect(self._play_song_from_tile)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(music_widget)
            self._music_scroll = scroll
            # Replace placeholder at index 1
            self.stack.removeWidget(self.stack.widget(1))
            self.stack.insertWidget(1, self._music_scroll)
        self.stack.setCurrentIndex(1)

    def _show_video(self) -> None:
        """Show Movies & TV page (stack index 4)."""
        if self._video_widget is None:
            try:
                from movies_tv import MoviesTVWindow
                widget = MoviesTVWindow()
                print("[Home] Created MoviesTVWindow")
            except Exception as e:
                placeholder = QWidget()
                ph_layout = QVBoxLayout(placeholder)
                msg = QLabel(f"Video page failed to load:\n{type(e).__name__}: {e}")
                msg.setWordWrap(True)
                ph_layout.addWidget(msg, alignment=Qt.AlignmentFlag.AlignCenter)
                widget = placeholder
                print(f"[Home] Failed to create MoviesTVWindow: {e}")
            old = self.stack.widget(4)
            if old:
                self.stack.removeWidget(old)
            self.stack.insertWidget(4, widget)
            self._video_widget = widget
        self.stack.setCurrentIndex(4)
        print("[Home] Showing Video page at index 4")

    def _show_games(self) -> None:
        """Show Games gallery (stack index 5)."""
        if self._games_widget is None:
            try:
                from games import GamesPage
                page = GamesPage()
                page.tileClicked.connect(self._launch_game_card)  # type: ignore[arg-type]
                print("[Home] Created GamesPage")
                widget = page
            except Exception as e:
                widget = QWidget()
                lo = QVBoxLayout(widget)
                msg = QLabel(f"Games page failed to load:\n{type(e).__name__}: {e}")
                msg.setWordWrap(True)
                lo.addWidget(msg, alignment=Qt.AlignmentFlag.AlignCenter)
                print(f"[Home] Failed to create GamesPage: {e}")
            old = self.stack.widget(5)
            if old:
                self.stack.removeWidget(old)
            self.stack.insertWidget(5, widget)
            self._games_widget = widget
        self.stack.setCurrentIndex(5)
        print("[Home] Showing Games page at index 5")
        # If there's text in the global search box, reflect it on Games filter
        try:
            if hasattr(self, 'search_box') and self.search_box is not None and hasattr(self._games_widget, 'apply_filter'):
                self._games_widget.apply_filter(self.search_box.text())  # type: ignore[attr-defined]
        except Exception:
            pass

    # --------------------------- Search -----------------------------------
    def _on_search_submit(self) -> None:
        term = self.search_box.text().strip()
        # If on Games page, apply filter instead of jumping to music search
        if self.stack.currentIndex() == 5 and self._games_widget is not None:
            try:
                # games widget is a GamesPage
                self._games_widget.apply_filter(term)  # type: ignore[attr-defined]
            except Exception:
                pass
            return
        if not term:
            self._show_home()
            return
        self._show_search_results(term)

    def _on_search_changed(self, text: str) -> None:
        # While viewing Games, filter interactively
        if self.stack.currentIndex() == 5 and self._games_widget is not None:
            try:
                self._games_widget.apply_filter(text)  # type: ignore[attr-defined]
            except Exception:
                pass

    def _show_search_results(self, term: str) -> None:
        from music import search_songs, SearchResultsPage
        songs = search_songs(self.db_path, term)
        # Lazy create or rebuild scroll
        results_widget = SearchResultsPage()
        results_widget.set_results(term, songs)
        results_widget.songSelected.connect(self._play_song_from_tile)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(results_widget)
        # Replace existing search page widget (index 2)
        old = self.stack.widget(2)
        if old:
            self.stack.removeWidget(old)
        self.stack.insertWidget(2, scroll)
        self._search_scroll = scroll
        self.stack.setCurrentIndex(2)

    # --------------------------- Playback ----------------------------------
    def _update_now_playing(self, title: str, artist: str) -> None:
        self.now_playing.setText(f"{title}\n{artist}")

    def _play_song_from_tile(self, song) -> None:
        # song is music.Song dataclass
        path = getattr(song, 'file_path', None)
        title = getattr(song, 'title', 'Unknown')
        artist = getattr(song, 'artist', '')
        # Build playlist from DB order and jump to this song
        try:
            from music import list_songs
        except Exception:
            list_songs = None
        self.current_playlist = []
        if list_songs is not None:
            rows = list_songs(self.db_path)
            for s in rows:
                self.current_playlist.append({
                    'id': getattr(s, 'id', None),
                    'title': getattr(s, 'title', ''),
                    'artist': getattr(s, 'artist', ''),
                    'path': getattr(s, 'file_path', None),
                    'album': getattr(s, 'album', ''),
                    'cover_path': getattr(s, 'cover_path', None),
                })
            # find index
            target_id = getattr(song, 'id', None)
            idx = next((i for i, it in enumerate(self.current_playlist) if it['id'] == target_id), -1)
            self.current_index = idx if idx >= 0 else -1
        # Fall back to single-item play if we couldn't build list
        if self.current_index == -1:
            self.current_playlist = [{
                'id': getattr(song, 'id', None),
                'title': title,
                'artist': artist,
                'path': path,
                'album': getattr(song, 'album', ''),
                'cover_path': getattr(song, 'cover_path', None),
            }]
            self.current_index = 0
        self.shuffle_history.clear()
        # Reset played tracking; mark current as played so shuffle picks new ones
        self.played_indices = set([self.current_index]) if self.current_index >= 0 else set()
        self._play_current_index()
        # After starting playback via tile click, navigate to detail view
        try:
            self._show_song_detail(song)
        except Exception:
            pass

    def _toggle_play(self) -> None:
        state = self.player.playbackState()
        from PyQt6.QtMultimedia import QMediaPlayer as MP
        if state in (MP.PlaybackState.PlayingState,):
            self.player.pause()
        else:
            self.player.play()
        # Update icon immediately; signal will also keep it synced
        self._update_play_icon()

    def _prev(self) -> None:
        if not self.current_playlist:
            return
        if self.shuffle_enabled and self.shuffle_history:
            # Go back in shuffle history
            self.current_index = self.shuffle_history.pop()
        else:
            self.current_index = max(0, self.current_index - 1)
        self._play_current_index()

    def _next(self) -> None:
        if not self.current_playlist:
            return
        if self.repeat_mode == 'one':
            # Replay same track
            self._play_current_index()
            return
        if self.shuffle_enabled:
            n = len(self.current_playlist)
            if n <= 1:
                self.current_index = 0
            else:
                # Choose among unplayed indices first to minimize repeats
                unplayed = [i for i in range(n) if i not in self.played_indices]
                if unplayed:
                    next_idx = random.choice(unplayed)
                    self.shuffle_history.append(self.current_index)
                    self.current_index = next_idx
                else:
                    # All tracks already played: reset cycle and continue shuffling
                    self.played_indices.clear()
                    self.shuffle_history.clear()
                    pool = list(range(n))
                    if n > 1 and self.current_index in pool:
                        pool.remove(self.current_index)
                    self.current_index = random.choice(pool) if pool else self.current_index
        else:
            if self.current_index + 1 < len(self.current_playlist):
                self.current_index += 1
            else:
                # Always loop back to start (no 'off' state)
                self.current_index = 0
        self._play_current_index()

    def _on_media_status(self, status) -> None:
        try:
            from PyQt6.QtMultimedia import QMediaPlayer as MP
            ended = (status == MP.MediaStatus.EndOfMedia)
        except Exception:
            ended = False
        if ended:
            self._next()

    def _play_current_index(self) -> None:
        if not (0 <= self.current_index < len(self.current_playlist)):
            return
        item = self.current_playlist[self.current_index]
        path = item.get('path')
        title = item.get('title', 'Unknown')
        artist = item.get('artist', '')
        if not path:
            self._update_now_playing(title, artist or 'No file path')
            return
        p = Path(path)
        if not p.exists():
            self._update_now_playing(title, f"Missing file: {p}")
            return
        # Mark as played for shuffle cycle tracking
        try:
            self.played_indices.add(self.current_index)
        except Exception:
            pass
        self.player.setSource(QUrl.fromLocalFile(str(p)))
        self.player.play()
        self._update_now_playing(title, artist)
        self._update_play_icon()
        # If detail page is visible, refresh its content to current track
        self._refresh_detail_page_current()

    def _show_song_detail(self, song) -> None:
        """Build or refresh a song detail page similar to provided design screenshot."""
        from song_detail import SongDetailPage
        # Build widget each time for simplicity (could cache)
        detail = SongDetailPage(song, self.db_path)
        detail.backRequested.connect(self._show_music)
        # When a related song is clicked, play it
        detail.songSelected.connect(self._play_song_from_tile)
        # Replace placeholder/index 3
        old = self.stack.widget(3)
        if old:
            self.stack.removeWidget(old)
        self.stack.insertWidget(3, detail)
        self._detail_widget = detail
        self.stack.setCurrentIndex(3)

    def _refresh_detail_page_current(self) -> None:
        """Update existing detail page with current playlist item (used on next/prev)."""
        if self.stack.currentIndex() != 3 or not self._detail_widget:
            return
        if not (0 <= self.current_index < len(self.current_playlist)):
            return
        item = self.current_playlist[self.current_index]
        try:
            from types import SimpleNamespace
            song_obj = SimpleNamespace(
                file_path=item.get('path'),
                title=item.get('title'),
                artist=item.get('artist'),
                album=item.get('album'),
                cover_path=item.get('cover_path'),
            )
            self._detail_widget.set_song(song_obj)
        except Exception:
            pass

    def _toggle_shuffle(self) -> None:
        self.shuffle_enabled = not self.shuffle_enabled
        self.shuffle_btn.setChecked(self.shuffle_enabled)
        self.shuffle_btn.setToolTip("Shuffle: On" if self.shuffle_enabled else "Shuffle: Off")
        if not self.shuffle_enabled:
            self.shuffle_history.clear()
            self.played_indices.clear()
        else:
            # When enabling shuffle, seed played with current item to avoid repeating it immediately
            self.played_indices = set([self.current_index]) if self.current_index >= 0 else set()
        self._update_shuffle_icon()
        self._update_shuffle_icon()

    def _cycle_repeat(self) -> None:
        # Toggle between 'all' and 'one' only
        self.repeat_mode = 'one' if self.repeat_mode == 'all' else 'all'
        tip = 'Repeat: One' if self.repeat_mode == 'one' else 'Repeat: All'
        # Consider checked state indicates 'one'
        self.repeat_btn.setChecked(self.repeat_mode == 'one')
        self.repeat_btn.setToolTip(tip)
        self._update_repeat_icon()

    def _toggle_mute(self) -> None:
        # Toggle mute on/off and refresh icon
        self.audio.setMuted(not self.audio.isMuted())
        self._update_volume_icon()

    def _update_volume_icon(self) -> None:
        # Switch icon based on mute state
        icon_name = "mute" if self.audio.isMuted() else "volume"
        self.volume_btn.setIcon(load_nav_icon(icon_name, size=22))
        self.volume_btn.setIconSize(QSize(22,22))
        tooltip = "Click to Unmute" if self.audio.isMuted() else "Click to Mute"
        self.volume_btn.setToolTip(tooltip)

    def _on_playback_state_changed(self, state) -> None:
        # Keep the play button icon synced with player state
        self._update_play_icon(state)

    def _update_play_icon(self, state=None) -> None:
        from PyQt6.QtMultimedia import QMediaPlayer as MP
        if state is None:
            state = self.player.playbackState()
        playing = (state == MP.PlaybackState.PlayingState)
        icon_name = "pause" if playing else "play"
        self.play_btn.setIcon(load_nav_icon(icon_name, size=22))
        self.play_btn.setIconSize(QSize(22,22))
        self.play_btn.setToolTip("Pause" if playing else "Play")

    def _update_repeat_icon(self) -> None:
        # Map repeat_mode to icon name, allowing PNG overrides (repeat_all.png, repeat_one.png)
        mapping = {
            'all': 'repeat_all',
            'one': 'repeat_one',
        }
        icon_name = mapping.get(self.repeat_mode, 'repeat_all')
        self.repeat_btn.setIcon(load_nav_icon(icon_name, size=22))
        self.repeat_btn.setIconSize(QSize(22,22))

    def _update_shuffle_icon(self) -> None:
        # Switch icon when shuffle enabled; supports shuffle_on.(png|jpg) override
        icon_name = 'shuffle_on' if self.shuffle_enabled else 'shuffle'
        self.shuffle_btn.setIcon(load_nav_icon(icon_name, size=22))
        self.shuffle_btn.setIconSize(QSize(22,22))

    def _update_shuffle_icon(self) -> None:
        # Switch icon when shuffle enabled; supports shuffle_on.(png|jpg) override
        icon_name = 'shuffle_on' if self.shuffle_enabled else 'shuffle'
        self.shuffle_btn.setIcon(load_nav_icon(icon_name, size=22))
        self.shuffle_btn.setIconSize(QSize(22,22))

    # --------------------------- Progress ---------------------------------
    def _on_duration_changed(self, duration_ms: int) -> None:
        # duration_ms is in milliseconds
        self.progress.setRange(0, duration_ms if duration_ms > 0 else 0)
        # Mirror duration on detail page if open
        if self.stack.currentIndex() == 3 and self._detail_widget is not None:
            try:
                self._detail_widget.update_progress(self.progress.value(), duration_ms)
            except Exception:
                pass

    def _on_position_changed(self, position_ms: int) -> None:
        if self._is_seeking:
            return  # user dragging
        self.progress.setValue(position_ms)
        if self.stack.currentIndex() == 3 and self._detail_widget is not None:
            try:
                self._detail_widget.update_progress(position_ms, self.progress.maximum())
            except Exception:
                pass

    def _on_seek_released(self) -> None:
        self._is_seeking = False
        target = self.progress.value()
        try:
            self.player.setPosition(target)
        except Exception:
            pass

    # --------------------------- Games Integration ------------------------
    def _launch_game_card(self, card) -> None:
        """Handle click on a game tile. 'Game One' launches pixel_crosser pygame."""
        title = getattr(card, 'title', '')
        if title == 'Game One':
            self._start_pixel_crosser()
        else:
            try:
                from game_play import GamePlayDialog
                print(f"[Home] Launch mini dialog game for: {title}")
                dlg = GamePlayDialog(title, self)
                dlg.show()
            except Exception as e:
                print(f"[Home] Failed to launch mini game dialog: {e}")

    def _start_pixel_crosser(self) -> None:
        """Launch pixel_crosser.py in a separate process so PyQt stays responsive."""
        if self._pixel_crosser_proc and self._pixel_crosser_proc.poll() is None:
            print("[Home] Pixel Crosser already running.")
            return
        script_path = Path.cwd() / 'pixel_crosser.py'
        if not script_path.exists():
            print(f"[Home] pixel_crosser.py not found at {script_path}")
            return
        try:
            self._pixel_crosser_proc = subprocess.Popen([sys.executable, str(script_path)])
            print(f"[Home] Started Pixel Crosser (pid={self._pixel_crosser_proc.pid})")
        except Exception as e:
            print(f"[Home] Failed to start Pixel Crosser: {e}")

    def closeEvent(self, event):  # type: ignore[override]
        # Ensure external game process is terminated when app exits
        try:
            if self._pixel_crosser_proc and self._pixel_crosser_proc.poll() is None:
                self._pixel_crosser_proc.terminate()
        except Exception:
            pass
        return super().closeEvent(event)


if __name__ == "__main__":
    try:
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts, True)
    except Exception:
        pass
    app = QApplication(sys.argv)
    w = HomeWindow("User")
    w.show()
    sys.exit(app.exec())
