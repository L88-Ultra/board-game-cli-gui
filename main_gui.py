"""
main_gui.py — GUI 模式启动入口

用法：
    python main_gui.py

依赖：Python 标准库 tkinter（无需额外安装）
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.app import main

if __name__ == "__main__":
    main()
