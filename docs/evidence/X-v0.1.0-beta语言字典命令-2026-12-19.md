# X v0.1.0 Beta 发布前补强验收 · X Studio 语言字典命令

- 日期：2026-12-19 23:12 起（Asia/Shanghai）
- 直接授权（原文，保留原始拼写）：Aster：“允许推出到github和gitee，但在之前，需要在加入UI命令，左斜杠问号和holp指令，调出X语言字典，以方便用户编译X语言程序”
- 更正与建库授权：Aster 随后指出帮助单词可能存在笔误并要求 DSH 修改，指定 X 语言英文标准名为 **X Studio**，并答复“你来创建”。最终标准命令为 `help`，首个独立仓库采用 `X-Studio` 路径；原话引文中的 `holp` 不改。
- 第一署名（理论开发者 / 项目发起人）：Aster-ded（Aster）
- 第二署名（代码开发支持）：DSH Agent
- 决定记录：[ADR-0017](../decisions/0017-XStudio语言字典与命令.md)

## 1. 交付内容

- 新增 [`xlang/dictionary.py`](../../xlang/dictionary.py)：15 条字典数据、搜索和只读窗口 `DictionaryWindow`。14 条状态 READY（本版可用），1 条 REFERENCE（已定义/规划边界，明确未实现）。
- 修改 [`xlang/gui.py`](../../xlang/gui.py)：右栏输出卡下方命令栏，初始占位“/? 或 help → X 语言字典”；Enter 提交；`/?` 与 `help`（忽略首尾空白与 ASCII 大小写）打开/置前单例字典；未知输入只提示“可用：/? 或 help 调出 X 语言字典”，不清空原有编译输出；Esc 关闭后可重新打开。`holp` 不再作为命令，仅作未知命令负例。不改变编译器语言表面、IR、后端、源文件保存/编辑/编译热键。
- 新增 [`tests/test_dictionary.py`](../../tests/test_dictionary.py)8 条：词条唯一与状态；全部 READY 示例经当前 `Compiler.frontend` 验证；无结果搜索；搜索排序；边界/规划不允许当可编译示例；焦点占位不是命令；`help`、`/?` 单例/搜索/清空/保留输出；未知命令（含旧 `holp`）；关闭重开。
- 文档：更新 README、CHANGELOG、Beta 发布说明、策略、AGENTS、历史册、存储账本；新增 ADR-0017 与本证据 MD/JSON、3 张截图。

## 2. 字典内容与真实边界

字典是帮助使用者写当前 Beta 程序的只读资料窗口，不是语法扩展、不是执行命令的 shell、不是新标准库。条目：快速开始、程序结构/缩进、`int`、`str`、变量与赋值、运算/优先级/比较、`ifs/elif/else`、`while`、`dif`、`printif`、`str(int)`、`uibox`、常见边界与错误、工作台命令、规划边界。

- READY 指当前 `xlang` 前端/后端实际支持；示例经真实 `Compiler.frontend` 验证，未用宿主 Python 结果替代。
- REFERENCE 条目只列 `loint`、浮点、`list`、`for`、通用返回/递归、输入/文件/模块、无头、自有标准库/后端/自举等未实现规划；不提供“可直接运行”的假示例。
- `uibox` 继续标注为 DSH 原型内建、非 Aster 标准库定稿；`printif` 的 C++/CRT 输出为临时借用脚手架。无新增标准函数或自有库声明。
- 语言核心/编译器版本/发布标识未改动，仍是 Beta 最小闭环。

## 3. 自动回归

环境：Windows x86-64、`D:\Dev\Python\python.exe`（Python 3.14.2）、g++ 16.2.0 借用后端；仅 CPU，无下载、无新第三方 Python 包。命令在 `D:\office\X` 运行。

| 套件 | 命令 | 实际结果 | 日志 |
|---|---|---|---|
| 字典专项 | `D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_dictionary -v` | exit 0；`Ran 8 tests in 1.506s / OK`（拼写更正后重跑） | `.tmp/dictionary-focused-test.log`，3,508 B，SHA-256 `e29140ea14845ab083be9ba06f67bf781f5224d3427531d09150262cbf6e12b8` |
| 全量发现 | `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v` | exit 0；`Ran 238 tests in 49.127s / OK (skipped=1)`（墙钟 49.737s；237 通过、1 条既有符号链接权限 skip） | `.tmp/dictionary-full-test.log`，62,382 B，SHA-256 `0cd19590f9d87cdaa30a3c14c79a0e47555798168dc8eda1f763be775f170b5e` |

原 230 条基线（含 `test_xlang` 26、`test_xstudio` 7）均保留；新增 8 条全部通过。未新增 skip，未将既有 skip 报成全绿。

## 4. UI 实机截图与验收

实际本机启动器 `bin\XStudio.exe --auto-run` 经 Python `subprocess.Popen` 启动，Win32 查找可见窗口 `X Studio · X v0.1.0 Beta`（1416×939），以 `PrintWindow` 捕获成功，等待自动编译运行完成后发送 `WM_CLOSE`；UI 进程与启动器均 exit 0。实际启动主界面右下命令栏占位可见，既有三行 stdout 和退出码仍在。字典窗口/搜索在 Tk 测试流程中由 `XStudio._submit_command` 打开真实 `DictionaryWindow`、输入搜索词并捕获屏幕；同样使用实际 `xlang` GUI 类，无 mock 数据。

| 截图 | 观察 | 大小 | SHA-256 |
|---|---|---:|---|
| [X Studio 命令栏](../evidence/assets/X-v0.1.0-beta-XStudio-命令栏-2026-12-19.png) | 实际启动器主窗；右栏底部“命令 `/? 或 help → X 语言字典`”；编译运行成功、stdout完整 | 129,298 B | `7baa47dc52c35076138be9f59b66793b9f9f51cf99edb627d120cbd4ebd7cbb8` |
| [X 语言字典](../evidence/assets/X-v0.1.0-beta-X语言字典-2026-12-19.png) | 字典首页，标题、15条索引、README式入门（含 `/? 或 help` 提示）、示例与边界；深色可读 | 116,812 B | `cef4b63f321a4ceab0b99d94f32992112b854dfe204349a62af1f7fb780585bc` |
| [字典搜索 help](../evidence/assets/X-v0.1.0-beta-字典搜索-2026-12-19.png) | 搜索词 help，左栏匹配2/15并选中“工作台命令：/? 与 help”，右栏显示两种命令与边界 | 96,442 B | `85b1100630ae7d32addc4e53c656b2eabeb28569061ce6ec9874aec5d8cea9e5` |

截图是最终代码的实渲染；没有 Photoshop、重画或伪造界面。机器可读哈希与日志元数据见 [JSON](X-v0.1.0-beta语言字典命令-2026-12-19.json)。

## 5. 资源与制品

更正后重新测试与重新截图期间，`tools\xdisk.py --json` 快照（2026-12-19T23:37:53+08:00）：X 已用 **32,887,571 B**（约0.066%的50GB常态基线），D 盘可用 **187,432,345,600 B**，距 100GiB 底线余量 **80,058,163,200 B**；`ok / floor_ok / baseline_ok` 全 true，`over_baseline / experiment` false，无 reasons/warnings。无下载、无第三方包、无超基线实验、无后台常驻；仅写 `D:\office\X`，未改 AsterAI/原 Word/全局工具链。本机 Edge 尝试打开 GitHub 新建页受环境沙箱限制，未观察到可用浏览器窗口，也未创建任何外部对象；不能用浏览器完成建库。

最终 Git 提交、附注标签、GitHub/Gitee 远端与推送结果见本证据 JSON `git` 字段及历史册/账本末条；如远端尚未配置或缺少凭据，应如实记未推送，不得把本地 tag 称为线上 release。
