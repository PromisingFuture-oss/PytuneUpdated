from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QScrollArea,
    QFrame,
    QHBoxLayout,
    QPushButton,
    QDialog,
    QMessageBox,
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QPainterPath
from pathlib import Path
import sys
from functools import partial

# Try to import WebEngine (optional dependency)
_webengine_import_error: str | None = None
try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView  # type: ignore
    from PyQt6.QtWebEngineCore import (
        QWebEngineSettings,
        QWebEnginePage,
    )  # type: ignore
except Exception as _e:  # pragma: no cover - fall back if not installed
    QWebEngineView = None  # type: ignore
    _webengine_import_error = f"{type(_e).__name__}: {_e}"


class MoviesTVWindow(QWidget):
    """
    Lightweight placeholder Movies & TV page.
    Provides a scrollable list of categories with simple cards.
    This can be replaced later with a full-featured implementation.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        # Initialize fields BEFORE building UI because UI creation uses them
        # (thumbnails for Item 1 are requested during _build_ui)
        self._nam = QNetworkAccessManager(self)  # networking for async image loads
        self._video_id = "HRn3lK9syUg"  # default video for Item 1 (cover + playback)
        # Use shared helper so Home and this window stay in sync.
        try:
            from movies_tv import get_movies_sections  # safe self-import; executed after module load
            self._sections = get_movies_sections()
        except Exception:
            # Fallback to minimal mapping if helper unavailable
            self._sections = {
                "Trending": {1: {"id": self._video_id, "embed": False}},
            }
        self._build_ui()
        # Runtime diagnostics to help verify correct interpreter and WebEngine import
        try:
            print("[MoviesTVWindow] Python:", sys.executable)
            print("[MoviesTVWindow] WebEngine available:", QWebEngineView is not None)
            if _webengine_import_error:
                print("[MoviesTVWindow] WebEngine import error:", _webengine_import_error)
        except Exception:
            pass

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        title = QLabel("Movies & TV")
        title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        title.setStyleSheet("font-size: 20px; font-weight: 600;")
        root.addWidget(title)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        root.addWidget(scroll, 1)

        container = QWidget()
        scroll.setWidget(container)

        v = QVBoxLayout(container)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(16)

        for section_name in ("Trending", "Popular", "Recommended"):
            video_map = self._sections.get(section_name, {})
            v.addWidget(self._make_section(section_name, video_map))

        v.addStretch(1)

    def _make_section(self, title: str, video_map: dict[int, dict]) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        lbl = QLabel(title)
        lbl.setStyleSheet("font-size: 16px; font-weight: 500;")
        lay.addWidget(lbl)

        # Horizontal scroller so this section can show any number of items
        row_scroll = QScrollArea()
        row_scroll.setWidgetResizable(True)
        row_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        row_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        row_scroll.setFrameShape(QFrame.Shape.NoFrame)
        row_scroll.setFixedHeight(180)  # fits 160px tiles + padding

        row = QWidget()
        row_l = QHBoxLayout(row)
        row_l.setContentsMargins(0, 0, 0, 0)
        row_l.setSpacing(8)
        row_scroll.setWidget(row)

        # Create as many items as configured; allow more than 6 and scroll horizontally
        # Only create buttons for actual configured items
        for i in sorted(video_map.keys()):
            btn = QPushButton(f"Item {i}")
            btn.setFixedSize(120, 160)
            btn.setStyleSheet(
                """
                QPushButton {
                    background: #333; color: #eee; border: none; border-radius: 8px;
                }
                QPushButton:hover { background: #444; }
                """
            )
            # Wire buttons that have a video configured for this section
            if i in video_map:
                meta = video_map[i]
                vid = meta["id"]
                btn.setToolTip("Play video")
                btn.clicked.connect(partial(self._open_youtube_video, vid, meta.get("embed", False)))  # type: ignore[arg-type]
                self._set_button_thumbnail(btn, vid)
            row_l.addWidget(btn)

        row_l.addStretch(1)
        lay.addWidget(row_scroll)
        return w

    # -------------------- Video handling --------------------
    def _show_youtube_video(self) -> None:
        """Open a small dialog with an embedded YouTube player for Item 1.

        If PyQt6-WebEngine isn't available, fall back to opening the link in the
        system browser so the user still gets to the content.
        """
    # Prefer loading the normal watch page inside WebEngine. Some videos
        # return Player Error 153 when using the embed endpoint due to
        # uploader or cookie policies. The watch page is more reliable.
        watch_url = f"https://www.youtube.com/watch?v={self._video_id}&bp=0&autoplay=1"

        if QWebEngineView is None:
            # Graceful fallback: inform user and open external browser.
            QMessageBox.information(
                self,
                "Missing Component",
                (
                    "PyQt6-WebEngine is not installed or failed to load, so the video will open in your browser.\n\n"
                    "Install/repair it to enable in-app playback:\n  pip install --upgrade PyQt6-WebEngine\n\n"
                    f"Details: {_webengine_import_error or 'unknown'}"
                ),
            )
            QDesktopServices.openUrl(QUrl(watch_url))
            return

        dlg = QDialog(self)
        dlg.setWindowTitle("Now Playing • YouTube")
        dlg.setModal(True)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        view = QWebEngineView(dlg)
        lay.addWidget(view)

        # Configure a more permissive profile for media playback
        try:
            page = view.page()
            if page is not None:
                profile = page.profile()
                profile.setHttpUserAgent(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/118.0 Safari/537.36"
                )
        except Exception:
            pass

        try:
            s = view.settings()
            s.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
            s.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
            s.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
        except Exception:
            pass

        # Allow fullscreen/audio/video automatically
        try:
            page = view.page()
            if page is not None:
                page.fullScreenRequested.connect(lambda r: r.accept())  # type: ignore[arg-type]

            def _grant(url, feature):
                try:
                    view.page().setFeaturePermission(
                        url,
                        feature,
                        QWebEnginePage.PermissionPolicy.PermissionGrantedByUser,
                    )
                except Exception:
                    pass

            if page is not None:
                page.featurePermissionRequested.connect(_grant)  # type: ignore[arg-type]
        except Exception:
            pass

        # Load the watch page directly (avoid embed Error 153)
        view.setUrl(QUrl(watch_url))
        dlg.resize(960, 540)
        dlg.show()

    def _open_youtube_video(self, video_id: str, use_embed: bool = False) -> None:
        """Open a YouTube video by ID in an in-app dialog using WebEngine.

        Falls back to system browser if WebEngine is unavailable.
        """
        if use_embed:
            # Start with embed, but we'll auto-fallback to watch page if it fails
            embed_url = f"https://www.youtube.com/embed/{video_id}?rel=0&modestbranding=1&autoplay=1"
            watch_url = f"https://www.youtube.com/watch?v={video_id}&bp=0&autoplay=1"
        else:
            embed_url = None
            watch_url = f"https://www.youtube.com/watch?v={video_id}&bp=0&autoplay=1"

        if QWebEngineView is None:
            QMessageBox.information(
                self,
                "Missing Component",
                (
                    "PyQt6-WebEngine is not installed or failed to load, so the video will open in your browser.\n\n"
                    "Install/repair it to enable in-app playback:\n  pip install --upgrade PyQt6-WebEngine\n\n"
                    f"Details: {_webengine_import_error or 'unknown'}"
                ),
            )
            QDesktopServices.openUrl(QUrl(watch_url))
            return

        dlg = QDialog(self)
        dlg.setWindowTitle("Now Playing • YouTube")
        dlg.setModal(True)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        view = QWebEngineView(dlg)
        lay.addWidget(view)

        try:
            page = view.page()
            if page is not None:
                profile = page.profile()
                profile.setHttpUserAgent(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/118.0 Safari/537.36"
                )
        except Exception:
            pass

        try:
            s = view.settings()
            s.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
            s.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
            s.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
        except Exception:
            pass

        try:
            page = view.page()
            if page is not None:
                page.fullScreenRequested.connect(lambda r: r.accept())  # type: ignore[arg-type]

            def _grant(url, feature):
                try:
                    view.page().setFeaturePermission(
                        url,
                        feature,
                        QWebEnginePage.PermissionPolicy.PermissionGrantedByUser,
                    )
                except Exception:
                    pass

            if page is not None:
                page.featurePermissionRequested.connect(_grant)  # type: ignore[arg-type]
        except Exception:
            pass

        # Load chosen URL with automatic fallback when using embed
        if use_embed and embed_url:
            def _post_load(ok: bool):
                if not ok:
                    view.setUrl(QUrl(watch_url))
                    return
                # Heuristic: detect common YouTube embed error and fallback
                try:
                    view.page().runJavaScript(
                        "document.body && document.body.innerText && document.body.innerText.includes('Error 153')",
                        lambda has_error: view.setUrl(QUrl(watch_url)) if has_error else None,
                    )
                except Exception:
                    pass

            try:
                view.loadFinished.connect(_post_load)  # type: ignore[arg-type]
            except Exception:
                pass
            view.setUrl(QUrl(embed_url))
        else:
            view.setUrl(QUrl(watch_url))
        dlg.resize(960, 540)
        dlg.show()

    # -------------------- Thumbnails --------------------
    def _set_button_thumbnail(self, btn: QPushButton, video_id: str) -> None:
        """Set a YouTube thumbnail as the button background/icon.

        Attempts cache first, then tries maxresdefault and hqdefault.
        """
        cache_dir = Path.cwd() / "assets" / "cache" / "yt_thumbs"
        cache_dir.mkdir(parents=True, exist_ok=True)
        local = cache_dir / f"{video_id}.jpg"

        def apply_pix(pix: QPixmap):
            if not pix.isNull():
                # Scale like CSS background-size: cover (no letterboxing)
                target_size = btn.size()
                if target_size.width() <= 0 or target_size.height() <= 0:
                    return

                scaled = pix.scaled(
                    target_size,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
                # Center-crop to the exact button size
                x = max(0, (scaled.width() - target_size.width()) // 2)
                y = max(0, (scaled.height() - target_size.height()) // 2)
                cropped = scaled.copy(x, y, target_size.width(), target_size.height())

                # Apply rounded corners mask so image follows the button shape
                radius = 8
                rounded = QPixmap(cropped.size())
                rounded.fill(Qt.GlobalColor.transparent)
                p = QPainter(rounded)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                path = QPainterPath()
                path.addRoundedRect(0, 0, cropped.width(), cropped.height(), radius, radius)
                p.setClipPath(path)
                p.drawPixmap(0, 0, cropped)
                p.end()

                btn.setText("")
                btn.setIcon(QIcon(rounded))
                btn.setIconSize(target_size)
                btn.setStyleSheet(
                    """
                    QPushButton { border: none; border-radius: 8px; background: #222; }
                    QPushButton:hover { background: #2a2a2a; }
                    """
                )

        # Use cache if available
        if local.exists():
            pix = QPixmap(str(local))
            if not pix.isNull():
                apply_pix(pix)
                return

        # Otherwise fetch from YouTube
        urls = [
            QUrl(f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg"),
            QUrl(f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"),
        ]

        def apply_placeholder():
            # Simple dark placeholder with "Video" label
            btn.setText("Video")
            btn.setStyleSheet(
                """
                QPushButton { background:#333;color:#bbb;border:none;border-radius:8px; }
                QPushButton:hover { background:#444;color:#fff; }
                """
            )

        def fetch_next(index: int = 0):
            if index >= len(urls):
                apply_placeholder()
                return
            req = QNetworkRequest(urls[index])
            reply = self._nam.get(req)

            def finished():
                nonlocal index
                data = reply.readAll()
                # Heuristic: ensure we have a non-trivial JPEG
                if reply.error() == reply.NetworkError.NoError and data.size() > 1024:
                    pix = QPixmap()
                    if pix.loadFromData(bytes(data)):
                        try:
                            pix.save(str(local), "JPG")
                        except Exception:
                            pass
                        apply_pix(pix)
                        reply.deleteLater()
                        return
                # Try next resolution
                reply.deleteLater()
                fetch_next(index + 1)

            reply.finished.connect(finished)  # type: ignore[arg-type]

        fetch_next(0)

# ---------------------- Public helpers for Home page ----------------------
def get_movies_sections() -> dict[str, dict[int, dict]]:
    """Return the default Movies/TV sections mapping used by MoviesTVWindow.

    Structure: {section_name: {position: {"id": <youtube_id>, "embed": bool}}}
    """
    # Mirror the defaults in MoviesTVWindow without requiring an instance.
    return {
        "Trending": {
            1: {"id": "HRn3lK9syUg", "embed": False},
            2: {"id": "dQw4w9WgXcQ", "embed": False},
            3: {"id": "_MCRvV_c6xk", "embed": False},
            4: {"id": "mS95kogqUw8", "embed": False},
            5: {"id": "It5qxJkRZqg", "embed": False},
            6: {"id": "bVAS5afUTUk", "embed": False},
            7: {"id": "RUhfTpUQ8eo", "embed": False},
            8: {"id": "rUM245Ulgdg", "embed": False},
        },
        "Popular": {
            1: {"id": "iI3MxONFtYI", "embed": False},
            2: {"id": "uvLMS_i-XUw", "embed": False},
            3: {"id": "0s8ry-22gjA", "embed": False},
            4: {"id": "mfPiwrh5IGY", "embed": False},
            5: {"id": "CzakIsY5SpY", "embed": False},
            6: {"id": "1k7yUSKH1oA", "embed": False},
            7: {"id": "JeH1i8PDS4o", "embed": False},
            8: {"id": "dQIhvPGipJs", "embed": False},
        },
        "Recommended": {
            1: {"id": "RUhfTpUQ8eo", "embed": False},
            2: {"id": "Zx_vvhsxcYo", "embed": False},
        },
    }

