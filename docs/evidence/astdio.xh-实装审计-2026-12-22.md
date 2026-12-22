# `astdio.xh` 实装审计与默认原生可用性更正

- 日期：2026-12-22
- 依据：Aster m17072；ADR-0042
- 结论：**声明已纠正；基础完整原始库未完成，暂不能进入“三语言全面独立化即可”阶段。**

## 可重跑命令

```powershell
Set-Location D:\office\X
& D:\Dev\Python\python.exe -B -X utf8 tools\audit_astdio.py --json .tmp\astdio-audit-after.json | Out-File -Encoding utf8 .tmp\astdio-audit-after.stdout.txt
& D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v *> .tmp\astdio-full.log
```

审计工具不修改系统或全局环境；它在仓库 `.testtmp` 下使用短生命周期的构建/运行目录。
构建仍按现有架构借用本机 GCC 做显式 cpp 对照；默认 native 结果单独记录，不作为借用证明。

## 实测结果

| 归属 | 数量 | 名称 | 判定 |
|---|---:|---|---|
| 默认 native-x64 实际编译运行 | 9 | `printif`、`str`、`dif`、`if`、`ifs`、`elif`、`else`、`while`、`int` | 前端接受、构建成功、退出码 0、stdout 匹配、stderr 空 |
| 仅显式 cpp 诊断后端实际编译运行 | 4 | `loint`、`float`、`floats`、`dabou` | 默认 native 报 `XNAT9001` 且不产生产物，绝不回退/冒充 |
| 两种后端均未实装 | 9 | `scunif`、`ifinput`、`andifs`、`for`、`list`、`afts`、`ifos`、`rootos`、`rtos` | 仅有定义/登记或未来内核库线索，不计入可用数 |

26 个审计用例（含正例、类型/控制流边界和仅 cpp 对照）保存于
[审计 JSON](astdio.xh-实装审计-2026-12-22.json)，字段 `observed` 与 `manifest_claims` 一致，
`manifest_check.passed=true`、`mismatches=[]`。该 JSON 的 SHA-256：
`99008c4c39cef0041de3e12e3cca3fa6fcd7250e1d5b632bebb3d9a3fb76c1f6`。

补充探测：

- 旧式固定求和 `dif` 在实际原生后端可生成/运行，输出符合测试预期；`dif` 的值返回 `-> int` 与 `-> str` 有实际原生成功路径。
- 四个额外数值类型前端可接受，但默认 native 构建返回不支持且无产物；显式 cpp 可构建/运行，这一差异是旧清单夸大的根源。
- 每个 READY 且非模态 `uibox` 的控制台字典示例均实际走默认 native 验证；有窗口的原型 `uibox` 另属实验内建，不计 `astdio`。

## 纠正的声明

- `lib/astdio.xh` 的 `exports` 从 13 项收窄到 9 项；新增 `cpp_backend_exports` 4 项；`declared_only` 为 9 项。
- `xlang/dictionary.py` 中 `int/str/ifs/dif/printif/str(...)` 的“默认可用”说明改为已测范围；库条目标题改为“实验性基本库描述符”，避免“已实装完整库”的误读。
- `tests/test_dictionary.py`、`tests/test_multilang.py` 中旧的“实验性实装/完整描述”断言一起纠正；新增 `tests/test_astdio_audit.py` 三条自动审计回归。

## 验收记录

- 定向：`tests.test_astdio_audit`、`tests.test_dictionary`、`tests.test_multilang` 共 30 条通过（`.tmp/astdio-targeted-tests.log`）。
- 全量：`Ran 395 tests in 118.507s / OK (skipped=1)`；394 通过、1 条既有符号链接权限 skip、0 失败/错误；退出 0，日志 `.tmp/astdio-full.log`，SHA-256 `f0c3b72e2a2909eec8d373ccc337d5e8e3c49bc84aa28916ffa084b505829651`。
- 版本仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`；未改旧标签，未发布新包，未新增外部依赖/下载/付费 API。
- 更早定义流程文档与本次审计共 20 个文件提交为 `f6dcf0bc9759370d02c51d86ac2457ffe0d10595`；它们不把定义登记当库实现。既有 xseed 0.3.0 阶段代码（`seed/xseed.c`、`seed/xstudio_native.c`、`tests/test_xseed.py`、`tests/test_xstudio_native.py`）仍未暂存/未提交、未发布。
- 本轮无可信的独立 bili 起止账单读数，不虚报实际花费/余额；授权与账单以用户侧为准。

## 判定与后续

**基础完整原始库不属实。** `astdio.xh` 仍是描述符，已实测面只覆盖默认原生 9 项，另有 9 项登记未实现；
因此不能按“接下来即可三语言合作独立化”宣称条件已经满足。按 Aster m17072 的审计要求，本轮先纠正
声明与证据，下一步继续补实装默认 native 的已定义基本能力，待真实可运行清单达到定义验收后再组织三语言
协作独立化。

## 提交、推送与收尾回执（2026-12-22 17:06:09 +08:00）

- 本地提交：`f6dcf0bc9759370d02c51d86ac2457ffe0d10595`（`audit: correct astdio native availability claims`），20 文件，严格不包含 xseed 0.3.0 的 4 个未暂存 WIP 文件。
- `git push origin main` 与 `git push gitee main` 均退出 0；`git ls-remote origin refs/heads/main` 与 `git ls-remote gitee refs/heads/main` 均为 `f6dcf0bc9759370d02c51d86ac2457ffe0d10595`。首次直连 SSH 的 `signal pipe, Win32 error 5` 是环境错误；使用仓库既有 `.tmp/git-ssh-wrapper.cmd` 调用系统 OpenSSH 后成功，不是认证/权限失败。
- 旧标签未移动、未建新标签、未新发软件包/版本：`v0.1.0-beta` 标签对象 `a960d4ae1cc7859c4752c00e07c202983b326bf1`（peel `bffa87cccad367939f233cbca9ddc54b4ac45766`）；`v0.1.1-beta` 标签对象 `c3bea911d30898ccd364409e82334af98e5768e3`（peel `b8616d83ea6a77994795ffa1157fe3d915c7b1df`）；两端 ls-remote 与本地一致。
- 推送后收尾测盘：`used_bytes=954,341,387`、`free_bytes=184,283,516,928`、headroom=76,909,334,528，floor/baseline OK，无超基线实验/告警。WIP 四文件仍在工作区且不属已发布提交。
- 本回执文档随后再同步至两端的 main；这不改变软件版本、标签、语言功能或库实现范围。
