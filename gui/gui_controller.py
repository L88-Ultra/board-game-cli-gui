"""
gui/gui_controller.py — GUI 控制器

处理所有 GUI 事件，转换为对 GameEngine 的调用，
再通过 GUIRenderer 刷新视图。
新增：围棋 SCORING 阶段的死子标记、确认、取消流程。
"""

from __future__ import annotations
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Optional

from backend.engine import GameEngine, GameFactory, GameStatus
from backend.board import BLACK, WHITE, COLOR_NAME
from gui.gui_renderer import GUIRenderer


class GUIController:

    def __init__(self, renderer: GUIRenderer, root: tk.Tk):
        self._renderer = renderer
        self._root = root
        self._engine: Optional[GameEngine] = None

    # ── 外部事件入口 ──────────────────────────

    def on_board_click(self, row: int, col: int) -> None:
        if self._engine is None:
            return
        status = self._engine.status

        if status == GameStatus.PLAYING:
            self._do_place(row, col)
        elif status == GameStatus.SCORING:
            self._do_toggle_dead(row, col)

    def on_new_game(self, game_type: str, size: int) -> None:
        try:
            self._engine = GameFactory.create(game_type, size)
        except ValueError as e:
            messagebox.showerror("参数错误", str(e))
            return
        self._renderer.clear_last_pos()
        name = self._engine.rule.game_name
        self._renderer.log_system(f"新游戏 — {name} {size}×{size}，黑方先手")
        self._refresh()

    def on_undo(self) -> None:
        if not self._ensure_engine():
            return
        if self._engine.status == GameStatus.SCORING:
            self._renderer.log_error("死子确认阶段不支持悔棋，请先取消计分")
            return
        msg = self._engine.undo()
        if "失败" in msg or "无可悔棋" in msg:
            self._renderer.log_error(msg)
        else:
            self._renderer.clear_last_pos()
            self._renderer.log_ok(msg)
        self._refresh()

    def on_resign(self) -> None:
        if not self._ensure_playing("投子认负"):
            return
        ok = messagebox.askyesno("投子认负",
            f"{COLOR_NAME[self._engine.current_color]} 确定要认负吗？")
        if ok:
            msg = self._engine.resign()
            self._renderer.log_system(msg)
            self._show_result()
            self._refresh()

    def on_pass(self) -> None:
        if not self._ensure_playing("虚着"):
            return
        msg = self._engine.pass_move()
        if msg.startswith("[非法操作]"):
            self._renderer.log_error(msg)
        else:
            self._renderer.clear_last_pos()
            lines = msg.split("\n")
            self._renderer.log_ok(lines[0])
            for extra in lines[1:]:
                if extra.strip():
                    self._renderer.log_system(extra.strip())
            # 进入死子确认阶段
            if self._engine.status == GameStatus.SCORING:
                self._renderer.log_system("请点击棋盘上的死子进行标记，然后点击「确认计分」")
        self._refresh()

    def on_confirm_score(self) -> None:
        """确认死子标记，完成计分"""
        if self._engine is None or self._engine.status != GameStatus.SCORING:
            return
        msg = self._engine.confirm_score()
        self._renderer.log_system(msg.split("\n")[0])
        self._show_result()
        self._refresh()

    def on_cancel_scoring(self) -> None:
        """取消死子确认，返回对局"""
        if self._engine is None or self._engine.status != GameStatus.SCORING:
            return
        msg = self._engine.cancel_scoring()
        self._renderer.clear_last_pos()
        self._renderer.log_ok(msg)
        self._refresh()

    def on_save(self) -> None:
        if not self._ensure_engine():
            return
        filepath = filedialog.asksaveasfilename(
            title="保存局面", defaultextension=".json",
            filetypes=[("JSON 存档", "*.json"), ("所有文件", "*.*")],
            initialdir="saves",
        )
        if filepath:
            msg = self._engine.save_game(filepath)
            if "失败" in msg:
                self._renderer.log_error(msg)
                messagebox.showerror("保存失败", msg)
            else:
                self._renderer.log_ok(msg)

    def on_load(self) -> None:
        if not self._ensure_engine():
            return
        filepath = filedialog.askopenfilename(
            title="读取存档",
            filetypes=[("JSON 存档", "*.json"), ("所有文件", "*.*")],
            initialdir="saves",
        )
        if filepath:
            msg = self._engine.load_game(filepath)
            if "失败" in msg:
                self._renderer.log_error(msg)
                messagebox.showerror("读取失败", msg)
            else:
                self._renderer.clear_last_pos()
                self._renderer.log_ok(msg)
                self._refresh()

    def on_score(self) -> None:
        if not self._ensure_engine():
            return
        from backend.rules.go import GoRule
        if not isinstance(self._engine.rule, GoRule):
            messagebox.showinfo("提示", "仅围棋支持当前估分")
            return
        info = self._engine.rule.score_game(self._engine.board)
        b, w = info["black"], info["white"]
        winner = COLOR_NAME[info["winner"]]
        self._renderer.log_system(f"估分 — 黑 {b:.1f} / 白 {w:.1f} → {winner} 领先")
        messagebox.showinfo("围棋估分（数子法）",
            f"黑方：{b:.1f} 目\n白方：{w:.1f} 目（含贴目 6.5）\n\n预计获胜：{winner}")

    # ── 内部操作 ──────────────────────────────

    def _do_place(self, row: int, col: int) -> None:
        msg = self._engine.place(row, col)
        if msg.startswith("[非法落子]"):
            self._renderer.log_error(msg)
        else:
            self._renderer.set_last_pos(row, col)
            self._renderer.log_ok(msg.split("\n")[0])
            for extra in msg.split("\n")[1:]:
                if extra.strip():
                    self._renderer.log_system(extra.strip())
            if self._engine.status == GameStatus.FINISHED:
                self._show_result()
        self._refresh()

    def _do_toggle_dead(self, row: int, col: int) -> None:
        msg = self._engine.toggle_dead_stone(row, col)
        if msg.startswith("[操作失败]"):
            self._renderer.log_error(msg)
        else:
            self._renderer.log(msg, "warn")
        self._refresh()

    # ── 辅助 ──────────────────────────────────

    def _ensure_engine(self) -> bool:
        if self._engine is None:
            messagebox.showinfo("提示", "请先开始一局游戏")
            return False
        return True

    def _ensure_playing(self, action: str = "该操作") -> bool:
        if not self._ensure_engine():
            return False
        if self._engine.status == GameStatus.SCORING:
            messagebox.showinfo("提示", f"死子确认阶段不支持{action}")
            return False
        if self._engine.status != GameStatus.PLAYING:
            messagebox.showinfo("提示", "当前对局已结束，请开始新游戏")
            return False
        return True

    def _refresh(self) -> None:
        if self._engine:
            self._renderer.render(self._engine.get_state_summary())

    def _show_result(self) -> None:
        result = self._engine.result
        if result:
            self._root.after(200, lambda: messagebox.showinfo(
                "游戏结束", result.reason))
