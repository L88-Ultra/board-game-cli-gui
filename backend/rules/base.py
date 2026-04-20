"""
rules/base.py — 游戏规则抽象基类（策略模式 Strategy Pattern）

GameRule 是所有游戏规则的抽象接口。
客户端通过该接口与后端交互，无需感知具体游戏类型。
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Optional
from backend.board import Board


class MoveResult:
    """落子结果，封装新棋盘状态及附加信息"""

    def __init__(
        self,
        board: Board,
        captured: int = 0,
        message: str = "",
    ):
        self.board = board          # 落子后的新棋盘
        self.captured = captured    # 本次提子数（围棋用）
        self.message = message      # 额外提示信息


class GameRule(ABC):
    """
    游戏规则策略接口。

    子类需实现：
      - validate_move: 判断落子是否合法
      - apply_move:    执行落子，返回新棋盘状态
      - check_winner:  判断胜负
      - game_name:     游戏名称
    """

    @property
    @abstractmethod
    def game_name(self) -> str:
        """游戏名称"""
        ...

    @abstractmethod
    def validate_move(
        self,
        board: Board,
        row: int,
        col: int,
        color: int,
        history: list[Board],
    ) -> Optional[str]:
        """
        验证落子合法性。
        合法返回 None，不合法返回错误描述字符串。
        """
        ...

    @abstractmethod
    def apply_move(
        self,
        board: Board,
        row: int,
        col: int,
        color: int,
    ) -> MoveResult:
        """
        执行落子并返回 MoveResult。
        调用前应先通过 validate_move 确认合法性。
        """
        ...

    @abstractmethod
    def check_winner(
        self,
        board: Board,
        last_row: int,
        last_col: int,
        last_color: int,
    ) -> Optional[int]:
        """
        检查是否有玩家获胜。
        返回获胜方颜色（BLACK/WHITE），无胜者返回 None。
        """
        ...

    @abstractmethod
    def can_pass(self) -> bool:
        """是否允许虚着（围棋允许，五子棋不允许）"""
        ...
