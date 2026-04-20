"""
rules/go.py — 围棋规则实现

规则：
  - 黑白交替落子，黑先
  - 落子后对方无气的棋子被提走
  - 自身落子后无气（自杀）为非法（提子后有气则合法）
  - 劫争规则：不能恢复到上一手之前的局面（简单劫）
  - 允许虚着（pass）
  - 终局：双方连续虚着，或无子可下
  - 胜负：数子法（棋子数 + 围住的空点数）
"""

from __future__ import annotations
from typing import Optional
from backend.board import Board, EMPTY, BLACK, WHITE, opponent
from backend.rules.base import GameRule, MoveResult


class GoRule(GameRule):
    """围棋规则策略"""

    @property
    def game_name(self) -> str:
        return "围棋"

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

        # 模拟落子后状态，检查自杀和劫争
        temp_board = board.place(row, col, color)
        temp_board = self._capture_dead_stones(temp_board, row, col, color)

        # 自杀检测：落子后自身连通块无气
        if not self._get_liberties(temp_board, row, col):
            return f"坐标 ({row+1},{col+1}) 为自杀位，不合法"

        # 劫争检测：不能还原到上一手前的局面
        if history and temp_board == history[-1]:
            return "劫争：不能立即恢复上一局面"

        return None

    def apply_move(
        self,
        board: Board,
        row: int,
        col: int,
        color: int,
    ) -> MoveResult:
        """执行落子，自动提子"""
        new_board = board.place(row, col, color)
        opp = opponent(color)
        before_count = new_board.count(opp)
        new_board = self._capture_dead_stones(new_board, row, col, color)
        captured = before_count - new_board.count(opp)
        msg = f"提子 {captured} 枚" if captured > 0 else ""
        return MoveResult(board=new_board, captured=captured, message=msg)

    def check_winner(
        self,
        board: Board,
        last_row: int,
        last_col: int,
        last_color: int,
    ) -> Optional[int]:
        """围棋中途不判胜，终局由 score_game 决定，此处返回 None"""
        return None

    def can_pass(self) -> bool:
        return True

    def score_game(self, board: Board, komi: float = 6.5) -> dict:
        """
        终局计分（数子法 + 贴目）。
        komi：黑棋贴给白棋的目数，默认 6.5（现代规则）。
        返回 {'black': float, 'white': float, 'winner': int}
        """
        black_score = 0.0
        white_score = komi  # 白棋贴目

        visited = set()
        size = board.size

        for r in range(size):
            for c in range(size):
                color = board.get(r, c)
                if color == BLACK:
                    black_score += 1
                elif color == WHITE:
                    white_score += 1
                elif (r, c) not in visited:
                    # 统计空点归属
                    territory, border_colors = self._flood_fill_territory(
                        board, r, c, visited
                    )
                    if border_colors == {BLACK}:
                        black_score += len(territory)
                    elif border_colors == {WHITE}:
                        white_score += len(territory)
                    # 双方都包围的空点为公共地，不计分

        winner = BLACK if black_score > white_score else WHITE
        return {
            "black": black_score,
            "white": white_score,
            "winner": winner,
        }

    # ──────────────────────────────────────────────
    # 内部方法
    # ──────────────────────────────────────────────

    def _get_group_and_liberties(
        self, board: Board, row: int, col: int
    ) -> tuple[set, set]:
        """BFS 计算连通块及其所有气"""
        color = board.get(row, col)
        group: set[tuple[int, int]] = set()
        liberties: set[tuple[int, int]] = set()
        stack = [(row, col)]

        while stack:
            r, c = stack.pop()
            if (r, c) in group:
                continue
            group.add((r, c))
            for nr, nc in board.neighbors(r, c):
                nb_color = board.get(nr, nc)
                if nb_color == EMPTY:
                    liberties.add((nr, nc))
                elif nb_color == color and (nr, nc) not in group:
                    stack.append((nr, nc))

        return group, liberties

    def _get_liberties(self, board: Board, row: int, col: int) -> set:
        """获取 (row, col) 所在连通块的气"""
        _, liberties = self._get_group_and_liberties(board, row, col)
        return liberties

    def _capture_dead_stones(
        self, board: Board, last_row: int, last_col: int, color: int
    ) -> Board:
        """提走对手无气的棋子"""
        opp = opponent(color)
        to_remove: set[tuple[int, int]] = set()

        for nr, nc in board.neighbors(last_row, last_col):
            if board.get(nr, nc) == opp and (nr, nc) not in to_remove:
                group, liberties = self._get_group_and_liberties(board, nr, nc)
                if not liberties:
                    to_remove |= group

        for r, c in to_remove:
            board = board.remove(r, c)

        return board

    def _flood_fill_territory(
        self, board: Board, start_r: int, start_c: int, visited: set
    ) -> tuple[set, set]:
        """
        从空点 (start_r, start_c) 出发 BFS，
        找出连通空点集合及其边界颜色集合。
        """
        territory: set[tuple[int, int]] = set()
        border_colors: set[int] = set()
        stack = [(start_r, start_c)]

        while stack:
            r, c = stack.pop()
            if (r, c) in visited:
                continue
            if board.get(r, c) != EMPTY:
                border_colors.add(board.get(r, c))
                continue
            visited.add((r, c))
            territory.add((r, c))
            for nr, nc in board.neighbors(r, c):
                if (nr, nc) not in visited:
                    stack.append((nr, nc))

        return territory, border_colors
