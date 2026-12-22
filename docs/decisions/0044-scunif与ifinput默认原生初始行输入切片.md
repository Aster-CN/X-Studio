# ADR-0044：`scunif` / `ifinput` 默认原生初始行输入切片

- 日期：2026-12-22
- 依据：Aster m17072 要求继续核对并补齐 `astdio.xh` 的真实可用性；最新输入口径见定义填空录 §70–§71
- 执行：DSH Agent；第一署名理论开发者仍为 Aster-ded（Aster）
- 状态：**两个同义输入名已在默认 native-x64 接通初始“读一行”切片，并通过原生/显式 cpp 实测；尚不是 §71 的完整输入实现，基础原始库仍不完整**

## 背景与范围

ADR-0042 实查时 `scunif`、`ifinput` 只在前端声明，默认原生和显式 cpp 均未实装。Aster 最新补答（§70–§71）要求：无参读取一行返回 `str`；EOF 无数据返回 `""`；LF 或 EOF 终止，CRLF 去掉 `\r\n` 两个字符，单独 LF 去一个，末行无 LF 完整返回；非法 UTF-8 或 I/O 错误运行期报错终止；不设额外固定行长上限，仅受可用内存限制。

本轮先把这两个名字接到默认自有 native-x64 运行时，并保留显式 cpp 诊断对照。功能范围是“一次调用读取下一行”；不是完整 `scanf` 格式系统，也不改变软件、语法代、兼容代、IR 格式或旧标签。

## 实现与归属

- **前端/IR：** `xlang/sema.py` 仅特殊处理无参 `scunif()` / `ifinput()`，返回 `str`，IR 保留 `IRCall(name, (), str)`；带任何实参报 `XV3210`。没有新 AST/IR 节点，不改变 `xcf-ir/0.2`。
- **默认 native-x64：** `xlang/backends/native.py` 的 `_emit_call` 直接把这两个零参调用编码为自有 `rt_read_line` 机器码；`native_asm.py` 的 KERNEL32 导入表增加系统 API `ReadFile`。运行时调用 `GetStdHandle(STD_INPUT_HANDLE)` 与 `ReadFile`，不调用 CPython 的 input、C/C++ 标准库、GCC、g++、汇编器或链接器，不嵌入 CRT/解释器。`ReadFile` 属 OS 边界。
- **行语义：** 逐字节读入直到 LF；LF 本身不进入结果，若此前一字节是 CR 则只去掉这一个尾随 CR；行中 CR 保留。未遇到 LF 的 EOF 末行仍完整返回；调用开始时即 EOF 返回空串。UTF-8 字节原样保存不做转义、规范化或解码。
- **显式 cpp 诊断对照：** `xlang/backends/cpp.py` 增加 `std::getline(std::cin, value)` 的宿主 shim，并在有尾随 CR 时弹出一个；仅用于显式 `--backend cpp` 对照，不是默认 X Studio 路线。
- **已知未达最新定义处：** 当前 native 运行时每次调用的数据上限是 **65534 字节**，第 65535 个数据字节触发 `runtime error XNAT02: input line exceeds 65534 bytes\n` 并停止（退出码 4，不返回截断结果）。这仍是**额外固定行长上限**，与 §71 的“不设额外固定上限，仅受可用内存限制”不一致。当前也未做 UTF-8 合法性检查和 I/O 失败诊断分类。因此本轮只能称初始行输入切片，不可称完整遵循 §71。

## 描述符、字典、审计声明同步

- `lib/astdio.xh`：`exports` 增 `scunif`、`ifinput`，默认原生实测 **12 项**：`printif, scunif, ifinput, str, dif, if, ifs, elif, else, while, int, loint`。`cpp_backend_exports` 为这 12 项再加仍仅显式 cpp 的 `float, floats, dabou`。`declared_only` 剩 7 项：`andifs, for, list, afts, ifos, rootos, rtos`。仍为实验性 JSON 描述符 `status=partial`、语法代 `X-0.1.3`，不是可独立链接的完整库。
- `xlang/dictionary.py`：新增 READY `scunif` 与 `ifinput`（总条目由 19 增至 21），示例分别读入姓名并输出 `hello Aster` 和读入一行后输出；明确同义、EOF 空串、行尾处理、65534 上限、原始字节不验证 UTF-8 及并非完整 scanf。同步 planned/astdio 文案为原生实测12项、7项仍登记未实现。
- `tools/audit_astdio.py`：审计顺序与 manifest 同步；新增带真实 stdin 的 `scunif_input`（`alpha\r\n` → `alpha\n`）与 `ifinput_input`（`世界\n` → `世界\n`）案例，每次使用全新后端/新产物，要求 exit0、stdout 匹配、stderr 空；记录 `stdin_utf8`。审计报告 `manifest_check.passed=true`、无失配，native_verified 12、cpp_backend_only 为 3 个浮点、not_implemented 7。`uibox` 仍原型内建，不计入库导出。`loint` 等既有已实测项保留。

## 验收

- 新增 `tests/test_native_input.py` 4 条：两个名字共享读行/EOF/空行/中间 CR 保留语义并在 mock 禁止 `subprocess.Popen/run/os.system` 时仍可构建；显式 cpp 与 native 相同输入一致；原生 65534 字节接受、65535 字节明确 `XNAT02` exit4 且 stdout 为空；带参报 `XV3210`、成功返回类型 `str`。
- 初跑全量 406 条中失败 1 条：`tests/test_astdio_audit.py` 硬编码旧10项/未实现9项，实际审计已正确报12项/7项。同步期望后重跑全过。
- 最终全量：`Ran 406 tests in 133.869s / OK (skipped=1)`，即 **406 条中 405 通过、1 条既有符号链接权限 skip、0 失败/错误**；日志 `.tmp/scunif-full-tests.log` SHA-256 `eec432dffc759ef9deda08914c39d15b28d1fc7d99dda0b3cd5fd9549a93f86c`。
- 默认 CLI 实测：`python -B -X utf8 -m xlang build .tmp/scunif-demo.x -o .tmp/scunif-demo.exe` → exit0，native-x64，PE 7168 B；传入 UTF-8 `Aster\r\n世界\n`，stdout 为 `hello Aster\n世界\n`、stderr 空、exit0。
- 审计 JSON 副本：`docs/evidence/astdio-audit-scunif-2026-12-22.json`；关键源码/测试哈希见证据 JSON。没有新下载、安装、第三方 Python 包、付费 API 或常驻后台。

## 版本、边界与后继

版本仍 `X v0.1.1 Beta` / `0.1.1-beta`、语言 `X v0.1.1`、语法代 `X-0.1.3`、兼容代 `M-0.1.1`、IR `xcf-ir/0.2`；旧标签不动、无新包/新标签。默认 X 的原生生成不借 GCC/CPython/汇编器/链接器（OS API 除外）；编译器种子与 GUI 仍借 CPython/Tk，显式 cpp 对照仍借宿主 iostream/CRT，C/Python 兼容仍借用回退。`xseed 0.3.0` 四文件 WIP 原样保留且不暂存。

**结论：`scunif`/`ifinput` 从“未实装”变为默认原生可用的初始行输入；但 65534 字节固定上限、UTF-8/I/O 错误行为尚未达到最新 §71 定义，且 `for/list/andifs/afts` 等与默认原生浮点仍未补齐。基础完整原始库不属实，继续留在“补缺口并逐项实测”阶段，不能立即宣称三语言全面独立化完成。**

## 提交与推送回执

- 实现、声明、测试与收尾文档提交 `260716e4e98debec79e7ba816af1e4c7acc83cfe`，已推送 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 的 `main`；两端 `ls-remote` 均为同一 SHA。旧标签未移动、无新标签或新包，xseed 0.3.0 WIP 四文件保持未暂存、未进入提交。
- 推送后测量 `.tmp/scunif-receipt-xdisk.json`（2026-12-22T18:35:13+08:00）：X used **970,748,879 B**、D free **184,266,833,920 B**、headroom **76,892,651,520 B**；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false，无告警。仅写 `D:\office\X`；无下载/安装/新工具链/第三方包/付费 API。授权花费仍以用户侧为准，无独立读数不虚报。
