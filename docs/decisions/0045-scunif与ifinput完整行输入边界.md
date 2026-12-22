# ADR-0045：`scunif` / `ifinput` 补齐 §71 行输入边界

- 日期：2026-12-22
- 依据：Aster m17072 的原始库实装核验任务；最新定义见《X 定义填空录 v0.1-draft》§70–§71
- 执行：DSH Agent；第一署名理论开发者仍为 Aster-ded（Aster）
- 状态：**取代 ADR-0044 的 65534 字节固定上限；同一默认原生 `native-x64` 运行时已可跨过旧上限读入长行，严格校验 UTF-8 并区分 I/O 失败。仍有 native 32 MiB arena 的总内存边界，尚不足以宣称“基础完整原始库属实”或立即全面三语言独立化。**

## 背景

ADR-0044 只实现了初始切片：超过 65534 数据字节报 `XNAT02`、按原始字节返回、不区分 I/O 错误。§71 的 Aster 选答明确：读到 LF 或 EOF；CRLF 去两字节、单独 LF 去一个；末行无 LF 完整返回；非法 UTF-8 或 I/O 错误运行期报错终止；不设额外固定行长上限，仅受可用内存限制。因此旧切片不能算完成输入函数，更不能作为“完整原始库”的证据。

## 本轮实现

- **动态行缓冲：** `xlang/backends/native.py` 中 `rt_read_line` 初始申请 4096 字节数据区；装满时容量翻倍，经该产物自己的 `rt_alloc` 申请新块并逐字节复制旧内容，再继续读，不再在 65534 或 65535 字节报错。仍每次只 `ReadFile` 1 字节，因此读到 LF 时不吞下一行。理论上限是产物内 native bump arena 的总量（`ARENA_SIZE = 32 * 1024 * 1024`）；这是**总内存边界**，不是原 65534 行上限。可读入远大于旧上限的单行；当 arena 用尽仍会明确 `XNAT01`/exit4，绝不返回截断串。因此只完成了固定行长限制的移除，不是 OS 堆上无上限/可回收输入缓冲。
- **EOF/I/O 区分：** `ReadFile` 成功且读 0 字节按 EOF；失败时查 `GetLastError`：`ERROR_BROKEN_PIPE=109`、`ERROR_HANDLE_EOF=38` 为正常 EOF，其余失败报 `runtime error XNAT03: standard input read failed\n` 并 exit4。无效的 stdin handle 也报 `XNAT03`。只读打开文件作为 stdin 的 I/O 失败实测 `ERROR_ACCESS_DENIED`。
- **严格 UTF-8：** 成功读到的非空原始字节由 Win32 `MultiByteToWideChar(CP_UTF8=65001, MB_ERR_INVALID_CHARS=8, ...)` 仅做合法性验证，不转码、不改写原字节；返回 0 报 `runtime error XNAT04: invalid UTF-8 on standard input\n` 并 exit4。空串、NUL、合法 UTF-8 多字节字符保留原字节。Windows API 仅属 OS 边界，不调用宿主语言编译器/运行时。
- **行尾：** LF 终止并排除 LF；仅当 LF 终止时移除紧邻其前的一个 CR。单独 LF 只移除 LF；中间 CR、CRCRLF 只移除紧邻 LF 的一个 CR；EOF 尾 CR 是内容。EOF 无数据返回空 `""`，与空行返回同一值且不报错。
- **失败时退出：** 所有错误路径先用 `leave` 恢复栈帧再跳 `rt_die`，保持 Win32 调用栈对齐；返回结果只在成功时写最终 `len`/NUL。`native_asm.py` 的 KERNEL32 导入加入 `GetLastError`（已有 ReadFile/MultiByteToWideChar 等系统 API）。

## 同步与边界

- `xlang/dictionary.py` 两个 READY 条目同步 §70–§71：LF/EOF、严格 CRLF 语义、原始字节保留、严格 UTF-8 校验 `XNAT04`/exit4、I/O `XNAT03`/exit4，以及 native arena 总内存限制和 `XNAT01`。字典共 21 条。
- `README.md`、`CHANGELOG.md`、`docs/00-开发策略.md`、历史册、账本和 `AGENTS.md` 追加本轮记录/新口径，旧 ADR-0044、旧证据与旧历史保留为当时事实，不回写成已经完整。
- `lib/astdio.xh` 的 native 实测仍为 12 项：`printif/scunif/ifinput/str/dif/if/ifs/elif/else/while/int/loint`；`float/floats/dabou` 仍仅显式 cpp 诊断后端；`andifs/for/list/afts/ifos/rootos/rtos` 仍未实装。`uibox` 仍为原型内建，不计入导出。正式软件版本仍 `0.1.1-beta`、语言 `X v0.1.1`、语法代 `X-0.1.3`、兼容代 `M-0.1.1`、IR `xcf-ir/0.2`，旧标签不动、无新包。
- 编译器种子、X Studio/GUI 仍借 CPython/Tk；显式 cpp 对照仍借宿主 iostream/CRT，C/Python 兼容仍有借用回退；未提交的 `xseed 0.3.0` 四文件 WIP 原样保留且不暂存。本轮是默认 X 的 `astdio.xh` 真实缺口补齐，不是完整原始库、全部去宿主、G4 或自举完成。

## 验收摘要

- `tests/test_native_input.py` 增为 **5 条**并通过：两输入名同义、LF/CRLF/中间 CR/EOF 无末尾 LF/EOF 空串/不吞下一行；显式 cpp 对照；零参返回 `str` 及带参 `XV3210`；**1,000,000 数据字节 + LF** 跨旧 65534 上限读入并完整回显，随后一行仍正确；65535 数据 + `\r` EOF 保留尾 CR；真实文件重定向 EOF 正常；非法 UTF-8 序列与 stdio I/O 错误分别精确 `XNAT04`/`XNAT03` exit4、stdout 为空、无截断文本；合法 NUL 与 UTF-8 原始字节保留。原强制 65534/65535 的旧用例不再作为要求。
- 定向 `tests.test_native_input tests.test_dictionary tests.test_native_backend tests.test_multilang` 39 条全过；全量 `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v` 得 `Ran 407 tests in 130.985s / OK (skipped=1)`，407 条中 406 通过、1 既有符号链接权限 skip、0 失败/错误，exit0；日志 `.tmp/native-input-complete-full.log` SHA-256 `10740edb4355bb0352f7a43f0ba3a1c5bd0b27bec74f96809087f7c5bb67f345`。
- 最新实测审计 `tools/audit_astdio.py --json .tmp/astdio-audit-native-input.json` exit0；JSON 副本 `docs/evidence/astdio-audit-native-input-complete-2026-12-22.json`；`manifest_check.passed=true`、`mismatches=[]`。native_verified 12、cpp_backend_only `float/floats/dabou`、not_implemented 7；`scunif_input` 与 `ifinput_input` 在 native-x64、cpp 均 passed/exit0。补齐后的实测证据见 `docs/evidence/X-v0.1.1-M-0.1.1-scunif与ifinput完整行输入-2026-12-22.md/.json`。无下载、安装、第三方包、付费 API、后台常驻。

## 结论与后继

**本轮真实补上了 §71 的三个关键缺口：旧 65534 行上限、无效 UTF-8 未校验、I/O 错误未分类；1 MB 行与两条错误路径均经默认原生实跑证实。** 但是 native arena 仍是 32 MiB 总量上限，不是完整“只受可用内存限制”的通用分配器；此外默认 native 浮点三型和 7 项函数尚未实装。因此保持**基础完整原始库尚不属实、尚不能立即全面三语言独立化**的判断，继续先补默认原生真实缺口并逐项实测，待基础声明全部有实测支撑后再推进三语言协作独立化。早期版本、可执行程序、没有数字证书的告知不变。
