# X 编程语言

Aster 开源计划第二项目的工作区：`D:\office\X`。

- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
- 第二署名（代码开发支持）：**DSH Agent**

## 当前状态（2026-12-19 夜）

**编译框架首帧已接通：自有小前端 → 静态语义 → 类型化规范化 IR → 可替换后端契约 → 借 g++ 原生 `.exe` → 控制台/真实 Windows 窗口。** 这是 **XCF-0 实验首片**，不是完整 X、不是自有后端/标准库、不是自举，也不能称 G2/G4。

- **Aster 需求：**“构建框架，将后端分开，如果可能，前端和后端留出接口以便换血，不直接写入xcf中，xcf仅做x语言开发与实现，一切为X语言服务”。本轮据此另建 `xcf/`，没有改 `xb3.py` 或恢复 xcc0。
- **当前入口：** [`xcf/`](xcf/__init__.py)，`python -B -X utf8 -m xcf <命令>`。`check`、`ir`、`emit-cpp` 是纯前端命令，不需要 g++；`build` 调用当前唯一注册的 `cpp` 后端。`Compiler(backend=...)`、`Backend.info/prepare/emit/build` 与 [`backends/base.py`](xcf/backends/base.py) 是换后端的接口；后端只消费 `IRModule`，不依赖 Lexer/Parser/AST。
- **分层：** [`lexer.py`](xcf/lexer.py) + [`ast.py`](xcf/ast.py) + [`parser.py`](xcf/parser.py) → [`sema.py`](xcf/sema.py) → [`lower.py`](xcf/lower.py) / [`ir.py`](xcf/ir.py)（`xcf-ir/0.1`）→ [`backends/cpp.py`](xcf/backends/cpp.py) → g++。驱动 [`driver.py`](xcf/driver.py) 只编排；诊断/Token 在 [`diagnostics.py`](xcf/diagnostics.py)、[`tokens.py`](xcf/tokens.py)；CLI 在 [`__main__.py`](xcf/__main__.py)。
- **XCF-0 当前表面：** 可选 `#x headed`、`dif` 固定求和体、`int` 有界字面量与逐步加法（实验闭区间 `[-16,+16]`，越界诊断）、单/双引号单行 `str` 与已登记转义、`str + str`、`str(int表达式)`、`printif(整数/字符串)` 追加 LF 并刷新，以及原型内建 `uibox(标题, 正文)` → Win32 `MessageBoxW`。
- **真实控制台：** [`examples/xb3_console_str.x`](examples/xb3_console_str.x) 经 `xcf` 原生编译后 exit 0，stdout UTF-8 显示 `X 的字符串已经能进入程序：3\n`（末字节 `0a`，无 `0d`）、stderr 空。
- **真实原生 UI：** [`examples/xb3_ui_hello.x`](examples/xb3_ui_hello.x) 经 `xcf` 编译为原生 Windows GUI exe；实际启动、按窗口标题找到可见窗口、读取原生控件正文与“确定”按钮，`WM_CLOSE` 后 exit 0。截图见 [XCF 原生 UI 证据 PNG](docs/evidence/assets/XCF-原生UI首片-2026-12-19.png)。
- **验收：** `tests.test_xcf` 31 条全过；全量 **197 条中 196 通过、1 条既有符号链接权限跳过**（`Ran 197 tests in 32.802s`，`OK (skipped=1)`）。旧 XB0/XB1/XB2/XB3、X0 与工具回归仍覆盖；XB2 只保留历史口径与证据，不按最新 `printif` LF 规则复验为合规实现。
- **归属与边界：** 词法、AST、静态语义、IR/降级与 C++ 文本发射是自有实验代码；Python 3.14.2、g++ 16.2.0、CRT/UCRT、Win32 `MessageBoxW` 是**借宿主（计划退出）/系统工具/OS 边界**。`uibox` **是 DSH 临时原型内建，未获 Aster 标准库审定**，不在标准库定义稿中冒充正式函数。
- **本片不支持的：** 普通变量/赋值、通用运算符表达式、显式返回、条件、循环、递归/任意函数、`loint`、浮点、`list`、输入、文件、模块、无头表面、自有库或自举；同一程序暂不能混用 `uibox` 与 `printif`。XCF-0 是“为 X 扩起来的第一个框架”，不是“统一全部语法已完成”。详见 [ADR-0014](docs/decisions/0014-XCF0统一编译框架与半原接线.md)。

## 运行 XCF-0

```powershell
cd D:\office\X
$py = 'D:\Dev\Python\python.exe'

# 只看前端，不调用 g++（输出 CHECK OK ... / xcf-ir/0.1 JSON / C++ 文本）
& $py -B -X utf8 -m xcf check examples\xb3_console_str.x
& $py -B -X utf8 -m xcf ir examples\xb3_ui_hello.x -o .tmp\xcf-ui-ir.json
& $py -B -X utf8 -m xcf emit-cpp examples\xb3_ui_hello.x -o .tmp\xcf-ui.cpp

# 借 g++ 生成原生控制台 exe 并运行
& $py -B -X utf8 -m xcf build examples\xb3_console_str.x -o .tmp\xcf-console.exe
& '.\.tmp\xcf-console.exe'

# 借 g++ 生成原生 GUI exe（正常打开消息框，点“确定”或关闭后退 0）
& $py -B -X utf8 -m xcf build examples\xb3_ui_hello.x -o .tmp\xcf-ui.exe
Start-Process '.\.tmp\xcf-ui.exe'

# 专项与全量回归
& $py -B -X utf8 -m unittest tests.test_xcf -v
& $py -B -X utf8 -m unittest discover -s tests -v
```

当前 `cpp` 后端用 GNU g++ `-static` 链接最小 Windows 程序，避免依赖 PATH 上的 MinGW 运行 DLL；不做打包壳、混淆、联网、常驻或持久化。防误报策略只是最小化与本地实测，不保证所有杀毒软件、也不绕过 Windows 安全设置。详见 [XCF-0 证据（Markdown）](docs/evidence/XCF-0统一编译框架-2026-12-19.md)。

## 路线速览

| 台阶 | 问题 | 当前事实 |
|---|---|---|
| XB0 | 真实名字能否接通自有前端 → 借 g++ → 原生运行？ | 历史接线首片；21 条专项仍过 |
| XB1 | 能否做旧口径计算？ | 历史实验；uint64 模加不符合正式 `int` 范围 |
| XB2 | 有界 `int` 求和/溢出是否可控？ | 历史实验；旧 `printif` 无换行，保留原证据 |
| XB3 | 能否让 X 源片段编译出真实原生 UI？ | 已完成最小字符串/UI 接线；21 条专项仍过 |
| **XCF-0** | **前端/语义/IR 与后端能否分界，后端可替换且能实际产出原生程序？** | **本轮：包 `xcf/`、自有前端/IR、可注入后端、借 g++ 实跑控制台与原生 MessageBox；31 条专项全过** |
| XB4 | X 能否读源码、写编译器并自举？ | 尚未；缺输入/文件、变量、控制流、集合等大量能力 |
| XB5 | 逐件替换 g++/Python/CRT/Win32 借用，最终固定点？ | 目标；未达 G4，不称独立/自有 |

## 定义进展与边界

- **策略：** [《开发策略》v0.4](docs/00-开发策略.md) 与 [ADR-0006](docs/decisions/0006-撤回xcc0改走半原最小闭环.md)：终点是自己的编译器、库、标准函数；当前先半原（自有前端/语义，借 C 族后端与 Python），库实验必须由 X 自己实现。旧 xcc0 已删除，不恢复。
- **标准库定义：** [定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md) 逐条保存 Aster 第一手原文；[标准库与函数定义 v0.2-draft](docs/specs/X-标准库与函数定义-v0.2.md) 是未冻结草案，仍有多项 U。Aster 已在 Word 中亲手加页的 `astdio.xh` 原文优先，原 Word 不改不重建（[ADR-0004](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)）。
- **内核编译库定义：** [内核编译库定义 v0.1-draft](docs/specs/X-内核编译库定义-v0.1.md) 与 [定义填空录内核专项](docs/specs/X-定义填空录-v0.1.md) 已按 Aster 15:39“提问式补全、遇争议优先简单可编译口径”恢复逐项补问；当前仅登记已答原文，不是完整规格或权限实现。
- **旧实验保留：** [xb3.py](xb3.py) 与其原证据保持原貌；[xb2.py](xb2.py)、[xb1.py](xb1.py)、[xb0.py](xb0.py)、[x.py](x.py) 与 `tools/xcore.py` 只作历史接线/参考回归，不替代 XCF-0。
- **证据入口：** [XCF-0 当前证据](docs/evidence/XCF-0统一编译框架-2026-12-19.md)（[JSON](docs/evidence/XCF-0统一编译框架-2026-12-19.json)）、[XB3 历史证据](docs/evidence/XB3-字符串与原生UI接线-2026-12-19.md)、[XB2 历史证据](docs/evidence/XB2-有界int与输出口径-2026-12-19.md)、[XB1 历史证据](docs/evidence/XB1-首片-int变参求和-2026-12-15.md)、[XB0 证据](docs/evidence/XB0-半原接线首片-2026-12-15.md)。
- **过程记录：** [历史册](docs/history/历史册.md)、[存储账本](docs/STORAGE-LEDGER.md)、[并线协议](docs/01-并线协议.md)、[最新决定 ADR-0014](docs/decisions/0014-XCF0统一编译框架与半原接线.md)。

## 目录（节略）

```text
X/
├─ xcf/                            # 当前 XCF-0 可扩展编译框架（自有前端/语义/IR + 后端契约）
│  ├─ backends/base.py             # Backend 接口、BackendInfo、EmitOnlyBackend
│  ├─ backends/cpp.py              # 可替换的当前借用后端：IR→C++→g++
│  ├─ lexer.py parser.py ast.py    # 词法/语法/AST
│  ├─ sema.py lower.py ir.py       # 静态检查/降级/规范化 IR
│  └─ driver.py __main__.py        # 注入式驱动/CLI
├─ examples/xb3_*.x                # XCF-0 复用已验证的真实控制台/GUI X 源示例
├─ tests/test_xcf.py               # 31 条框架专项；当前全量 197 条
├─ xb3.py, xb2.py, xb1.py, xb0.py   # 历史实验与回归，不冒充完整语言
├─ x.py                            # X0 旧参考入口
├─ docs/decisions/                 # ADR-0001..0014
├─ docs/specs/                     # 逐项定义底稿、Aster 原稿、XB1 需求表
├─ docs/evidence/                  # 当前与历史证据、UI 截图
├─ docs/history/历史册.md
├─ docs/STORAGE-LEDGER.md
└─ tools/                          # 存储守卫、X1 Word 保护、旧参考工具
```

## 存储红线（始终有效）

- 只写 `D:\office\X`；AsterAI 目录只读；不改系统盘/全局工具链/D 盘根；Aster 原 Word 不覆盖。
- D 盘可用始终 ≥ **100GiB（107,374,182,400 B）**；X 常态 ≤ **50GB（50,000,000,000 B，十进制）**。超基线仅限登记实验且绝不能破 100GiB。
- 最近快照见 [存储账本](docs/STORAGE-LEDGER.md)：本轮 XCF-0 构建/测试/文档后 X 用量约 13.1 MB；D 盘可用约 174.58 GiB，高于 100GiB 底线约 74.58 GiB；ok/floor/baseline 全 true，无超基线实验。

## 下一步

1. 继续按 Aster 的提问式补全，把标准库与内核编译库未定项逐条确认；未确认的词不擅自定型或实现。
2. XCF-0 的下一步不是把旧 xcc0 的特性清单搬回来：扩展 X 表面须由 Aster 明示并另立 ADR，优先服务自举所需的数据/函数/控制能力；后端接口已实际可注入，后续可开发独立自有后端替换借用后端。
3. 库实验必须由 X 实现；`uibox` 目前只是 DSH 借 Win32 的原型内建，不混入正式标准库定义。最终目标是逐件换血、自举，当前借用阶段不称完成。
