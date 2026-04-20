"""
main.py — 程序入口

主循环：
  1. 读取用户输入
  2. 解析为 ParsedCommand
  3. 控制器处理并返回反馈
  4. 渲染器展示最新棋盘和反馈
"""

import sys
import os

# 确保项目根目录在路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from client.parser import CommandParser
from client.controller import GameController
from client.renderer import CLIRenderer


def main():
    parser = CommandParser()
    controller = GameController()
    renderer = CLIRenderer()

    print(renderer.render_welcome())

    while True:
        try:
            raw = input(">>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  再见！")
            break

        if not raw:
            continue

        cmd = parser.parse(raw)
        result = controller.handle(cmd)

        # 特殊控制信号
        if result == "__quit__":
            print("  再见！")
            break
        elif result == "__hint__":
            print(renderer.render_ok(renderer.toggle_hints()))
        elif result == "__nohint__":
            print(renderer.render_ok(renderer.toggle_hints()))
        else:
            # 打印操作反馈
            if result:
                if result.startswith("["):
                    print(renderer.render_error(result))
                else:
                    print(renderer.render_ok(result))

        # 如果游戏存在，始终重新渲染棋盘
        if controller.has_game():
            state = controller.engine.get_state_summary()
            print(renderer.render(state))


if __name__ == "__main__":
    main()
