"""
serializer.py — 局面序列化与反序列化（备忘录模式 Memento Pattern）

GameMemento 封装游戏快照，支持 JSON 持久化。
GameSerializer 负责文件读写，与业务逻辑完全解耦。
"""

from __future__ import annotations
import json
import os
from typing import Any
from backend.board import Board


class GameMemento:
    """
    游戏状态快照（Memento）。
    包含棋盘、当前玩家、悔棋历史、连续虚着次数、已提子数。
    """

    def __init__(
        self,
        game_type: str,
        board_grid: list[list[int]],
        current_color: int,
        move_count: int,
        consecutive_passes: int,
        captured: dict[int, int],
        history_grids: list[list[list[int]]],
    ):
        self.game_type = game_type
        self.board_grid = board_grid
        self.current_color = current_color
        self.move_count = move_count
        self.consecutive_passes = consecutive_passes
        self.captured = captured                    # {BLACK: n, WHITE: n}
        self.history_grids = history_grids          # 历史棋盘列表（用于劫争/悔棋）

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": "1.0",
            "game_type": self.game_type,
            "board": self.board_grid,
            "current_color": self.current_color,
            "move_count": self.move_count,
            "consecutive_passes": self.consecutive_passes,
            "captured": {str(k): v for k, v in self.captured.items()},
            "history": self.history_grids,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GameMemento:
        if data.get("version") != "1.0":
            raise ValueError("存档版本不兼容，无法读取")
        return cls(
            game_type=data["game_type"],
            board_grid=data["board"],
            current_color=data["current_color"],
            move_count=data["move_count"],
            consecutive_passes=data.get("consecutive_passes", 0),
            captured={int(k): v for k, v in data.get("captured", {}).items()},
            history_grids=data.get("history", []),
        )


class GameSerializer:
    """
    负责将 GameMemento 持久化到文件，以及从文件恢复。
    只依赖 GameMemento，不依赖任何游戏逻辑。
    """

    @staticmethod
    def save(memento: GameMemento, filepath: str) -> None:
        """保存局面到 JSON 文件"""
        dirpath = os.path.dirname(filepath)
        if dirpath and not os.path.exists(dirpath):
            try:
                os.makedirs(dirpath, exist_ok=True)
            except OSError as e:
                raise IOError(f"无法创建目录 '{dirpath}'：{e}") from e

        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(memento.to_dict(), f, ensure_ascii=False, indent=2)
        except OSError as e:
            raise IOError(f"保存文件失败：{e}") from e

    @staticmethod
    def load(filepath: str) -> GameMemento:
        """从 JSON 文件读取局面"""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"存档文件不存在：'{filepath}'")

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"存档文件格式错误，无法解析：{e}") from e
        except OSError as e:
            raise IOError(f"读取文件失败：{e}") from e

        try:
            return GameMemento.from_dict(data)
        except (KeyError, TypeError) as e:
            raise ValueError(f"存档数据字段缺失或类型错误：{e}") from e
