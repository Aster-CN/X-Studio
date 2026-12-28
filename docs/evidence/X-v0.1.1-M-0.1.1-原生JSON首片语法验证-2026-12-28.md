# X v0.1.1 Beta · 原生通用 JSON 首片语法验证（`json.valid(str) -> bool`）
> **修订注记（2026-12-28，ADR-0056）：** 本文件保留首片历史记录与当时哈希/计数；其中 `\uXXXX` “代理配对”声明不实（实际仅四位十六进制语法，孤立高/低代理可为True），且当时未设递归深度护栏，≥20000层会栈溢出。现行口径、`JSON_MAX_DEPTH=1024`、15000层安全边界、差分3128条0不一致及472测试通过见 `X-v0.1.1-M-0.1.1-原生JSON深度守卫与口径更正-2026-12-28.md/.json` 与 ADR-0056。


- 日期：2026-12-28（Asia/Shanghai）
- 依据：Aster m17072 基础库逐项实核；m19232 以 X/X Studio 为中心；m21760 + ADR-0053 通用 JSON 路线；本轮决定 ADR-0055。
- 状态：实现、默认 `native-x64` 实际构建运行、定向/全量回归与审计、UI 字典通过；未重打包。**基础原始库仍不完整。**
- 第一署名/理论开发者：Aster-ded（Aster）；第二署名/代码开发支持：DSH Agent。

## 本轮范围

- 新增额外通用内建 `json.valid(str) -> bool`，由默认自有 `native-x64` 直接编码 x86-64/PE 的严格 JSON 语法验证；早期只验证，不做 X 风格模型或数据访问。
- 不改变 `astdio.xh` 导出数（native 实测 17、cpp 16 且缺 native-only `list`）；不是新库导出，不把 `json.valid` 冒充 `andifs/afts/ifos/rootos/rtos` 的实现。
- 修改文件：`xlang/parser.py`、`xlang/sema.py`、`xlang/backends/native.py`、`xlang/dictionary.py`、`tools/audit_astdio.py`、`lib/astdio.xh`、`tests/test_astdio_audit.py`、`tests/test_dictionary.py`；新增 `tests/test_native_json.py`、`examples/x_v015_json_valid.x`；新增审计 JSON 与本证据。

## 行为与边界

- 语法验证覆盖 RFC 8259 的空白、对象、数组、字符串（转义、`\uXXXX` 四位十六进制语法；历史误称代理配对，见上修订注记）、数值语法、`true/false/null` 和尾随内容拒绝；输入是合法 UTF-8 `str`，输出 bool，不触发宿主异常。
- **只做通用 JSON 语法验证首片：** 不返回解析树、不读字段/值、不转数字、不做范围检查、不序列化、不做 X 风化模型；未做恶意输入安全审计，固定栈/深度有限，不能承诺生产/高安全用途。
- 默认 native 生成/运行不借 GCC/g++/CPython；显式 `cpp` 对照后端对此额外定义 unsupported，不静默回退。编译器种子/GUI 仍借 CPython/Tk；不称全部换血、G4 或自举。
- 旧 `dist` 未重打包、不含本切片；版本 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2` 与旧标签不动；xseed0.3.0 四份 WIP 保留在 `wip/paused-basic-library-20261222`，不混入 main、不发布。

## 真实运行与哈希

默认 native CLI（未设置 `XSTUDIO_GCC`，不借宿主生成）：

```text
D:\Dev\Python\python.exe -B -X utf8 -m xlang build examples/x_v015_json_valid.x -o .tmp/json-valid-example.exe
BUILT D:\office\X\.tmp\json-valid-example.exe (14336 bytes, backend=native-x64, console)
run exit=0; stderr empty; stdout:
True
False
True
```

- 示例源 `examples/x_v015_json_valid.x`：SHA-256 `f72968ff34f27fbadd8640ef437abc18b83ac75557209ee98e63bff85fd03043`。
- 默认 native 示例 PE：14,336 B，SHA-256 `cf47ed3ffc86a642c7de7535517ae114fbd015a43f6c850ad4c475dfa1d4be09`。
- `tools/audit_astdio.py --workdir .tmp/json-audit --json docs/evidence/astdio-audit-json-2026-12-28.json` → exit0。审计 JSON 36 用例，`manifest_check.passed=true`、`native_verified` 17、`cpp_backend_only=[]`、`not_implemented=[andifs,afts,ifos,rootos,rtos]`、`extra_definitions["json.valid"]="native_verified"`。审计 JSON SHA-256 `6a81f21b33de0d9c97adc4c8e9e0acf5ca280c11cc8cfae65158845ca7944a92`。

## 测试结果

- 新增 `tests/test_native_json.py` 9 条，覆盖合法对象/数组/数值/字面量、非法尾逗号/尾随内容/截断/非法字符串、X 侧调用实参数量/类型及额外定义边界；默认 native 实际编译运行。
- 字典与审计测试同步：READY 总数 26（仅说明当前实测/文档条目，不等于完整库）；`json.valid` 作为额外定义，不占 17 项导出。
- 全量：`Ran 471 tests in 189.891s` / `OK (skipped=1)`（470 通过 + 1 既有符号链接权限 skip，0 失败/错误）。日志 `.tmp/json-full.log` SHA-256 `39BD1D2D3EC1886A74874C93BF4B44B9AA4730F757C497D4A389D1DFB52F1B46`。
- 初次定向有字典总条数 25→26 与错误搜索断言失败，已修；不将首次失败写成全绿，也不删除失败记录。

## 存储与发布

- 文档写入前 `.tmp/json-prestorage.json`（`2026-12-28T16:06:58+08:00`）：X used **1,187,361,904 B**、D free **179,067,854,848 B**、headroom **71,693,672,448 B**；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、无 reasons/warnings。
- 本轮无新下载、安装、第三方包、付费云调用、后台常驻；只写 `D:\office\X`，不改 AsterAI/系统盘。
- 后续文档后/推送后快照与提交回执见本文件追加记录；无独立可信本轮 token 账单读数，不虚报实际金额/余额。

## 文档后快照

- .tmp/json-postdoc-xdisk.json（2026-12-28T16:11:21+08:00）：X used **1,187,390,039 B**、D free **179,067,785,216 B**、headroom **71,693,602,816 B**；quota=50000000000 B、floor=107374182400 B；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、reasons/warnings=[]。文档写入仅增加约24–27KB仓内占用，仍在50GB基线与100GiB底线内。

## 发布回执（2026-12-28）

- 功能提交 **`06f7c2ab4bee3aa6c92e03a3095ce97fb91bad2a`** `feat(native): add strict JSON syntax validation` 已推送至 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 的 `main`；推送后 `git ls-remote` 两端均为该完整 SHA，与本地 HEAD 一致。docs 回执另以独立提交同步同一 `main`，不移动旧标签、不打新标签、不重打包。
- 发布通道留档：Gitee 直连 Git ssh 遇 `sh.exe` signal pipe `Win32 error 5`，改用仓内既有 `.tmp/git-ssh-wrapper.cmd` 与 `GIT_SSH` 成功；GitHub HTTPS 在 schannel 下报 `SEC_E_NO_CREDENTIALS`，改用本机既有 OpenSSL 后端和既有授权凭据（只在子进程临时使用，不打印/落盘/改 remote 或配置）成功后已用 `ls-remote` 复核。这是发布通道排障，不改变功能/测试结论。
- 推送后 `.tmp/json-postpush-xdisk.json`（`2026-12-28T16:17:25+08:00`）：X used **1,187,813,206 B**、D free **162,838,298,624 B**、headroom **55,464,116,224 B**；quota=50,000,000,000 B、floor=107,374,182,400 B；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、reasons/warnings=[]。D 盘读数有外层波动，但远高于 100GiB 底线，X 仍在 50GB 基线内。
- 未产生新的下载/安装/第三方包/后台常驻/付费云调用；无独立可信本轮 token 账单读数，不虚报实际金额或余额。旧 `v0.1.0-beta`/`v0.1.1-beta` 未移动；`xseed0.3.0` 四文件 WIP 留在独立 `wip/paused-basic-library-20261222` 分支，不混入本次发布。基础原始库仍未补齐五项，不能称完整原始库或完成全部独立化。
