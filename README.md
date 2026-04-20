# 棋类对战平台

支持**五子棋**与**围棋**的命令行双人对战平台。

## 快速开始

```bash
# 安装依赖（仅 pytest，无其他第三方库）
pip install -r requirements.txt

# 启动 GUI 图形界面（推荐）
python main_gui.py

# 启动命令行界面
python main.py
```

启动后输入指令即可开始：

```
>>> new gobang 15      # 开始一局 15×15 五子棋
>>> new go 19          # 开始一局 19×19 围棋
>>> place 8 8          # 在第8行第8列落子
>>> undo               # 悔棋一步
>>> resign             # 投子认负
>>> save game1.json    # 保存当前局面
>>> load game1.json    # 读取存档
>>> quit               # 退出
```

---

## 项目结构

```
board_game/
├── backend/
│   ├── board.py          # Board 棋盘数据结构
│   ├── engine.py         # GameEngine 状态机 + GameFactory
│   ├── serializer.py     # GameMemento / GameSerializer（备忘录模式）
│   └── rules/
│       ├── base.py       # GameRule 抽象基类（策略模式接口）
│       ├── gobang.py     # 五子棋规则
│       └── go.py         # 围棋规则（含提子、劫争、计分）
├── client/               # CLI 客户端
│   ├── controller.py     # GameController（前后端桥接）
│   ├── parser.py         # CommandParser（命令解析）
│   └── renderer.py       # CLIRenderer + Builder 组件
├── gui/                  # GUI 客户端（tkinter，加分项）
│   ├── app.py            # BoardGameApp 主窗口
│   ├── board_canvas.py   # BoardCanvas 棋盘画布组件
│   ├── control_panel.py  # ControlPanel 侧边栏
│   ├── gui_renderer.py   # GUIRenderer 渲染协调器
│   └── gui_controller.py # GUIController GUI事件处理
├── tests/                # 单元测试
├── saves/                # 存档目录
├── main.py               # CLI 启动入口
├── main_gui.py           # GUI 启动入口
└── requirements.txt
```

---

## 设计模式说明

### 1. 策略模式（Strategy）— `backend/rules/`

`GameRule` 为抽象策略接口，`GobangRule` 和 `GoRule` 是具体策略。  
`GameEngine` 通过依赖注入持有 `GameRule`，对外接口完全一致，客户端无需判断游戏类型。

```
GameRule (ABC)
  ├── GobangRule
  └── GoRule
```

### 2. 工厂模式（Factory）— `backend/engine.py`

`GameFactory.create(game_type, size)` 根据字符串参数构造对应引擎，  
隐藏了 `GobangRule` / `GoRule` 的实例化细节。

### 3. 命令模式（Command）— `client/controller.py` + `backend/engine.py`

用户输入经 `CommandParser` 解析为 `ParsedCommand`，  
`GameController.handle()` 分派到对应处理器，  
`GameEngine` 内部以 `_board_history` 栈支持单步悔棋（撤销操作）。

### 4. 备忘录模式（Memento）— `backend/serializer.py`

`GameMemento` 封装完整游戏快照（棋盘、当前玩家、历史、提子数），  
`GameSerializer` 负责 JSON 持久化，与业务逻辑解耦。  
存档格式为 UTF-8 JSON，可跨平台读写。

### 5. 建造者模式（Builder）— `client/renderer.py`

界面由三个独立 `UIComponent` 组成（`BoardComponent`、`StatusBarComponent`、`HintPanelComponent`），  
`UIDirector` 定义组装顺序，`CLIUIBuilder` 完成具体拼接。  
若将来替换为 GUI，只需实现新的 `UIBuilder` 子类，业务逻辑零修改。

---

## 游戏规则

### 五子棋
- 黑方先手，双方交替落子
- 任意方向（横/竖/斜）连成五子即获胜
- 棋盘占满且无胜者则平局
- 支持悔棋一步、投子认负

### 围棋
- 黑方先手，双方交替落子
- 落子后自动提走对方无气棋子
- 落入自杀位（提子后仍无气）为非法
- 劫争规则：不能立即恢复上一局面
- 支持虚着（Pass），双方连续虚着终局
- 终局采用**数子法**计分，白方贴目 6.5
- 支持 `score` 指令随时查看当前估分

---

## 运行测试

```bash
cd board_game
pytest
```

预期全部测试通过。

---

## 异常处理说明

| 异常情况 | 处理层 | 反馈方式 |
|---|---|---|
| 坐标超出范围 | Controller | `[非法落子] ...` |
| 位置已有棋子 | Engine（规则验证） | `[非法落子] ...` |
| 围棋自杀位 | Engine（规则验证） | `[非法落子] ...` |
| 围棋劫争 | Engine（规则验证） | `[非法落子] ...` |
| 无棋可悔 | Engine | `[悔棋失败] ...` |
| 游戏未开始时落子 | Controller | `[操作失败] ...` |
| 文件保存失败 | Serializer → Engine | `[保存失败] ...` |
| 存档文件不存在 | Serializer → Engine | `[读取失败] ...` |
| 存档格式错误 | Serializer → Engine | `[读取失败] ...` |
| 存档游戏类型不匹配 | Engine | `[读取失败] ...` |
| 棋盘大小不合法 | Controller | `[参数错误] ...` |
| 未知指令 | Parser | `[指令错误] ...` |
| 参数数量错误 | Parser | `[指令错误] ...` |
