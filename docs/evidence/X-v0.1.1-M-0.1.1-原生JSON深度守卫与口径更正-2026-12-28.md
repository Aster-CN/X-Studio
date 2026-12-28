# X v0.1.1 Beta · 原生通用 JSON 验证器递归深度守卫与口径更正 · 2026-12-28

- 决定：[ADR-0056](../decisions/0056-原生JSON验证递归深度守卫与语法口径更正.md)；承接 [ADR-0055](../decisions/0055-原生通用JSON首片语法验证.md) 首片
- 版本口径不变：`X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`
- 范围：仅修 `json.valid(str)->bool` 原生语法验证器的真实资源边界并更正文案；不新增语法/api、不改变库导出、不重打包、不动旧标签
- 告知：早期版本；X Studio 与生成程序是可执行程序；我们没有数字证书。

## 1. 真实问题与失败留档

1. **旧原生验证器未设递归深度上限。** 原实现 `rt_json_value` 直接递归 `rt_json_array`/`rt_json_object`，无深度计数。以 `printif(json.valid(scunif()))` 生成的 native PE 喂入嵌套数组：100/500/1000/5000 层返回 True；20000、60000、150000 层被 Windows 以 `3221225725 = 0xC00000FD (STATUS_STACK_OVERFLOW)` 终止，stdout/stderr 空。首片 README 声称“严格语法、深嵌套有固定边界”但当时只有栈的偶然限制，不能算可靠边界。
2. **文档过度声明代理配对。** 实际验证器只检查 `\uXXXX` 四位十六进制；不解码、不组合代理，孤立 `\uD800`、`\uDC00`、成对 `\uD800\uDC00` 均可为 True。原字典“拒绝未配对代理项/验证配对”的说法错误，不能用“更严格”掩盖。RFC 8259 ABNF 是语法，不要求 Unicode 语义配对；现明确仅语法检查。
3. **差分脚本首轮自身 off-by-one。** 循环上界曾写 N 造成 N+1 行，把 `for i in N-1` 后 3128 输出对应 3128 输入、0 不一致。这不是验证器错误，但作为失败/调试留档。另原始 PowerShell Tee 管道首跑 `$LASTEXITCODE=1` 不能冒充测试失败或成功；用纯 Python unittest 重跑得 exit0、Ran472/OK(skipped=1) 留证。

## 2. 修复与边界

- `xlang/backends/native.py`：新增 `JSON_MAX_DEPTH=1024`；`rt_json_valid` 根深度0；`rt_json_value` 在读取值前比较 R8 并超限转 invalid；array/object 入栈时保存父深度，调用每个子值前 `parent+1`，返回后父深度不变；仅这些递归入口加计数，保持字符串/数字扫描逻辑不变。
- **边界实测（容器层数）：** 1023 层包标量 True、1024 层包标量 False；1024 层空数组 True、1025 层空数组 False；object + literal 1023 True / 1024 False；15000 层安全 False、exit0、stderr 空。深度是资源上限，不是 RFC 语法本身；超限是合法的语法判定 False，不使进程崩溃。
- `\uXXXX`：只校验四位十六进制，**不检查或解码 UTF-16 代理配对**。孤立代理语法可为 True；输入必须先为合法 UTF-8 `str`，不提供 Unicode 语义/安全互操作保证。必须明确：反复说“严格 RFC”不能代替这些资源/语义边界。

## 3. 代码/文档改动清单

- 代码：`xlang/backends/native.py`（深度常量、根初始化、入口 guard、array/object 子值深度传递）；`xlang/dictionary.py`（`json.valid` summary/notes 更正、1024 边界、不检查代理）。
- 测试：`tests/test_native_json.py` 增至 10 条（新增深嵌套边界、孤立代理语法、保留原有首片9条）；`tests/test_dictionary.py` 15 条断言更正；无新第三方依赖。
- 新工具：`tools/json_valid_differential.py`（Python stdlib `json.loads` 仅测试 oracle；被测输出由 native PE 产生；stdlib 不进入生成/运行路径）。
- 证据文件：`docs/evidence/json-valid-differential-2026-12-28.log`、`docs/evidence/json-depth-boundary-2026-12-28.log`、`docs/evidence/astdio-audit-json-hardening-2026-12-28.json`。
- 现势文档与规则：README、CHANGELOG、docs/00-开发策略.md、docs/history/历史册.md、AGENTS.md；ADR-0055 与旧首片证据 MD 仅加修订注记，不改旧哈希/旧记录冒充当轮。历史错误表述应标“当时误称/被 ADR-0056 修订”，不继续传播。

## 4. 验证命令与结果

- 定向默认 native 深度/语法：`python -B -X utf8 -m unittest tests.test_native_json -v` → 初跑9/旧版到新增全部通过；修正后 `tests.test_native_json` 10条。
- 定向字典：`python -B -X utf8 -m unittest tests.test_dictionary -v` → 15条通过；连同 native 合计 `Ran 25 tests ... OK`。
- 差分：`python -B -X utf8 tools/json_valid_differential.py` → cases=3128 outputs=3128 stderr_bytes=0 mismatches=0（stdout 判定按 oracle）。
- 深度边界：`python -B -X utf8 tools/json_valid_differential.py` 或本轮已生成 `.tmp/json-depth-boundary-2026-12-28.log` 对应原生日志 → 7条全部 exit0、stderr空；真实旧版150000崩溃与新版15000安全False均已记录（旧版无保留自动日志，但命令/退出码/输出如实）。
- 全量：`python -B -X utf8 -m unittest discover -s tests -v 2>&1 | Tee-Object ... .tmp/json-hardening-full.log | Select -Last14` → `Ran 472 tests in 176.803s`、`OK (skipped=1)`，日志 SHA-256 `79495F315F16F3FD87F92DAE8C59E2AA890C111BBAA57CB923AA3DDECF7C06CB`；管道外层 shell exit1 仅错误流记录问题，不是 unittest 失败。另 `python -c "import unittest; ... TextTestRunner(verbosity=0) ..."` 重跑 `Ran 472 tests in 189.956s`、`OK (skipped=1)`、`EXIT=0`；`.tmp/json-hardening-full-plain.log` SHA-256 `78B7BAADE989CE5D9EFA2449045351F63804A664D628B895ACA9875E311E6D09`。

## 5. 产物、审计与解释

- 示例仍 `examples/x_v015_json_valid.x`；重编 `.tmp/json-valid-hardening-example.exe`（不入 Git）14,336 B，SHA-256 `C8BB8BF116EEF430006CF8DB61CC3735DA44DA6728D3850966E50EB507DA2A7D`，exit0，stdout `True\nFalse\nTrue\n`（符合该例期望），stderr空。旧首片证据中的 hash `cf47…` 是旧构建记录，已被本轮取代，不冒充当前。
- 审计 `docs/evidence/astdio-audit-json-hardening-2026-12-28.json` SHA-256 `4D8483FE54A37A9BC715FDEF69116ED285A54DD5A45A496BD4974AF75EFF2E75`；36用例、manifest一致、native_verified17、cpp_backend_only空、not_implemented5、extra_definitions `json.valid=native_verified`。审计中每个仍只据真实入口计，不把额外内建增为库导出。
- 差分日志SHA-256 `823A7E5CA9D0A24DE6A0F208E4BC613203FBD4403445555ED33E323B430D8598`；深度边界日志SHA-256 `34D50487107402F405455AC8BB0FF88A1DFA5A7DFBB053F073426632625FC69C`。
- 默认 X 生成与运行仍不调用CPython/GCC/g++；stdlib json仅测试oracle。原生PE仍无CPython/CRT依赖（保留首片验证范围），显式cpp后端对额外内建不接受；未新增宿主回退。

## 6. 限制 / 存储 / 发布

- 仍只是 JSON 语法验证首片；没有解析树、字段/值访问、数字转换或范围检查、序列化、X 风化模型或 Unicode 解码语义；未做全面恶意输入安全审计。不是完整 JSON 库、`astdio.xh` 导出、完整原始库、G4、Studio 独立化或自举完成。
- 未重打包，旧 dist 不含本轮及其后源码能力；未改正式版本、语法代、兼容代、IR、旧标签。`xseed0.3.0` 等未提交 WIP 保留在独立分支，不混入 main、不报告为发布。
- 存储：写文档前 `.tmp/json-hardening-predoc-xdisk.json` = X used **1,207,021,883 B**、D free **155,792,244,736 B**、headroom **48,418,062,336 B**、ok/floor_ok/baseline_ok=true、over_baseline=false、experiment=false。收尾 JSON 同目录 `X-v0.1.1-M-0.1.1-原生JSON深度守卫与口径更正-2026-12-28.json` 记录更新快照。只写 `D:\office\X`；无新下载/安装/第三方包/付费云；不改 AsterAI/系统盘。
- 发布：功能提交 **`6392e988b2085a5940c27482536d13a92b8ee9f7`**（`fix(native): bound JSON validator recursion and correct Unicode wording`）已推送至 **GitHub `Aster-CN/X-Studio`** 与 **Gitee `Aster-home/X-Studio`** 的 `main`；两端 `git ls-remote refs/heads/main` 均为该完整 SHA、与本地 HEAD 一致。旧 `v0.1.0-beta`/`v0.1.1-beta` 未动、无新标签、未重打包；`xseed0.3.0` 等未提交 WIP 仍在独立 `wip/paused-basic-library-20261222` 分支，不混入 main、不发布。
- 通道留档（不记录凭据）：Gitee 直接 ssh 遇 `sh.exe` signal pipe，使用既有本地 SSH wrapper 后成功（`764c353..6392e98`）；GitHub HTTPS 的 schannel/GCM 交互/Schannel 失败后，使用既有授权本地令牌通过临时 `GIT_CONFIG_COUNT` extraheader 与 OpenSSL 子进程推送成功（`764c353..6392e98`）；未打印/落盘令牌、未改 remote 或系统工具链。首次 Gitee wrapper 成功后 GitHub wrapper SSH 被拒，随后换既有授权 HTTPS 成功，两端最终均已核验。
- 推送后 `.tmp/json-hardening-postpush-xdisk.json`（`2026-12-28T16:49:51+08:00`）：X used **1,207,468,809 B**、D free **155,791,589,376 B**、headroom **48,417,406,976 B**；quota=50,000,000,000 B、floor=107,374,182,400 B；ok/floor_ok/baseline_ok=true、over_baseline=false、experiment=false。随后仅 docs 回执以单独提交同步 main；无独立可信本轮 token 账单读数，不虚报金额/余额。范围仍是原始库未完成；本阶段只加固已有 `json.valid` 单函数，不能宣称语言或 Studio 已完全独立。
