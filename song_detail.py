from __future__ import annotations
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap, QIcon
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QFrame, QSlider, QListWidget, QListWidgetItem
)

from music import Song, list_songs


def _load_cover(path: Optional[str], size: int = 200) -> QPixmap:
    if path and Path(path).exists():
        pm = QPixmap(path)
        if not pm.isNull():
            return pm.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    fallback = QPixmap(size, size)
    fallback.fill(Qt.GlobalColor.black)
    return fallback


def _load_lyrics(song: Song) -> list[str]:
    """Locate and load lyrics for a song with a few fallbacks.

    Priority:
      1) Same base filename as the audio with .lrc or .txt
      2) Any .lrc/.txt in the same folder whose name best matches title/artist
    """
    def _read_lines(path: Path) -> list[str]:
        try:
            # utf-8-sig handles BOM if present
            text = path.read_text(encoding='utf-8-sig', errors='ignore')
        except Exception:
            try:
                text = path.read_text(encoding='utf-8', errors='ignore')
            except Exception:
                return []
        return [line.rstrip('\n') for line in text.splitlines() if line.strip()]

    fp = getattr(song, 'file_path', None)
    title = getattr(song, 'title', '') or ''
    artist = getattr(song, 'artist', '') or ''
    search_roots: list[Path] = []
    if fp:
        p = Path(fp)
        # 1) exact same stem
        for ext in ('.lrc', '.txt'):
            cand = p.with_suffix(ext)
            if cand.exists():
                lines = _read_lines(cand)
                if lines:
                    return lines
        # Collect candidate search roots
        search_roots.append(p.parent)
    # Also consider common assets folder as a safety net
    assets_music = Path.cwd() / 'assets' / 'music'
    if assets_music.exists():
        search_roots.append(assets_music)
    # De-duplicate roots
    seen = set()
    roots = []
    for r in search_roots:
        try:
            rp = r.resolve()
        except Exception:
            rp = r
        if rp in seen:
            continue
        seen.add(rp)
        roots.append(r)

    # Try a few exact-name candidates first using title/artist patterns
    def sanitize_stem(s: str) -> str:
        # keep common filename characters; collapse whitespace
        keep = ''.join(ch if (ch.isalnum() or ch in " _-()[]{}&,'@!+") else ' ' for ch in s)
        return ' '.join(keep.split())

    stems: list[str] = []
    if fp:
        stems.append(Path(fp).stem)
    if title:
        stems.append(title)
    if title and artist:
        stems.append(f"{title} - {artist}")
    # Add sanitized variants
    stems = list(dict.fromkeys(stems + [sanitize_stem(s) for s in stems]))  # dedupe

    for root in roots:
        for stem in stems:
            for ext in ('.lrc', '.txt'):
                cand = (root / f"{stem}{ext}")
                try:
                    if cand.exists():
                        lines = _read_lines(cand)
                        if lines:
                            return lines
                except Exception:
                    pass

    # 2) fuzzy search across roots (non-recursive first)
    candidates: list[Path] = []
    for root in roots:
        try:
            candidates.extend(list(root.glob('*.lrc')))
            candidates.extend(list(root.glob('*.txt')))
        except Exception:
            pass
    # If still nothing, try recursive under assets/music
    if not candidates and assets_music.exists():
        try:
            candidates = list(assets_music.rglob('*.lrc')) + list(assets_music.rglob('*.txt'))
        except Exception:
            candidates = []
        # score by token overlap with title+artist
        def norm_tokens(s: str) -> set[str]:
            s = s.lower()
            clean = ''.join(ch if ch.isalnum() or ch.isspace() else ' ' for ch in s)
            return set(tok for tok in clean.split() if len(tok) >= 3)
        wanted = norm_tokens(f"{title} {artist}")
        best_path: Optional[Path] = None
        best_score = 0.0
        if candidates and wanted:
            for c in candidates:
                stem_tokens = norm_tokens(c.stem)
                if not stem_tokens:
                    continue
                overlap = len(wanted & stem_tokens)
                score = overlap / max(1, len(wanted))
                if score > best_score:
                    best_score = score
                    best_path = c
        if best_path is not None and best_score >= 0.2:
            lines = _read_lines(best_path)
            if lines:
                return lines
    # fallback placeholder lines
    return [
        'No lyrics found.',
        
    ]


class SongDetailPage(QWidget):
    backRequested = pyqtSignal()
    songSelected = pyqtSignal(object)  # emit a Song-like object when a related item is clicked

    def __init__(self, song: Song, db_path: str):
        super().__init__()
        self.song = song
        self.db_path = db_path
        self._build_ui()
        self._populate()

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(20,16,20,16)
        root.setSpacing(24)

        # Left main content column
        left_col = QVBoxLayout()
        left_col.setSpacing(18)

        back_btn = QPushButton('<  Back to Library')
        back_btn.setObjectName('BackBtn')
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.clicked.connect(self.backRequested.emit)
        back_btn.setFixedHeight(40)
        left_col.addWidget(back_btn, 0)

        # Song area
        song_row = QHBoxLayout()
        song_row.setSpacing(20)
        self.cover = QLabel()
        self.cover.setObjectName('DetailCover')
        self.cover.setFixedSize(200, 200)
        song_row.addWidget(self.cover, 0)

        meta_col = QVBoxLayout()
        self.title_lbl = QLabel()
        self.title_lbl.setObjectName('DetailTitle')
        self.title_lbl.setWordWrap(True)
        self.title_lbl.setMinimumHeight(36)
        # Allow full title height (removed max height to prevent cutting long titles)
        self.artist_lbl = QLabel()
        self.artist_lbl.setObjectName('DetailArtist')
        self.artist_lbl.setMinimumHeight(20)
        self.album_lbl = QLabel()
        self.album_lbl.setObjectName('DetailAlbum')
        self.album_lbl.setMinimumHeight(18)
        for w in (self.title_lbl, self.artist_lbl, self.album_lbl):
            w.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        meta_col.addWidget(self.title_lbl)
        meta_col.addWidget(self.artist_lbl)
        meta_col.addWidget(self.album_lbl)
        meta_col.addStretch(1)
        song_row.addLayout(meta_col, 1)
        left_col.addLayout(song_row)

        # Progress slider (mirrors global one; updated externally)
        self.progress = QSlider(Qt.Orientation.Horizontal)
        self.progress.setObjectName('DetailProgress')
        self.progress.setRange(0,0)
        self.progress.setFixedHeight(12)
        left_col.addWidget(self.progress)

        # Related (scrollable horizontal list of other songs' covers)
        from PyQt6.QtWidgets import QScrollArea
        related_scroll = QScrollArea()
        related_scroll.setFrameShape(QFrame.Shape.NoFrame)
        related_scroll.setWidgetResizable(True)
        related_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        related_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        related_scroll.setFixedHeight(90)

        related_widget = QWidget()
        related_layout = QHBoxLayout(related_widget)
        related_layout.setContentsMargins(8, 6, 8, 6)
        related_layout.setSpacing(12)

        try:
            songs = list_songs(self.db_path)
        except Exception:
            songs = []
        for s in songs:
            if getattr(s, 'id', None) == getattr(self.song, 'id', None):
                continue
            pm = _load_cover(getattr(s, 'cover_path', None), 72)
            btn = QPushButton()
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFlat(True)
            btn.setFixedSize(80, 80)
            btn.setStyleSheet('QPushButton { background: transparent; border: none; } QPushButton:hover { background: #2C323A; border-radius: 8px; }')
            btn.setIcon(QIcon(pm))
            btn.setIconSize(QSize(72,72))
            # Capture song in lambda and emit when clicked
            btn.clicked.connect(lambda _=False, song=s: self.songSelected.emit(song))
            related_layout.addWidget(btn)

        related_layout.addStretch(0)
        related_scroll.setWidget(related_widget)
        left_col.addWidget(related_scroll)
        left_col.addStretch(1)

        root.addLayout(left_col, 2)

        # Lyrics panel (scrollable)
        lyr_container = QVBoxLayout()
        lyr_container.setSpacing(12)
        lyr_label = QLabel('Lyrics')
        lyr_label.setObjectName('LyricsTitle')
        lyr_container.addWidget(lyr_label, 0)

        self.lyrics_list = QListWidget()
        self.lyrics_list.setObjectName('LyricsList')
        lyr_container.addWidget(self.lyrics_list, 1)

        lyr_frame = QFrame()
        lyr_frame.setLayout(lyr_container)
        lyr_frame.setFixedWidth(380)
        root.addWidget(lyr_frame, 1)

        self.setStyleSheet('''
        #BackBtn { background:#2C323A; border:1px solid #3E4652; border-radius:8px; padding:4px 14px; color:#EAEAEA; }
        #BackBtn:hover { border-color:#2E7BFF; }
        #DetailTitle { font-size:24px; font-weight:700; }
        #DetailArtist { font-size:16px; color:#C9CFD8; }
        #DetailAlbum { font-size:14px; color:#9AA2AE; }
        #LyricsTitle { font-size:18px; font-weight:600; }
        #LyricsList { background:#1E2328; border:1px solid #2E2E2E; }
    #DetailProgress { height:6px; }
    ''')

    def _populate(self):
        # Fill current song data
        self.cover.setPixmap(_load_cover(getattr(self.song, 'cover_path', None), 180))
        self.title_lbl.setText(getattr(self.song, 'title', 'Unknown'))
        self.artist_lbl.setText(getattr(self.song, 'artist', ''))
        self.album_lbl.setText(getattr(self.song, 'album', ''))
        # Load lyrics
        self.lyrics_list.clear()
        for line in _load_lyrics(self.song):
            self.lyrics_list.addItem(QListWidgetItem(line))

    def set_song(self, song: Song):
        self.song = song
        self._populate()

    def update_progress(self, pos: int, duration: int):
        self.progress.blockSignals(True)
        self.progress.setRange(0, duration)
        self.progress.setValue(pos)
        self.progress.blockSignals(False)
