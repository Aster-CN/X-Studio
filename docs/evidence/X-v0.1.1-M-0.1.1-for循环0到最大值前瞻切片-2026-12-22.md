# 证据：`for i in 最大值` 有界循环的 X-0.1.5 前瞻切片

- 日期：2026-12-22
- ADR：[ADR-0049](../decisions/0049-for循环0到最大值前瞻切片.md)
- 归属：X 自有词法/解析/语义/类型化 IR；默认 `native-x64` 自有机器码；显式 `cpp` 为诊断对照；编译器种子/GUI 仍借 CPython/Tk，C/Python 借用回退边界不变。
- 版本口径：软件 `X v0.1.1 Beta` / `0.1.1-beta`、语言核心 `X v0.1.1`、语法代 `X-0.1.3`、兼容代 `M-0.1.1`、IR `xcf-ir/0.2`。本轮的“X-0.1.5 前瞻切片”只指实现已登记的 `for` 定义子集，不改版本常量、标签或旧包。

## 1. 缺口依据

- `lib/astdio.xh` 实测仍为 `partial` 描述符；ADR-0047 后 `tools/audit_astdio.py` 的 `native_verified=15`、`not_implemented=andifs/for/list/afts/ifos/rootos/rtos`。
- `for` 是已确认的定义条目；本轮只补 `for i in 最大值`、`break`、`continue` 的前瞻切片，不同时扩大未定容器或逻辑运算。

## 2. 语义和实现文件

| 文件 | 归属与变化 |
|---|---|
| `xlang/ast.py`、`xlang/parser.py` | 自有前端：`ForStmt`/`BreakStmt`/`ContinueStmt`、`for i in <int表达式>:` 解析；非法旧式 for 报 `XV2006`。 |
| `xlang/ir.py`、`xlang/sema.py` | 类型化 `IRFor`/`IRBreak`/`IRContinue`（`ir.for`/`ir.break`/`ir.continue`）；绑定必须是 int，循环外跳转及返回路径检查；错误码 `XV3302/3303/3304/3305`。 |
| `xlang/backends/native.py` | 默认自有 x64：一次求上界、比较/跳转、检查步进、`break/continue` 标签；循环受支持时生成/运行不调用 GCC/g++/CPython。 |
| `xlang/backends/cpp.py` | 仅供显式诊断对照的 C++ goto 等价实现，不是默认 X。 |
| `xlang/dictionary.py`、`xlang/gui.py`、`xlang/multilang.py` | READY `for`、速览/高亮/补全词同步 `for/break/continue`，并更正旧“for未实现”说明。 |
| `lib/astdio.xh` | 仍 `partial` 实验描述符；exports/cpp_backend_exports 加 `for` 到 **16项**；declared_only 降为6项 `andifs/list/afts/ifos/rootos/rtos`。 |
| `examples/x_v015_for_loop.x` | 新增公开示例：求和、`continue`/`break`、上界只求值一次。 |
| `tests/test_for_loop.py` | 新增9条；`tests/test_xlang.py`、`test_astdio_audit.py`、`test_dictionary.py`、`test_multilang.py`、`tools/audit_astdio.py` 同步。 |

实现语义：上界只求值一次；`i` 从0到max（含端点）每轮正常步长+1；max为负时零次；`i` 是当前作用域的 int，可复用/赋值；体内把 `i` 赋到 max 之上立即退出，体内改小仍在本轮末尾自动+1；步进受检查整数范围约束，`max == INT_MAX` 的退出步进仍按 `XRT01`。`break` 只退出最内层循环；`continue` 在 for 中进步进/下一轮，在 while 中回条件。

## 3. 测试与真实运行

### 3.1 定向

- `tests.test_for_loop` **9/9** 通过；覆盖首手“`for i in4` 体内 `i=i+1` 输出 `0,2,4,5,6`”、正常/负上界/复用/上界只求值一次、体内超界立即结束、体内减小仍+1、break/continue最内层与while、值返回函数 `factorial(4)=120` 及恒真while分析、错误码/IR形状、mock `subprocess.Popen/run/os.system` 禁止仍可native构建运行、字典/补全/清单一致。
- 曾有一条新增测试误写 `IRModule.language` 属性导致 AttributeError，改按真实 `IRModule.statements` 检查；最终通过，失败不作为产品成功结果。
- 后续 `tests.test_xlang tests.test_for_loop tests.test_dictionary tests.test_multilang` 等同步定向通过；旧测试期望通用 `XV2001` 已按实际更精确的 `XV2006` 更新。

### 3.2 全量

命令（`D:\office\X`）：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`

`Ran 429 tests in 144.306s`

`OK (skipped=1)`

失败0、错误0；428通过 + 1条既有符号链接权限skip。日志 `.tmp/for-full.log` SHA-256 `cbcd2844129a77a826bb8a71851ddf96b571e87d82932e2765e31a0a03bc185a`。

### 3.3 默认 native CLI

- 命令：`python -B -X utf8 -m xlang build examples\x_v015_for_loop.x -o .tmp\for-slice-demo.exe`；返回码0，输出 `BUILT ... (10752 bytes, backend=native-x64, console)`。
- 直接运行该PE：exit0，stderr 0字节，stdout九行 `15,0,1,3,4,0,1,2,3`。
- PE **10752 B**，SHA-256 `0b853c94d996e2eba77ca3f4b1b9d4742cfd9f3c0e37441db080d602dfedbd7d`。
- 输出解释：`for i in5` 求和15；`for i in6` 跳过2、遇到5退出，输出0/1/3/4；上界=3的循环里把limit改0仍按已保存的3运行输出0/1/2。

### 3.4 astdio.xh 清单审计

- 命令 `python -B -X utf8 tools\audit_astdio.py --workdir .tmp\for-audit --json .tmp\for-audit.json` exit0；证据副本 `docs/evidence/astdio-audit-for-2026-12-22.json`，SHA-256 `e2d9179aa7e0995f729ba61cc3178977e7ca5c61f4e18d0300ad7b93c39bcc2b`。
- 26用例；`manifest_check.passed=true`、`mismatches=[]`。`native_verified` 16项 `[printif, scunif, ifinput, str, dif, if, ifs, elif, else, while, int, loint, float, floats, dabou, for]`；`cpp_backend_only=[]`、`frontend_only=[]`；`not_implemented=[andifs,list,afts,ifos,rootos,rtos]`；额外 `true/false/&&/^//` 仍未实现。`for` 的 native/cpp 实际 stdout 都是 `6\n`、exit0。
- PowerShell 控制台显示审计JSON时把UTF8中文转码造成一次 ConvertFrom-Json 报错；以Python读取同一文件及审计退出0确认真实JSON有效，这不是产品失败。

## 4. 失败、限制与结论

- 无未解决的定向/全量失败。上述草稿测试断言属性错误和旧错误码期望已在最终测试更新；没有把失败写成功能成功。
- 仅`for i in 最大值`一步长、闭区间0..max；不实现普通C式for、步长/反向/范围/多变量/`+=`/Alt+C。循环体可改写`i`，因此不保证所有程序终止；大范围可能耗时很长，无取消机制，不称完整控制流/完整 X-0.1.5。
- `andifs/list/afts/ifos/rootos/rtos`、`len(list)`仍未实现；`astdio.xh`仍partial，不能宣布基础原始库完整属实或立即全面三语言独立化。
- 默认原生X的该切片生成/运行不调用其他语言编译器/解释器；编译器种子/GUI仍借CPython/Tk，随包标准库仍借，显式cpp/C/Python回退边界不变，不是G4/自举完成。
- 本轮不改软件/语法/兼容/IR版本、不移动或建标签、不重打便携包。当前`dist`仍是ADR-0048的源码快照，尚不包含本切片；须后续重新打包后才能将此能力算入便携包。保留未提交xseed0.3.0四份WIP不暂存、不打包。
- 早期版本、可执行程序、没有数字证书告知保留；不声称独立可信账单读数，实际金额/余额以用户侧为准。

## 5. 存储与发布回执

- 写文档前 `.tmp/for-pre-doc-xdisk.json`（2026-12-22T21:39:12+08:00）：X used **1,078,095,278 B**，D free **184,155,639,808 B**，headroom **76,781,457,408 B**；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、`reasons=[]`、`warnings=[]`，在50GB基线/100GiB底线内。
- 写后 `.tmp/for-postdoc-xdisk.json`（2026-12-22T21:43:20+08:00）：X used **1,078,139,934 B**，D free **184,155,590,656 B**，headroom **76,781,408,256 B**；`ok/floor_ok/baseline_ok=true`，无超基线或告警。
- 发布提交 **`fae2aeeb295a450ac07889018b551ca953f9ac4f`**（`feat: add bounded for loop slice and sync astdio audit`，27 files changed）已推送 `origin`（GitHub `Aster-CN/X-Studio`）与 `gitee`（Gitee `Aster-home/X-Studio`）的 `main`：`f356ba8..fae2aee`，两次 push 均 exit0；两端 `git ls-remote --heads … main` 均返回本提交完整 SHA。仅使用既有发布密钥包装器，未改远端配置、未建/移动标签，未推 AsterAI；四份 `xseed 0.3.0` WIP未暂存。
- 推送后 `.tmp/for-postpush-xdisk.json`（2026-12-22T21:47:48+08:00）：X used **1,078,596,206 B**，D free **184,155,033,600 B**，headroom **76,780,851,200 B**；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、无告警；在50GB基线与100GiB底线内。本回执文档另以 docs 提交同步同一 `main`，不改验证事实。
