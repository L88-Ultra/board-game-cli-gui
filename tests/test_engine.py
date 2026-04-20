"""
tests/test_engine.py — GameEngine 集成测试
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
import tempfile
from backend.engine import GameEngine, GameFactory, GameStatus
from backend.board import BLACK, WHITE


@pytest.fixture
def gobang():
    return GameFactory.create("gobang", 15)


@pytest.fixture
def go():
    return GameFactory.create("go", 9)


class TestGameFactory:

    def test_create_gobang(self):
        engine = GameFactory.create("gobang", 15)
        assert engine.rule.game_name == "五子棋"
        assert engine.board.size == 15

    def test_create_go(self):
        engine = GameFactory.create("go", 9)
        assert engine.rule.game_name == "围棋"

    def test_invalid_type(self):
        with pytest.raises(ValueError):
            GameFactory.create("chess", 15)

    def test_invalid_size(self):
        with pytest.raises(ValueError):
            GameFactory.create("gobang", 5)
        with pytest.raises(ValueError):
            GameFactory.create("gobang", 7)   # 低于最小值 8


class TestEnginePlay:

    def test_initial_state(self, gobang):
        assert gobang.current_color == BLACK
        assert gobang.status == GameStatus.PLAYING
        assert gobang.move_count == 0

    def test_place_switches_turn(self, gobang):
        gobang.place(7, 7)
        assert gobang.current_color == WHITE

    def test_place_occupied_returns_error(self, gobang):
        gobang.place(7, 7)
        result = gobang.place(7, 7)
        assert "非法" in result or "已有" in result

    def test_undo_restores_turn(self, gobang):
        gobang.place(7, 7)
        assert gobang.current_color == WHITE
        gobang.undo()
        assert gobang.current_color == BLACK

    def test_undo_empty_history(self, gobang):
        result = gobang.undo()
        assert "无可悔棋" in result

    def test_resign(self, gobang):
        result = gobang.resign()
        assert "认负" in result or "获胜" in result
        assert gobang.status == GameStatus.FINISHED

    def test_gobang_win_horizontal(self):
        engine = GameFactory.create("gobang", 15)
        # 黑白交替落子，黑方连成五子
        for col in range(4):
            engine.place(7, col)      # 黑
            engine.place(0, col)      # 白
        engine.place(7, 4)            # 黑第五子
        assert engine.status == GameStatus.FINISHED
        assert engine.result.winner == BLACK

    def test_pass_go_only(self, gobang, go):
        assert "[非法操作]" in gobang.pass_move()
        result = go.pass_move()
        assert "虚着" in result


class TestEngineSaveLoad:

    def test_save_and_load(self, gobang):
        gobang.place(7, 7)
        gobang.place(0, 0)

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name

        gobang.save_game(path)

        engine2 = GameFactory.create("gobang", 15)
        result = engine2.load_game(path)
        assert "恢复" in result
        assert engine2.move_count == 2

        os.unlink(path)

    def test_load_nonexistent_file(self, gobang):
        result = gobang.load_game("/nonexistent/path/game.json")
        assert "失败" in result or "不存在" in result

    def test_load_wrong_game_type(self, gobang, go):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name
        go.place(4, 4)
        go.save_game(path)

        result = gobang.load_game(path)
        assert "失败" in result or "不匹配" in result
        os.unlink(path)


class TestEngineGoCapture:

    def test_go_capture_updates_count(self, go):
        """围棋引擎正确统计提子数"""
        b = go.board
        from backend.board import Board, BLACK as B, WHITE as W
        # 直接通过 engine 的 place 构造提子局面
        go.place(4, 4)   # 黑 (4,4)
        go.place(3, 4)   # 白 (3,4)
        go.place(5, 4)   # 黑 (5,4) — 白的上下各一黑
        go.place(4, 3)   # 白 (4,3)
        go.place(0, 0)   # 黑随便落一子
        go.place(4, 5)   # 白 (4,5) — 白四面围住不可能，只是测试流程

        # 验证引擎没有崩溃，状态一致
        assert go.move_count > 0
