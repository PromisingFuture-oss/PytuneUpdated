"""Games gallery page with clickable tiles that launch a simple demo game.

Re-created after accidental removal. Each tile loads an image (cached) and emits
`tileClicked(GameCard)` when clicked.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QPixmap, QPainter, QColor
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QGridLayout,
    QFrame,
)


@dataclass(frozen=True)
class GameCard:
    title: str
    image_url: str


def default_game_cards() -> List["GameCard"]:
    """Public helper to get the default list of games.

    Used by Home page to render a preview row without depending on
    GamesPage internals.
    """
    return [
        GameCard("Game One", "https://images.unsplash.com/photo-1605902711622-cfb43c44367f?w=400"),
        GameCard("Game Two", "https://images.unsplash.com/photo-1542751371-adc38448a05e?w=400"),
        GameCard("Game Three", "https://images.unsplash.com/photo-1526401281623-7ae50b2f0e4b?w=400"),
        GameCard("Game Four", "https://images.unsplash.com/photo-1511512578047-dfb367046420?w=400"),
        GameCard("Game Five", "https://images.unsplash.com/photo-1600180758890-6b94519a8ba3?w=400"),
        GameCard("Game Six", "https://images.unsplash.com/photo-1527866959252-deab85ef7d9d?w=400"),
    ]


class GamesPage(QWidget):
    tileClicked = pyqtSignal(object)  # emits GameCard

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._nam = QNetworkAccessManager(self)
        # Use public helper so other modules can fetch the same list
        self._cards: List[GameCard] = list(default_game_cards())
        self._cache_dir = Path.cwd() / "assets" / "cache" / "game_covers"
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._build_ui()
        self._active_filter = ""

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 16, 22, 16)
        layout.setSpacing(18)

        title = QLabel("Games")
        title.setObjectName("SectionTitle")
        title.setStyleSheet("font-size: 24px; font-weight: 800;")
        layout.addWidget(title)

        self._grid = QGridLayout()
        self._grid.setHorizontalSpacing(28)
        self._grid.setVerticalSpacing(26)
        layout.addLayout(self._grid)

        # Initial population
        self._populate_grid(self._cards)

        layout.addStretch(1)

    # Public API: apply a text filter to cards (case-insensitive substring)
    def apply_filter(self, text: str) -> None:
        text = (text or "").strip().lower()
        if text == self._active_filter:
            return
        self._active_filter = text
        if not text:
            filtered = self._cards
        else:
            filtered = [c for c in self._cards if text in c.title.lower()]
        self._populate_grid(filtered)

    # Reset filter programmatically
    def clear_filter(self) -> None:
        self.apply_filter("")

    def _clear_grid(self) -> None:
        # Remove all items and delete widgets
        while self._grid.count():
            item = self._grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

    def _populate_grid(self, cards: List[GameCard]) -> None:
        self._clear_grid()
        for index, card in enumerate(cards):
            row, col = divmod(index, 3)
            tile = self._make_tile(card)
            self._grid.addWidget(tile, row, col)

    def _make_tile(self, card: GameCard) -> QFrame:
        tile = QFrame()
        tile.setObjectName("GameTile")
        tile.setStyleSheet(
            """
            #GameTile { background: #2C323A; border-radius: 16px; padding: 14px; }
            #GameTile:hover { background: #39414B; }
            #GameCover { background: #3A4358; border-radius: 12px; }
            #GameTitle { margin-top: 12px; font-size: 13px; font-weight: 600; color: #EAEAEA; }
            """
        )
        lo = QVBoxLayout(tile)
        lo.setContentsMargins(0, 0, 0, 0)
        lo.setSpacing(0)
        cover = QLabel()
        cover.setObjectName("GameCover")
        cover.setFixedSize(140, 140)
        cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lo.addWidget(cover, alignment=Qt.AlignmentFlag.AlignHCenter)
        name = QLabel(card.title)
        name.setObjectName("GameTitle")
        name.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        lo.addWidget(name)
        self._load_cover(card, cover)

        def _press(event):
            if event.button() == Qt.MouseButton.LeftButton:
                self.tileClicked.emit(card)
            return QFrame.mousePressEvent(tile, event)
        tile.mousePressEvent = _press  # type: ignore
        return tile

    def _default_cards(self) -> Iterable[GameCard]:
        # Backward compatibility for any external calls; delegate to helper
        return tuple(default_game_cards())

    def _load_cover(self, card: GameCard, label: QLabel) -> None:
        # Special local cover for Game One (Pixel Crosser chicken) rendered procedurally.
        if card.title == "Game One":
            pm = QPixmap(140, 140)
            pm.fill(QColor("#1E252D"))  # dark starry bg approx
            painter = QPainter(pm)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            # Define a simple pixel grid for the chicken (10x10 logical grid)
            g = 10  # cell size
            origin_x = (140 - g*10)//2
            origin_y = (140 - g*10)//2
            def cell(cx, cy, color):
                painter.fillRect(origin_x + cx*g, origin_y + cy*g, g, g, QColor(color))
            # Body (white rectangle)
            for cy in range(2,9):
                for cx in range(2,8):
                    cell(cx, cy, "#FFFFFF")
            # Head top extension
            for cy in range(1,4):
                for cx in range(3,7):
                    cell(cx, cy, "#FFFFFF")
            # Eye
            cell(5,2, "#000000")
            # Beak (orange) and wattle (red)
            cell(7,2, "#FFA500")
            cell(8,2, "#FFA500")
            cell(7,3, "#D81434")
            cell(7,4, "#D81434")
            # Feet (green)
            cell(3,9, "#21C34B")
            cell(6,9, "#21C34B")
            painter.end()
            label.setPixmap(pm)
            return

        # Default: remote image with caching
        cache_file = self._cache_dir / f"{self._slug(card.title)}.jpg"
        if cache_file.exists():
            pix = QPixmap(str(cache_file))
            if not pix.isNull():
                label.setPixmap(self._scaled_pixmap(pix))
                return
        request = QNetworkRequest(QUrl(card.image_url))
        reply = self._nam.get(request)

        def finished() -> None:
            data = reply.readAll()
            if reply.error() == reply.NetworkError.NoError and data.size() > 1024:
                pix = QPixmap()
                if pix.loadFromData(bytes(data)):
                    pix.save(str(cache_file), "JPG")
                    label.setPixmap(self._scaled_pixmap(pix))
            reply.deleteLater()
        reply.finished.connect(finished)  # type: ignore[arg-type]

    @staticmethod
    def _scaled_pixmap(pix: QPixmap) -> QPixmap:
        return pix.scaled(140, 140, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)

    @staticmethod
    def _slug(text: str) -> str:
        return "".join(ch.lower() for ch in text if ch.isalnum() or ch in ("-", "_")) or "game"

__all__ = ["GamesPage", "GameCard", "default_game_cards"]
