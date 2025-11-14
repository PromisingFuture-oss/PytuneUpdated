"""Minimal demo game dialog launched from GamesPage.
Player moves a square with arrow keys to collect a target; score increases.
Time limit counts down.
"""
from __future__ import annotations

from random import randint
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QFrame
from PyQt6.QtGui import QColor


class GamePlayDialog(QDialog):
    def __init__(self, title: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Playing • {title}")
        self.resize(640, 420)
        self.setModal(True)
        self.board = QFrame()
        self.board.setStyleSheet("QFrame{background:#14181E;border:2px solid #2E7BFF;border-radius:6px}")
        lo = QVBoxLayout(self)
        lo.setContentsMargins(10,10,10,10)
        lo.setSpacing(8)
        self.info = QLabel("Score: 0    Time: 60")
        self.info.setStyleSheet("font-weight:600")
        lo.addWidget(self.info)
        lo.addWidget(self.board, 1)

        self.player = QLabel(self.board)
        self.player.resize(36,36)
        self.player.setStyleSheet("background:#F2C230;border-radius:6px")
        self.target = QLabel(self.board)
        self.target.resize(28,28)
        self.target.setStyleSheet("background:#2E7BFF;border-radius:14px")
        self.score = 0
        self.time_left = 60
        self._place_player_center()
        self._place_target_random()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(1000)

        self.anim = QTimer(self)
        self.anim.timeout.connect(self._check_collision)
        self.anim.start(40)

    def _place_player_center(self):
        w = self.board.width()
        h = self.board.height()
        self.player.move(max(0, w//2 - self.player.width()//2), max(0, h//2 - self.player.height()//2))

    def _place_target_random(self):
        w = max(0, self.board.width() - self.target.width())
        h = max(0, self.board.height() - self.target.height())
        self.target.move(randint(0, w), randint(0, h))

    def _tick(self):
        if self.time_left <= 0:
            self.timer.stop()
            self.anim.stop()
            self.info.setText(f"Final Score: {self.score} • Time: 0")
            return
        self.time_left -= 1
        self._update_info()

    def _update_info(self):
        self.info.setText(f"Score: {self.score}    Time: {self.time_left}")

    def keyPressEvent(self, event):
        step = 18
        x = self.player.x()
        y = self.player.y()
        if event.key() == Qt.Key.Key_Left:
            x -= step
        elif event.key() == Qt.Key.Key_Right:
            x += step
        elif event.key() == Qt.Key.Key_Up:
            y -= step
        elif event.key() == Qt.Key.Key_Down:
            y += step
        # clamp
        x = max(0, min(x, self.board.width() - self.player.width()))
        y = max(0, min(y, self.board.height() - self.player.height()))
        self.player.move(x, y)
        self._check_collision()
        return super().keyPressEvent(event)

    def resizeEvent(self, event):
        # Re-center player & keep target inside after resize
        self._place_player_center()
        self._place_target_random()
        return super().resizeEvent(event)

    def _check_collision(self):
        if self.player.geometry().intersects(self.target.geometry()):
            self.score += 1
            self._place_target_random()
            self._update_info()

__all__ = ["GamePlayDialog"]
