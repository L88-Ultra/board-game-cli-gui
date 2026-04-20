"""
client/parser.py — 命令解析器

将用户输入的字符串解析为结构化的 ParsedCommand，
供 GameController 分派执行。
解析层只负责语法检查，不做业务逻辑判断。
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ParsedCommand:
    """解析后的用户命令"""
    name: str                       # 命令名（小写）
    args: list[str] = field(default_factory=list)
    error: Optional[str] = None     # 解析错误信息（非空则命令无效）

    @property
    def is_valid(self) -> bool:
        return self.error is None


class CommandParser:
    """
    用户输入解析器。
    对未知指令或参数数量不符时立即返回 error，
    由控制层决定如何向用户反馈。
    """

    # 命令名 -> (最少参数数, 最多参数数, 用法说明)
    COMMANDS: dict[str, tuple[int, int, str]] = {
        "place":  (2, 2, "用法：place <行> <列>"),
        "pass":   (0, 0, "用法：pass"),
        "undo":   (0, 0, "用法：undo"),
        "resign": (0, 0, "用法：resign"),
        "save":   (1, 1, "用法：save <文件名>"),
        "load":   (1, 1, "用法：load <文件名>"),
        "new":    (2, 2, "用法：new <gobang|go> <棋盘大小>"),
        "hint":   (0, 0, "用法：hint"),
        "nohint": (0, 0, "用法：nohint"),
        "quit":   (0, 0, "用法：quit"),
        "exit":   (0, 0, "用法：exit"),
        "help":   (0, 0, "用法：help"),
        "score":  (0, 0, "用法：score  （围棋终局计分）"),
        "dead":   (2, 2, "用法：dead <行> <列>  （标记/取消死子）"),
        "confirm":(0, 0, "用法：confirm  （确认死子，完成计分）"),
        "resume": (0, 0, "用法：resume   （取消计分，返回对局）"),
    }

    def parse(self, raw: str) -> ParsedCommand:
        """解析一行用户输入"""
        raw = raw.strip()
        if not raw:
            return ParsedCommand(name="", error="空输入")

        parts = raw.split()
        name = parts[0].lower()
        args = parts[1:]

        if name not in self.COMMANDS:
            return ParsedCommand(
                name=name,
                error=f"未知指令 '{name}'，输入 'help' 查看所有可用指令",
            )

        min_args, max_args, usage = self.COMMANDS[name]
        if not (min_args <= len(args) <= max_args):
            expected = (
                f"{min_args}" if min_args == max_args else f"{min_args}~{max_args}"
            )
            return ParsedCommand(
                name=name,
                args=args,
                error=f"参数数量错误（期望 {expected} 个，实际 {len(args)} 个）\n  {usage}",
            )

        return ParsedCommand(name=name, args=args)
