"""
client/renderer.py — CLI 渲染器（建造者模式 Builder Pattern）

按照"先设计后建造"的原则，将界面分拆为多个组件：
  - BoardComponent：棋盘显示
  - StatusBarComponent：状态栏
  - HintPanelComponent：操作提示

UIDirector 负责组合这些组件，CLIRenderer 是最终建造者。
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Optional
from backend.board import Board, BLACK, WHITE, EMPTY, COLOR_NAME, COLOR_CHAR
from backend.engine import GameResult, GameStatus


# ──────────────────────────────────────────────
# 组件抽象接口（Builder 中的 Product 部件）
# ──────────────────────────────────────────────

class UIComponent(ABC):
    @abstractmethod
    def render(self, **kwargs) -> str:
        ...


# ──────────────────────────────────────────────
# 具体组件
# ──────────────────────────────────────────────

class BoardComponent(UIComponent):
    """棋盘组件：渲染棋盘格子和坐标"""

    def render(self, board: Board, **kwargs) -> str:
        size = board.size
        lines = []

        # 列坐标（最多两位数时对齐）
        if size <= 9:
            col_header = "    " + "  ".join(str(c + 1) for c in range(size))
        else:
            col_header = "    " + " ".join(f"{c+1:2d}" for c in range(size))
        lines.append(col_header)

        for r in range(size):
            row_label = f"{r+1:2d} "
            cells = []
            for c in range(size):
                color = board.get(r, c)
                cells.append(COLOR_CHAR[color])
            if size <= 9:
                row_str = row_label + "  ".join(cells)
            else:
                row_str = row_label + " ".join(cells)
            lines.append(row_str)

        return "\n".join(lines)


class StatusBarComponent(UIComponent):
    """状态栏组件：显示当前对局信息"""

    def render(
        self,
        game_name: str,
        size: int,
        move_count: int,
        current_color: int,
        status: str,
        captured: dict,
        result: Optional[GameResult] = None,
        **kwargs,
    ) -> str:
        sep = "─" * 40
        lines = [sep]

        if status == GameStatus.PLAYING:
            lines.append(f"  游戏：{game_name}  棋盘：{size}×{size}  第 {move_count} 手")
            lines.append(f"  轮到：{COLOR_CHAR[current_color]} {COLOR_NAME[current_color]}")
            if captured.get(BLACK, 0) or captured.get(WHITE, 0):
                lines.append(
                    f"  提子：黑方提 {captured.get(BLACK,0)} 枚，白方提 {captured.get(WHITE,0)} 枚"
                )
        elif status == GameStatus.FINISHED and result:
            lines.append(f"  ⏹ 游戏结束 — {game_name}")
            lines.append(f"  结果：{result.reason}")

        lines.append(sep)
        return "\n".join(lines)


class HintPanelComponent(UIComponent):
    """操作提示组件：显示可用指令列表"""

    GOBANG_HINTS = """  【可用指令】
  place <行> <列>     —— 在指定位置落子（例：place 5 5）
  undo                —— 悔棋一步
  resign              —— 投子认负
  save <文件名>       —— 保存局面（例：save game1.json）
  load <文件名>       —— 读取存档
  new <类型> <大小>   —— 重新开始（例：new gobang 15）
  hint / nohint       —— 显示/隐藏本提示
  quit                —— 退出游戏"""

    GO_HINTS = """  【可用指令】
  place <行> <列>     —— 落子（例：place 5 5）
  pass                —— 虚着
  undo                —— 悔棋一步
  resign              —— 投子认负
  save <文件名>       —— 保存局面
  load <文件名>       —— 读取存档
  new <类型> <大小>   —— 重新开始
  hint / nohint       —— 显示/隐藏本提示
  quit                —— 退出游戏"""

    def render(self, can_pass: bool = False, **kwargs) -> str:
        return self.GO_HINTS if can_pass else self.GOBANG_HINTS


# ──────────────────────────────────────────────
# 建造者接口
# ──────────────────────────────────────────────

class UIBuilder(ABC):
    """抽象建造者"""

    @abstractmethod
    def set_board(self, board: Board) -> None: ...

    @abstractmethod
    def set_status(self, **kwargs) -> None: ...

    @abstractmethod
    def set_hints(self, visible: bool, can_pass: bool) -> None: ...

    @abstractmethod
    def get_result(self) -> str: ...


# ──────────────────────────────────────────────
# 具体建造者
# ──────────────────────────────────────────────

class CLIUIBuilder(UIBuilder):
    """CLI 具体建造者，拼接各组件输出"""

    def __init__(self):
        self._parts: list[str] = []
        self._board_comp = BoardComponent()
        self._status_comp = StatusBarComponent()
        self._hint_comp = HintPanelComponent()

    def set_board(self, board: Board) -> None:
        self._parts.append(self._board_comp.render(board=board))

    def set_status(self, **kwargs) -> None:
        self._parts.append(self._status_comp.render(**kwargs))

    def set_hints(self, visible: bool, can_pass: bool) -> None:
        if visible:
            self._parts.append(self._hint_comp.render(can_pass=can_pass))

    def get_result(self) -> str:
        return "\n".join(self._parts)


# ──────────────────────────────────────────────
# 指挥者（Director）
# ──────────────────────────────────────────────

class UIDirector:
    """指挥者：定义界面组装顺序"""

    def __init__(self, builder: UIBuilder):
        self._builder = builder

    def construct(self, state: dict, hints_visible: bool) -> str:
        """按固定顺序组装界面"""
        self._builder = CLIUIBuilder()

        self._builder.set_board(state["board"])
        self._builder.set_status(
            game_name=state["game_name"],
            size=state["size"],
            move_count=state["move_count"],
            current_color=state["current_color"],
            status=state["status"],
            captured=state["captured"],
            result=state.get("result"),
        )
        self._builder.set_hints(
            visible=hints_visible,
            can_pass=state.get("can_pass", False),
        )
        return self._builder.get_result()


# ──────────────────────────────────────────────
# 对外渲染器
# ──────────────────────────────────────────────

class CLIRenderer:
    """
    CLI 渲染器门面类。
    维护提示显示状态，通过 Director+Builder 渲染完整界面。
    """

    def __init__(self):
        self._hints_visible = True
        self._builder = CLIUIBuilder()
        self._director = UIDirector(self._builder)

    def toggle_hints(self) -> str:
        self._hints_visible = not self._hints_visible
        return "操作提示已" + ("显示" if self._hints_visible else "隐藏")

    def render(self, state: dict) -> str:
        return self._director.construct(state, self._hints_visible)

    def render_message(self, msg: str) -> str:
        return f"\n  >> {msg}\n"

    def render_welcome(self) -> str:
        return (
            "\n"
            "  ╔══════════════════════════════════════╗\n"
            "  ║        棋类对战平台  v1.0             ║\n"
            "  ║    支持五子棋 / 围棋  双人对战         ║\n"
            "  ╚══════════════════════════════════════╝\n"
            "\n"
            "  输入 'new gobang 15' 开始一局五子棋\n"
            "  输入 'new go 19'     开始一局围棋\n"
            "  输入 'quit'          退出\n"
        )

    def render_error(self, msg: str) -> str:
        return f"\n  ✗ {msg}\n"

    def render_ok(self, msg: str) -> str:
        return f"\n  ✔ {msg}\n"
