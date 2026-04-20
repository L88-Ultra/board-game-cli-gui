"""
engine.py — 游戏引擎（平台后端核心）

GameEngine 是后端状态机，负责：
  - 维护棋盘状态和对局信息
  - 协调规则判断、命令执行
  - 对外暴露统一接口，客户端无需关心游戏类型

GameFactory 使用工厂模式创建具体引擎实例。
"""

from __future__ import annotations
from typing import Optional
from backend.board import Board, BLACK, WHITE, EMPTY, COLOR_NAME, opponent
from backend.rules.base import GameRule
from backend.rules.gobang import GobangRule
from backend.rules.go import GoRule
from backend.serializer import GameMemento, GameSerializer


# 游戏状态枚举
class GameStatus:
    WAITING  = "waiting"    # 未开始
    PLAYING  = "playing"    # 对局中
    SCORING  = "scoring"    # 围棋终局死子确认阶段
    FINISHED = "finished"   # 已结束


class GameResult:
    """对局结果"""

    def __init__(
        self,
        winner: Optional[int],
        reason: str,
        score_info: Optional[dict] = None,
    ):
        self.winner = winner            # 获胜方颜色，None 表示平局
        self.reason = reason            # 结束原因
        self.score_info = score_info    # 围棋计分详情


class GameEngine:
    """
    游戏引擎——平台后端主类。

    通过依赖注入接受 GameRule，对不同游戏类型透明。
    客户端始终通过相同接口调用，体现策略模式的优势。
    """

    def __init__(self, size: int, rule: GameRule):
        self._size = size
        self._rule = rule
        self._board = Board(size)
        self._current_color = BLACK         # 黑棋先手
        self._status = GameStatus.PLAYING
        self._move_count = 0
        self._consecutive_passes = 0        # 连续虚着次数（围棋终局判断）
        self._captured = {BLACK: 0, WHITE: 0}   # 各方累计提子数
        self._result: Optional[GameResult] = None

        # 悔棋快照（最多 1 步）
        self._undo_snapshot: Optional[tuple] = None   # (board, color, move_count, captures)
        # 劫争检测用的上一手棋盘（最多保留 1 个）
        self._ko_board: Optional[Board] = None
        # 围棋死子确认：记录双方标记为死子的坐标集合
        self._dead_marked: set[tuple[int, int]] = set()   # 玩家标记的死子
        self._scoring_board: Optional[Board] = None       # 进入计分阶段时的棋盘快照

    # ──────────────────────────────────────────────
    # 只读属性
    # ──────────────────────────────────────────────

    @property
    def board(self) -> Board:
        return self._board

    @property
    def current_color(self) -> int:
        return self._current_color

    @property
    def status(self) -> str:
        return self._status

    @property
    def move_count(self) -> int:
        return self._move_count

    @property
    def result(self) -> Optional[GameResult]:
        return self._result

    @property
    def rule(self) -> GameRule:
        return self._rule

    @property
    def captured(self) -> dict[int, int]:
        return dict(self._captured)

    def is_playing(self) -> bool:
        return self._status == GameStatus.PLAYING

    # ──────────────────────────────────────────────
    # 公开接口（供客户端调用）
    # ──────────────────────────────────────────────

    def place(self, row: int, col: int) -> str:
        """
        在指定位置落子。
        返回操作反馈字符串（成功或错误信息）。
        """
        self._assert_playing()

        ko_history = [self._ko_board] if self._ko_board else []
        error = self._rule.validate_move(
            self._board, row, col, self._current_color, ko_history
        )
        if error:
            return f"[非法落子] {error}"

        # 保存当前棋盘用于悔棋（只保留 1 步）
        self._push_history()

        move_result = self._rule.apply_move(
            self._board, row, col, self._current_color
        )
        # 更新劫争检测用的上一手棋盘（落子前状态）
        self._ko_board = self._board
        self._board = move_result.board
        self._consecutive_passes = 0
        if move_result.captured:
            self._captured[self._current_color] += move_result.captured

        self._move_count += 1
        color_name = COLOR_NAME[self._current_color]
        pos_str = f"({row+1},{col+1})"
        msg = f"{color_name} 落子于 {pos_str}"
        if move_result.message:
            msg += f"，{move_result.message}"

        # 检查胜负
        winner = self._rule.check_winner(
            self._board, row, col, self._current_color
        )
        if winner:
            self._end_game(GameResult(winner=winner, reason=f"{COLOR_NAME[winner]} 五子连珠，获胜！"))
            return msg + f"\n🎉 {self._result.reason}"

        # 五子棋平局检测
        if isinstance(self._rule, GobangRule) and self._rule.is_draw(self._board):
            self._end_game(GameResult(winner=None, reason="棋盘占满，平局！"))
            return msg + f"\n{self._result.reason}"

        self._switch_player()
        return msg

    def pass_move(self) -> str:
        """虚着（仅围棋可用）"""
        self._assert_playing()

        if not self._rule.can_pass():
            return "[非法操作] 当前游戏不支持虚着"

        self._push_history()
        self._ko_board = None  # 虚着不产生劫争
        self._consecutive_passes += 1
        self._move_count += 1
        color_name = COLOR_NAME[self._current_color]
        msg = f"{color_name} 选择虚着（Pass）"

        # 双方连续虚着 → 进入死子确认阶段
        if self._consecutive_passes >= 2:
            self._enter_scoring()
            return msg + "\n双方连续虚着，进入死子确认阶段。\n请标记死子后点击「确认计分」。"

        self._switch_player()
        return msg

    # ── 死子确认阶段接口 ──────────────────────

    def toggle_dead_stone(self, row: int, col: int) -> str:
        """
        标记/取消标记死子（仅 SCORING 阶段可用）。
        点击一处棋子，将其所在整个连通块标记/取消标记为死子。
        返回操作反馈字符串。
        """
        if self._status != GameStatus.SCORING:
            return "[操作失败] 当前不在死子确认阶段"
        if self._scoring_board is None:
            return "[内部错误] 计分棋盘为空"

        color = self._scoring_board.get(row, col)
        if color == EMPTY:
            return "[操作失败] 该位置没有棋子"

        # 找出整个连通块
        group = self._get_connected_group(self._scoring_board, row, col)

        # 如果连通块中有任意一个已标记，则全部取消；否则全部标记
        if group & self._dead_marked:
            self._dead_marked -= group
            return f"已取消标记 {len(group)} 枚棋子为死子"
        else:
            self._dead_marked |= group
            return f"已标记 {len(group)} 枚棋子为死子"

    def confirm_score(self) -> str:
        """
        确认死子标记，执行终局计分（仅 SCORING 阶段可用）。
        将所有标记为死子的棋子从棋盘上移除，再调用 score_game 计分。
        """
        if self._status != GameStatus.SCORING:
            return "[操作失败] 当前不在死子确认阶段"

        # 从计分棋盘移除所有死子
        board = self._scoring_board
        for (r, c) in self._dead_marked:
            board = board.remove(r, c)

        score_info = self._rule.score_game(board)
        winner = score_info["winner"]
        b_score = score_info["black"]
        w_score = score_info["white"]
        dead_count = len(self._dead_marked)
        reason = (
            f"终局计分 — 黑方：{b_score:.1f}，白方：{w_score:.1f}（含贴目 6.5）\n"
            + (f"  共移除死子 {dead_count} 枚\n" if dead_count else "")
            + f"  {COLOR_NAME[winner]} 获胜！"
        )
        self._end_game(GameResult(winner=winner, reason=reason, score_info=score_info))
        return reason

    def cancel_scoring(self) -> str:
        """
        取消死子确认，返回对局继续（双方可继续落子）。
        用于双方对死子归属有争议时，返回盘面继续下完。
        """
        if self._status != GameStatus.SCORING:
            return "[操作失败] 当前不在死子确认阶段"
        self._status = GameStatus.PLAYING
        self._consecutive_passes = 0
        self._dead_marked.clear()
        self._scoring_board = None
        self._switch_player()
        return f"已取消计分，对局继续。轮到 {COLOR_NAME[self._current_color]} 落子"

    def get_dead_marked(self) -> set[tuple[int, int]]:
        """返回当前标记为死子的坐标集合（供 GUI 渲染高亮使用）"""
        return set(self._dead_marked)

    def undo(self) -> str:
        """悔棋一步"""
        self._assert_playing()

        if self._undo_snapshot is None:
            return "[悔棋失败] 无可悔棋步"

        board, color, move_count, captured = self._undo_snapshot
        self._board = board
        self._current_color = color
        self._move_count = move_count
        self._captured = dict(captured)
        self._undo_snapshot = None
        self._ko_board = None
        self._consecutive_passes = 0
        return f"悔棋成功，当前轮到 {COLOR_NAME[self._current_color]} 落子"

    def resign(self) -> str:
        """投子认负"""
        self._assert_playing()
        loser = self._current_color
        winner = opponent(loser)
        reason = f"{COLOR_NAME[loser]} 投子认负，{COLOR_NAME[winner]} 获胜！"
        self._end_game(GameResult(winner=winner, reason=reason))
        return f"🏳️ {reason}"

    def save_game(self, filepath: str) -> str:
        """保存当前局面"""
        try:
            memento = self._create_memento()
            GameSerializer.save(memento, filepath)
            return f"局面已保存至 '{filepath}'"
        except IOError as e:
            return f"[保存失败] {e}"

    def load_game(self, filepath: str) -> str:
        """从文件读取局面"""
        try:
            memento = GameSerializer.load(filepath)
            self._restore_memento(memento)
            return f"已从 '{filepath}' 恢复局面（第 {self._move_count} 手，轮到 {COLOR_NAME[self._current_color]}）"
        except (FileNotFoundError, ValueError, IOError) as e:
            return f"[读取失败] {e}"

    def get_state_summary(self) -> dict:
        """返回当前状态摘要，供客户端渲染使用"""
        return {
            "game_name":    self._rule.game_name,
            "board":        self._board,
            "scoring_board": self._scoring_board,   # 进入计分阶段后的棋盘快照
            "dead_marked":  set(self._dead_marked),
            "size":         self._size,
            "current_color": self._current_color,
            "move_count":   self._move_count,
            "status":       self._status,
            "captured":     dict(self._captured),
            "result":       self._result,
            "can_pass":     self._rule.can_pass(),
        }

    # ──────────────────────────────────────────────
    # 内部方法
    # ──────────────────────────────────────────────

    def _switch_player(self):
        self._current_color = opponent(self._current_color)

    def _push_history(self):
        """保存当前状态快照（只保留 1 步，满足题目"悔棋一步"要求）"""
        self._undo_snapshot = (
            self._board.copy(),
            self._current_color,
            self._move_count,
            dict(self._captured),
        )

    def _end_game(self, result: GameResult):
        self._status = GameStatus.FINISHED
        self._result = result

    def _enter_scoring(self) -> None:
        """进入死子确认阶段（SCORING），保存棋盘快照"""
        self._status = GameStatus.SCORING
        self._scoring_board = self._board.copy()
        self._dead_marked.clear()

    def _finalize_go_game(self) -> None:
        """直接终局计分（无死子确认，保留兼容 CLI 用途）"""
        score_info = self._rule.score_game(self._board)
        winner = score_info["winner"]
        b_score = score_info["black"]
        w_score = score_info["white"]
        reason = (
            f"终局计分 — 黑方：{b_score:.1f}，白方：{w_score:.1f}（含贴目 6.5）\n"
            f"  {COLOR_NAME[winner]} 获胜！"
        )
        self._end_game(GameResult(winner=winner, reason=reason, score_info=score_info))

    def _get_connected_group(self, board: Board, row: int, col: int) -> set[tuple[int, int]]:
        """BFS 求 (row,col) 处棋子的整个同色连通块"""
        color = board.get(row, col)
        group: set[tuple[int, int]] = set()
        stack = [(row, col)]
        while stack:
            r, c = stack.pop()
            if (r, c) in group:
                continue
            group.add((r, c))
            for nr, nc in board.neighbors(r, c):
                if board.get(nr, nc) == color and (nr, nc) not in group:
                    stack.append((nr, nc))
        return group

    def _assert_playing(self):
        if self._status != GameStatus.PLAYING:
            raise RuntimeError("当前对局已结束，请开始新游戏")

    def _create_memento(self) -> GameMemento:
        game_type = "gobang" if isinstance(self._rule, GobangRule) else "go"
        return GameMemento(
            game_type=game_type,
            board_grid=self._board.to_list(),
            current_color=self._current_color,
            move_count=self._move_count,
            consecutive_passes=self._consecutive_passes,
            captured=dict(self._captured),
            history_grids=[],  # 存档不需要保存悔棋快照
        )

    def _restore_memento(self, memento: GameMemento):
        """从快照恢复引擎状态（覆盖当前局面）"""
        # 验证游戏类型匹配
        current_type = "gobang" if isinstance(self._rule, GobangRule) else "go"
        if memento.game_type != current_type:
            raise ValueError(
                f"存档类型（{memento.game_type}）与当前游戏（{current_type}）不匹配"
            )
        size = len(memento.board_grid)
        self._size = size
        self._board = Board.from_grid(memento.board_grid)
        self._current_color = memento.current_color
        self._move_count = memento.move_count
        self._consecutive_passes = memento.consecutive_passes
        self._captured = memento.captured
        self._status = GameStatus.PLAYING
        self._result = None
        self._undo_snapshot = None
        self._ko_board = None
        self._dead_marked.clear()
        self._scoring_board = None


class GameFactory:
    """
    游戏工厂（工厂模式 Factory Pattern）。
    根据游戏类型字符串创建对应的 GameEngine 实例。
    客户端无需直接依赖具体规则类。
    """

    SUPPORTED = {"gobang": "五子棋", "go": "围棋"}

    @classmethod
    def create(cls, game_type: str, size: int) -> GameEngine:
        """
        创建游戏引擎。

        Args:
            game_type: 'gobang' 或 'go'
            size: 棋盘大小（8~19）

        Returns:
            配置好规则的 GameEngine 实例
        """
        if game_type not in cls.SUPPORTED:
            supported = "、".join(f"'{k}'({v})" for k, v in cls.SUPPORTED.items())
            raise ValueError(f"不支持的游戏类型 '{game_type}'，可用类型：{supported}")

        rule = GobangRule() if game_type == "gobang" else GoRule()
        return GameEngine(size, rule)
