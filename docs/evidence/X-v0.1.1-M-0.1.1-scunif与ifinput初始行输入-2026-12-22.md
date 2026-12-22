# `scunif` / `ifinput` 默认原生初始行输入切片 · 验收记录

日期：2026-12-22。版本仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`，无新包/标签。

> **告知：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

## 结论

- 默认 native-x64 现在无参调用 `scunif()` 或 `ifinput()`，会由自己的 x86-64 运行时代码调用 Win32 `GetStdHandle`/`ReadFile` 读取标准输入一行，返回 `str`；不调用 Python/C/C++ 的输入函数，不调用宿主编译器、汇编器或链接器。不把显式 cpp 诊断对照算作默认能力。
- 两个名字语义相同；LF 或 EOF 终止，CRLF 去掉尾部 CR 和 LF，单独 LF 只去 LF，中间 CR 保留，EOF 无字节返回空串。原生与显式 cpp 实跑一致。
- **尚未完全达到最新 §71：** native 初始切片仍有 **65534 数据字节固定上限**（第65535字节报 `XNAT02`、exit4、不返回截断串），且未做 UTF-8 合法性验证或 I/O 错误分类。故只完成初始行输入；完整基础原始库仍不属实，不能宣布可立即全面三语言独立化。

## 变更与归属

| 文件/组件 | 变更 | 归属 |
|---|---|---|
| `xlang/sema.py` | 仅两名字零参返回 str；带参 `XV3210`；IR 仍 `IRCall` | 自有前端 |
| `xlang/backends/native.py` | 自有机器码 `rt_read_line`；行尾与 EOF 处理、65534上限 | 自有 native-x64；OS ReadFile 边界 |
| `xlang/backends/native_asm.py` | KERNEL32 导入增 `ReadFile` | 自有 PE 后端 |
| `xlang/backends/cpp.py` | `getline` 宿主 shim | 仅显式 cpp 诊断对照，借用 C++/CRT |
| `lib/astdio.xh`、`xlang/dictionary.py`、`tools/audit_astdio.py` | 默认12项实测、21条字典、带stdin审计 | 声明与实测同步 |
| `tests/test_native_input.py`及关联测试 | 4条新增与旧期望同步 | 回归 |

## 命令与结果

1. 定向：
   `D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_astdio_audit tests.test_dictionary tests.test_native_input -v`
   → 21 tests OK（`.tmp/scunif-focused2.log`）。
2. 全量（最终）：
   `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`
   → `Ran 406 tests in 133.869s / OK (skipped=1)`，即405通过1既有skip0失败/错误。日志 `.tmp/scunif-full-tests.log` SHA-256 `eec432dffc759ef9deda08914c39d15b28d1fc7d99dda0b3cd5fd9549a93f86c`。
   - 首次全量有1失败：audit回归硬编码旧native10项/未实现9项，实际新审计结果已是12项/7项；改期望后重跑全绿。失败未删改、未将失败冒充通过。
3. 真实审计：
   `D:\Dev\Python\python.exe -B -X utf8 tools\audit_astdio.py --json .tmp\scunif-audit.json`
   → exit0；JSON 副本 `docs/evidence/astdio-audit-scunif-2026-12-22.json`（18,387 B，SHA-256 `20bf7662260fbd11c8723be9a514101f15c007894219ddbef1714fe5b00b6719`），`manifest_check={"passed":true,"mismatches":[]}`。
   - `observed.native_verified` = `["printif","scunif","ifinput","str","dif","if","ifs","elif","else","while","int","loint"]`（12项）。
   - `cpp_backend_only` = `["float","floats","dabou"]`；`frontend_only=[]`；`not_implemented` = `["andifs","for","list","afts","ifos","rootos","rtos"]`（7项）。
   - `scunif_input`：source `printif(scunif())`，stdin UTF-8 `alpha\r\n`，native-x64 与 cpp 都 passed、exit0、stdout `alpha\n`、stderr空、artifact分别7168 B / 2709611 B。
   - `ifinput_input`：source `printif(ifinput())`，stdin UTF-8 `世界\n`，native-x64 与 cpp 都 passed、exit0、stdout `世界\n`、stderr空。
4. 默认 CLI 构建/实跑（`.tmp/scunif_cli_probe.py` 的独立捕获）：
   build exit0，`BUILT .tmp\scunif-demo.exe (7168 bytes, backend=native-x64, console)`；传 `Aster\r\n世界\n` 得 stdout 字节 `hello Aster\n世界\n`（UTF-8）、stderr空、exit0。源码 `.tmp/scunif-demo.x` 为有头 `#xiflook<>`，用 `name=scunif()`、`ifinput()`。
5. 新增测试覆盖：
   - 原生两别名读4行，含CRLF/中文/空行/中段CR，以及EOF后空串；构建时mock禁 `subprocess.Popen/run/os.system` 仍产生产物，说明不是构建期调用宿主。
   - 显式cpp对照同输入输出一致。
   - native 65534数据字节+LF被接受并原样输出，65535+LF退出4、stdout为空、stderr精确 `runtime error XNAT02: input line exceeds 65534 bytes\n`。
   - `scunif(1)`/`ifinput(1)`前端报`XV3210`“不接受实参”；只接受0参并返回str。

## 已知差距与后续

- §71 要求无额外固定行长、仅受可用内存限制；当前原生切片固定65534，不是完全合规。
- §71 要求非法UTF-8或I/O错误运行期报错终止；当前原生按原始字节保留、未验证；文档与字典已写明限制。
- `for`、`list`、`andifs`、`afts`等尚未实现；默认native的float/floats/dabou仍报`XNAT9001`，仅显式cpp对照可用。
- `uibox`仍是原型内建，不计入astdio导出。`xseed 0.3.0`四WIP保留且未暂存，不在本次功能声明内。软件/GUI/种子仍借CPython/Tk，C/Python兼容仍借用回退；不称完整原始库、全部去宿主/G4/自举完成。

## 快照与提交

- 收尾前 `tools\xdisk.py --need 0 --json`（`.tmp\scunif-closing-xdisk-final.json`，2026-12-22T18:32:47+08:00）：X used **970,365,722 B**、D free **184,267,280,384 B**、headroom **76,893,097,984 B**；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、reasons/warnings空；在50GB基线与100GiB底线内。
- 授权/账单以用户侧读数为主，本轮没有独立可信的bili起止账单，不虚报金额/余额。无下载、安装、第三方Python包、付费API、后台常驻；只写`D:\office\X`，不改AsterAI。
- **提交与推送回执：** 提交 `260716e4e98debec79e7ba816af1e4c7acc83cfe` 已推送 GitHub/Gitee `main`，两端 `ls-remote` 同 SHA；旧标签未动，xseed 0.3.0 WIP 四文件保持未暂存。
- **推送后快照：** `.tmp/scunif-receipt-xdisk.json`（2026-12-22T18:35:13+08:00）：X used **970,748,879 B**、D free **184,266,833,920 B**、headroom **76,892,651,520 B**；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false，无告警。随后仅追加本回执并推送文档提交，不改变代码/包/标签。
