"""
gui/board_canvas.py — 棋盘画布组件（扁平现代风格 + 图片棋子）

棋子采用 PIL 预渲染的球形渐变图片（base64 内嵌于 stone_images.py），
通过 tkinter PhotoImage 绘制，满足题目"棋盘和棋子有图片画面显示"要求。
显示逻辑与业务逻辑完全分离，本模块零游戏规则代码。
"""

from __future__ import annotations
import tkinter as tk
import base64, io
from typing import Callable, Optional
from backend.board import Board, BLACK, WHITE, EMPTY

# ── 配色（扁平现代 iOS 风格） ─────────────────
BG_DARK    = "#1C1C1E"
BOARD_BG   = "#2C2C2E"
LINE_COLOR = "#48484A"
LINE_BOLD  = "#636366"
STAR_COLOR = "#636366"
ACCENT     = "#0A84FF"   # 悬停圆圈 / 最后落子标记

PADDING  = 36
MIN_CELL = 28
MAX_CELL = 44


class _StoneImageCache:
    """
    棋子 PhotoImage 缓存。
    tkinter PhotoImage 必须在 Tk 根窗口建立后才能创建，
    且不能被 GC，所以统一在这里持有引用。
    """
    _cache: dict[tuple[int, str], tk.PhotoImage] = {}

    @classmethod
    def get(cls, cell: int, color: str) -> Optional[tk.PhotoImage]:
        key = (cell, color)
        if key not in cls._cache:
            cls._load(cell, color)
        return cls._cache.get(key)

    @classmethod
    def _load(cls, cell: int, color: str) -> None:
        try:
            from gui.stone_images import get_stone_b64
            b64 = get_stone_b64(cell, color)
            data = base64.b64decode(b64)
            # tkinter 直接支持 PNG
            photo = tk.PhotoImage(data=b64)
            cls._cache[(cell, color)] = photo
        except Exception:
            cls._cache[(cell, color)] = None   # 降级：后续用圆形兜底


class BoardCanvas(tk.Canvas):
    """
    棋盘画布组件。

    - 深色磨砂背景 + 低对比度细线网格
    - 棋子使用 PIL 生成的球形渐变图片（PhotoImage）
    - 图片加载失败时自动降级为扁平圆形
    - 最后落子蓝色圆点标记
    - 死子红叉标记（SCORING 阶段）
    - 鼠标悬停蓝色圆圈预览
    - 点击通过 on_click(row, col) 回调通知外部
    """

    def __init__(
        self,
        parent: tk.Widget,
        size: int = 15,
        on_click: Optional[Callable[[int, int], None]] = None,
        **kwargs,
    ):
        self._size = size
        self._cell = self._calc_cell(size)
        px = PADDING * 2 + self._cell * (size - 1)

        super().__init__(
            parent,
            width=px, height=px,
            bg=BOARD_BG,
            highlightthickness=1,
            highlightbackground="#3A3A3C",
            **kwargs,
        )

        self._on_click = on_click
        self._board: Optional[Board] = None
        self._last_pos: Optional[tuple[int, int]] = None
        self._hover_pos: Optional[tuple[int, int]] = None
        self._interactive = True

        self.bind("<Button-1>", self._handle_click)
        self.bind("<Motion>",   self._handle_hover)
        self.bind("<Leave>",    self._handle_leave)

    # ── 公开接口 ─────────────────────────────

    def draw(
        self,
        board: Board,
        last_pos: Optional[tuple[int, int]] = None,
        interactive: bool = True,
        dead_marked: Optional[set] = None,
        is_scoring: bool = False,
    ) -> None:
        self._board = board
        self._last_pos = last_pos
        self._interactive = interactive
        self._size = board.size
        self._cell = self._calc_cell(board.size)
        px = PADDING * 2 + self._cell * (board.size - 1)
        self.config(width=px, height=px)
        self.delete("all")
        self._draw_grid()
        self._draw_stars()
        self._draw_stones()
        if dead_marked:
            self._draw_dead_marks(dead_marked)
        if is_scoring:
            self._draw_scoring_banner()
        if self._hover_pos and interactive:
            self._draw_hover()

    # ── 坐标转换 ─────────────────────────────

    def _to_pixel(self, row: int, col: int) -> tuple[int, int]:
        return PADDING + col * self._cell, PADDING + row * self._cell

    def _to_grid(self, x: int, y: int) -> Optional[tuple[int, int]]:
        col = round((x - PADDING) / self._cell)
        row = round((y - PADDING) / self._cell)
        if not (0 <= row < self._size and 0 <= col < self._size):
            return None
        px, py = self._to_pixel(row, col)
        if abs(x - px) < self._cell * 0.46 and abs(y - py) < self._cell * 0.46:
            return row, col
        return None

    # ── 绘制方法 ─────────────────────────────

    def _calc_cell(self, size: int) -> int:
        return max(MIN_CELL, min(MAX_CELL, 540 // max(size - 1, 1)))

    def _draw_grid(self) -> None:
        n = self._size
        for i in range(n):
            x0, y0 = self._to_pixel(0, i)
            x1, y1 = self._to_pixel(n - 1, i)
            self.create_line(x0, y0, x1, y1, fill=LINE_COLOR, width=1)
            x0, y0 = self._to_pixel(i, 0)
            x1, y1 = self._to_pixel(i, n - 1)
            self.create_line(x0, y0, x1, y1, fill=LINE_COLOR, width=1)
        # 外框稍粗
        x0, y0 = self._to_pixel(0, 0)
        x1, y1 = self._to_pixel(n - 1, n - 1)
        self.create_rectangle(x0, y0, x1, y1, outline=LINE_BOLD, width=2)
        # 坐标标签
        fsize = max(7, self._cell // 4)
        font = ("Arial", fsize)
        for i in range(n):
            cx, _ = self._to_pixel(0, i)
            _, cy = self._to_pixel(i, 0)
            lbl = str(i + 1)
            self.create_text(cx, PADDING // 2, text=lbl, fill=STAR_COLOR, font=font)
            self.create_text(PADDING // 2, cy,  text=lbl, fill=STAR_COLOR, font=font)

    def _star_points(self) -> list[tuple[int, int]]:
        n = self._size
        if n == 19:
            pts = [3, 9, 15]
            return [(r, c) for r in pts for c in pts]
        if n == 13:
            return [(3,3),(3,9),(9,3),(9,9),(6,6)]
        if n == 9:
            return [(2,2),(2,6),(6,2),(6,6),(4,4)]
        if n >= 15:
            m, e = n//2, 3
            return [(e,e),(e,n-1-e),(n-1-e,e),(n-1-e,n-1-e),(m,m)]
        return []

    def _draw_stars(self) -> None:
        r = max(2, self._cell // 11)
        for row, col in self._star_points():
            if 0 <= row < self._size and 0 <= col < self._size:
                x, y = self._to_pixel(row, col)
                self.create_oval(x-r, y-r, x+r, y+r, fill=STAR_COLOR, outline="")

    def _draw_stone_at(self, row: int, col: int, color: int) -> None:
        """尝试用图片绘制棋子，失败时降级为扁平圆形"""
        x, y = self._to_pixel(row, col)
        color_key = "black" if color == BLACK else "white"

        # 尝试获取图片
        photo = _StoneImageCache.get(self._cell, color_key)

        if photo is not None:
            # 图片模式：PhotoImage 以中心坐标定位
            self.create_image(x, y, image=photo, anchor="center", tags="stone")
        else:
            # 降级：扁平圆形
            r = int(self._cell * 0.43)
            fill = "#0A0A0A" if color == BLACK else "#F2F2F7"
            rim  = "#3A3A3C" if color == BLACK else "#C7C7CC"
            self.create_oval(x-r, y-r, x+r, y+r,
                             fill=fill, outline=rim, width=1, tags="stone")

    def _draw_stones(self) -> None:
        if not self._board:
            return
        for row in range(self._size):
            for col in range(self._size):
                c = self._board.get(row, col)
                if c != EMPTY:
                    self._draw_stone_at(row, col, c)

        # 最后落子：蓝色小圆点（反色）
        if self._last_pos:
            pr, pc = self._last_pos
            if self._board.get(pr, pc) != EMPTY:
                x, y = self._to_pixel(pr, pc)
                mr = max(3, self._cell // 8)
                stone_c = self._board.get(pr, pc)
                dot = "#F2F2F7" if stone_c == BLACK else "#0A0A0A"
                self.create_oval(x-mr, y-mr, x+mr, y+mr,
                                 fill=dot, outline="", tags="last_mark")

    def _draw_hover(self) -> None:
        if not self._board or not self._hover_pos:
            return
        row, col = self._hover_pos
        if self._board.get(row, col) != EMPTY:
            return
        x, y = self._to_pixel(row, col)
        r = int(self._cell * 0.43)
        self.create_oval(x-r, y-r, x+r, y+r,
                         fill="", outline=ACCENT, width=2, tags="hover")

    def _draw_dead_marks(self, dead_marked: set) -> None:
        """在死子上绘制红色叉标记"""
        for (row, col) in dead_marked:
            x, y = self._to_pixel(row, col)
            r = int(self._cell * 0.32)
            w = max(2, self._cell // 9)
            self.create_line(x-r, y-r, x+r, y+r,
                             fill="#FF453A", width=w, tags="dead")
            self.create_line(x+r, y-r, x-r, y+r,
                             fill="#FF453A", width=w, tags="dead")

    def _draw_scoring_banner(self) -> None:
        """顶部提示条：死子确认阶段"""
        px = PADDING * 2 + self._cell * (self._size - 1)
        self.create_rectangle(0, 0, px, 22, fill="#2C2C2E", outline="")
        self.create_text(px // 2, 11,
                         text="死子确认阶段 — 点击棋子标记死子",
                         fill="#FF453A", font=("Arial", 9), tags="banner")

    # ── 事件处理 ─────────────────────────────

    def _handle_click(self, event: tk.Event) -> None:
        if not self._interactive or not self._on_click:
            return
        pos = self._to_grid(event.x, event.y)
        if pos:
            self._on_click(pos[0], pos[1])

    def _handle_hover(self, event: tk.Event) -> None:
        if not self._interactive:
            return
        pos = self._to_grid(event.x, event.y)
        if pos != self._hover_pos:
            self._hover_pos = pos
            self.delete("hover")
            if pos and self._board and self._board.get(*pos) == EMPTY:
                self._draw_hover()

    def _handle_leave(self, event: tk.Event) -> None:
        self._hover_pos = None
        self.delete("hover")
