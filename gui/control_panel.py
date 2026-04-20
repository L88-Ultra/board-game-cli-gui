"""
gui/control_panel.py — 侧边栏控制面板（扁平现代风格）

纯 UI 组件，不含任何业务逻辑。所有按钮动作通过回调传出。
"""

from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional

# ── 配色：iOS 暗色系 ──────────────────────────
BG_DARK      = "#1C1C1E"
BG_PANEL     = "#1C1C1E"
BG_CARD      = "#2C2C2E"
BG_CARD2     = "#3A3A3C"
TEXT_PRI     = "#F2F2F7"
TEXT_SEC     = "#8E8E93"
TEXT_TER     = "#636366"
ACCENT       = "#0A84FF"   # iOS 蓝
ACCENT_DARK  = "#0066CC"
RED          = "#FF453A"   # iOS 红
RED_DARK     = "#CC2A20"
GREEN        = "#30D158"   # iOS 绿
GREEN_DARK   = "#22A040"
SEPARATOR    = "#38383A"


def _flat_btn(
    parent, text, command,
    bg=BG_CARD2, fg=TEXT_PRI,
    hover=None, font_size=10, pady=7,
) -> tk.Button:
    if hover is None:
        hover = _lighten(bg)
    btn = tk.Button(
        parent, text=text, command=command,
        bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
        relief="flat", cursor="hand2", bd=0,
        font=("Arial", font_size), padx=12, pady=pady,
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=hover))
    btn.bind("<Leave>", lambda e: btn.config(bg=bg))
    return btn


def _lighten(hex_color: str, amount: int = 20) -> str:
    """将十六进制颜色稍微提亮"""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
    r = min(255, r + amount)
    g = min(255, g + amount)
    b = min(255, b + amount)
    return f"#{r:02X}{g:02X}{b:02X}"


class ControlPanel(tk.Frame):
    """
    侧边栏控制面板。

    Callbacks（全部可选）：
      on_new(game_type, size)
      on_undo() / on_resign() / on_pass()
      on_save() / on_load() / on_score()
    """

    def __init__(
        self,
        parent,
        on_new=None, on_undo=None, on_resign=None,
        on_pass=None, on_save=None, on_load=None, on_score=None,
        on_confirm_score=None, on_cancel_scoring=None,
        **kwargs,
    ):
        super().__init__(parent, bg=BG_PANEL, **kwargs)
        self._cbs = dict(
            new=on_new, undo=on_undo, resign=on_resign,
            pass_=on_pass, save=on_save, load=on_load, score=on_score,
            confirm_score=on_confirm_score, cancel_scoring=on_cancel_scoring,
        )
        self._btn_pass: Optional[tk.Button] = None
        self._scoring_frame: Optional[tk.Frame] = None
        self._build()

    # ── 构建 ─────────────────────────────────

    def _build(self) -> None:
        self._section_new()
        self._divider()
        self._section_info()
        self._divider()
        self._section_scoring()   # 死子确认区（默认隐藏）
        self._section_actions()
        self._divider()
        self._section_log()

    def _divider(self) -> None:
        tk.Frame(self, height=1, bg=SEPARATOR).pack(fill="x", padx=0, pady=2)

    def _label(self, parent, text, size=9, color=TEXT_SEC) -> tk.Label:
        return tk.Label(parent, text=text, bg=BG_PANEL, fg=color,
                        font=("Arial", size))

    # ── 新游戏区 ──────────────────────────────

    def _section_new(self) -> None:
        outer = tk.Frame(self, bg=BG_PANEL, padx=16, pady=12)
        outer.pack(fill="x")

        tk.Label(outer, text="棋类对战平台", bg=BG_PANEL, fg=TEXT_PRI,
                 font=("Arial", 15, "bold")).pack(anchor="w")
        tk.Label(outer, text="Board Game Platform", bg=BG_PANEL, fg=TEXT_TER,
                 font=("Arial", 8)).pack(anchor="w", pady=(0, 10))

        # 游戏类型 toggle-like radio
        self._game_type = tk.StringVar(value="gobang")
        type_row = tk.Frame(outer, bg=BG_PANEL)
        type_row.pack(fill="x", pady=(0, 8))
        for label, val in [("五子棋", "gobang"), ("围棋", "go")]:
            tk.Radiobutton(
                type_row, text=label, variable=self._game_type, value=val,
                bg=BG_PANEL, fg=TEXT_PRI, selectcolor=BG_CARD,
                activebackground=BG_PANEL, activeforeground=ACCENT,
                indicatoron=True, font=("Arial", 10), cursor="hand2",
            ).pack(side="left", padx=(0, 14))

        # 棋盘大小
        size_row = tk.Frame(outer, bg=BG_PANEL)
        size_row.pack(fill="x", pady=(0, 10))
        tk.Label(size_row, text="棋盘大小", bg=BG_PANEL, fg=TEXT_SEC,
                 font=("Arial", 9)).pack(side="left")
        self._size_var = tk.IntVar(value=15)
        cb = ttk.Combobox(size_row, textvariable=self._size_var,
                          values=[8,9,13,15,19], width=4, state="readonly")
        cb.pack(side="right")

        _flat_btn(outer, "开始游戏", self._on_new,
                  bg=ACCENT, hover=ACCENT_DARK, pady=8).pack(fill="x")

    # ── 对局信息区 ────────────────────────────

    def _section_info(self) -> None:
        outer = tk.Frame(self, bg=BG_PANEL, padx=16, pady=10)
        outer.pack(fill="x")

        self._label(outer, "对局信息", 9).pack(anchor="w", pady=(0, 6))

        card = tk.Frame(outer, bg=BG_CARD, padx=12, pady=10)
        card.pack(fill="x")

        # 行棋方
        turn_row = tk.Frame(card, bg=BG_CARD)
        turn_row.pack(fill="x")
        self._turn_dot = tk.Label(turn_row, text="●", bg=BG_CARD,
                                  fg=TEXT_TER, font=("Arial", 16))
        self._turn_dot.pack(side="left")
        self._turn_label = tk.Label(turn_row, text="等待开始", bg=BG_CARD,
                                    fg=TEXT_SEC, font=("Arial", 11, "bold"))
        self._turn_label.pack(side="left", padx=8)

        self._info_sub = tk.Label(card, text="", bg=BG_CARD,
                                  fg=TEXT_TER, font=("Arial", 9))
        self._info_sub.pack(anchor="w", pady=(4, 0))

    # ── 死子确认区（默认隐藏，SCORING 时显示）─────

    def _section_scoring(self) -> None:
        """死子确认专属操作区，平时隐藏"""
        self._scoring_frame = tk.Frame(self, bg="#2A1A1A", padx=16, pady=10)
        # 不 pack，等 update_state 根据状态控制显示/隐藏

        tk.Label(self._scoring_frame, text="死子确认", bg="#2A1A1A",
                 fg="#FF453A", font=("Arial", 9, "bold")).pack(anchor="w", pady=(0,6))

        tk.Label(self._scoring_frame,
                 text="点击棋盘标记/取消死子连通块\n标记完成后点击「确认计分」",
                 bg="#2A1A1A", fg="#FF8080", font=("Arial", 8),
                 justify="left").pack(anchor="w", pady=(0,8))

        _flat_btn(self._scoring_frame, "✓  确认计分",
                  lambda: self._fire("confirm_score"),
                  bg="#1A3A1A", fg="#30D158", hover="#1A4A1A", pady=8,
                  ).pack(fill="x", pady=2)

        _flat_btn(self._scoring_frame, "✕  争议，返回对局",
                  lambda: self._fire("cancel_scoring"),
                  bg="#2A1A1A", fg="#FF453A", hover="#3A2A2A", pady=8,
                  ).pack(fill="x", pady=2)

    # ── 操作按钮区 ────────────────────────────

    def _section_actions(self) -> None:
        outer = tk.Frame(self, bg=BG_PANEL, padx=16, pady=10)
        outer.pack(fill="x")
        self._actions_frame = outer   # 供 scoring frame 定位用

        self._label(outer, "操作", 9).pack(anchor="w", pady=(0, 6))

        # 悔棋
        _flat_btn(outer, "悔棋一步", lambda: self._fire("undo"),
                  pady=7).pack(fill="x", pady=2)

        # 虚着（围棋专用）
        self._btn_pass = _flat_btn(outer, "虚着  Pass", lambda: self._fire("pass_"),
                                   pady=7)
        self._btn_pass.pack(fill="x", pady=2)

        # 投子认负（红色）
        _flat_btn(outer, "投子认负", lambda: self._fire("resign"),
                  bg=BG_CARD, fg=RED, hover=BG_CARD2, pady=7).pack(fill="x", pady=2)

        # 存/读/估分 小按钮横排
        row3 = tk.Frame(outer, bg=BG_PANEL)
        row3.pack(fill="x", pady=(6, 0))
        for label, key in [("保存", "save"), ("读取", "load"), ("估分", "score")]:
            _flat_btn(row3, label, lambda k=key: self._fire(k),
                      font_size=9, pady=5).pack(side="left", expand=True,
                                                fill="x", padx=1)

    # ── 消息日志区 ────────────────────────────

    def _section_log(self) -> None:
        outer = tk.Frame(self, bg=BG_PANEL, padx=16, pady=10)
        outer.pack(fill="both", expand=True)

        hdr = tk.Frame(outer, bg=BG_PANEL)
        hdr.pack(fill="x", pady=(0, 4))
        self._label(hdr, "消息", 9).pack(side="left")
        tk.Button(hdr, text="清空", command=self._clear_log,
                  bg=BG_PANEL, fg=TEXT_TER, relief="flat", bd=0,
                  font=("Arial", 8), cursor="hand2").pack(side="right")

        txt_frame = tk.Frame(outer, bg=BG_CARD)
        txt_frame.pack(fill="both", expand=True)

        self._log_box = tk.Text(
            txt_frame, bg=BG_CARD, fg=TEXT_PRI,
            font=("Menlo", 9) if tk.TkVersion >= 8.6 else ("Courier", 9),
            relief="flat", wrap="word", state="disabled",
            insertbackground=TEXT_PRI, selectbackground=ACCENT,
            padx=8, pady=6,
        )
        sb = tk.Scrollbar(txt_frame, command=self._log_box.yview,
                          bg=BG_PANEL, troughcolor=BG_CARD, width=6)
        self._log_box.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self._log_box.pack(fill="both", expand=True)

    # ── 公开更新接口 ──────────────────────────

    def update_state(self, state: dict) -> None:
        from backend.board import BLACK, WHITE
        from backend.engine import GameStatus

        status   = state.get("status", "waiting")
        color    = state.get("current_color", BLACK)
        moves    = state.get("move_count", 0)
        cap      = state.get("captured", {})
        can_pass = state.get("can_pass", False)
        result   = state.get("result")
        dead     = state.get("dead_marked", set())

        # 死子确认区 显示/隐藏
        if self._scoring_frame:
            if status == GameStatus.SCORING:
                # 插在 _section_actions 之前
                self._scoring_frame.pack(fill="x", before=self._actions_frame)
            else:
                self._scoring_frame.pack_forget()

        if status == GameStatus.PLAYING:
            self._turn_dot.config(fg="#1A1A1A" if color == BLACK else "#E0E0E0")
            self._turn_label.config(
                text="黑方落子" if color == BLACK else "白方落子",
                fg=TEXT_PRI,
            )
            parts = [f"第 {moves} 手"]
            cb, cw = cap.get(BLACK, 0), cap.get(WHITE, 0)
            if cb or cw:
                parts.append(f"黑提 {cb}  白提 {cw}")
            self._info_sub.config(text="  ·  ".join(parts))
            if self._btn_pass:
                self._btn_pass.config(
                    state="normal" if can_pass else "disabled",
                    fg=TEXT_PRI   if can_pass else TEXT_TER,
                )
        elif status == GameStatus.SCORING:
            self._turn_dot.config(fg="#FF453A")
            self._turn_label.config(text="死子确认", fg="#FF453A")
            self._info_sub.config(
                text=f"已标记 {len(dead)} 枚死子" if dead else "点击棋子标记死子"
            )
        elif status == GameStatus.FINISHED and result:
            self._turn_dot.config(fg=ACCENT)
            self._turn_label.config(text="游戏结束", fg=ACCENT)
            self._info_sub.config(text=result.reason.split("\n")[0][:28])

    def log(self, msg: str, tag: str = "normal") -> None:
        TAG_COLORS = {
            "ok":     GREEN,
            "error":  RED,
            "system": ACCENT,
            "warn":   "#FFD60A",
            "normal": TEXT_SEC,
        }
        color = TAG_COLORS.get(tag, TEXT_SEC)
        self._log_box.config(state="normal")
        self._log_box.tag_config(tag, foreground=color)
        self._log_box.insert("end", msg + "\n", tag)
        self._log_box.config(state="disabled")
        self._log_box.see("end")

    def _clear_log(self) -> None:
        self._log_box.config(state="normal")
        self._log_box.delete("1.0", "end")
        self._log_box.config(state="disabled")

    # ── 内部回调 ──────────────────────────────

    def _on_new(self) -> None:
        cb = self._cbs.get("new")
        if cb:
            cb(self._game_type.get(), self._size_var.get())

    def _fire(self, key: str) -> None:
        cb = self._cbs.get(key)
        if cb:
            cb()
