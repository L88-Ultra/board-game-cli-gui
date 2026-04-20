"""
rules/gobang.py — 五子棋规则实现

规则：
  - 黑白双方交替落子
  - 任意方向连成五子即获胜
  - 棋盘占满则平局
  - 不允许虚着
"""

from __future__ import annotations
from typing import Optional
from backend.board import Board, EMPTY
from backend.rules.base import GameRule, MoveResult


class GobangRule(GameRule):
    """五子棋规则策略"""

    @property
    def game_name(self) -> str:
        return "五子棋"

    def validate_move(
        self,
        board: Board,
        row: int,
        col: int,
        color: int,
        history: list[Board],
    ) -> Optional[str]:
        """验证落子合法性"""
        if not board.is_valid_pos(row, col):
            return f"坐标 ({row+1},{col+1}) 超出棋盘范围"
        if not board.is_empty(row, col):
            return f"坐标 ({row+1},{col+1}) 已有棋子"
        return None

    def apply_move(
        self,
        board: Board,
        row: int,
        col: int,
        color: int,
    ) -> MoveResult:
        """执行落子"""
        new_board = board.place(row, col, color)
        return MoveResult(board=new_board)

    def check_winner(
        self,
        board: Board,
        last_row: int,
        last_col: int,
        last_color: int,
    ) -> Optional[int]:
        """检查最后一手是否形成五连"""
        if self._has_five(board, last_row, last_col, last_color):
            return last_color
        return None

    def can_pass(self) -> bool:
        return False

    # ──────────────────────────────────────────────
    # 内部方法
    # ──────────────────────────────────────────────

    def _has_five(self, board: Board, row: int, col: int, color: int) -> bool:
        """判断 (row, col) 处是否形成五连"""
        directions = [(0, 1), (1, 0), (1, 1), (1, -1)]
        for dr, dc in directions:
            count = 1
            # 正向延伸
            r, c = row + dr, col + dc
            while board.is_valid_pos(r, c) and board.get(r, c) == color:
                count += 1
                r += dr
                c += dc
            # 反向延伸
            r, c = row - dr, col - dc
            while board.is_valid_pos(r, c) and board.get(r, c) == color:
                count += 1
                r -= dr
                c -= dc
            if count >= 5:
                return True
        return False

    def is_draw(self, board: Board) -> bool:
        """判断是否平局（棋盘占满且无胜者）"""
        return board.is_full()
