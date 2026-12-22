# X v0.1.1 Beta · M-0.1.1 历史遗留缺陷审计与回归加固

日期：2026-12-21 至 2026-12-22（收尾快照 2026-12-22 13:10:44 +08:00）

> **早期版本告知：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；
> 我们没有数字证书，Windows SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护；
> 不承诺生产、关键或高安全适用。**

决策记录：[ADR-0036](../decisions/0036-历史遗留缺陷审计与回归加固.md)。前序交付：
ADR-0034 默认 X 原生后端，ADR-0035 C/Python 原生限域首片。本证据记录在其上的审计加固，
**不替换**旧证据中的历史哈希。

## 1. 范围、版本与结论

- Aster 授权先修最要紧且可复现的历史遗留 bug，集中修复并做回归，不制造修复、不夸大；
  本轮专项额度 ¥2。没有新增付费云端调用；没有独立可信的计费差分，不虚报花费/余额。
- 版本仍 `X v0.1.1 Beta` / `0.1.1-beta` / 语言 `X v0.1.1` / 语法代 `X-0.1.3` /
  兼容代 `M-0.1.1` / `xcf-ir/0.2`。旧标签不移动。
- 审计完成并修复 **18 个可复现缺陷的回归场景**，新增 `tests/test_audit_regressions.py`
  共 18 条、全部通过；全量由 349 增到 **367 条，366 通过、1 条既有符号链接权限 skip、
  0 失败/错误**。
- **边界：不是“所有历史 bug 已修复”。** 未确认的数值嫌疑没有制造修复；未实现的语义、
  标准库、任意 Python/C、宿主种子替换不在本轮。前端审计另记录了一处参数/后定义同名函数
  的接受顺序边角，无错误机器码实证，待 Aster 确认，不自行改变语义。

## 2. 可复现修复清单（18 条回归）

| 回归场景 | 修复前可复现问题 | 修复后可观察行为 |
|---|---|---|
| 原生数值局部仅分支赋值 | 进入函数时数值槽保留栈垃圾，与 C++ 对照不一致 | 数值槽从 0 开始，`printif` 得到一致结果 |
| 原生字符串槽未赋值读取 | 0 槽被当字符串指针打印/访问崩溃 | 字符串槽指向有效空字符串 `rt.empty` |
| 原生拼接的结尾 NUL | 拼接缓冲缺结尾 0，借入 `uibox` 时可能越界 | 多分配 1 字节并写 NUL，正文长度/内容不变 |
| 原生字符串堆分配失败 | 空指针继续写入触发 0xC0000005 | 进入可读的运行时失败诊断并以非零退出 |
| C 反斜线续行 | 被静默忽略，可能改变指令/字符串边界 | C 限域前端显式诊断拒绝 |
| Python `while ... else` / 重绑 `print` | 前前端未实现却被降级成错误语义或崩溃 | 显式诊断拒绝，不伪装执行宿主语义 |
| Python 过深一元链 | 向前端泄漏 Python `RecursionError`/traceback | 返回编译器可读诊断 |
| `true`/`false` 作变量名 | 被静默当普通变量，与布尔保留字冲突 | 保留字；读取产生 `XV3206`，正确表达式仍工作 |
| `while 1` 且体每条路径 `ruturn` | `_always_returns` 认为无返回值，误拒合法函数 | 保守接受这一静态恒真且必返回情形 |
| BOM 起始的 C 头语法错误 | 列偏移错误 | 仍报第 1 行第 1 列 |
| 基本库列表混合逗号/分号/空白 | 不同入口处理不同或产生空项 | 统一扫描、过滤空项，结果一致 |
| `ast.pretty` 的 `ifs` 链 | 调试输出误印 `elif` | 统一打印 `ifs`；不改变两套语义 |
| 原生 PE 导入目录/描述符 | 缺零封底/ IAT 范围未精确覆盖实际槽 | 加完整零项封底，IAT 连续且目录精确覆盖 |
| 借用工具超时 | 丢弃此前已经刷新到 stdout 的部分输出 | 保留已 flush 字节，再清理子进程树 |
| 成功父进程留下持有管道的孙进程 | 读管等待 EOF 悬挂 | 用 Job Object 回收，及时返回 |
| 后台忙时另存为 | 成功写盘但拒绝允许的路径更新 | 用户显式允许时写新路径，只更新对应标签元数据/语言 |
| 后台忙时关闭 dirty 标签 | 无法在确认后关闭，或可能误关/丢编辑 | 确认激活后允许丢弃；取消保留文本与作业状态 |
| worker 异常尾部 | 末尾异常覆盖更早有用诊断 | GUI 保留异常/堆栈中可读的存活部分 |

18 个 test method 名称：

1. `test_native_locals_start_zero_like_cpp_for_branch_only_assignments`
2. `test_native_str_slot_zero_before_assignment_prints_empty_not_crash`
3. `test_native_string_concat_appends_nul_for_uibox`
4. `test_native_string_arena_oom_is_diagnostic_not_access_violation`
5. `test_c_line_splice_is_rejected_not_silently_ignored`
6. `test_python_while_else_and_print_rebinding_are_rejected`
7. `test_python_deep_unary_is_diagnostic_not_recursion_error`
8. `test_bool_words_are_reserved_and_not_silently_variables`
9. `test_syntactic_tautology_while_body_return_is_accepted`
10. `test_bom_c_header_points_to_line_one_column_one`
11. `test_inspect_source_mixed_library_separators_and_blank_entries`
12. `test_pretty_ifs_chain_uses_ifs_not_elif`
13. `test_import_directory_has_zero_terminator_and_exact_iat_run`
14. `test_timeout_preserves_flushed_partial_output`
15. `test_successful_parent_with_pipe_holding_grandchild_is_reaped`
16. `test_save_as_explicit_allow_busy_writes_and_keeps_document_metadata`
17. `test_close_confirmation_can_activate_and_discard_dirty_tab_while_busy`
18. `test_worker_failure_carries_surviving_stack_text_to_gui`

## 3. 代码与归属

修改 10 个语言/界面文件（260 insertions / 73 deletions）：
`xlang/ast.py`、`xlang/sema.py`、`xlang/basiclib.py`、`xlang/modes.py`、
`xlang/multilang.py`、`xlang/native_compat.py`、`xlang/proc.py`、`xlang/gui.py`、
`xlang/backends/native.py`、`xlang/backends/native_asm.py`。

- **自有**：X/C/Python 限域前端、类型化 IR、x86-64 指令编码、PE 写出和对应原生运行时
  的首片；本轮只加固其已公布子集。
- **借用，计划退出**：X Studio/Tk/编译器种子依赖 CPython 3.14.2；随包标准库复制自
  借用 CPython；GCC/g++ 显式回退/旧对照仍借用。默认 X 与 native-compat 成功路径不调用
  GCC/g++、不嵌 CPython/CRT。
- 原生兼容 C 不是完整 C11；原生兼容 Python 不是完整 Python 3；共用一个工作台不是统一
  ABI/自动互操作/技术自举完成。未知输入仍拒绝，合法超集才按其既定归属显式借用宿主；
  不静默回退且不把借用产物标 native。

## 4. 最终测试与真实冻结证据

- 基线：ADR-0035 全量 349 条中 348 通过、1 既有 skip、0 失败。
- 专项：`D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_audit_regressions -v`
  → 18 tests，全部通过，0 fail/error。`.tmp/audit-regress.log` SHA-256
  `d6bec83985deefe2cc45c31f1acd88e0aa1ba4d5a3fd88325c47943ed687e74b`。
- 全量：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`
  → `Ran 367 tests in 102.058s` / `OK (skipped=1)`，0 失败/错误。`.tmp/audit-full.log`
  104,554 B，SHA-256 `95208990e3fdf77f572381026d2fc862f95fa9083b409cf81bf666c230f58985`。
- 最终目录重打包后，在隔离环境（PATH 只留系统目录，移除 PYTHONHOME/PYTHONPATH）真实
  启动冻结 X Studio：默认 X flow → 输出 `X v0.1.1 · even=6, odd=4 / add=11 /
  precedence=7`、退出 0；原生兼容 C → `Hello from C in X Studio!`、退出 0；原生兼容
  Python → `sum 15 / 14`、退出 0。产物均在 `.tmp/xstudio-builds`，不是旧证据。

冻结截图（1920×1080 级 QA 浏览；附件见下表）：

| 用途 | 归档文件 | 字节 | SHA-256 |
|---|---|---:|---|
| 冻结默认 X flow | `docs/evidence/assets/X-v0.1.1-M-0.1.1-审计加固-冻结X流程-2026-12-22.png` | 142,113 | `449ce60e9dcbb8f521cac5835668cd37923dde3c4010c1ec5b0b2ac6d28dc3ae` |
| 冻结原生兼容 C | `docs/evidence/assets/X-v0.1.1-M-0.1.1-审计加固-冻结原生兼容C-2026-12-22.png` | 109,777 | `752a50b49a3e4a4dd5abb9384b9629ba4b82a37624f81b370b69e357f2980a36` |
| 冻结原生兼容 Python | `docs/evidence/assets/X-v0.1.1-M-0.1.1-审计加固-冻结原生兼容Python-2026-12-22.png` | 108,458 | `fc0e0fd6d55cc59ae47a197f080bac70bbea9493dbd622cd1da9f9e7b1c7eade` |

## 5. 便携包与存储

- 最终目录：`dist\XStudio-v0.1.1-beta-Windows-x64\`，1,749 文件，45,616,437 B；
  `SHA256SUMS.txt` 1,748 条、坏 0；ZIP 1,749 条目、`testzip None`。
- ZIP：`dist\XStudio-v0.1.1-beta-Windows-x64.zip`，**19,181,587 B**，SHA-256
  `39c2ced081b1f88b22b63b4cc7d4363c5779b674e4d275b839eeb8278fe04cce`。
- `XStudio.exe`：**2,627,118 B**，SHA-256
  `a327c290ca8e6017ef3dca8423ef4aaf2f250d133287e2e03f9a9b390049e6cb`。
- 生成物不纳入 Git；包继承早期版本、可执行程序、没有数字证书的显著 README 告知。
- 收尾 `tools/xdisk.py --json` 快照（原始在 `.tmp/audit-closing-xdisk.json`）：
  `checked_at=2026-12-22T13:10:44+08:00`；`floor_ok=true`，`baseline_ok=true`，
  `over_baseline=false`，`experiment=false`；X used **936,412,605 B**；D free
  **184,300,978,176 B**，高于 100 GiB 底线 107,374,182,400 B；headroom
  **76,926,795,776 B**。无新增大型下载、无安装第三方包，工具链未改。
- **发布回执（2026-12-22 13:19，Asia/Shanghai）：** 实现、回归、最终便携包说明与
  审计证据的提交 **`348d3b155edbf063f984d3b8ff322fab120c7d07`** 已推 GitHub
  `origin`（Aster-CN/X-Studio）与 Gitee `gitee`（Aster-home/X-Studio）的 `main`；
  两端均成功快进，`git ls-remote` 返回同一完整 SHA，本地 `HEAD/main` 一致。既有
  `v0.1.0-beta`（对象 `a960d4ae…`）与 `v0.1.1-beta`（对象 `c3bea911…`）未移动，
  未创建新标签。沿用仓库 `.tmp/git-ssh-wrapper.cmd` 与既有只读密钥/known_hosts，
  未改全局配置。推送后快照 `.tmp/audit-push-xdisk.json`
  （`2026-12-22T13:19:51+08:00`）：X used **937,140,227 B**，D free
  **184,301,215,744 B**，headroom **76,927,033,344 B**；`ok/floor_ok/baseline_ok=true`、
  `over_baseline/experiment=false`、无 reasons/warnings。仅追加本回执的 docs 提交
  将随后再同步两端 `main`，不复述为另一个版本或功能验收。

## 6. 未决、已知限制与后续

- `true`/`false` 诊断、未赋值槽零初始化与空串槽是已定义的最小安全行为；正式语言未定
  的未初始化规则仍由 Aster 定夺，本轮不把测试当语法冻结。
- 同参数/后定义函数同名的接受顺序不对称仅登记待确认，不改规则。
- 有些托管语义虽可被 CPython 接受，当前 native-compat 尚未实现，将按既有规则显式借用；
  不将本轮审计理解成新增 Python/C 特性。
- 18 条只覆盖本轮审计的可复现问题；后续继续按真实输入和回归寻找问题，不宣称穷尽。
- 早期版本 / 可执行程序 / 没有数字证书的告知、显示归属、旧证据和旧版本记录均保留。

第一署名（理论开发者 / 项目发起人）：Aster-ded（Aster）。第二署名（代码开发支持）：DSH Agent。
