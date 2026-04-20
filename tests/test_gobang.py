"""
tests/test_gobang.py — 五子棋规则单元测试
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from backend.board import Board, BLACK, WHITE
from backend.rules.gobang import GobangRule


@pytest.fixture
def rule():
    return GobangRule()


@pytest.fixture
def board():
    return Board(15)


class TestGobangValidation:

    def test_valid_move(self, rule, board):
        assert rule.validate_move(board, 7, 7, BLACK, []) is None

    def test_occupied_position(self, rule, board):
        board = board.place(7, 7, BLACK)
        err = rule.validate_move(board, 7, 7, WHITE, [])
        assert err is not None
        assert "已有棋子" in err

    def test_out_of_bounds(self, rule, board):
        err = rule.validate_move(board, 15, 0, BLACK, [])
        assert err is not None


class TestGobangWinner:

    def _make_line(self, size, row, col, dr, dc, color, length=5):
        b = Board(size)
        for i in range(length):
            b = b.place(row + dr*i, col + dc*i, color)
        return b

    def test_horizontal_five(self, rule):
        b = self._make_line(15, 7, 0, 0, 1, BLACK)
        assert rule.check_winner(b, 7, 4, BLACK) == BLACK

    def test_vertical_five(self, rule):
        b = self._make_line(15, 0, 7, 1, 0, WHITE)
        assert rule.check_winner(b, 4, 7, WHITE) == WHITE

    def test_diagonal_five(self, rule):
        b = self._make_line(15, 0, 0, 1, 1, BLACK)
        assert rule.check_winner(b, 4, 4, BLACK) == BLACK

    def test_anti_diagonal_five(self, rule):
        b = self._make_line(15, 4, 0, -1, 1, WHITE)
        assert rule.check_winner(b, 0, 4, WHITE) == WHITE

    def test_no_winner_four(self, rule):
        b = self._make_line(15, 7, 0, 0, 1, BLACK, length=4)
        assert rule.check_winner(b, 7, 3, BLACK) is None

    def test_draw(self, rule):
        b = Board(8)
        # 手动填满棋盘（交替放，不形成五连）
        color = BLACK
        for r in range(8):
            for c in range(8):
                b = b.place(r, c, color)
                # 不切换颜色，这里只是测满盘
        assert rule.is_draw(b)
