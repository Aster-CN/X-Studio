# 原生 `list` 前瞻切片验收证据（2026-12-27）

- 归属：Aster 开源计划 · X；第一署名 Aster-ded（Aster），代码开发支持 DSH Agent。
- 版本不变：`X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`。本轮是默认 `native-x64` 的初始异构列表前瞻切片，不是完整容器库或完整 X-0.1.5，未重打包/移动标签。

## 已完成与边界

- 支持列表字面量、空列表、异构元素（整数/布尔/字符串/嵌套列表）、非负与负索引、索引赋值、`append`、`len`、`printif`/`str` 显示、别名与嵌套别名观察；嵌套字面量使用 `.lst` 标记。默认 native 直接生成 x64/PE，运行期索引错误为 `XNAT05`/exit4。
- **未实现**：切片、所有权回收/释放、环检测、更多容器方法、完整 X-0.1.5；自引用环可能泄漏，未做恶意输入安全审计。显式 `cpp` 对照后端不支持 `list`，必须明确拒绝，不静默回退。
- `lib/astdio.xh`仍`status=partial`；实测 `exports` 17 项（新增 `list`），`cpp_backend_exports` 16 项不含 `list`，`declared_only` 剩 `andifs/afts/ifos/rootos/rtos` 5 项。`len(str)` 是额外通用能力，不属导出表。仍未达到“基础原始库完整属实”。

## 验证记录

- 新 `tests/test_native_list.py` 9 条：异构显示、空表/转义、增长/别名/负索引/嵌套、动态复制/再标记、越界错误、静态边界、IR、不调用宿主工具、显式 cpp 拒绝。
- 定向 `tests.test_native_list tests.test_astdio_audit` 14 条通过；更早五项定向 50 条通过（在 WIP 分支上运行的历史结果）。
- 在 `main` 基线上（仅复制列表相关变更，不含 xseed WIP）的最终全量：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`，**434 条中 433 通过、1 条既有符号链接权限 skip、0 失败/错误**，`Ran 434 tests in 297.177s / OK (skipped=1)`。日志 `.tmp/native-list-main-full.log` 125314 B，SHA-256 `21abb9261f4d0ac02037ba1510b960eed28f68a62a7e4543234f533112ccc8a5`。
- `tools/audit_astdio.py --workdir .tmp/list-audit --json docs/evidence/astdio-audit-list-2026-12-27.json` exit0，manifest 一致、native_verified 17、cpp_backend_only []、frontend_only []、not_implemented 5。审计 JSON 18828 B SHA-256 `75e12f4d0b68d035ecdd88ab434a4d8a6a74daa94010b9579d42a47e10ee1020`。
- 新 `examples/x_v015_list_slice.x` 默认 native CLI 实际运行 exit0、stderr 空，输出六行：`[1, "two", 2.50]`、`3`、`[[1, "TWO", 2.50, 3]]`、`[1, "TWO", 2.50, 3]`、`TWO`、`"TWO"`。PE 12800 B SHA-256 `d2b42b092de044feae65c9dff4fccf3c88e1ef5216c36abfef43f328d6204c29`。
- 失败归档：WIP 首轮 50 条中 3 失败（字典条目总数旧期望16→17、for计划文字、审计把 native-only list 错期望给 cpp）；已修审计为逐后端实测并同步测试，后续全过。迁至 main 首跑报 `ImportError: AppendStmt`，原因是漏复制 ast/lexer/parser/ir 四文件；补齐后定向与全量均通过。这些是集成/测试问题，最终不隐瞒。

## 存储与发布

- 写前 `.tmp/list-pre-doc-xdisk.json`（2026-12-27T18:51:36+08:00）：X used 1,092,060,033 B、D free 188,292,616,192 B、headroom 80,918,433,792 B；ok/floor/baseline 均 true、over_baseline=false。
- 文档后 `.tmp/list-postdoc-xdisk.json`（2026-12-27T19:02:58+08:00）：X used 1,092,405,483 B、D free 188,292,182,016 B、headroom 80,917,999,616 B；ok/floor/baseline 均 true。仅写 `D:\office\X`，无新依赖/下载/付费云；`xseed0.3.0` 未提交阶段成果仍保留在 WIP 分支 `wip/paused-basic-library-20261222`（提交含 `bdfff72`；`1d99773`/`fb157dc` 历史 WIP），未推远端、未误报发布。
- 当前未重打包便携包；`dist` 仍是旧快照，不含本切片。对外早期版本、可执行程序、没有数字证书告知继续显著保留。

## 提交与推送回执
- 2026-12-27：实现、测试、清单、证据与文档提交 **3290553210a65dd6ef76c7f23167d27c1837403b**（feat(native): add initial heterogeneous list slice）已推 GitHub origin 与 Gitee gitee 的 main；git ls-remote 两端均同 SHA，旧标签未动，WIP 分支/提交仍只在本地、未推送。
- 推送后 .tmp/list-postpush-xdisk.json（2026-12-27T19:48:33+08:00）：X used **1092695276 B**、D free **188291866624 B**、headroom **80917684224 B**；ok/floor_ok/baseline_ok=true，仍在50GB基线、100GiB底线内。
