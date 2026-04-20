"""
tests/test_client.py — 命令解析器和控制器单元测试
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from client.parser import CommandParser
from client.controller import GameController


@pytest.fixture
def parser():
    return CommandParser()


@pytest.fixture
def controller():
    return GameController()


@pytest.fixture
def active_controller():
    ctrl = GameController()
    ctrl.handle(ctrl._cmd_new.__func__(ctrl, type("C", (), {"args": ["gobang", "15"]})()))
    return ctrl


class TestCommandParser:

    def test_parse_place(self, parser):
        cmd = parser.parse("place 5 7")
        assert cmd.is_valid
        assert cmd.name == "place"
        assert cmd.args == ["5", "7"]

    def test_parse_case_insensitive(self, parser):
        cmd = parser.parse("PLACE 1 1")
        assert cmd.name == "place"

    def test_parse_new(self, parser):
        cmd = parser.parse("new gobang 15")
        assert cmd.is_valid
        assert cmd.args == ["gobang", "15"]

    def test_parse_unknown_command(self, parser):
        cmd = parser.parse("fly 3 3")
        assert not cmd.is_valid
        assert "未知指令" in cmd.error

    def test_parse_wrong_arg_count(self, parser):
        cmd = parser.parse("place 5")
        assert not cmd.is_valid
        assert "参数" in cmd.error

    def test_parse_empty(self, parser):
        cmd = parser.parse("   ")
        assert not cmd.is_valid

    def test_parse_quit(self, parser):
        cmd = parser.parse("quit")
        assert cmd.is_valid
        assert cmd.name == "quit"

    def test_parse_save(self, parser):
        cmd = parser.parse("save my_game.json")
        assert cmd.is_valid
        assert cmd.args == ["my_game.json"]


class TestGameController:

    def test_no_game_place_fails(self, controller, parser):
        cmd = parser.parse("place 7 7")
        result = controller.handle(cmd)
        assert "未开始" in result or "失败" in result

    def test_new_game(self, controller, parser):
        cmd = parser.parse("new gobang 15")
        result = controller.handle(cmd)
        assert "新游戏" in result or "开始" in result

    def test_new_invalid_type(self, controller, parser):
        cmd = parser.parse("new chess 15")
        result = controller.handle(cmd)
        assert "错误" in result or "不支持" in result

    def test_new_invalid_size(self, controller, parser):
        cmd = parser.parse("new gobang 5")
        result = controller.handle(cmd)
        assert "错误" in result or "范围" in result

    def test_place_after_new(self, controller, parser):
        controller.handle(parser.parse("new gobang 15"))
        result = controller.handle(parser.parse("place 8 8"))
        assert "落子" in result

    def test_place_out_of_range(self, controller, parser):
        controller.handle(parser.parse("new gobang 15"))
        result = controller.handle(parser.parse("place 20 20"))
        assert "超出" in result or "非法" in result

    def test_undo_no_history(self, controller, parser):
        controller.handle(parser.parse("new gobang 15"))
        result = controller.handle(parser.parse("undo"))
        assert "悔棋" in result

    def test_resign(self, controller, parser):
        controller.handle(parser.parse("new gobang 15"))
        result = controller.handle(parser.parse("resign"))
        assert "认负" in result or "获胜" in result

    def test_invalid_cmd_passthrough(self, controller, parser):
        cmd = parser.parse("blabla")
        result = controller.handle(cmd)
        assert "指令" in result or "错误" in result

    def test_hint_toggle(self, controller, parser):
        result = controller.handle(parser.parse("nohint"))
        assert result == "__nohint__"
        result = controller.handle(parser.parse("hint"))
        assert result == "__hint__"
