"""
client/controller.py — 游戏控制器（前后端桥接层）

GameController 承担：
  1. 接受已解析的 ParsedCommand
  2. 校验前置条件（游戏是否已启动、参数类型等）
  3. 调用后端 GameEngine 接口
  4. 返回反馈字符串供渲染器展示

设计原则：
  - 控制器对不同游戏类型无感知（多态通过 GameEngine 屏蔽）
  - 异常处理集中在此层，后端只抛出，前端只显示
"""

from __future__ import annotations
from typing import Optional
from backend.engine import GameEngine, GameFactory, GameStatus
from backend.board import COLOR_NAME
from client.parser import ParsedCommand


class GameController:
    """
    游戏控制器。

    持有一个可空的 GameEngine 引用；
    游戏未启动时拒绝大部分指令并给出明确提示。
    """

    def __init__(self):
        self._engine: Optional[GameEngine] = None

    @property
    def engine(self) -> Optional[GameEngine]:
        return self._engine

    def is_game_active(self) -> bool:
        return (
            self._engine is not None
            and self._engine.status == GameStatus.PLAYING
        )

    def has_game(self) -> bool:
        return self._engine is not None

    # ──────────────────────────────────────────────
    # 命令分派
    # ──────────────────────────────────────────────

    def handle(self, cmd: ParsedCommand) -> str:
        """
        分派命令到对应处理器。
        返回反馈字符串（成功信息或错误信息）。
        """
        if not cmd.is_valid:
            return f"[指令错误] {cmd.error}"

        handlers = {
            "new":    self._cmd_new,
            "place":  self._cmd_place,
            "pass":   self._cmd_pass,
            "undo":   self._cmd_undo,
            "resign": self._cmd_resign,
            "save":   self._cmd_save,
            "load":   self._cmd_load,
            "hint":   lambda _: "__hint__",
            "nohint": lambda _: "__nohint__",
            "quit":   lambda _: "__quit__",
            "exit":   lambda _: "__quit__",
            "help":   self._cmd_help,
            "score":  self._cmd_score,
            "dead":   self._cmd_dead,
            "confirm":self._cmd_confirm,
            "resume": self._cmd_resume,
        }

        handler = handlers.get(cmd.name)
        if handler is None:
            return f"[内部错误] 未找到指令 '{cmd.name}' 的处理器"
        return handler(cmd)

    # ──────────────────────────────────────────────
    # 各指令处理器
    # ──────────────────────────────────────────────

    def _cmd_new(self, cmd: ParsedCommand) -> str:
        game_type = cmd.args[0].lower()
        try:
            size = int(cmd.args[1])
        except ValueError:
            return f"[参数错误] 棋盘大小必须为整数，收到 '{cmd.args[1]}'"

        if not (8 <= size <= 19):
            return f"[参数错误] 棋盘大小必须在 8~19 之间，当前值：{size}"

        try:
            self._engine = GameFactory.create(game_type, size)
        except ValueError as e:
            return f"[参数错误] {e}"

        game_name = self._engine.rule.game_name
        return f"新游戏已开始 — {game_name}，棋盘 {size}×{size}，黑方先手"

    def _cmd_place(self, cmd: ParsedCommand) -> str:
        if not self._require_playing():
            return self._require_playing_msg()
        try:
            row = int(cmd.args[0]) - 1   # 转为 0-indexed
            col = int(cmd.args[1]) - 1
        except ValueError:
            return f"[参数错误] 行列坐标必须为整数"

        size = self._engine.board.size
        if not (0 <= row < size and 0 <= col < size):
            return f"[非法落子] 坐标 ({row+1},{col+1}) 超出棋盘范围（1~{size}）"

        try:
            return self._engine.place(row, col)
        except RuntimeError as e:
            return f"[操作失败] {e}"

    def _cmd_pass(self, cmd: ParsedCommand) -> str:
        if not self._require_playing():
            return self._require_playing_msg()
        try:
            return self._engine.pass_move()
        except RuntimeError as e:
            return f"[操作失败] {e}"

    def _cmd_undo(self, cmd: ParsedCommand) -> str:
        if not self._require_playing():
            return self._require_playing_msg()
        try:
            return self._engine.undo()
        except RuntimeError as e:
            return f"[操作失败] {e}"

    def _cmd_resign(self, cmd: ParsedCommand) -> str:
        if not self._require_playing():
            return self._require_playing_msg()
        try:
            return self._engine.resign()
        except RuntimeError as e:
            return f"[操作失败] {e}"

    def _cmd_save(self, cmd: ParsedCommand) -> str:
        if not self.has_game():
            return "[操作失败] 尚未开始游戏，无局面可保存"
        filepath = cmd.args[0]
        return self._engine.save_game(filepath)

    def _cmd_load(self, cmd: ParsedCommand) -> str:
        if not self.has_game():
            return "[操作失败] 请先用 'new' 开始一局游戏，再读取同类型的存档"
        filepath = cmd.args[0]
        return self._engine.load_game(filepath)

    def _cmd_score(self, cmd: ParsedCommand) -> str:
        if not self.has_game():
            return "[操作失败] 尚未开始游戏"
        from backend.rules.go import GoRule
        if not isinstance(self._engine.rule, GoRule):
            return "[操作失败] 仅围棋支持手动计分"
        score_info = self._engine.rule.score_game(self._engine.board)
        b = score_info["black"]
        w = score_info["white"]
        winner = COLOR_NAME[score_info["winner"]]
        return (
            f"当前估分（数子法）：\n"
            f"  黑方：{b:.1f} 目\n"
            f"  白方：{w:.1f} 目（含贴目 6.5）\n"
            f"  预计获胜：{winner}"
        )

    def _cmd_dead(self, cmd: ParsedCommand) -> str:
        if not self.has_game():
            return "[操作失败] 尚未开始游戏"
        try:
            row = int(cmd.args[0]) - 1
            col = int(cmd.args[1]) - 1
        except ValueError:
            return "[参数错误] 行列坐标必须为整数"
        return self._engine.toggle_dead_stone(row, col)

    def _cmd_confirm(self, cmd: ParsedCommand) -> str:
        if not self.has_game():
            return "[操作失败] 尚未开始游戏"
        return self._engine.confirm_score()

    def _cmd_resume(self, cmd: ParsedCommand) -> str:
        if not self.has_game():
            return "[操作失败] 尚未开始游戏"
        return self._engine.cancel_scoring()

    def _cmd_help(self, cmd: ParsedCommand) -> str:
        return (
            "  ┌─ 可用指令 ─────────────────────────────────┐\n"
            "  │  new <gobang|go> <大小>  开始新游戏（8~19）    │\n"
            "  │  place <行> <列>         落子                │\n"
            "  │  pass                   虚着（仅围棋）       │\n"
            "  │  undo                   悔棋一步             │\n"
            "  │  resign                 投子认负             │\n"
            "  │  save <文件>            保存局面             │\n"
            "  │  load <文件>            读取存档             │\n"
            "  │  score                  围棋当前估分         │\n"
            "  │  hint / nohint          显示/隐藏提示        │\n"
            "  │  quit                   退出游戏             │\n"
            "  └─────────────────────────────────────────────┘"
        )

    # ──────────────────────────────────────────────
    # 辅助方法
    # ──────────────────────────────────────────────

    def _require_playing(self) -> bool:
        from backend.engine import GameStatus
        return self._engine is not None and self._engine.status == GameStatus.PLAYING

    def _require_playing_msg(self) -> str:
        from backend.engine import GameStatus
        if self._engine is None:
            return "[操作失败] 尚未开始游戏，请先输入 'new <类型> <大小>'"
        if self._engine.status == GameStatus.SCORING:
            return "[操作失败] 当前在死子确认阶段，请使用 'dead <行> <列>' 标记死子，'confirm' 确认计分，或 'resume' 返回对局"
        return "[操作失败] 当前对局已结束，请输入 'new <类型> <大小>' 开始新游戏"
