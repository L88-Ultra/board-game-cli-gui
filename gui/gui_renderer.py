"""
gui/gui_renderer.py — GUI 渲染器

将 GameEngine.get_state_summary() 的状态映射到视觉组件。
新增：SCORING 阶段渲染死子标记（半透明红叉覆盖）。
"""

from __future__ import annotations
from typing import Optional
from gui.board_canvas import BoardCanvas
from gui.control_panel import ControlPanel
from backend.engine import GameStatus


class GUIRenderer:

    def __init__(self, canvas: BoardCanvas, panel: ControlPanel):
        self._canvas = canvas
        self._panel = panel
        self._last_pos: Optional[tuple[int, int]] = None

    def render(self, state: dict) -> None:
        board    = state["board"]
        status   = state["status"]
        dead     = state.get("dead_marked", set())
        scoring_board = state.get("scoring_board")

        # 计分阶段显示计分棋盘快照（死子尚未移除）
        display_board = scoring_board if (status == GameStatus.SCORING and scoring_board) else board
        interactive   = (status == GameStatus.PLAYING)
        # SCORING 阶段棋盘也可点击（用于标记死子）
        scoring_interactive = (status == GameStatus.SCORING)

        self._canvas.draw(
            board=display_board,
            last_pos=self._last_pos if status == GameStatus.PLAYING else None,
            interactive=interactive or scoring_interactive,
            dead_marked=dead,
            is_scoring=(status == GameStatus.SCORING),
        )
        self._panel.update_state(state)

    def set_last_pos(self, row: int, col: int) -> None:
        self._last_pos = (row, col)

    def clear_last_pos(self) -> None:
        self._last_pos = None

    def log(self, msg: str, tag: str = "normal") -> None:
        self._panel.log(msg, tag)

    def log_ok(self, msg: str) -> None:
        self._panel.log(f"✔ {msg}", "ok")

    def log_error(self, msg: str) -> None:
        self._panel.log(f"✗ {msg}", "error")

    def log_system(self, msg: str) -> None:
        self._panel.log(f"▶ {msg}", "system")
