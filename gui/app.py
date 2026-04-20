"""
gui/app.py — 主窗口（扁平现代风格）

布局：左侧棋盘区 + 右侧控制面板，深色背景，无多余装饰。
"""

from __future__ import annotations
import tkinter as tk
from tkinter import ttk
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gui.board_canvas import BoardCanvas, BG_DARK, BOARD_BG
from gui.control_panel import ControlPanel, BG_DARK as PANEL_BG
from gui.gui_renderer import GUIRenderer
from gui.gui_controller import GUIController


def _apply_ttk_style() -> None:
    s = ttk.Style()
    try:
        s.theme_use("clam")
    except Exception:
        pass
    dark = "#2C2C2E"
    s.configure("TCombobox",
        fieldbackground=dark, background=dark,
        foreground="#F2F2F7", selectbackground="#0A84FF",
        selectforeground="#F2F2F7", arrowcolor="#8E8E93",
    )
    s.map("TCombobox",
        fieldbackground=[("readonly", dark)],
        foreground=[("readonly", "#F2F2F7")],
    )


class BoardGameApp:
    """主应用程序窗口（扁平现代风格）"""

    def __init__(self):
        self._root = tk.Tk()
        self._root.title("棋类对战平台")
        self._root.configure(bg=BG_DARK)
        self._root.minsize(680, 520)
        _apply_ttk_style()

        # 居中
        w, h = 900, 640
        sw, sh = self._root.winfo_screenwidth(), self._root.winfo_screenheight()
        self._root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

        self._build()

    def _build(self) -> None:
        # 顶部细分隔线（装饰）
        tk.Frame(self._root, height=1, bg="#3A3A3C").pack(fill="x")

        main = tk.Frame(self._root, bg=BG_DARK)
        main.pack(fill="both", expand=True)

        # ── 左：棋盘 ──────────────────────────
        board_wrap = tk.Frame(main, bg=BG_DARK)
        board_wrap.pack(side="left", fill="both", expand=True, padx=16, pady=16)

        self._canvas = BoardCanvas(
            board_wrap, size=15,
            on_click=self._on_board_click,
        )
        self._canvas.pack(anchor="center", expand=True)

        # ── 右：控制面板 ──────────────────────
        # 细竖线分隔
        tk.Frame(main, width=1, bg="#3A3A3C").pack(side="left", fill="y")

        self._panel = ControlPanel(
            main, width=220,
            on_new=self._on_new,
            on_undo=self._on_undo,
            on_resign=self._on_resign,
            on_pass=self._on_pass,
            on_save=self._on_save,
            on_load=self._on_load,
            on_score=self._on_score,
            on_confirm_score=self._on_confirm_score,
            on_cancel_scoring=self._on_cancel_scoring,
        )
        self._panel.pack(side="right", fill="y")
        self._panel.pack_propagate(False)

        # ── 连接渲染器和控制器 ────────────────
        self._renderer = GUIRenderer(self._canvas, self._panel)
        self._ctrl = GUIController(self._renderer, self._root)

        self._renderer.log_system("欢迎使用棋类对战平台")
        self._renderer.log("选择游戏类型后点击「开始游戏」", "normal")

        # 快捷键
        self._root.bind("<Control-z>", lambda e: self._on_undo())
        self._root.bind("<Control-s>", lambda e: self._on_save())
        self._root.bind("<Control-o>", lambda e: self._on_load())

    # ── 事件转发 ──────────────────────────────

    def _on_board_click(self, r, c):    self._ctrl.on_board_click(r, c)
    def _on_new(self, gt, sz):          self._ctrl.on_new_game(gt, sz)
    def _on_undo(self):                 self._ctrl.on_undo()
    def _on_resign(self):               self._ctrl.on_resign()
    def _on_pass(self):                 self._ctrl.on_pass()
    def _on_save(self):                 self._ctrl.on_save()
    def _on_load(self):                 self._ctrl.on_load()
    def _on_score(self):                self._ctrl.on_score()
    def _on_confirm_score(self):        self._ctrl.on_confirm_score()
    def _on_cancel_scoring(self):       self._ctrl.on_cancel_scoring()

    def run(self) -> None:
        self._root.mainloop()


def main():
    BoardGameApp().run()


if __name__ == "__main__":
    main()
