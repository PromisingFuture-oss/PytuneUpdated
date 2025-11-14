from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Iterable

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QMessageBox, QMenu
from PyQt6.QtGui import QColor, QPixmap
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QGridLayout,
    QFrame,
    QPushButton,
    QHBoxLayout,
)


# ------------------------------ Database ------------------------------------

@dataclass(frozen=True)
class Song:
    id: int
    title: str
    artist: str
    album: str
    cover_path: Optional[str]
    file_path: Optional[str]
    created_at: str


SONGS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS songs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    artist TEXT DEFAULT '',
    album TEXT DEFAULT '',
    cover_path TEXT DEFAULT NULL,
    file_path TEXT DEFAULT NULL UNIQUE,
    created_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_songs_file_path ON songs(file_path);
"""


def ensure_music_tables(db_path: str | Path) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        # Use executescript because SONGS_TABLE_SQL contains multiple statements
        conn.executescript(SONGS_TABLE_SQL)
        conn.commit()


def list_songs(db_path: str | Path) -> List[Song]:
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id, title, artist, album, cover_path, file_path, created_at FROM songs ORDER BY id DESC"
        ).fetchall()
    return [Song(*row) for row in rows]


def search_songs(db_path: str | Path, term: str) -> List[Song]:
    """Return songs where title/artist/album contains the term (case-insensitive)."""
    pattern = f"%{term.strip()}%"
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, title, artist, album, cover_path, file_path, created_at
            FROM songs
            WHERE title  LIKE ? COLLATE NOCASE
               OR artist LIKE ? COLLATE NOCASE
               OR album  LIKE ? COLLATE NOCASE
            ORDER BY id DESC
            """,
            (pattern, pattern, pattern),
        ).fetchall()
    return [Song(*row) for row in rows]


def insert_demo_songs(db_path: str | Path, count: int = 12) -> None:
    now = datetime.utcnow().isoformat(timespec="seconds") + "Z"
    demo: Iterable[tuple[str, str, str]] = [
        ("Midnight Drive", "Synthwave Collective", "Neon Nights"),
        ("Summer Breeze", "LoFi Beats", "Chillhop Essentials"),
        ("Stardust", "Dreamscapes", "Celestial"),
        ("Eclipse", "The Astrals", "Dark Matter"),
        ("Sunrise", "Morning Light", "Dawn"),
        ("Night Runner", "Cyber City", "Runner"),
        ("Ocean Eyes", "Blue Horizon", "Sea"),
        ("Sky High", "Cloud Nine", "Sky"),
        ("Afterglow", "Echoes", "Glow"),
        ("Retro Wave", "198X", "Arcade"),
        ("Serenity", "Mind Garden", "Calm"),
        ("Voyager", "Stellar", "Odyssey"),
    ][:count]
    with sqlite3.connect(db_path) as conn:
        conn.executemany(
            "INSERT INTO songs(title, artist, album, cover_path, file_path, created_at) VALUES (?,?,?,?,?,?)",
            [(t, a, al, None, None, now) for (t, a, al) in demo],
        )
        conn.commit()


# ------------------------------ UI -----------------------------------------

class SongTile(QFrame):
    clicked = pyqtSignal(object)  # emits Song
    changeCoverRequested = pyqtSignal(object)  # Song
    removeCoverRequested = pyqtSignal(object)  # Song
    deleteRequested = pyqtSignal(object)  # Song

    def __init__(self, song: Song, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.song = song
        self.setObjectName("MediaTile")
        self.setStyleSheet("#MediaTile{background:#D5D5D5;border-radius:6px}")
        self.setFixedSize(130,130)
        lo = QVBoxLayout(self)
        lo.setContentsMargins(6,6,6,6)
        lo.setSpacing(4)
        self.art = QLabel()
        self.art.setObjectName("Cover")
        self.art.setStyleSheet("background:#C7CBD1;border-radius:4px")
        self.art.setFixedHeight(92)
        self.art.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lo.addWidget(self.art)
        text = QLabel(f"{song.title}\n{song.artist}")
        text.setStyleSheet("font-size:11px;color:#14181E")
        lo.addWidget(text)

        self._apply_cover(song.cover_path)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.song)
        return super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        act_change = menu.addAction("Change Cover…")
        act_remove = menu.addAction("Remove Cover")
        menu.addSeparator()
        act_delete = menu.addAction("Delete Song…")
        chosen = menu.exec(event.globalPos())
        if chosen == act_change:
            self.changeCoverRequested.emit(self.song)
        elif chosen == act_remove:
            self.removeCoverRequested.emit(self.song)
        elif chosen == act_delete:
            self.deleteRequested.emit(self.song)

    def _apply_cover(self, path: Optional[str]):
        if path:
            p = Path(path)
            if p.exists():
                pm = QPixmap(str(p))
                if not pm.isNull():
                    # Scale to fill the label while keeping aspect
                    target_w = self.width() - 12 if self.width() else 118
                    target_h = 92
                    scaled = pm.scaled(target_w, target_h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
                    self.art.setPixmap(scaled)
                    return
        # fallback
        self.art.setPixmap(QPixmap())


class SearchResultsPage(QWidget):
    """Simple vertical results list with small cover thumbnails.

    Emits songSelected(Song) when a row is clicked.
    """

    songSelected = pyqtSignal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._songs: List[Song] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 16, 22, 16)
        layout.setSpacing(12)

        self.title = QLabel("Results")
        self.title.setObjectName("SectionTitle")
        self.title.setStyleSheet("font-size: 18px; font-weight: 800;")
        layout.addWidget(self.title)

        self.panel = QFrame()
        self.panel.setStyleSheet("background:#3A4358;border:1px solid #2E3A4A;border-radius:4px;")
        panel_lo = QVBoxLayout(self.panel)
        panel_lo.setContentsMargins(18, 16, 18, 16)
        panel_lo.setSpacing(10)
        self.list_lo = panel_lo
        layout.addWidget(self.panel)

    def set_results(self, term: str, songs: List[Song]) -> None:
        # Update title
        self.title.setText(f"Results for  {term}")
        self._songs = songs
        # Clear previous widgets
        while self.list_lo.count():
            item = self.list_lo.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)
        if not songs:
            # Show No Result message
            msg = QLabel("No Result")
            msg.setStyleSheet("color:#C9CFD8;font-weight:600")
            msg.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            self.list_lo.addWidget(msg)
        else:
            # Add rows
            for s in songs:
                row = self._make_row(s)
                self.list_lo.addWidget(row)
        # Add stretch to push content up
        self.list_lo.addStretch(1)

    def _make_row(self, s: Song) -> QWidget:
        w = QFrame()
        w.setStyleSheet("QFrame{background:#2C323A;border-radius:6px;} QFrame:hover{background:#404854;}")
        lo = QHBoxLayout(w)
        lo.setContentsMargins(10,8,10,8)
        lo.setSpacing(12)
        # cover
        cover = QLabel()
        cover.setFixedSize(40,40)
        cover.setStyleSheet("background:#C7CBD1;border-radius:4px")
        if s.cover_path and Path(s.cover_path).exists():
            pm = QPixmap(s.cover_path)
            if not pm.isNull():
                cover.setPixmap(pm.scaled(40,40, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation))
        lo.addWidget(cover)
        # title text
        by = f" by {s.artist}" if s.artist else ""
        label = QLabel(f"{s.title}{by}")
        label.setStyleSheet("font-weight:600;color:#EAEAEA")
        lo.addWidget(label, 1)
        # click handling
        def emit_click():
            self.songSelected.emit(s)
        w.mousePressEvent = lambda e: (emit_click())  # type: ignore
        return w


class MusicPage(QWidget):
    """Scroll-friendly grid that mirrors the mock: title + 3xN tiles.

    Use refresh() to reload from the DB. If empty, shows an action to add demo data.
    """

    def __init__(self, db_path: str | Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.db_path = str(db_path)
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 16, 22, 16)
        layout.setSpacing(12)

        # Top bar: Title (left) + buttons (right)
        top_bar = QHBoxLayout()
        title = QLabel("My Music Library")
        title.setObjectName("SectionTitle")
        title.setStyleSheet("font-size: 20px; font-weight: 800;")
        top_bar.addWidget(title)
        top_bar.addStretch(1)
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setToolTip("Reload songs from database")
        self.refresh_btn.clicked.connect(self.refresh)
        self.import_btn = QPushButton("Import Songs")
        self.import_btn.setToolTip("Add local audio files to your library")
        self.import_btn.clicked.connect(self._import_songs)
        top_bar.addWidget(self.refresh_btn)
        top_bar.addWidget(self.import_btn)
        layout.addLayout(top_bar)

        subtitle = QLabel("All Music")
        subtitle.setStyleSheet("font-size: 13px; color: #C9CFD8;")
        layout.addWidget(subtitle)

        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(24)
        self.grid.setVerticalSpacing(24)
        self.grid.setContentsMargins(0, 4, 0, 0)
        layout.addLayout(self.grid)
        # Track current songs and column count for responsive layout
        self._songs = []  # type: List[Song]
        self._cols = 4

        # Empty state box
        self.empty_box = QFrame()
        eb_lo = QVBoxLayout(self.empty_box)
        eb_lo.setContentsMargins(0, 40, 0, 0)
        eb_lo.setSpacing(10)
        msg = QLabel("No songs yet. Add some demo tracks?")
        msg.setStyleSheet("color:#C9CFD8;")
        msg.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        eb_lo.addWidget(msg)
        add_btn = QPushButton("Add Demo Songs")
        add_btn.setFixedWidth(160)
        add_btn.clicked.connect(self._add_demo)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(add_btn)
        row.addStretch(1)
        eb_lo.addLayout(row)
        layout.addWidget(self.empty_box)

    # ------------------------------ Actions ---------------------------------

    def _clear_grid(self) -> None:
        # Remove existing tiles
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)

    def refresh(self) -> None:
        songs = list_songs(self.db_path)
        self._songs = songs
        self._clear_grid()
        if not self._songs:
            self.empty_box.show()
            return
        self.empty_box.hide()
        self._recompute_columns()
        self._reflow_grid()

    # ------------------------ Responsive Grid -----------------------------

    def _recompute_columns(self) -> None:
        """Compute how many columns fit based on current width.

        Each tile is ~130px plus horizontal spacing. Leave some padding.
        """
        avail = max(200, self.width() - 44)  # subtract approximate side padding
        tile_plus_gap = 130 + self.grid.horizontalSpacing()
        cols = max(1, min(8, avail // tile_plus_gap))
        if cols != self._cols:
            self._cols = cols

    def _reflow_grid(self) -> None:
        self._clear_grid()
        if not self._songs:
            return
        r = c = 0
        for s in self._songs:
            tile = self._make_tile(s)
            self.grid.addWidget(tile, r, c)
            c += 1
            if c >= self._cols:
                c = 0
                r += 1

    def resizeEvent(self, event) -> None:
        # On resize, recompute columns and reflow tiles for responsiveness
        prev = self._cols
        self._recompute_columns()
        if self._cols != prev:
            self._reflow_grid()
        return super().resizeEvent(event)

    def _make_tile(self, s: Song) -> QWidget:
        tile = SongTile(s)
        tile.clicked.connect(lambda song: getattr(self, 'songSelected', None) and self.songSelected.emit(song))
        tile.changeCoverRequested.connect(lambda song, t=tile: self._change_cover(song, t))
        tile.removeCoverRequested.connect(lambda song, t=tile: self._remove_cover(song, t))
        tile.deleteRequested.connect(lambda song, t=tile: self._delete_song(song, t))
        return tile

    # Signal defined dynamically to avoid breaking existing imports; declare after class definition for type checking
    songSelected = pyqtSignal(object)  # Song

    def _add_demo(self) -> None:
        insert_demo_songs(self.db_path, 12)
        self.refresh()

    # ------------------------------ Import ---------------------------------
    def _import_songs(self) -> None:
        # Allow multi-select of common audio file types
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Audio Files",
            str(Path.home()),
            "Audio Files (*.mp3 *.wav *.flac *.ogg *.m4a);;All Files (*.*)"
        )
        if not files:
            return
        added = 0
        skipped = 0
        now = datetime.utcnow().isoformat(timespec="seconds") + "Z"
        with sqlite3.connect(self.db_path) as conn:
            for f in files:
                p = Path(f)
                title = p.stem
                try:
                    conn.execute(
                        "INSERT INTO songs(title, artist, album, cover_path, file_path, created_at) VALUES (?,?,?,?,?,?)",
                        (title, "", "", None, str(p), now),
                    )
                    added += 1
                except sqlite3.IntegrityError:
                    skipped += 1
            conn.commit()
        self.refresh()
        msg = f"Imported {added} new file(s)."
        if skipped:
            msg += f" Skipped {skipped} duplicate(s)."
        QMessageBox.information(self, "Import Complete", msg)

    # ------------------------------ Cover ops ------------------------------
    def _change_cover(self, song: Song, tile: 'SongTile') -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose Cover Image",
            str(Path.home()),
            "Images (*.png *.jpg *.jpeg *.bmp *.gif);;All Files (*.*)"
        )
        if not path:
            return
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE songs SET cover_path = ? WHERE id = ?", (path, song.id))
            conn.commit()
        # Update the tile view immediately
        tile.song = Song(song.id, song.title, song.artist, song.album, path, song.file_path, song.created_at)
        tile._apply_cover(path)

    def _remove_cover(self, song: Song, tile: 'SongTile') -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE songs SET cover_path = NULL WHERE id = ?", (song.id,))
            conn.commit()
        tile.song = Song(song.id, song.title, song.artist, song.album, None, song.file_path, song.created_at)
        tile._apply_cover(None)

    def _delete_song(self, song: Song, tile: 'SongTile') -> None:
        # Confirm deletion
        resp = QMessageBox.question(
            self,
            "Delete Song",
            f"Are you sure you want to delete:\n\n{song.title}\n{song.artist}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resp != QMessageBox.StandardButton.Yes:
            return
        # Delete from DB
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM songs WHERE id = ?", (song.id,))
            conn.commit()
        # Update UI: simplest is to refresh the grid
        self.refresh()
