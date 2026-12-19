# X 编程语言

Aster 开源计划第二项目的工作区：`D:\office\X`。

- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
- 第二署名（代码开发支持）：**DSH Agent**

## 当前状态（2026-12-19 晚）

**今天的最小闭环已打通：X 源片段 → 自有小前端/静态检查/文本发射 → 借 g++ 编译为原生 Windows x64 `.exe` → 真实带窗口程序。** 这是 **XB3 实验首片**，不是完整 X、不是自举、不是自有标准库。

- **Aster 目标：**“继续补，争取今天研发出可编译有UI的X语言”；范围答复：“在选项1的情况下，尽可能最小闭环，且满足基础编译，其次防止Windows的防病毒报错”。选项 1 指真实原生 GUI 程序，不是工具链 Web 界面。
- **最新实现：** [`xb3.py`](xb3.py) 是 XB2 后继独立实验。支持有头固定求和 `dif`、有界 `int` 字面量与结果、单/双引号 `str` 字面量、字符串 `+` 拼接、`str(int)`、`printif` 的整数/字符串输出（追加 LF 并刷新），以及原型内建 `uibox(标题, 正文)`。
- **真实 GUI：** [`examples/xb3_ui_hello.x`](examples/xb3_ui_hello.x) 经 `xb3.py build` 生成原生 GUI 子系统 exe，Windows `MessageBoxW` 实际显示中文标题、正文和确定按钮；正文来自 X 源码的字符串与 `sum(1,2,3)` 的结果。关闭窗口后进程退出 0。原生窗口截图见 [XB3 证据 PNG](docs/evidence/assets/XB3-原生UI窗口-2026-12-19.png)。
- **真实字符串控制台：** [`examples/xb3_console_str.x`](examples/xb3_console_str.x) 生成原生控制台 exe，exit 0，stdout 原始字节以 `0a` 结束、无 `0d`，显示 `X 的字符串已经能进入程序：3\n`，stderr 空。
- **验收：** `tests.test_xb3` 21 条全过；全量 **166 条中 165 通过、1 条既有符号链接权限跳过**（`Ran 166 tests in 26.244s`，`OK (skipped=1)`）。旧 XB0/XB1/XB2、X0 与工具回归仍覆盖。XB2 只保留历史口径与证据，不按最新 `printif` LF 规则复验为合规实现。
- **归属与边界：** 词法、AST、相关检查、求值顺序、有界求和语义和 C++ 文本发射是自有实验代码；Python 3.14.2、g++ 16.2.0、CRT/UCRT、Win32 `MessageBoxW` 是**借宿主（计划退出）/系统工具/OS 边界**。`uibox` **是 DSH 临时原型内建，未获 Aster 标准库审定**，不在标准库定义稿中充当正式函数。
- **本片不支持的：** 普通用户变量/赋值、通用表达式、显式返回、条件、循环、`loint`、浮点、`str`/`list` 类型、输入、文件、模块、无头表面、递归/任意函数、自有库或自举；同一程序暂不能混用 `uibox` 与 `printif`。详见 [ADR-0013](docs/decisions/0013-XB3最小字符串与原生UI闭环.md)。

## 运行 XB3

```powershell
cd D:\office\X

# 控制台字符串示例
& 'D:\Dev\Python\python.exe' -B -X utf8 xb3.py build examples\xb3_console_str.x -o .tmp\xb3-console.exe
& '.\.tmp\xb3-console.exe'

# 原生 GUI 示例（正常打开消息框，点“确定”或关闭后退 0）
& 'D:\Dev\Python\python.exe' -B -X utf8 xb3.py build examples\xb3_ui_hello.x -o .tmp\xb3-ui-hello.exe
Start-Process '.\.tmp\xb3-ui-hello.exe'

# 专项与全量回归
& 'D:\Dev\Python\python.exe' -B -X utf8 -m unittest tests.test_xb3 -v
& 'D:\Dev\Python\python.exe' -B -X utf8 -m unittest discover -s tests -v
```

本片用标准 GNU g++ `-static` 链接最小 Windows 程序，避免依赖 PATH 上的 MinGW 运行 DLL；不做打包壳、混淆、联网、常驻或持久化。防误报策略只是最小化与本地实测，不保证所有杀毒软件、也不绕过 Windows 安全设置。详见 [XB3 证据（Markdown）](docs/evidence/XB3-字符串与原生UI接线-2026-12-19.md)。

## 路线速览

| 台阶 | 问题 | 当前事实 |
|---|---|---|
| XB0 | 真实名字能否接通自有前端 → 借 g++ → 原生运行？ | 已完成零参函数与字符串接线首片；21 条专项 |
| XB1 | 能否做旧口径计算？ | 历史实验；uint64 模加不符合正式 `int` 范围，只保留回归 |
| XB2 | 有界 `int` 求和/溢出是否可控？ | 已完成有界整数实验；历史 `printif` 无换行，保留原证据 |
| **XB3** | **能否让 X 源片段编译出真实原生 UI？** | **本轮最小闭环：字符串、`str(int)`、有界 `int` 求和、`printif` 或 `uibox`，实际弹窗并运行** |
| XB4 | X 能否读源码、写编译器并自举？ | 尚未；缺输入/文件、变量、控制流、集合等大量能力 |
| XB5 | 逐件替换 g++/Python/CRT/Win32 借用，最终固定点？ | 目标；未达 G4，不称独立/自有 |

## 定义进展与边界

- **策略：** [《开发策略》v0.4](docs/00-开发策略.md) 与 [ADR-0006](docs/decisions/0006-撤回xcc0改走半原最小闭环.md)：终点是自己的编译器、库、标准函数；当前先半原（自有前端/语义，借 C 族后端与 Python），库实验必须由 X 自己实现。旧 xcc0 已删除，不恢复。
- **标准库定义：** [定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md) 逐条保存 Aster 第一手原文；[标准库与函数定义 v0.2-draft](docs/specs/X-标准库与函数定义-v0.2.md) 是未冻结草案，仍有多项 U。Aster 已在 Word 中亲手加页的 `astdio.xh` 原文优先，原 Word 不改不重建（[ADR-0004](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)）。
- **内核编译库定义：** [内核编译库定义 v0.1-draft](docs/specs/X-内核编译库定义-v0.1.md) 与 [定义填空录内核专项](docs/specs/X-定义填空录-v0.1.md) 已按 Aster 15:39“提问式补全、遇争议优先简单可编译口径”恢复逐项补问；当前仅登记已答原文，不是完整规格或权限实现。
- **旧实验保留：** [xb2.py](xb2.py) 及证据保持原貌；[xb1.py](xb1.py)、[xb0.py](xb0.py)、[x.py](x.py) 与 `tools/xcore.py` 只作历史接线/参考回归，不替代 XB3。
- **证据入口：** [XB3 当前证据](docs/evidence/XB3-字符串与原生UI接线-2026-12-19.md)（[JSON](docs/evidence/XB3-字符串与原生UI接线-2026-12-19.json)）、[XB2 历史证据](docs/evidence/XB2-有界int与输出口径-2026-12-19.md)、[XB1 历史证据](docs/evidence/XB1-首片-int变参求和-2026-12-15.md)、[XB0 证据](docs/evidence/XB0-半原接线首片-2026-12-15.md)。
- **过程记录：** [历史册](docs/history/历史册.md)、[存储账本](docs/STORAGE-LEDGER.md)、[并线协议](docs/01-并线协议.md)、[最新决定 ADR-0013](docs/decisions/0013-XB3最小字符串与原生UI闭环.md)。

## 目录（节略）

```text
X/
├─ xb3.py                         # 当前 XB3 实验：字符串/有界 int/printif/uibox 原生 UI
├─ xb2.py, xb1.py, xb0.py         # 历史实验与回归，不冒充当前完整语言
├─ x.py                           # X0 旧参考入口
├─ examples/xb3_ui_hello.x        # 本轮真实 GUI 示例
├─ examples/xb3_console_str.x     # 本轮控制台字符串示例
├─ tests/                         # 166 条当前全量（含 XB3 21 条专项）
├─ docs/decisions/                # ADR-0001..0013
├─ docs/specs/                    # 逐项定义底稿、Aster 原稿、XB1 需求表
├─ docs/evidence/                 # 本轮与历史证据、UI 截图
├─ docs/history/历史册.md
├─ docs/STORAGE-LEDGER.md
└─ tools/                         # 存储守卫、X1 Word 保护、旧参考工具
```

## 存储红线（始终有效）

- 只写 `D:\office\X`；AsterAI 目录只读；不改系统盘/全局工具链/D 盘根；Aster 原 Word 不覆盖。
- D 盘可用始终 ≥ **100GiB（107,374,182,400 B）**；X 常态 ≤ **50GB（50,000,000,000 B，十进制）**。超基线仅限登记实验且绝不能破 100GiB。
- 最近快照（2026-12-19T22:10:38+08:00，文档/证据落盘后的提交前终测）：X 已用 `11,705,028 B`；D 盘可用 `187,454,214,144 B`，高于 100GiB 底线 `80,080,031,744 B`；ok/floor/baseline 全 true，无超基线实验。详见 [存储账本](docs/STORAGE-LEDGER.md)。

## 下一步

1. 继续按 Aster 的提问式补全，把标准库与内核编译库未定项逐条确认；未确认的词不擅自定型或实现。
2. XB3 之后先补能让“真实 X 程序”更有意义的缺口：源码文件读取、变量/赋值、返回与条件等；仍需 Aster 明示具体范围并另立 ADR，不从 C/Python 直觉自动扩语法。
3. 库实验必须由 X 实现；`uibox` 目前只是 DSH 借 Win32 的原型内建，不混入正式标准库定义。最终目标是逐件换血、自举，当前借用阶段不称完成。
