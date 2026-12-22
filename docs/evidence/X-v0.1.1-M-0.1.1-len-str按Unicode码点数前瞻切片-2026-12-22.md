# 证据：`len(str)` 按 Unicode 码点数计数的 X-0.1.5 前瞻切片

- 日期：2026-12-22
- ADR：[ADR-0047](../decisions/0047-len-str按Unicode码点数前瞻切片.md)
- 归属：X 自有词法/解析/语义/类型化 IR；默认 `native-x64` 自有机器码；显式 `cpp` 为诊断对照；编译器种子/GUI 仍借 CPython/Tk，C/Python 回退边界不变。
- 版本口径：软件 `X v0.1.1 Beta` / `0.1.1-beta`、语言核心 `X v0.1.1`、语法代 `X-0.1.3`、兼容代 `M-0.1.1`、IR `xcf-ir/0.2`；本文的“X-0.1.5 前瞻切片”只指实现一项已定义语义，不更改版本/标签。

## 1. 缺口依据

- `lib/astdio.xh` 实测仍为 `partial` 描述符；`tools/audit_astdio.py` 的 `native_verified` 为 15，`cpp_backend_only` 为空，`not_implemented` 为 `andifs/for/list/afts/ifos/rootos/rtos`；`len(str)` 不在该清单导出里，是语言内建前瞻切片，不篡改清单成“完整库”。
- 定义 `len` 支持 list 与 str；本轮只做 `len(str)`，不声称 `len(list)` 或 `list` 完成。

## 2. 实现文件

- `xlang/ir.py`：新增 `IRStrLen(IRExpr)`（`value: IRExpr`、`ty: XType = INT`）及 JSON `kind=ir.str_len`。
- `xlang/sema.py`：`len` 保留字/内建检查，恰一实参且类型 `str`；错误 `XV3217`/`XV3218`；生成 `IRStrLen`。
- `xlang/parser.py`：`_KEYWORDS` 加入 `len`。
- `xlang/backends/native.py`：表达式降到 `rt_str_len`，直接编码 UTF-8 continuation 计数；无宿主调用。x64 自有后端沿用既有栈/字符串布局与错误通道。
- `xlang/backends/cpp.py`：显式 cpp 对照用 `xrt_str_len` 等价实现；默认 X 不经过它。
- `xlang/dictionary.py`、`xlang/gui.py`、`xlang/multilang.py`：新增 READY 字典项（展示示例、限制、诊断），增加 `len` 着色/补全词表。
- `examples/x_v015_len_str.x`：公开示例，展示空串、中文、emoji、组合字符、拼接、`str(int)`。
- `tests/test_str_len.py`：5 条新增；`tests/test_dictionary.py`：READY 集合与 22 条总数同步。

## 3. 真实结果

### 3.1 定向

| 命令/集合 | 结果 |
|---|---|
| `python -B -X utf8 -m unittest tests.test_str_len tests.test_dictionary -v` | Ran 18 tests ... OK |
| 追加 `tests.test_multilang tests.test_native_backend` | Ran 39 tests ... OK |

新增 `tests/test_str_len.py` 覆盖：

1. native 与显式 cpp 对同一有头程序逐行一致：`0,3,2,4,2,2,3,10,4,5`（含动态 `scunif()` 输入 `Ae\u0301中😀\n`）；
2. 无头形式两后端一致（`word = "无头😀"` → 3）；
3. native 构建在 mock `subprocess.Popen/run/os.system` 抛错时仍成功并输出 2；
4. IR 包含 `kind=ir.str_len`、type=int、str 操作数；
5. `len()`/`len("a","b")` → `XV3217`，`len(1)`/嵌套 int 结果 → `XV3218`。

### 3.2 全量

命令（`D:\office\X`）：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`

`Ran 420 tests in 165.246s`

`OK (skipped=1)`

失败 0、错误 0；419 通过 + 1 条既有符号链接权限 skip。日志 `.tmp/len-str-full.log` SHA-256 `3926a9b1af22548bacbe5ef1d7b611d17efb11d041fc9cb64758b0eae48e2a83`。

### 3.3 默认 native CLI 真实运行

命令：`python -B -X utf8 -m xlang build examples\x_v015_len_str.x -o .tmp\len-str-demo.exe` 然后直接运行产物。

- 默认 `native-x64`，console；生成 PE **10752 B**，SHA-256 `f20ca9e016aacb64528cad264b180351cba8af8eb47872e34cc069708baefaa4`。
- exit0，stdout 六行：`0\n2\n3\n2\n3\n10\n`。
- 输出分别对应空串、`"你好"`、`"A😀中"`、`e\u0301` 组合、`"中" + "😀" + "a"`、`str(4294967296)`；均是 Unicode 码点数，不是 UTF-8 字节数。

### 3.4 astdio.xh 清单审计

- 命令 `python -B -X utf8 tools\audit_astdio.py --workdir .tmp\astdio-audit-len-str --json .tmp\astdio-audit-len-str.json` exit0。
- 证据副本 `docs/evidence/astdio-audit-len-str-2026-12-22.json`；SHA-256 `f67361c080f452f112ec2493a5f4ce8b13dc7e774511217fdac1b0aa7b9c6460`；`cases=26`，`manifest_check.passed=true`、`mismatches=[]`；`native_verified=15`、`cpp_backend_only=[]`、`not_implemented=7`。审计 hash 与上一轮相同是因为 `astdio.xh` 清单与导出用例未改；不是复用了旧运行结果。

## 4. 失败、限制与结论

- 本轮的新增实现首次定向测试即通过；无需要保留的新失败修复日志。注意不要把此前轮次失败归到本轮。
- `len(str)` 为 X-0.1.5 前瞻切片；`list`、`len(list)`、`for`、`andifs`、`afts`、`ifos`、`rootos`、`rtos` 未实装，基础原始库仍不完整。
- 默认原生 X 的生成/运行 `len(str)` 不调用其他语言编译器/解释器；但整个 X Studio 的编译器种子/GUI 仍借 CPython/Tk，随包标准库仍借，显式 cpp/C/Python 借用边界不变，不是 G4/自举完成。
- 未提交的 xseed0.3.0 四份 WIP 保留在工作区，不属于本轮测试新增或提交。

## 5. 存储与发布回执

- 文档写前快照 `.tmp/len-str-pre-doc-xdisk.json`：`checked_at=2026-12-22T20:03:34+08:00`，X used 998,597,993 B，D free 184,238,497,792 B，headroom 76,864,315,392 B；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、`reasons/warnings=[]`。
- 文档写后/提交前快照 `.tmp/len-str-closing-xdisk.json`：`checked_at=2026-12-22T20:06:09+08:00`，X used **998,626,313 B**，D free **184,238,465,024 B**，headroom **76,864,282,624 B**；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、`reasons/warnings=[]`。仍在 50GB 基线与 100GiB 底线内。
- 提交与推送：实现/文档提交 `f0f95a22050697780ab5c8dd8e9bd95e50b8cbd3`（`feat(native): add Unicode code-point len for str`）已推 GitHub `origin` 与 Gitee `gitee` 的 `main`，两端 `ls-remote refs/heads/main` 均返回该 SHA；未创建/推送新标签，旧标签未动，xseed0.3.0 四份 WIP 未暂存。首次误用 `GIT_SSH_COMMAND` 报 `couldn't create signal pipe, Win32 error 5`（未推送，失败留档）；改用既有 `.tmp/git-ssh-wrapper.cmd` 作为 `GIT_SSH` 后两端成功，未改全局配置。
- 推送后最终快照 `.tmp/len-str-postpush-xdisk.json`（2026-12-22T20:08:25+08:00）：X used **999,050,477 B**，D free **184,237,780,992 B**，headroom **76,863,598,592 B**；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、`reasons/warnings=[]`。本回执以 docs 提交同步两端。
- 无新下载/安装/第三方包/付费 API/后台常驻；不写 AsterAI，不改系统/全局工具链。
- 授权与花费：不声称有独立可信的本轮账单读数；实际金额/余额以用户侧为准。
- 告知：这是早期版本，输出是可执行程序，项目没有数字证书，Windows 可能提示未知发布者；不要为运行而关闭安全防护。
