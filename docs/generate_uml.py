"""
docs/generate_uml.py — 生成 UML 类图 PNG

使用 matplotlib 绘制规范的 UML 类图，输出到 docs/class_diagram.png。
图中包含所有核心类、属性、方法、继承/依赖/组合关系及设计模式标注。
"""

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'Noto Sans CJK JP', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import matplotlib.patheffects as pe

# ── 配色 ──────────────────────────────────────
C_BG        = "#1C1C1E"
C_CLASS_BG  = "#2C2C2E"
C_CLASS_BOR = "#636366"
C_HEADER_BG = "#3A3A3C"
C_ABSTRACT  = "#1A2A3A"
C_ABSTRACT_B= "#0A84FF"
C_TEXT      = "#F2F2F7"
C_DIM       = "#8E8E93"
C_ARROW     = "#0A84FF"
C_INHERIT   = "#30D158"
C_COMPOSE   = "#FF9F0A"
C_NOTE_BG   = "#2A2A1A"
C_NOTE_BOR  = "#FFD60A"
C_PKG_BOR   = "#48484A"
C_PKG_LBL   = "#636366"

FIG_W, FIG_H = 28, 22

def draw_class(ax, x, y, w, h, name, attrs, methods,
               is_abstract=False, stereotype=None):
    """绘制一个 UML 类框"""
    bg  = C_ABSTRACT if is_abstract else C_CLASS_BG
    bor = C_ABSTRACT_B if is_abstract else C_CLASS_BOR

    # 外框
    rect = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02",
                          facecolor=bg, edgecolor=bor, linewidth=1.2, zorder=3)
    ax.add_patch(rect)

    line_h = 0.28
    cur_y = y + h

    # stereotype
    if stereotype or is_abstract:
        lbl = stereotype or "«abstract»"
        cur_y -= 0.22
        ax.text(x + w/2, cur_y, lbl, ha="center", va="center",
                fontsize=6.5, color=C_ABSTRACT_B if is_abstract else C_DIM,
                style="italic", zorder=4)

    # 类名
    cur_y -= 0.30
    weight = "bold"
    ax.text(x + w/2, cur_y, name, ha="center", va="center",
            fontsize=8.5, color=C_TEXT, fontweight=weight, zorder=4)

    # 分隔线（类名下方）
    cur_y -= 0.18
    ax.plot([x+0.04, x+w-0.04], [cur_y, cur_y],
            color=C_CLASS_BOR, linewidth=0.6, zorder=4)
    cur_y -= 0.04

    # 属性
    for attr in attrs:
        cur_y -= line_h
        ax.text(x + 0.12, cur_y, attr, ha="left", va="center",
                fontsize=6.5, color=C_DIM,
                fontfamily="monospace", zorder=4)

    if attrs and methods:
        cur_y -= 0.10
        ax.plot([x+0.04, x+w-0.04], [cur_y, cur_y],
                color=C_CLASS_BOR, linewidth=0.5, linestyle="--", zorder=4)
        cur_y -= 0.04

    # 方法
    for meth in methods:
        cur_y -= line_h
        ax.text(x + 0.12, cur_y, meth, ha="left", va="center",
                fontsize=6.5, color=C_TEXT,
                fontfamily="monospace", zorder=4)

    return (x + w/2, y + h/2)   # 中心点


def draw_pkg(ax, x, y, w, h, label):
    rect = mpatches.FancyBboxPatch((x, y), w, h,
                                   boxstyle="round,pad=0.05",
                                   facecolor="#1C1C1E", edgecolor=C_PKG_BOR,
                                   linewidth=0.8, linestyle="--", zorder=1)
    ax.add_patch(rect)
    ax.text(x + 0.15, y + h - 0.15, label, ha="left", va="top",
            fontsize=8, color=C_PKG_LBL, fontweight="bold", zorder=2)


def arrow(ax, x1, y1, x2, y2, style="->", color=C_ARROW, lw=1.2,
          label="", label_color=C_DIM, dashed=False):
    """绘制带箭头的连线"""
    ls = (0, (4, 3)) if dashed else "solid"
    arrowprops = dict(arrowstyle=style, color=color, lw=lw,
                      linestyle=ls,
                      connectionstyle="arc3,rad=0.0")
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=arrowprops, zorder=5)
    if label:
        mx, my = (x1+x2)/2, (y1+y2)/2
        ax.text(mx, my + 0.08, label, ha="center", va="bottom",
                fontsize=6, color=label_color, style="italic", zorder=6)


def note(ax, x, y, w, text):
    rect = FancyBboxPatch((x, y), w, 0.55,
                          boxstyle="round,pad=0.04",
                          facecolor=C_NOTE_BG, edgecolor=C_NOTE_BOR,
                          linewidth=0.8, zorder=5)
    ax.add_patch(rect)
    ax.text(x + w/2, y + 0.28, text, ha="center", va="center",
            fontsize=6.5, color="#FFD60A", zorder=6)


# ────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(FIG_W, FIG_H))
fig.patch.set_facecolor(C_BG)
ax.set_facecolor(C_BG)
ax.set_xlim(0, FIG_W)
ax.set_ylim(0, FIG_H)
ax.axis("off")

# 标题
ax.text(FIG_W/2, FIG_H - 0.4, "棋类对战平台 — UML 类图",
        ha="center", va="top", fontsize=14, color=C_TEXT, fontweight="bold")
ax.text(FIG_W/2, FIG_H - 0.85, "Board Game Platform · Class Diagram",
        ha="center", va="top", fontsize=8, color=C_DIM)

# ════════════════════════════════════════════════
#  backend 包
# ════════════════════════════════════════════════
draw_pkg(ax, 0.3, 0.4, 17.2, 20.6, "backend")

# Board
draw_class(ax, 0.6, 15.5, 3.8, 4.7, "Board",
    ["- _size : int", "- _grid : list[list[int]]"],
    ["+ size : int  {property}",
     "+ get(row, col) : int",
     "+ place(row, col, color) : Board",
     "+ remove(row, col) : Board",
     "+ neighbors(row, col) : list",
     "+ is_empty(row, col) : bool",
     "+ is_full() : bool",
     "+ count(color) : int",
     "+ copy() : Board",
     "+ to_list() : list",
     "+ from_grid(grid) : Board  {static}"])

# GameRule (abstract)
draw_class(ax, 0.6, 9.8, 3.8, 4.9, "GameRule",
    [],
    ["+ game_name : str  {abstract}",
     "+ validate_move(...) : str  {abstract}",
     "+ apply_move(...) : MoveResult  {abstract}",
     "+ check_winner(...) : int  {abstract}",
     "+ can_pass() : bool  {abstract}"],
    is_abstract=True, stereotype="«abstract»")

# GobangRule
draw_class(ax, 0.6, 5.8, 3.8, 3.6, "GobangRule",
    ['+ game_name = "五子棋"'],
    ["+ validate_move(...) : str",
     "+ apply_move(...) : MoveResult",
     "+ check_winner(...) : int",
     "+ can_pass() : bool",
     "+ is_draw(board) : bool",
     "- _has_five(...) : bool"])

# GoRule
draw_class(ax, 0.6, 0.6, 3.8, 4.8, "GoRule",
    ['+ game_name = "围棋"'],
    ["+ validate_move(...) : str",
     "+ apply_move(...) : MoveResult",
     "+ check_winner(...) : int",
     "+ can_pass() : bool",
     "+ score_game(board, komi) : dict",
     "- _get_group_and_liberties(...)",
     "- _capture_dead_stones(...)",
     "- _flood_fill_territory(...)"])

# MoveResult
draw_class(ax, 5.0, 9.0, 3.2, 2.5, "MoveResult",
    ["+ board : Board",
     "+ captured : int",
     "+ message : str"],
    [])

# GameStatus
draw_class(ax, 5.0, 11.8, 3.2, 2.6, "GameStatus",
    ['+ WAITING  = "waiting"',
     '+ PLAYING  = "playing"',
     '+ SCORING  = "scoring"',
     '+ FINISHED = "finished"'],
    [])

# GameResult
draw_class(ax, 5.0, 14.8, 3.2, 2.3, "GameResult",
    ["+ winner : int",
     "+ reason : str",
     "+ score_info : dict"],
    [])

# GameEngine (central)
draw_class(ax, 9.0, 8.8, 4.4, 9.4, "GameEngine",
    ["- _board : Board",
     "- _rule : GameRule",
     "- _size : int",
     "- _status : str",
     "- _current_color : int",
     "- _move_count : int",
     "- _undo_snapshot : tuple",
     "- _ko_board : Board",
     "- _dead_marked : set",
     "- _scoring_board : Board"],
    ["+ place(row, col) : str",
     "+ pass_move() : str",
     "+ undo() : str",
     "+ resign() : str",
     "+ toggle_dead_stone(row, col) : str",
     "+ confirm_score() : str",
     "+ cancel_scoring() : str",
     "+ save_game(filepath) : str",
     "+ load_game(filepath) : str",
     "+ get_state_summary() : dict",
     "- _push_history()",
     "- _enter_scoring()",
     "- _get_connected_group(...) : set"])

# GameFactory
draw_class(ax, 9.0, 6.6, 4.4, 1.9, "GameFactory",
    ["+ SUPPORTED : dict  {static}"],
    ["+ create(game_type, size) : GameEngine  {static}"],
    stereotype="«Factory»")

# GameMemento
draw_class(ax, 9.0, 1.5, 4.4, 4.7, "GameMemento",
    ["+ game_type : str",
     "+ board_grid : list",
     "+ current_color : int",
     "+ move_count : int",
     "+ consecutive_passes : int",
     "+ captured : dict",
     "+ history_grids : list"],
    ["+ to_dict() : dict",
     "+ from_dict(data)  {static}"],
    stereotype="«Memento»")

# GameSerializer
draw_class(ax, 9.0, 0.5, 4.4, 0.8, "GameSerializer",
    [],
    ["+ save(memento, filepath)  {static}",
     "+ load(filepath) : GameMemento  {static}"])

# ════════════════════════════════════════════════
#  client 包
# ════════════════════════════════════════════════
draw_pkg(ax, 17.8, 9.2, 9.8, 11.8, "client")

draw_class(ax, 18.1, 17.5, 4.0, 2.4, "CommandParser",
    ["- COMMANDS : dict"],
    ["+ parse(raw) : ParsedCommand"])

draw_class(ax, 18.1, 14.5, 4.0, 2.7, "ParsedCommand",
    ["+ name : str",
     "+ args : list[str]",
     "+ error : str"],
    ["+ is_valid : bool  {property}"])

draw_class(ax, 18.1, 10.0, 4.0, 4.2, "GameController",
    ["- _engine : GameEngine"],
    ["+ handle(cmd) : str",
     "+ has_game() : bool",
     "- _cmd_new(cmd) : str",
     "- _cmd_place(cmd) : str",
     "- _cmd_undo(cmd) : str",
     "- _cmd_dead(cmd) : str",
     "- _cmd_confirm(cmd) : str",
     "- _cmd_resume(cmd) : str"])

draw_class(ax, 22.4, 17.5, 4.9, 1.9, "UIComponent",
    [], ["+ render(**kwargs) : str  {abstract}"],
    is_abstract=True, stereotype="«abstract»")

draw_class(ax, 22.4, 15.3, 4.9, 1.9, "CLIUIBuilder",
    ["- _parts : list[str]"],
    ["+ set_board(board)",
     "+ set_status(**kwargs)",
     "+ get_result() : str"])

draw_class(ax, 22.4, 13.2, 4.9, 1.8, "UIDirector",
    ["- _builder : UIBuilder"],
    ["+ construct(state, hints_visible) : str"])

draw_class(ax, 22.4, 10.0, 4.9, 2.9, "CLIRenderer",
    ["- _hints_visible : bool"],
    ["+ render(state) : str",
     "+ toggle_hints() : str",
     "+ render_welcome() : str",
     "+ render_error(msg) : str"])

# ════════════════════════════════════════════════
#  gui 包
# ════════════════════════════════════════════════
draw_pkg(ax, 17.8, 0.3, 9.8, 8.6, "gui")

draw_class(ax, 18.1, 5.5, 4.0, 3.1, "BoardCanvas",
    ["- _board : Board",
     "- _on_click : Callable",
     "- _last_pos : tuple",
     "- _hover_pos : tuple"],
    ["+ draw(board, last_pos, ...)",
     "- _draw_grid()",
     "- _draw_stones()",
     "- _draw_dead_marks(dead_marked)",
     "- _to_grid(x, y) : tuple"])

draw_class(ax, 18.1, 2.8, 4.0, 2.4, "ControlPanel",
    ["- _game_type : StringVar",
     "- _scoring_frame : Frame"],
    ["+ update_state(state)",
     "+ log(msg, tag)"])

draw_class(ax, 18.1, 0.5, 4.0, 2.0, "GUIRenderer",
    ["- _canvas : BoardCanvas",
     "- _panel : ControlPanel"],
    ["+ render(state)",
     "+ log_ok(msg)",
     "+ log_error(msg)"])

draw_class(ax, 22.4, 5.5, 4.9, 3.1, "GUIController",
    ["- _engine : GameEngine",
     "- _renderer : GUIRenderer"],
    ["+ on_board_click(row, col)",
     "+ on_new_game(game_type, size)",
     "+ on_pass() / on_undo()",
     "+ on_confirm_score()",
     "+ on_cancel_scoring()"])

draw_class(ax, 22.4, 0.5, 4.9, 4.7, "BoardGameApp",
    ["- _canvas : BoardCanvas",
     "- _panel : ControlPanel",
     "- _renderer : GUIRenderer",
     "- _ctrl : GUIController"],
    ["+ run()",
     "- _on_board_click(r, c)",
     "- _on_new(gt, sz)",
     "- _on_pass()",
     "- _on_confirm_score()",
     "- _on_cancel_scoring()"])

# ════════════════════════════════════════════════
#  关系连线
# ════════════════════════════════════════════════

# 继承（绿色空心箭头）
# GobangRule -> GameRule
arrow(ax, 2.5, 9.4,  2.5, 9.8,  style="-|>", color=C_INHERIT, lw=1.5)
# GoRule -> GameRule
arrow(ax, 2.5, 5.4,  2.5, 9.8,  style="-|>", color=C_INHERIT, lw=1.5)

# 组合/关联（蓝色）
# GameEngine -> Board
arrow(ax, 9.0, 16.5, 4.4, 17.5, style="->", color=C_COMPOSE, lw=1.2, label="_board")
# GameEngine -> GameRule
arrow(ax, 9.0, 14.0, 4.4, 12.3, style="->", color=C_COMPOSE, lw=1.2, label="_rule")
# GameEngine -> GameMemento (依赖)
arrow(ax, 11.2, 8.8, 11.2, 6.2, style="->", dashed=True, color=C_ARROW, lw=1.0, label="creates")
# GameSerializer -> GameMemento
arrow(ax, 11.2, 1.3, 11.2, 1.5, style="->", dashed=True, color=C_ARROW, lw=1.0)
# GameFactory -> GameEngine
arrow(ax, 9.0, 7.5, 9.0, 8.8, style="->", dashed=True, color=C_ARROW, lw=1.0, label="creates")

# GameController -> GameEngine
arrow(ax, 18.1, 12.0, 13.4, 14.5, style="->", dashed=True, color=C_ARROW, lw=1.0, label="delegates")
# CommandParser -> ParsedCommand
arrow(ax, 20.1, 17.5, 20.1, 17.2, style="->", dashed=True, color=C_ARROW, lw=1.0)

# GUIController -> GameEngine
arrow(ax, 22.4, 7.0, 13.4, 11.5, style="->", dashed=True, color=C_ARROW, lw=1.0, label="delegates")
# GUIController -> GUIRenderer
arrow(ax, 22.4, 6.5, 22.1, 1.8, style="->", color=C_COMPOSE, lw=1.0)
# GUIRenderer -> BoardCanvas
arrow(ax, 20.1, 0.5, 20.1, 8.6, style="->", color=C_COMPOSE, lw=1.0)
# GUIRenderer -> ControlPanel
arrow(ax, 19.4, 0.5, 19.4, 2.8, style="->", color=C_COMPOSE, lw=1.0)

# UIDirector -> CLIUIBuilder
arrow(ax, 24.9, 13.5, 24.9, 15.3, style="->", color=C_COMPOSE, lw=1.0)
# CLIRenderer -> UIDirector
arrow(ax, 24.9, 10.0, 24.9, 14.0, style="->", color=C_COMPOSE, lw=1.0)

# ════════════════════════════════════════════════
#  设计模式注释框
# ════════════════════════════════════════════════
note(ax, 0.6, 9.2, 3.8,  "《策略模式 Strategy》\nGameEngine 依赖抽象 GameRule")
note(ax, 9.0, 6.0, 4.4,  "《工厂模式 Factory》\n隐藏规则类实例化细节")
note(ax, 9.0, 1.0, 4.4,  "《备忘录模式 Memento》\n封装快照，JSON 持久化")
note(ax, 22.4, 14.8, 4.9, "《建造者模式 Builder》\nDirector 控制组装顺序")
note(ax, 18.1, 9.3, 4.0,  "《命令模式 Command》\n解析→分派→执行，支持 undo")

# ── 图例 ──────────────────────────────────────
lx, ly = 0.5, 0.3
legend_items = [
    (C_INHERIT, "继承 extends"),
    (C_COMPOSE, "组合 composition"),
    (C_ARROW,   "依赖 dependency"),
]
for i, (clr, lbl) in enumerate(legend_items):
    ax.plot([lx + i*3.5, lx + i*3.5 + 0.6], [ly, ly],
            color=clr, linewidth=1.5)
    ax.annotate("", xy=(lx + i*3.5 + 0.6, ly),
                xytext=(lx + i*3.5, ly),
                arrowprops=dict(arrowstyle="->", color=clr, lw=1.2))
    ax.text(lx + i*3.5 + 0.7, ly, lbl,
            va="center", fontsize=7, color=C_DIM)

plt.tight_layout(pad=0.3)
out = "docs/class_diagram.png"
plt.savefig(out, dpi=150, bbox_inches="tight",
            facecolor=C_BG, edgecolor="none")
plt.close()
print(f"类图已保存: {out}")
