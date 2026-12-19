# X 编程语言

Aster 开源计划第二项目的工作区：`D:\office\X`。

- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
- 第二署名（代码开发支持）：**DSH Agent**

## 重要告知：早期版本 · 可执行程序 · 没有数字证书

**X 语言与 X Studio 目前是早期版本，是可执行程序，我们没有数字证书。**

- **早期版本：** 当前是 X v0.1.0 Beta 工程预览，功能/兼容性不完整，是早期软件，不是稳定版、完整语言或安全审计背书，仍可能有缺陷或发生不兼容变更。
- **可执行程序：** 交付或生成物包含 Windows PE 可执行文件（`.exe`），例如 X Studio 启动器和编译器生成的程序；执行前请自行评估风险。
- **没有数字证书：** 项目没有 Authenticode 代码签名证书，无法证明“已验证发布者”。Windows SmartScreen、系统或防病毒软件可能显示未知发布者或安全提示。请只从独立 X 仓库的正式发布渠道取得并核对版本/哈希，不要为运行软件而关闭安全防护。本项目不承诺适合生产、关键或高安全场景。

完整口径见 [重要告知与自举原始时代宣言](docs/releases/自举原始时代宣言-2026-12-19.md) 与 [ADR-0019](docs/decisions/0019-自举原始时代与发布告知.md)。

> **自举原始时代已开启。** Aster-ded（Aster）于 2026-12-19 宣告：“经过我们的共同合作努力现在起，X 语言（X Studio）正式进入自举原始时代”。这是 Aster 对当前发展阶段的正式命名与方向宣告，**不是自举已完成的技术验收**；现有标准库/后端等借用边界仍如实保留。

> **当前自举实践暂走有头模式（2026-12-20）。** Aster 确认：“有头模式可用，暂用有头模式自举，后期无头模式接通后，编译将会简单化。”当前实测有头检查、构建与原生运行均成功；`#x headless` 仍以 `XV2003` 明确拒绝，无头尚未接线。暂用有头不代表双模式均可用，也不代表自举已完成；见 [ADR-0020](docs/decisions/0020-暂用有头模式自举.md) 与 [双模式自检证据](docs/evidence/X-双模式可用性与暂用有头路线自检-2026-12-20.md)。

**正式发布入口（2026-12-20 00:02–00:03 +08:00 已推送并复核）：** [GitHub · Aster-CN/X-Studio](https://github.com/Aster-CN/X-Studio) 与 [Gitee · Aster-home/X-Studio](https://gitee.com/Aster-home/X-Studio)。两处独立的 X 仓库均已有 `main` 与附注标签 `v0.1.0-beta`；实际提交、标签对象、推送日志和发布回执见[GitHub/Gitee 发布回执](docs/evidence/X-v0.1.0-beta-GitHub-Gitee发布回执-2026-12-19.md)。GitHub/Gitee 是镜像托管，不是 AsterAI 仓库。

## 当前状态（2026-12-20 凌晨）· X v0.1.0 Beta（含发布后 UI 修复）

**Aster 已祝贺并授权 Beta 发布：“现在确保最小功能完整，允许发布到git上，版本为beta”。本版把已经跑通的最小闭环冻结为 X v0.1.0 Beta，不新增语言表面。** 闭环是：X 源码 → 自有前端/语义/IR → 暂时借用 C++20/g++ 后端 → Windows 原生 `.exe`；同时有可实际使用的原生桌面编译器 UI「X Studio」。这是 Beta 工程预览，不是 X 语言、标准库、后端或自举的完成声明。

Aster 先前的定名：“开始开发编译器+编译器UI，X语言库后期慢慢自举添加，此版本若成功，正式版本名为X v0.1.0争取原生化，但依旧允许临时借用C族和Python”。当前版本标识：**发布标签 `v0.1.0-beta`，编译器 `0.1.0-beta`，发布通道 `beta`，显示名 `X v0.1.0 Beta`**；语言版本核心标识仍为 `X v0.1.0`，IR 格式仍为 `xcf-ir/0.2`，因此旧样例输出的 `X v0.1.0` 与旧证据保持原貌。Beta 授权见 [ADR-0016](docs/decisions/0016-Xv0.1.0Beta发布与版本标识.md)，发布说明见 [v0.1.0-beta 发布说明](docs/releases/X-v0.1.0-beta.md) 与 [CHANGELOG](CHANGELOG.md)。

- **编译器入口：** [`xlang/`](xlang/__init__.py)，`python -B -X utf8 -m xlang <version|info|check|ir|emit-cpp|build>`。`check/ir/emit-cpp` 不需要 g++；`build` 才调用借用后端。
- **编译器 UI：** [`XStudio.pyw`](XStudio.pyw) / [`xlang/gui.py`](xlang/gui.py)，本机启动器 [`bin/XStudio.exe`](bin/XStudio.exe)（源码 [`tools/xstudio_launcher.cpp`](tools/xstudio_launcher.cpp) 与 [`tools/xstudio.rc`](tools/xstudio.rc)，二进制被 `.gitignore` 忽略，可按下方命令重建）。X Studio 提供深色三栏工作台、5 个内置示例、带行号和语法着色的编辑器、后台编译、输出/诊断面板、打开/保存/另存为、未保存确认、运行/生成 EXE/查看 IR；**2026-12-20 修复补上工具栏“新建”与 `Ctrl+N`**，新文件为以 `#x headed` 开头、可直接编译运行的有头模板，取消询问会保留未保存内容。Beta 版窗口标题、品牌区、启动日志和 `version` 输出均标明 Beta。它是**用 Python/Tk 写的编译器工具**，不是由 X 自举的 UI。
- **X 语言字典命令：** 在 X Studio 右栏底部的“命令”栏输入 `/?` 或 `help` 后按 Enter，打开可搜索的[X 语言字典](xlang/dictionary.py)窗口。Aster 原先把帮助命令写作 `holp`，随后指出可能为笔误并要求修改，最终标准拼写为 `help`；X 语言的英文标准名为 **X Studio**。15 条词条中 14 条“本版可用”覆盖当前真实语法、可编译示例与边界，1 条只列尚未实现的规划；全部可用示例通过当前前端回归。字典是只读工具窗口，不修改编辑器源码、不清空已有编译输出，不是新语言表面。见 [ADR-0017](docs/decisions/0017-XStudio语言字典与命令.md)。
- **桌面图标与快捷方式：** Aster 明确授权“在C盘注册图标，拉一个快捷方式到桌面，git那边等待指令”。已把七帧青绿白 X 图标装到 `C:\Users\22685\AppData\Local\XStudio\XStudio.ico`，在桌面创建 `X Studio.lnk`（目标 `bin\XStudio.exe`、工作目录仓库根、引用该图标）；实际 Shell 取图标、从 `.lnk` 启动及关闭退 0 均验证，主窗与字典 Toplevel 也使用同一 X 图标。图标资产见 [`assets/`](assets/xstudio.ico)，只授权写 C 盘这两处，不改注册表/全局工具链。Aster 随后确认 Git 两端已准备就绪，本增量纳入正式发布标签；推送回执见[Git 发布回执](docs/evidence/X-v0.1.0-beta-GitHub-Gitee发布回执-2026-12-19.md)。见 [ADR-0018](docs/decisions/0018-XStudio桌面图标与快捷方式.md)。**2026-12-20 修复：** 原启动器没有嵌入 Win32 图标资源，也没有显式 AppUserModelID，运行中的任务栏沿用了宿主样式。现启动器已嵌入 `assets/xstudio.ico` 并在创建子进程前声明 `Aster.XStudio`，GUI 在首窗之前声明同一身份；只给既有桌面快捷方式补上该 AppID，目标和图标位置不变。从桌面快捷方式真实启动后，任务栏高亮已实测为青绿白 X；主窗与字典标题栏也正常。见 [ADR-0021](docs/decisions/0021-XStudio新建文件与任务栏身份修复.md) 与[修复证据](docs/evidence/XStudio-新建与任务栏图标修复-2026-12-20.md)。
- **已实现表面（原型口径，未冻结）：** 有头 `#x headed`；有界有符号 `int`（实验闭区间 `[-16,+16]`，字面量静态检查、算术运行期检查）；`str` 字面量与拼接、`str(int)`；普通局部变量/首次赋值、算术 `+ - * / %`、比较、`ifs/elif/else`、`while`；原有 `dif 名称(int/int……)：/名称=a+b+……` 固定求和函数；`printif` 追加 LF 并刷新；DSH 原型内建 `uibox(标题,正文)` → 原生 Win32 `MessageBoxW`。五个内置示例源码首行均为 `#x headed`，并由当前有头前端成功编译；无头 `#x headless` 仍未接线（`XV2003`）。为消除误解，侧栏标明“有头示例程序”，编辑器标题栏显示“● 有头模式 · #x headed”；这不是新增语言表面。
- **实测产物：** `examples/x_v010_flow.x` 编译为本机控制台 PE，exit 0，输出 `X v0.1.0 · even=6, odd=4`、`add=11`、`precedence=7`；`examples/x_v010_window.x` 编译为 GUI PE，真实启动后原生窗口读到“你好，Aster！”及 `1 + 2 + 3 = 6`，WM_CLOSE 后 exit 0；`examples/x_v010_overflow.x` exit 4，已刷新输出保留，stderr 给 `XRT01` 越界诊断。这些功能口径在 Beta 版本标识改动中保持不变，并重新由全量回归覆盖。
- **X Studio 实测：** 用本机启动器 `bin/XStudio.exe --auto-run` 启动，Tk 窗口真实可见；自动载入「分支与循环」示例，后台编译并运行，右侧显示“运行成功”、三行 stdout 与退出码 0。发布前补强后再次实启，命令栏提示可读、`/?` 与 `help` 字典窗口和搜索已截图验收，关闭 UI 与启动器均退 0。Beta 截图见 [X Studio Beta 原生工作台](docs/evidence/assets/X-v0.1.0-beta-XStudio-2026-12-19.png)、[命令栏](docs/evidence/assets/X-v0.1.0-beta-XStudio-命令栏-2026-12-19.png)、[语言字典](docs/evidence/assets/X-v0.1.0-beta-X语言字典-2026-12-19.png)与[搜索 while](docs/evidence/assets/X-v0.1.0-beta-字典搜索-2026-12-19.png)；前一预览版截图保留为历史证据。
- **测试：** `tests.test_xlang` 26 条全过；`tests.test_xstudio` 9 条全过；`tests.test_dictionary` 8 条全过；`tests.test_xstudio_icon` 4 条全过；全量 `Ran 244 tests in 50.171 s`，`OK (skipped=1)`（243 通过，1 条为既有符号链接权限跳过）。其中版本断言核对 `0.1.0-beta` 与 `beta` 通道，X Studio 标题实际断言含 `Beta`，Tk 实窗断言已应用 X 图标；增补新建按钮/快捷键、有头模板可编译、取消新建不丢改动、五示例有头标识以及原生启动器图标资源/AppID 一致性回归。旧 XB0/XB1/XB2/XB3/XCF/X0 回归继续保留。
- **归属：** 词法、语法/AST、静态检查、类型化 `xcf-ir/0.2`、降级、IR→C++ 文本映射、诊断、CLI 与 X Studio 编排为项目自有实验代码；**Python 3.14.2、Tkinter、g++ 16.2.0、C++/CRT/UCRT、Win32 API 是借宿主/系统工具/OS 边界**，按 ADR-0005 的临时借用许可；后端仍是计划退出的借用件。`uibox` 是原型内建，**不是 Aster 审定的标准库函数**；`printif` 当前仍由生成的 C++/CRT 落输出，不是自有库完成。
- **尚未实现：** 完整 X 规范/无头表面；`loint`（定义已答，但编译器未接入，仅在越界诊断中提示它）；浮点、`list`、通用函数返回/递归、`for`、`andifs`/逻辑运算符、输入、文件、模块；标准库 `astdio.xh` 的实现；自有后端、自举、自有编译器 UI 工具链。`for`、`ruturn`/`return` 等当前明确拒绝或未接入，不静默当成宿主语义。

实现沿革见 [ADR-0015](docs/decisions/0015-Xv0.1.0编译器与XStudio工程预览.md)，Beta 发布口径见 [ADR-0016](docs/decisions/0016-Xv0.1.0Beta发布与版本标识.md)，发布前语言字典见 [ADR-0017](docs/decisions/0017-XStudio语言字典与命令.md)，桌面图标与快捷方式见 [ADR-0018](docs/decisions/0018-XStudio桌面图标与快捷方式.md)，自举原始时代宣告与发布告知见 [ADR-0019](docs/decisions/0019-自举原始时代与发布告知.md)，发布后 UI 修复见 [ADR-0021](docs/decisions/0021-XStudio新建文件与任务栏身份修复.md)；前一阶段工程验收记录为 [预览证据](docs/evidence/X-v0.1.0-编译器与XStudio-2026-12-19.md)、[JSON](docs/evidence/X-v0.1.0-编译器与XStudio-2026-12-19.json)，首次 Beta 复验见 [Beta 证据](docs/evidence/X-v0.1.0-beta发布验收-2026-12-19.md)、[JSON](docs/evidence/X-v0.1.0-beta发布验收-2026-12-19.json)，最终字典补强复验见 [字典命令证据](docs/evidence/X-v0.1.0-beta语言字典命令-2026-12-19.md)、[JSON](docs/evidence/X-v0.1.0-beta语言字典命令-2026-12-19.json)，图标增量见 [图标与快捷方式证据](docs/evidence/XStudio-桌面图标与快捷方式-2026-12-19.md)、[JSON](docs/evidence/XStudio-桌面图标与快捷方式-2026-12-19.json)，2026-12-20 UI 修复见[修复证据](docs/evidence/XStudio-新建与任务栏图标修复-2026-12-20.md)、[JSON](docs/evidence/XStudio-新建与任务栏图标修复-2026-12-20.json)，最终对外发布记录见 [Git 发布回执](docs/evidence/X-v0.1.0-beta-GitHub-Gitee发布回执-2026-12-19.md)。

## 运行 X v0.1.0 Beta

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
# UI 内：工具栏“新建”或 Ctrl+N 创建合法有头模板；取消未保存询问不丢编辑
# UI 内：右栏底部“命令”输入 /? 或 help，按 Enter 打开并搜索 X 语言字典

# 专项与全量回归
& $py -B -X utf8 -m unittest tests.test_xlang -v
& $py -B -X utf8 -m unittest tests.test_xstudio -v
& $py -B -X utf8 -m unittest discover -s tests
```

重建桌面启动器（图标资源已纳入版本控制，产物在 `.gitignore` 中，不提交 EXE）：

```powershell
$bin = 'D:\Dev\C-MSYS\ucrt64\bin'
New-Item -ItemType Directory -Path .tmp -Force | Out-Null
& "$bin\windres.exe" -I tools -i tools\xstudio.rc -O coff -o .tmp\xstudio_icon.o
& "$bin\g++.exe" -std=c++20 -O2 -Wall -Wextra -pedantic -static -municode -mwindows `
  tools\xstudio_launcher.cpp .tmp\xstudio_icon.o -o .tmp\XStudio-new.exe
Copy-Item .tmp\XStudio-new.exe bin\XStudio.exe -Force
```

启动器与 GUI 都显式使用 `Aster.XStudio` 作为任务栏身份；若手动重新创建桌面快捷方式，其目标应指向这份新构建的 `bin\XStudio.exe`。图标嵌入只解决呈现，不代表代码签名。

## 路线速览

| 台阶 | 问题/结果 | 当前定位 |
|---|---|---|
| X0/XB0/XB1/XB2 | 旧接线、整数求和与口径探针 | 历史参考/回归，不冒充新编译器 |
| XB3 | 最小字符串 + 原生 MessageBox 闭环 | 已完成的历史实验 |
| XCF-0 | 统一框架、类型化 IR、可注入后端契约 | 历史框架首帧，仍保留 |
| **X v0.1.0 Beta** | **可编译有 UI 的 X：编译器 + X Studio；冻结已有最小闭环** | **当前发布：变量/控制流/有界算术/str/原生窗口/桌面 IDE；语言核心标识仍为 X v0.1.0** |
| 后续 | 语言库/更多定义、自有后端、换血与自举 | 目标；库后期慢慢自举添加，当前不称自有完成 |

## 定义进展与边界

- **策略：** [《开发策略》v0.4 及后续执行更新](docs/00-开发策略.md)；总目标是自己的编译器、库、标准函数，半原先行、逐件换血，库实验最终必须用 X 自己实现。
- **标准库定义：** [定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md) 保存 Aster 第一手原文；[标准库与函数定义 v0.2-draft](docs/specs/X-标准库与函数定义-v0.2.md) 是未冻结草案。Aster 亲手加页的 Word 原稿不改不重建（[ADR-0004](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)）。
- **内核编译库定义：** [内核编译库定义 v0.1-draft](docs/specs/X-内核编译库定义-v0.1.md) 仍只登记已答原文，不是完整规格或权限实现。
- **历史保留：** `xcf/`、`xb3.py`、`xb2.py`、`xb1.py`、`xb0.py`、`x.py` 与原测试/证据保留；`xlang/` 是本轮新增主线，不恢复已删除的 xcc0，不改 AsterAI。
- **过程记录：** [历史册](docs/history/历史册.md)、[存储账本](docs/STORAGE-LEDGER.md)、[并线协议](docs/01-并线协议.md)、[最新决定 ADR-0021](docs/decisions/0021-XStudio新建文件与任务栏身份修复.md)、[CHANGELOG](CHANGELOG.md)。

## 目录（节略）

```text
X/
├─ xlang/                     # X v0.1.0 Beta 编译器（自有前端/语义/类型化 IR/借用 C++ 后端）
│  ├─ lexer.py parser.py ast.py sema.py
│  ├─ ir.py lower.py backends/base.py backends/cpp.py
│  ├─ driver.py __main__.py dictionary.py
│  └─ gui.py                  # X Studio 桌面编译器 UI（Python/Tk，借用宿主）
├─ XStudio.pyw                # UI 模块入口
├─ bin/XStudio.exe            # 本机构建的原生启动器（不进 Git，可由 tools/xstudio_launcher.cpp 重建）
├─ assets/xstudio.ico         # 七帧应用图标；xstudio-256.png 为预览
├─ tools/xstudio_launcher.cpp  tools/xstudio.rc  tools/make_xstudio_icon.py
├─ examples/x_v010_*.x        # hello / sum / flow / window / overflow 官方示例
├─ tests/test_xlang.py        # 26 条编译器专项
├─ tests/test_xstudio.py      # 9 条 X Studio/样例/新建/有头标识/原生 PE 回归
├─ tests/test_dictionary.py   # 8 条语言字典与命令回归
├─ tests/test_xstudio_icon.py # 4 条 ICO/预览/原生资源与 AppID 回归
├─ xcf/ xb3.py xb2.py xb1.py xb0.py x.py   # 历史框架与实验回归
├─ docs/decisions/            # ADR-0001..0021
├─ docs/releases/             # 版本发布说明
├─ CHANGELOG.md               # 变更录
├─ docs/specs/               # Aster 原稿、逐项定义底稿、需求表
├─ docs/evidence/            # 当前与历史证据、截图
├─ docs/history/历史册.md
├─ docs/STORAGE-LEDGER.md
└─ tools/                    # 存储守卫、文档检查、构建辅助
```

## 存储红线（始终有效）

- 只写 `D:\office\X`；AsterAI 目录只读；不改系统盘/全局工具链/D 盘根；Aster 原 Word 不覆盖。唯一例外是 2026-12-19 Aster 明确授权的用户级图标 `C:\Users\22685\AppData\Local\XStudio\XStudio.ico` 与桌面 `X Studio.lnk`；未写注册表。
- D 盘可用始终 ≥ **100GiB（107,374,182,400 B）**；X 常态 ≤ **50GB（50,000,000,000 B，十进制）**。超基线仅限登记实验且绝不能破 100GiB。
- 本轮最终快照与结论见 [存储账本](docs/STORAGE-LEDGER.md) 和 [最新 UI 修复证据 JSON](docs/evidence/XStudio-新建与任务栏图标修复-2026-12-20.json)；无下载、无第三方包、CPU-only、无超基线实验。

## Beta 发布与下一步

1. **Beta、字典、图标与时代宣告纳入最终发布：** 附注标签 `v0.1.0-beta` 覆盖已实测的最小闭环、`/?`/`help` 语言字典命令、图标/快捷方式集成、早期版本告知与 Aster 的“自举原始时代”宣告。Aster 已确认 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 就绪并授权推送；X 使用独立仓库，不推送到 AsterAI。2026-12-20 00:02–00:03 已向两处 `main` 与标签实际推送成功，并经两处 `git ls-remote` 核验；实际远端、提交/标签哈希与核验结果以[Git发布回执](docs/evidence/X-v0.1.0-beta-GitHub-Gitee发布回执-2026-12-19.md)为准。
2. **图标与快捷方式：** 已装用户图标、桌面 `.lnk`，应用与字典标题栏均显示 X 标识；仓库提交图标资产、生成器、测试与 GUI 集成。2026-12-20 修复了运行中任务栏沿用宿主样式的问题：启动器嵌入图标和显式 AppID、GUI 同身份、既有桌面快捷方式补 AppID；同一快捷方式真实启动后任务栏高亮已验证为 X。本机原生启动器仍在 `.gitignore`，由仓库源码重建；它是**未签名的早期可执行程序**，告示见上。
3. **发布后 UI 修复：** `main` 已包含“新建”/`Ctrl+N`、合法有头新文件模板和更显著的“有头示例程序 / ● 有头模式 · #x headed”标识。五个内置示例均本来以 `#x headed` 开头，本轮没有伪造无头→有头的代码修复；有头标签是可用性澄清。版本标识仍 `0.1.0-beta`，`v0.1.0-beta` 标签不移动，修复提交在其后推进 `main`。
4. 由 Aster 试用 Beta 并决定后续优先项；需要扩充/修订的语法与库名继续逐项确认，不从 C/Python 同名推断。
5. `loint` 已定义但未实现；`for`、通用函数返回/递归、逻辑运算、`list`、输入/文件等后续按已答定义逐片实现并补测试。库后期慢慢以 X 自举添加；编译器 UI 与后端当前借用 Python/Tk 与 g++，后续按可验收阶段换血，最终目标是自有编译器/库/标准函数与自举。当前不称完整 X、稳定版、G4 或原生化完成。
