# X 编程语言

Aster 开源计划第二项目的工作区：`D:\office\X`。

- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
- 第二署名（代码开发支持）：**DSH Agent**

## 当前状态（2026-12-19 深夜）· X v0.1.0 工程预览

**目标已跑出第一版真实闭环：X 源码 → 自有前端/语义/IR → 暂时借用 C++20/g++ 后端 → Windows 原生 `.exe`；同时有可实际使用的原生桌面编译器 UI「X Studio」。** 这是首个可编译、可运行并带编译器界面的工程预览，不是 X 语言、标准库、后端或自举的完成声明。

Aster 指令：“继续补，争取今天研发出可编译有UI的X语言”；“开始开发编译器+编译器UI，X语言库后期慢慢自举添加，此版本若成功，正式版本名为X v0.1.0争取原生化，但依旧允许临时借用C族和Python”。本轮采用 **X v0.1.0** 名称；是否达到正式定版/原生化验收由 Aster 判断，当前明确标为**工程预览**。

- **编译器入口：** [`xlang/`](xlang/__init__.py)，`python -B -X utf8 -m xlang <version|info|check|ir|emit-cpp|build>`。`check/ir/emit-cpp` 不需要 g++；`build` 才调用借用后端。
- **编译器 UI：** [`XStudio.pyw`](XStudio.pyw) / [`xlang/gui.py`](xlang/gui.py)，本机启动器 [`bin/XStudio.exe`](bin/XStudio.exe)（源码 [`tools/xstudio_launcher.cpp`](tools/xstudio_launcher.cpp)，二进制被 `.gitignore` 忽略，可按下方命令重建）。X Studio 提供深色三栏工作台、5 个内置示例、带行号和语法着色的编辑器、后台编译、输出/诊断面板、打开/保存/另存为、未保存确认、运行/生成 EXE/查看 IR。它是**用 Python/Tk 写的编译器工具**，不是由 X 自举的 UI。
- **已实现表面（原型口径，未冻结）：** 有头 `#x headed`；有界有符号 `int`（实验闭区间 `[-16,+16]`，字面量静态检查、算术运行期检查）；`str` 字面量与拼接、`str(int)`；普通局部变量/首次赋值、算术 `+ - * / %`、比较、`ifs/elif/else`、`while`；原有 `dif 名称(int/int……)：/名称=a+b+……` 固定求和函数；`printif` 追加 LF 并刷新；DSH 原型内建 `uibox(标题,正文)` → 原生 Win32 `MessageBoxW`。
- **实测产物：** `examples/x_v010_flow.x` 编译为本机控制台 PE，exit 0，输出 `X v0.1.0 · even=6, odd=4`、`add=11`、`precedence=7`；`examples/x_v010_window.x` 编译为 GUI PE，真实启动后原生窗口读到“你好，Aster！”及 `1 + 2 + 3 = 6`，WM_CLOSE 后 exit 0；`examples/x_v010_overflow.x` exit 4，已刷新输出保留，stderr 给 `XRT01` 越界诊断。
- **X Studio 实测：** 用本机启动器 `bin/XStudio.exe --auto-run` 启动，Tk 窗口真实可见；自动载入「分支与循环」示例，后台编译并运行，右侧显示“运行成功”、三行 stdout 与退出码 0。截图见 [X Studio 原生工作台](docs/evidence/assets/X-v0.1.0-XStudio-2026-12-19.png) 与 [X v0.1.0 原生窗口](docs/evidence/assets/X-v0.1.0-原生窗口-2026-12-19.png)。
- **测试：** `tests.test_xlang` 26 条全过；`tests.test_xstudio` 7 条全过；全量 `Ran 230 tests`，`OK (skipped=1)`（229 通过，1 条为既有符号链接权限跳过）。旧 XB0/XB1/XB2/XB3/XCF/X0 回归继续保留。
- **归属：** 词法、语法/AST、静态检查、类型化 `xcf-ir/0.2`、降级、IR→C++ 文本映射、诊断、CLI 与 X Studio 编排为项目自有实验代码；**Python 3.14.2、Tkinter、g++ 16.2.0、C++/CRT/UCRT、Win32 API 是借宿主/系统工具/OS 边界**，按 ADR-0005 的临时借用许可；后端仍是计划退出的借用件。`uibox` 是原型内建，**不是 Aster 审定的标准库函数**；`printif` 当前仍由生成的 C++/CRT 落输出，不是自有库完成。
- **尚未实现：** 完整 X 规范/无头表面；`loint`（定义已答，但编译器未接入，仅在越界诊断中提示它）；浮点、`list`、通用函数返回/递归、`for`、`andifs`/逻辑运算符、输入、文件、模块；标准库 `astdio.xh` 的实现；自有后端、自举、自有编译器 UI 工具链。`for`、`ruturn`/`return` 等当前明确拒绝或未接入，不静默当成宿主语义。

详见 [ADR-0015](docs/decisions/0015-Xv0.1.0编译器与XStudio工程预览.md) 与 [本轮证据](docs/evidence/X-v0.1.0-编译器与XStudio-2026-12-19.md)、[JSON](docs/evidence/X-v0.1.0-编译器与XStudio-2026-12-19.json)。

## 运行 X v0.1.0

```powershell
cd D:\office\X
$py = 'D:\Dev\Python\python.exe'

# 版本、后端与归属
& $py -B -X utf8 -m xlang version
& $py -B -X utf8 -m xlang info

# 纯前端：检查/查看类型化 IR/查看生成的 C++（不需要 g++）
& $py -B -X utf8 -m xlang check examples\x_v010_flow.x
& $py -B -X utf8 -m xlang ir examples\x_v010_flow.x -o .tmp\flow-ir.json
& $py -B -X utf8 -m xlang emit-cpp examples\x_v010_flow.x -o .tmp\flow.cpp

# 生成并运行真实原生控制台 exe
& $py -B -X utf8 -m xlang build examples\x_v010_flow.x -o .tmp\flow.exe
& .\.tmp\flow.exe

# 生成并启动真实原生窗口 exe（点“确定”或关闭后退 0）
& $py -B -X utf8 -m xlang build examples\x_v010_window.x -o .tmp\window.exe
Start-Process .\.tmp\window.exe

# 编译器桌面 UI（二进制不存在时先按下方命令重建）
Start-Process .\bin\XStudio.exe
# 或直接：& 'D:\Dev\Python\pythonw.exe' -B -X utf8 -m xlang.gui

# 专项与全量回归
& $py -B -X utf8 -m unittest tests.test_xlang -v
& $py -B -X utf8 -m unittest tests.test_xstudio -v
& $py -B -X utf8 -m unittest discover -s tests
```

重建桌面启动器（产物在 `.gitignore` 中，不提交 EXE）：

```powershell
& 'D:\Dev\C-MSYS\ucrt64\bin\g++.exe' -std=c++20 -O2 -Wall -Wextra -pedantic -static -municode -mwindows `
  tools\xstudio_launcher.cpp -o bin\XStudio.exe
```

## 路线速览

| 台阶 | 问题/结果 | 当前定位 |
|---|---|---|
| X0/XB0/XB1/XB2 | 旧接线、整数求和与口径探针 | 历史参考/回归，不冒充新编译器 |
| XB3 | 最小字符串 + 原生 MessageBox 闭环 | 已完成的历史实验 |
| XCF-0 | 统一框架、类型化 IR、可注入后端契约 | 历史框架首帧，仍保留 |
| **X v0.1.0 预览** | **可编译有 UI 的 X：编译器 + X Studio** | **本轮主线：变量/控制流/有界算术/str/原生窗口/桌面 IDE** |
| 后续 | 语言库/更多定义、自有后端、换血与自举 | 目标；库后期慢慢自举添加，当前不称自有完成 |

## 定义进展与边界

- **策略：** [《开发策略》v0.4 及后续执行更新](docs/00-开发策略.md)；总目标是自己的编译器、库、标准函数，半原先行、逐件换血，库实验最终必须用 X 自己实现。
- **标准库定义：** [定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md) 保存 Aster 第一手原文；[标准库与函数定义 v0.2-draft](docs/specs/X-标准库与函数定义-v0.2.md) 是未冻结草案。Aster 亲手加页的 Word 原稿不改不重建（[ADR-0004](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)）。
- **内核编译库定义：** [内核编译库定义 v0.1-draft](docs/specs/X-内核编译库定义-v0.1.md) 仍只登记已答原文，不是完整规格或权限实现。
- **历史保留：** `xcf/`、`xb3.py`、`xb2.py`、`xb1.py`、`xb0.py`、`x.py` 与原测试/证据保留；`xlang/` 是本轮新增主线，不恢复已删除的 xcc0，不改 AsterAI。
- **过程记录：** [历史册](docs/history/历史册.md)、[存储账本](docs/STORAGE-LEDGER.md)、[并线协议](docs/01-并线协议.md)、[最新决定 ADR-0015](docs/decisions/0015-Xv0.1.0编译器与XStudio工程预览.md)。

## 目录（节略）

```text
X/
├─ xlang/                     # X v0.1.0 编译器（自有前端/语义/类型化 IR/借用 C++ 后端）
│  ├─ lexer.py parser.py ast.py sema.py
│  ├─ ir.py lower.py backends/base.py backends/cpp.py
│  ├─ driver.py __main__.py
│  └─ gui.py                  # X Studio 桌面编译器 UI（Python/Tk，借用宿主）
├─ XStudio.pyw                # UI 模块入口
├─ bin/XStudio.exe            # 本机构建的原生启动器（不进 Git，可由 tools/xstudio_launcher.cpp 重建）
├─ tools/xstudio_launcher.cpp
├─ examples/x_v010_*.x        # hello / sum / flow / window / overflow 官方示例
├─ tests/test_xlang.py        # 26 条编译器专项
├─ tests/test_xstudio.py      # 7 条 X Studio/样例/原生 PE 回归
├─ xcf/ xb3.py xb2.py xb1.py xb0.py x.py   # 历史框架与实验回归
├─ docs/decisions/            # ADR-0001..0015
├─ docs/specs/               # Aster 原稿、逐项定义底稿、需求表
├─ docs/evidence/            # 当前与历史证据、截图
├─ docs/history/历史册.md
├─ docs/STORAGE-LEDGER.md
└─ tools/                    # 存储守卫、文档检查、构建辅助
```

## 存储红线（始终有效）

- 只写 `D:\office\X`；AsterAI 目录只读；不改系统盘/全局工具链/D 盘根；Aster 原 Word 不覆盖。
- D 盘可用始终 ≥ **100GiB（107,374,182,400 B）**；X 常态 ≤ **50GB（50,000,000,000 B，十进制）**。超基线仅限登记实验且绝不能破 100GiB。
- 本轮最终快照与结论见 [存储账本](docs/STORAGE-LEDGER.md) 和 [本轮证据 JSON](docs/evidence/X-v0.1.0-编译器与XStudio-2026-12-19.json)；无下载、无第三方包、CPU-only、无超基线实验。

## 下一步

1. 由 Aster 审阅 X v0.1.0 工程预览；需要扩充/修订的语法与库名继续逐项确认，不从 C/Python 同名推断。
2. `loint` 已定义但未实现；`for`、通用函数返回/递归、逻辑运算、`list`、输入/文件等后续按已答定义逐片实现并补测试。
3. 库后期慢慢以 X 自举添加；编译器 UI 与后端当前借用 Python/Tk 与 g++，后续按可验收阶段换血，最终目标是自有编译器/库/标准函数与自举。当前不称完整 X、G4 或原生化完成。
