"""
tests/test_board.py — Board 类单元测试
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from backend.board import Board, BLACK, WHITE, EMPTY, opponent


class TestBoardBasic:

    def test_create_valid_size(self):
        for size in [9, 13, 15, 19]:
            b = Board(size)
            assert b.size == size

    def test_create_invalid_size(self):
        with pytest.raises(ValueError):
            Board(7)
        with pytest.raises(ValueError):
            Board(20)

    def test_initial_empty(self):
        b = Board(9)
        for r in range(9):
            for c in range(9):
                assert b.get(r, c) == EMPTY

    def test_place_returns_new_board(self):
        b = Board(9)
        b2 = b.place(0, 0, BLACK)
        assert b.get(0, 0) == EMPTY       # 原棋盘不变
        assert b2.get(0, 0) == BLACK      # 新棋盘有棋子

    def test_remove(self):
        b = Board(9).place(3, 3, WHITE)
        b2 = b.remove(3, 3)
        assert b2.get(3, 3) == EMPTY

    def test_is_full(self):
        b = Board(8)
        assert not b.is_full()

    def test_count(self):
        b = Board(9)
        b = b.place(0, 0, BLACK).place(0, 1, BLACK).place(1, 0, WHITE)
        assert b.count(BLACK) == 2
        assert b.count(WHITE) == 1

    def test_equality(self):
        b1 = Board(9).place(0, 0, BLACK)
        b2 = Board(9).place(0, 0, BLACK)
        assert b1 == b2

    def test_neighbors_corner(self):
        b = Board(9)
        nb = b.neighbors(0, 0)
        assert set(nb) == {(0, 1), (1, 0)}

    def test_neighbors_center(self):
        b = Board(9)
        nb = b.neighbors(4, 4)
        assert len(nb) == 4

    def test_opponent():
        assert opponent(BLACK) == WHITE
        assert opponent(WHITE) == BLACK
