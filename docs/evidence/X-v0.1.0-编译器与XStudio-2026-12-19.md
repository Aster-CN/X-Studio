# X v0.1.0 工程预览 · 编译器与 X Studio 实测证据

- 日期：2026-12-19（Asia/Shanghai，夜）
- 版本标识：**X v0.1.0 · 工程预览**
- 决定来源：Aster-ded（Aster）——“继续补，争取今天研发出可编译有UI的X语言”；“开始开发编译器+编译器UI，X语言库后期慢慢自举添加，此版本若成功，正式版本名为X v0.1.0争取原生化，但依旧允许临时借用C族和Python”。
- 实现：DSH Agent；ADRs：[ADR-0015](../decisions/0015-Xv0.1.0编译器与XStudio工程预览.md)。
- 机器可读版：[同轮证据 JSON](X-v0.1.0-编译器与XStudio-2026-12-19.json)；[X Studio 截图](assets/X-v0.1.0-XStudio-2026-12-19.png)；[原生 UI 程序截图](assets/X-v0.1.0-原生窗口-2026-12-19.png)。

## 1. 本轮成功口径

**编译器真的编译出当前机器可直接运行的原生 `.exe`；原生桌面工具 X Studio 真的能编辑、检查、生成 IR、编译并运行 X 程序。** 两者都已实际运行、留输出、留测试、留截图。因此采用 Aster 指定的版本名 **X v0.1.0**，但明确限定为 **工程预览（第一个可运行闭环）**，不外推为完整语言、自有库、自有后端、正式原生化、G2/G3/G4 或自举。

## 2. 已实现表面（有头原型）

| 类别 | 当前实现 | 依据/限制 |
|---|---|---|
| 模式 | 可选 `#x headed`、注释、缩进块、全角/半角标点归一、UTF-8 | 仍仅有头；无头未实现 |
| 值/变量 | 有界 `int`（-16..+16）、`str` 字面量（单/双引号、转义）、字符串 `+`、`str(int)`、局部变量首次赋值 | `int` 端点本轮按闭区间实验，正式开闭留白；`loint` 尚未接入 |
| 函数 | `dif sum (int/int……)：`、缩进体 `sum=a+b+……`；调用 2..16 个实参 | 仅固定求和形状；无一般返回/递归声明 |
| 表达式/语句 | 括号、一元负号、`* / %`、`+ -`、比较、`ifs/elif/else`、`while`、调用；逐步有界整数检查、除零/取模零检查 | 逻辑运算/`for` 未实现；其余与宿主同名不等同宿主语义 |
| 输出/原生 UI | `printif(int/str)` 追加 LF 并刷新；`uibox(标题,正文)` → Win32 `MessageBoxW`；控制台/窗口子系统二选一 | `uibox` 是 DSH 临时原型内建，**不是 Aster 标准库定稿**；`printif` 经借用 CRT，不是自有库 |
| 前端/中端 | 自有 tokens、lexer、AST、parser、静态语义、类型检查、`xcf-ir/0.2` 降级 | Python 标准库实现，无第三方包 |
| 后端 | `Backend` 契约 + `Compiler(backend=...)` 注入；当前唯一注册后端 `cpp`：自有 IR→C++20 文本→借 g++ 16.2.0 `-static` 生成原生 PE | 借来的 C++/CRT/UCRT/Win32/g++ 都是临时脚手架，计划退出 |
| CLI | `python -B -X utf8 -m xlang version|info|check|ir|emit-cpp|build` | `check/ir/emit-cpp` 不启动 g++；`build` 才借后端 |

**未实现：**`loint`、浮点/`float`/`floats`/`dabou`、`list`、`for`、逻辑/`andifs`、通用返回/递归、输入/文件/模块、无头模式、自有标准库、自有后端、原生化换血完成、自举。库和内核编译库定义/实现仍由 Aster 后续审定，本轮没有把 `uibox` 写进正式库定义，也没有新增官方函数。

## 3. 编译器与 UI 结构

- [`xlang/`](../../xlang)：`tokens.py`, `lexer.py`, `ast.py`, `parser.py`, `sema.py`, `ir.py`, `lower.py`, `driver.py`, `__main__.py`, `gui.py`, `backends/base.py`, `backends/cpp.py`, `backends/__init__.py`。
- [`XStudio.pyw`](../../XStudio.pyw)：`pythonw` 直接启动；[`tools/xstudio_launcher.cpp`](../../tools/xstudio_launcher.cpp) 编成 `bin/XStudio.exe` 原生启动壳。
- X Studio：1400×900 深色三栏。**5 个内置示例**（Hello X、分支与循环、有界求和 dif、原生窗口 uibox、有界 int 溢出）；编辑/行号/着色/dirty；F5 编译并运行、Ctrl+B 生成 EXE、F6 查看 IR、打开/保存/另存为、未保存确认；后台线程 + 队列更新状态，不冻结界面；控制台程序捕获 stdout/stderr/退出码，窗口程序用 `Popen` 启动。UI 仅编排已验证的前端/IR/后端，不替代静态语义。

## 4. 运行结果

命令环境：工作目录 `D:\office\X`，Python `D:\Dev\Python\python.exe` 3.14.2，g++ `D:\Dev\C-MSYS\ucrt64\bin\g++.exe` 16.2.0，Windows x64。

| 官方样例（源码在 examples） | 原生 exe | 大小 | 退出码 | stdout（逐字节含终止 LF）/stderr |
|---|---|---:|---:|---|
| `x_v010_hello.x` | `x_v010_hello.exe` | 497,263 B | 0 | `你好，Aster！  X v0.1.0 已就绪。\n1 + 2 + 3 + 4 = 10\n`，无 CRLF |
| `x_v010_sum.x` | `x_v010_sum.exe` | 497,314 B | 0 | `sum(1, 2, 3, 4) = 10\nsum(-16, 16, 16) = 16\n`，无 CRLF |
| `x_v010_flow.x` | `x_v010_flow.exe` | 499,884 B | 0 | `X v0.1.0 · even=6, odd=4\nadd=11\nprecedence=7\n` |
| `x_v010_overflow.x` | `x_v010_overflow.exe` | 496,642 B | 4 | stdout `before overflow: 14\n`；stderr `runtime error XRT01: int overflow in + (14 + 3 = 17); use loint\n`；缓冲已刷新的 stdout 不撤回 |
| `x_v010_window.x` | `x_v010_window.exe` | 622,977 B | 0（关闭后） | 无控制台；Win32 原生窗口见下 |

> 上表 stdout 原文均取自证据 JSON `native_runs.*.stdout_utf8`，并由对应原生 exe 实际运行采集。

- **原生窗口程序：**实际启动 `x_v010_window.exe` 后，用 Win32 API 读到标题 `X v0.1.0 · 你的第一个 X 窗口`，控件文本 `你好，Aster！\n这个窗口由 X 源代码编译并运行。\n\n1 + 2 + 3 = 6`，按钮“确定”；截图由 `PrintWindow(PW_RENDERFULLCONTENT)` 读取，图像 276×201。发送 `WM_CLOSE` 后进程退出码 0。见[截图](assets/X-v0.1.0-原生窗口-2026-12-19.png)。
- **X Studio：**`bin\XStudio.exe --auto-run` 成功启动原生 Tk 窗口 `X Studio · X v0.1.0`，自动加载“分支与循环”，后台编译运行后右栏显示 **运行成功**、stdout `X v0.1.0 · even=6, odd=4` / `add=11` / `precedence=7`、退出码0。截图 1416×939，已人工目视确认没有卡在“编译中”、无横向截断/重叠，示例列表、编辑器、输出均正常。关闭后 `pythonw` 退出码0。见[截图](assets/X-v0.1.0-XStudio-2026-12-19.png)。
- 本轮最终截图 SHA-256：X Studio `0a045bfb38b5e3bdfc710f5f9507f5dcf8ede0fbfc941c88d382fa582ac9595d`；原生窗口 `1f22b89f8ca9f7a25de3f2e6ce437f20851e16cea234d7ca3c5946c35bcecfec`。官方窗口 exe SHA-256 `d68a102581a344ef1f884629265dbbf07b4345c913fa7083d146af56be9aaf8a`；原生启动器 `bin\XStudio.exe` 629,550 B SHA-256 `a37802a13b24c1e093eb39a585b16bd1cbefcb0cc740a39e447c65d57a380a1b`。其余源码/样例哈希见 JSON。

## 5. 测试证据

| 命令（均 cwd `D:\office\X`） | 结果 |
|---|---|
| `D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_xlang -v` | 26 tests，全部通过：词法/全半角/CRLF、转义/有界字面量、语法与语义诊断、类型/作用域、优先级、分支/循环、后端注入、前端不依赖 g++、原生算术/溢出/除零、UTF-8/NUL/LF 精确输出、原生 GUI 控件文本 |
| `D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_xstudio -v` | 7 tests，全部通过：5示例目录同步、控制台与GUI样本真实构建/运行、真实 Tk withdrawn 工作流（编辑dirty/F6 IR/F5运行/输出状态） |
| `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests` | `Ran 230 tests in 51.499s` / `OK (skipped=1)`，即 **229 通过、0失败、0错误、1 既有符号链接权限跳过** |

- 构成：此前可复跑的 197（含 X0 及工具/旧 XB0、XB1、XB2、XB3、XCF 回归）+ 新增 `test_xlang` 26 + `test_xstudio` 7 = 230。旧 XCC0 及 23 条回归在早前已删除，不列入当前基线；旧片保留原貌，不把旧片口径当最新 X v0.1.0 语义。
- 纯前端独立性：`test_frontend_is_independent_of_gxx` 注入记录型 stub 后端；不调用 g++ 也能 `compile_to_ir/emit_source`。当前唯一注册后端为 `cpp`。

## 6. 失败、修正与回归留档

1. `test_xlang` 首跑 26 中 2 个测试期望错误：合法真实 TAB 应使用带真实 tab 的 `printif(\\t1)`；缺比较符 `while True:` 应返回 XV2020。只修测试，没有放松编译器规则。复跑全过。
2. X Studio 初版导入 `ImportError: ROOT`：改为从 `__file__` 所在包外路径定位，并避免从 `driver` 导入额外私有项。修复后短生命周期启动成功。
3. 初截图右栏卡在“编译中”：后台工作函数把 `build_ir` 返回的 `Path` 错当 `BuildResult`，异常发生前状态未恢复。修为按 `built.stat().st_size`、相对路径显示并处理错误；重新实跑截屏显示“运行成功”三行输出。
4. 编辑器深色主题细节：ttk 滚动条设为 dark 并隐藏 unnecessary horizontal；默认 flow 示例的单行字符串过长被窗口横向截断，拆成两行 `summary = ...` 和多行 `printif`，最终截图无截断。
5. `test_xstudio` 首跑发现把不存在的 `ROOT` 当预期导出、以及 overflow 输出期望漏掉表达式打印值的第二个 `+`；修测试预期后 7 全过。没有改产品语义适配错误预期。
6. 桌面自动枚举尝试（CUA listApps/getApp）未能枚举 Tk 新进程，一次调用超时；没有强制改变桌面/安全设置。之后用同一台机器上 Win32 `PrintWindow` + `EnumWindows/EnumChildWindows/GetWindowTextW/IsWindowVisible` + PIL 保存 PNG 实测并目视截图；进程由 `PostMessageW WM_CLOSE` 关闭、exit0。`bin\XStudio.exe --auto-run` 退出仅表示启动器交接成功，实际 GUI 由 `pythonw` 渲染与关闭，退出码单独检查。
7. 本轮无编译语义失败被隐瞒：所有失败测试/截图问题与修正都在上文列出；实际成功的原生输出按原字节保存在 JSON。

## 7. 存储与边界

- 仅写 `D:\office\X` 内；没有写/删/移动 AsterAI 任何目录，没有改系统盘/全局工具链/注册表/安全设置，没有下载、没有新第三方 Python 包、没有常驻后台服务，没有超基线具名实验。
- 2026-12-19 22:47:01 xdisk 快照：D free = **187,446,640,640 B**（远高于 107,374,182,400 B 底线）；X used = **19,038,706 B**（远低于 50,000,000,000 B 基线）；headroom = 80,072,458,240 B；`ok/floor_ok/baseline_ok=true`。本轮新增源码/文档/截图远小于 1MB；构建临时 C++/EXE（控制台样本约0.5MB/个、GUI约0.62MB）在仓库 `.tmp`（gitignore）滚动保存，`bin\XStudio.exe` 由启动器源码重建且被忽略。最终提交前快照与操作记录见 `docs/STORAGE-LEDGER.md`。
- 借用声明：`xlang`/X Studio 的 Python 实现、Tk 桌面窗口、g++ 代码生成/链接、C++/CRT/UCRT/Win32 输出及 `MessageBoxW` 全部临时借用、计划退出，不因命名 X v0.1.0 而冒充自有/原生化完成。自有贡献是语言前端/语义/IR/映射与 UI 编排；标准库与内核库后期以 X 慢慢自举添加。

## 8. 交付判定与后续

**已达成（工程预览）：**有可运行编译器、有可运行原生 UI 桌面工具、能真实编译并运行带原生窗口的 X 样本、测试与证据完整。**未达成（不冒称）：**正式原生化/换血、自举、完整语言特性、标准库实装与正式冻结。下一步由 Aster 决定先补哪一项已确认语言定义（如 `loint`、返回值/递归、`for`、`list`）或先实现另一可注入后端替换 g++；任何新语义先确认再实现。
