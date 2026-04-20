"""
board.py — 棋盘数据结构

使用不可变设计：所有修改操作返回新的 Board 实例，
保证命令模式中历史状态可以安全快照。
"""

from __future__ import annotations
from typing import Optional
import copy


# 棋子颜色常量
EMPTY = 0
BLACK = 1
WHITE = 2

COLOR_CHAR = {EMPTY: "·", BLACK: "●", WHITE: "○"}
COLOR_NAME = {BLACK: "黑方", WHITE: "白方"}


def opponent(color: int) -> int:
    """返回对手颜色"""
    return WHITE if color == BLACK else BLACK


class Board:
    """
    棋盘类，封装棋盘状态。
    内部使用二维列表存储，行列均从 0 开始。
    对外坐标统一为 (row, col) 元组。
    """

    def __init__(self, size: int):
        if not (8 <= size <= 19):
            raise ValueError(f"棋盘大小必须在 8~19 之间，当前值：{size}")
        self._size = size
        self._grid: list[list[int]] = [[EMPTY] * size for _ in range(size)]

    @classmethod
    def from_grid(cls, grid: list[list[int]]) -> Board:
        """从已有二维列表构造棋盘（用于反序列化）"""
        size = len(grid)
        board = cls.__new__(cls)
        board._size = size
        board._grid = copy.deepcopy(grid)
        return board

    @property
    def size(self) -> int:
        return self._size

    def get(self, row: int, col: int) -> int:
        """获取指定位置的棋子颜色"""
        return self._grid[row][col]

    def is_valid_pos(self, row: int, col: int) -> bool:
        return 0 <= row < self._size and 0 <= col < self._size

    def is_empty(self, row: int, col: int) -> bool:
        return self._grid[row][col] == EMPTY

    def place(self, row: int, col: int, color: int) -> Board:
        """在指定位置落子，返回新棋盘（不修改自身）"""
        new_board = self.copy()
        new_board._grid[row][col] = color
        return new_board

    def remove(self, row: int, col: int) -> Board:
        """移除指定位置棋子，返回新棋盘"""
        new_board = self.copy()
        new_board._grid[row][col] = EMPTY
        return new_board

    def neighbors(self, row: int, col: int) -> list[tuple[int, int]]:
        """返回上下左右四个合法邻居坐标"""
        dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        return [
            (row + dr, col + dc)
            for dr, dc in dirs
            if self.is_valid_pos(row + dr, col + dc)
        ]

    def count(self, color: int) -> int:
        """统计指定颜色棋子数量"""
        return sum(
            self._grid[r][c] == color
            for r in range(self._size)
            for c in range(self._size)
        )

    def is_full(self) -> bool:
        return all(
            self._grid[r][c] != EMPTY
            for r in range(self._size)
            for c in range(self._size)
        )

    def copy(self) -> Board:
        return Board.from_grid(self._grid)

    def to_list(self) -> list[list[int]]:
        return copy.deepcopy(self._grid)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Board):
            return False
        return self._grid == other._grid

    def __repr__(self) -> str:
        return f"Board(size={self._size})"
