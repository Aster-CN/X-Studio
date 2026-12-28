# X v0.1.1 Beta · 逻辑运算与短路求值前瞻切片 — 验收证据

- 日期：2026-12-28（Asia/Shanghai）
- 决定：ADR-0054
- 版本与边界：软件仍 `X v0.1.1 Beta` / `0.1.1-beta`，正式语法代仍 `X-0.1.3`，兼容代 `M-0.1.1`，IR `xcf-ir/0.2`；逻辑运算为已确认的前瞻语法切片。未重打旧便携包、旧标签不动。
- 第一署名／发起人：Aster-ded（Aster）；代码开发支持：DSH Agent。

## 1. 已确认口径

- 有头模式：符号 `&&` 逻辑与、`||` 逻辑或、`!` 逻辑非；无头模式：单词 `and`/`or`/`not`。按模式隔离，混用或错模式拼写报 `XV2030`。
- 有头 `!` 为高优先级一元，`&&` 高于 `||`；无头 `not` 低于比较，`and` 高于 `or`。有头 `!a == b` 为 `(!a) == b`；无头 `not a == b` 为 `not (a == b)`。
- 操作数必须为 bool，结果 bool；不存在数字真值隐式转换。非 bool 一元 `XV3207`、二元 `XV3208`。短路：`&&/and` 左假不执行右支；`||/or` 左真不执行右支。两侧仍静态检查，右支的副作用/输入只在实际求值时发生。

## 2. 改动范围

- 编译管线：`xlang/ast.py`、`lexer.py`、`parser.py`、`sema.py`、`ir.py`、`backends/native.py`、`backends/cpp.py`。
- 字典/UI/描述符：`xlang/dictionary.py`、`xlang/gui.py`、`xlang/multilang.py`、`lib/astdio.xh` 的 note（仍 partial；逻辑运算仅属 extra_definitions，不增加 17 项导出）。
- 测试：新增 `tests/test_logical_ops.py` 11 条；更新 `tests/test_dictionary.py`、`test_multilang.py`、`test_for_loop.py`、`test_astdio_audit.py`；`tools/audit_astdio.py` 增逻辑运算审计用例、extra 记录及 manifest note 验证。
- 示例：`examples/x_v015_logical_ops.x`；证据、ADR-0054、README/CHANGELOG/策略/历史/AGENTS/存储账本随轮更新。只写仓库 `D:\office\X`，不改 AsterAI 或系统盘。

## 3. 真实应用与审计结果

默认 native CLI 构建新示例并运行（`.tmp/logical-ops.exe`，即临时产物，非稳定发布包）：

```text
BUILT D:\office\X\.tmp\logical-ops.exe (12288 bytes, backend=native-x64, console)
size= 12288 sha256= f753066bd66b3ba03ddfb338e57b387dc6093e5b11000ff2f35b0801f7be262a
returncode= 0
stdout= 'True\nTrue\nFalse\nTrue\n'
stderr= ''
```

示例依序验证 `&&` 与高优先级 `!`、`||`、`false && (1 / 0 == 0)` 的短路、`true || (1 / 0 == 0)` 的短路；显式 cpp 对照和更多短路副作用/输入行为由 `tests/test_logical_ops.py` 实跑覆盖。

最终审计：

- 文件：`docs/evidence/astdio-audit-logical-2026-12-28.json`，26,486 B，SHA-256 `bdc925c7c2d722567e58ab3e8fdca38ab51dbf47c882495fbd8ad74a7cde774c`。
- 命令：`D:\Dev\Python\python.exe -B -X utf8 tools\audit_astdio.py --workdir .tmp\audit-logical-final --json docs\evidence\astdio-audit-logical-2026-12-28.json`（exit 0；输出副本 `.tmp/audit-logical-final.txt`）。
- 结果：34 用例；`manifest_check.passed=true`、mismatches=[]；`native_verified` 17；`cpp_backend_only=[]`；`frontend_only=[]`；`not_implemented=[andifs, afts, ifos, rootos, rtos]`。新增 `logical_and_operator`、`logical_or_operator`、`logical_not_operator`、`logical_and_word`、`logical_or_word`、`logical_not_word` 六项 native/cpp 均 passed、exit0、匹配 stdout。`extra_definitions` 为 true/false/&&/||/!/and/or/not/^// 均 native_verified。

## 4. 测试结果与失败留档

- 最终全量命令：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`；日志 `.tmp/logical-full.log`，SHA-256 `b84922401899f6622d3a3d3344af267433b3bf2d386b413f2dd83037a28284e9`；`Ran 460 tests in 183.382s / OK (skipped=1)` —— 459 通过、1 条既有符号链接权限 skip、0 失败/0 错误。后台作业 `pwsh-7e591d7875394776` 已完成 exit0。
- 定向最终复核日志 `.tmp/logical-retest.log`：42 条通过（含 `tests.test_logical_ops` 11、`tests.test_dictionary`、`tests.test_multilang`、1 条 pretty 回归、1 条 for 文档回归）。
- 首跑定向 39 条时 1 失败：`xlang/dictionary.py` 新 logical 条目多了一个右括号 `),`，导入失败；修正括号后重跑。
- 首跑全量 `Ran 460 tests` 中 2 失败：① `tests.test_audit_regressions...test_pretty_ifs_chain_uses_ifs_not_elif` 因 `pretty` 给 `Compare` 加了外层括号输出 `ifs (x==1)` 而非原 `ifs x==1`；修 `xlang/ast.py condition_text` 仅对 Compare 保留旧无括号形式，LogicalOp 仍由 `expr_text` 带括号。② `tests/test_for_loop.py` 仍断言“未实现：逻辑运算…”的旧字典文案；同步为“已实现：逻辑运算…”，未实现清单只留切片等。修复后定向 42 全过、全量 460 OK。旧失败记录留作历史，未修改旧阶段证据。

## 5. 存储快照（写文档前）

`docs/STORAGE-LEDGER.md` 同时记录。`.tmp/logical-pre-doc-xdisk.json`，`checked_at=2026-12-28T14:44:07+08:00`：

- D free **179,073,888,256 B**、X used **1,183,428,067 B**、headroom **71,699,705,856 B**。
- quota=50,000,000,000 B、floor=107,374,182,400 B；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、reasons/warnings 均空。文档/提交/推送后的快照另记存储账本与回执。
- 无新下载/安装/第三方包/付费云调用；无独立可信 token 账单读数，不虚报实际金额或余额。
- 写文档后复核 `.tmp/logical-post-doc-xdisk.json`，`checked_at=2026-12-28T14:49:21+08:00`：D free **179,090,300,928 B**、X used **1,166,991,294 B**、headroom **71,716,118,528 B**；ok/floor_ok/baseline_ok=true、over_baseline=false、reasons/warnings 空。

## 6. 必须保留的边界

**这是早期版本，是可执行程序，我们没有数字证书**；不承诺生产/关键/高安全适用，不要求关闭安全防护。`astdio.xh` 仍是 `partial` 实验描述符，不是完整原生标准库；逻辑运算补上的是语言级 bool 短路表达式，不能冒充 `andifs` 等仍登记的语句/关系函数。`native-x64` 生成/运行受支持子集不依赖宿主编译器或语言运行库，但编译种子/GUI 仍借用 CPython/Tk，显式 `cpp` 仍借 g++ 对照，C/Python 原生兼容仍是限域首片并保留明示的借用回退；不称完全独立化/全部换血/G4/自举完成。未重打包，旧 `dist` 不含本切片。`xseed0.3.0` 四份阶段文件已保存在独立本地分支 `wip/paused-basic-library-20261222`（wip 提交 `bdfff72`），未并入 main、不发布。后续仍按 ADR-0053：基础原始库确认成功后才直接导入通用 JSON，早期不做 X 风化；当前尚未实现 JSON，也未宣布基础原始库已经完整。

## 7. 发布回执（2026-12-28）

- 实现、测试、示例、审计与文档提交：`c19459da0bd741040bcee3ce2500560c9a3d0ee9`（`feat(logic): add bool logical operators with short circuit`）。主分支 `main`；旧标签不动、无新标签；软件/正式语法/兼容/IR 版本不变；未重打包，旧 `dist` 不含本切片。
- 已推 Gitee `gitee`：`9d62424..c19459d  main -> main`；已推 GitHub HTTPS：`9d62424..c19459d  HEAD -> main`。推送后 `git ls-remote`：GitHub `https://github.com/Aster-CN/X-Studio.git refs/heads/main` 与 Gitee `refs/heads/main` 均为 `c19459da0bd741040bcee3ce2500560c9a3d0ee9`，等于本地 `HEAD`。
- 旧标签核验：`v0.1.0-beta` peel 后 `bffa87cccad367939f233cbca9ddc54b4ac45766`、`v0.1.1-beta` peel 后 `b8616d83ea6a77994795ffa1157fe3d915c7b1df`，两端不变。
- 推送过程失败留档：①默认 PATH 的 Git ssh 出现 `fatal error - couldn't create signal pipe, Win32 error 5`；②以 `GIT_SSH_COMMAND` 指向既有 `.tmp/git-ssh-wrapper.cmd` 时由 `sh.exe` 报同类 signal pipe 错误；③以 `GIT_SSH` 指向 wrapper、在获准读取既有发布密钥后，Gitee 成功、GitHub 返回 `Permission denied (publickey)`。随后仅只读使用既有 GitHub 凭据（不记录其内容）经 HTTPS 推送成功，未更改远端配置、未新建凭据。发布路径是使用本仓库既有授权材料，不是改写系统工具链。
- 推送后 `tools/xdisk.py --need 0 --json` → `.tmp/logical-postpush-xdisk.json`，`checked_at=2026-12-28T15:25:01+08:00`：X used **1,167,470,891 B**、D free **179,088,789,504 B**、headroom **71,714,607,104 B**；quota=50,000,000,000 B、floor=107,374,182,400 B；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、reasons/warnings=[]。仍高于100GiB底线且低于50GB基线。
- `git status --short` 为空；`xseed0.3.0` 阶段工作已保存在独立 `wip/paused-basic-library-20261222` 分支（未并入 main、未发布），本次提交不包含；旧包与旧标签保留。此为 feature commit 推送回执；其后另以 docs 提交同步本回执，最终 main 以 docs 提交为准。
- docs 回执提交 `fadaea8f1832b23b254a4a1125d1e83029f61495` 已推 GitHub/Gitee `main`；两端 `ls-remote` 在该次推送后均为 `fadaea8...`。功能提交为 `c19459d...`，docs 回执随后推进 `main`；旧标签/旧包未动。
