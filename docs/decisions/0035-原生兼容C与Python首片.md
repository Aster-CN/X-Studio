# ADR-0035 · C/Python 原生兼容首片与借用回退边界

- 日期：2026-12-21
- 状态：已实装并在本轮验收；限域子集，不冻结完整语言语义、不移动发布标签
- 授权：Aster m13232 本轮专项 ¥5：“优先确保 X Studio 可以不借助其他语言即可原生编译 X 语言，随后再继续原生兼容 C 和 Python 文件的打开与编译，考虑到工程庞大，本次专项定向 ￥5 额度，啃掉这块硬骨头”。
- 第一署名：Aster-ded（Aster）；代码开发支持：DSH Agent。
- 前置：ADR-0034 的原生 X 首片已完成；本轮不撤回 native X 默认，不修改其安全语义。

## 1. 决定

在同一个 X Studio 中，把 C 与 Python 的一小块**明确公开的兼容子集**接入自有 `X-0.1.3` / `xcf-ir/0.2` 前端与 `native-x64` 后端：从 C/Python 源码构造同一个类型化 IRModule，直接由 `NativeBackend` 生成 Windows PE32+。该子集生成/运行不调用 GCC、g++、MSVC、ld/as、CPython 或 MinGW/CRT。

这是一块可执行、可检验的**原生兼容首片**，不是完整 C11/Python 编译器。解析和 GUI 仍运行于随包的借用 CPython/Tk 种子；X Studio 自身尚未全部去 Python 化。子集外若语法合法，只允许显式借用回退（C 用本机 GCC；Python 用随包 CPython），并在界面/输出说明借用归属；宿主不可用则保留编辑、不产出假成功。native 成功绝不悄悄转交宿主。

## 2. 实现

- 新增 `xlang/native_compat.py: compile_module(language, text, label) -> IRModule`，仅接受 `C` / `Python`。返回已显式标为原生兼容子集模式的 IR，供默认 `NativeBackend().build(module, output)` 消费；`build()` 是 CLI 便捷入口。C 的裸注释/字符串/转义由小词法器处理；Python 采用标准库 `ast.parse` 后再做静态类型与可用节点白名单限制。
- `xlang/multilang.py`：`native_badge`、`native_compatible`、`run_native_action`、`run_language_action` 串起首片；native 编译到独立随机名 PE；native 超子集诊断仅在显式 host 路径成功后不冒充 native，失败时同时保留原生原因与借用原因。结果对象 `HostOutcome.native` 区分生成归属。
- `xlang/__main__.py`：增加 `native-compat {c,python} SOURCE -o OUTPUT`，输出 `backend=native-x64` 和子集名；不改默认 X 的命令面。
- `xlang/gui.py`：C/Python 模式先试 native 子集，成功徽标/输出写“自有原生后端（无 GCC 生成）”或“原生 x64（产物不运行 CPython）”；缺失 GCC/CPython 不再阻断该子集。非 native 或超子集仍探测/借用宿主并显示“仅可编写”降级。修复 native 设置依赖后旧宿主徽标残留的显示顺序问题。
- 新增 `tests/test_native_compat.py` 10 条；更新 `test_multilang.py`、`test_host_dependencies.py` 的旧“C/Python 仍借宿主”断言为“原生子集成功、缺宿主仍可运行”。

## 3. 当前真实范围（不扩大解读）

- **C 首片：** 只支持 `#include <stdio.h>`、`int main(void)` / `int main()`、字符串字面量的 `printf`（无 `%` 格式且须以换行结尾，IR 输出追加 LF）或 `puts`（自动 LF）、`return 0`。拒绝多实参/格式串、无换行 printf、`return 0` 后还有不可达语句、以及任何变量/普通表达式/控制流/结构/函数/指针等。真正的 `#include` 头文件并不加载；stdio 是允许列表标记，由自有机器码运行时实现这两个输出。
- **Python 首片：** 仅顶层 `int`/`str` 常量与变量赋值、`int` 的 `+ - *`/一元负号、`str` 的 `+`/`+=`、整数六种比较、同型字符串 `==`/`!=`、`if/elif/else`、`while`、`+=` / `-=` / `*=`、`print(int/str 常量或变量，空格/换行)`。整数为 X 有界 `int`（±2^32，运行期 XRT01 检查失败退出），不是 Python 任意精度；不支持 `def/class/import`、`float/bool` 变量、`list/dict`、`for`、除法/取模、文件、异常、模块/标准库等。
- **回退：** 超子集且语法合法时，C 用本机 GCC；Python 用随包 CPython。未安装 GCC 的隔离环境仍可原生编译 C 首片，但 C 其他程序只可编辑。Python 子集外仍借 CPython。没有统一跨语言 ABI/自动链接。
- **不是完成：** 仍借 CPython/Tk 作为种子与 GUI、借 CPython 标准库作借用回退；未完成完整 C/Python 兼容、全部工具链去 Python 化、完整 X/标准库、G4 或编译器自举。版本仍 `X v0.1.1 Beta` / `0.1.1-beta` / `X v0.1.1`、语法 `X-0.1.3`、兼容 `M-0.1.1`、IR `xcf-ir/0.2`，不重打标签。

## 4. 验收

- 原生兼容专项 10/10；与 `test_multilang` 合跑 24/24；`test_host_dependencies` 6/6。全量 `Ran 349 tests in 102.094s / OK (skipped=1)` = 348 通过、1 条既有符号链接权限 skip、0 失败/错误；完整日志 `.tmp/native-compat-final-full.log`，98,504 B，SHA-256 `0d682d5187a3e8a59c43a7c4c20986a8046d68c606953d5a4c585613f68d7b4b`。
- 旧 `test_host_dependencies` 曾因旧“C 新建仅可编写”期望失败，并暴露 native/gui 徽标残留的真实小缺陷；均修复后复验，失败留档而未弱化降级测试。
- 冻结隔离包（PATH 仅 `C:\Windows\System32`，清除 PYTHONHOME/PYTHONPATH/PYTHONSTARTUP/XSTUDIO_*）：真实 GUI 打开 `.c`，原生输出 `Hello from C in X Studio!`、exit0、徽标“自有原生后端（无 GCC 生成）”；真实 GUI 打开 `.py`，原生输出 `sum 15` / `14`、exit0、徽标“原生 x64（产物不运行 CPython）”。两图见证据归档。
- 最终便携目录 `dist\XStudio-v0.1.1-beta-Windows-x64`：1750 文件、45,617,355 B；UTF-8 `SHA256SUMS.txt` 1749 条逐项坏0；ZIP 19,205,427 B，SHA-256 `2c0bddf111158c0a909950c144de9f04dd1aca67eddaf01c89bcbec0bc8dbacf`，entries 1750、`testzip` None；EXE 2,623,321 B，SHA-256 `6006b4a90341b6d875618e006b97dc58bdb9a67b4182778d1086e1e6b0e0f0c9`。生成物不入 Git；宣传片未重做。
- 最终 `tools\xdisk.py --json`（2026-12-21T22:12:29+08:00）：X used 850,520,377 B，D free 184,391,073,792 B，headroom 77,016,891,392 B；`ok/floor_ok/baseline_ok=true`、over_baseline/experiment=false、无告警。本轮无独立可信 bili 差分，实际花费/余额以用户侧为准，不虚报。

## 5. 后果与后续

这证明 C/Python 的限域源码可以进入自有类型化 IR、由自有机器码/PE 后端直接生成，而不借宿主编译器；仍没有达到一般 C11/Python 兼容或软件自带标准库全量实现。后续在保持 native 首片与回退边界可审计的基础上，逐步扩大语法、类型、诊断、约定 ABI 与测试矩阵；不得把本首片宣传成完整 C/Python，也不得因宿主看起来能编译就伪称 native 成功。
