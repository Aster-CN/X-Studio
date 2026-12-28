# X v0.1.1 Beta · 原生通用 JSON 字符串序列化 `json.stringify(str) -> str` · 2026-12-28

- 决定：[ADR-0057](../decisions/0057-原生JSON字符串序列化与转义边界.md)；路线来自 ADR-0053，承接 ADR-0055/0056 的 `json.valid` 语法验证
- 版本口径不变：`X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`
- 范围：新增一个额外通用内建（非 `astdio.xh` 导出），只序列化单个 `str` 为 JSON 字符串字面量；不改语法、不改旧标签、不重打包
- 告知：这是早期版本；X Studio 与生成程序是可执行程序；我们没有数字证书。

## 1. 背景、API 与边界

`astdio.xh` 当前的 17 项声明导出已在默认 `native-x64` 实测覆盖；剩余 `andifs/afts/ifos/rootos/rtos` 仍是经定义问答明确只登记、后续或属于内核编译库的条目，不以假实现凑数。按通用 JSON 路线新增 **`json.stringify(str) -> str`**：

- 只接受恰好 1 个 `str`；其他数量/类型沿用 `XV3210`/`XV3215`；返回 `str`。不接收 int/float/bool/list/任意对象，也不提供解析树、字段访问、数字转换、反序列化或格式化。
- 返回一个带两端双引号的 RFC 8259 JSON 字符串字面量。`"`→`\"`，`\`→`\\`，U+0008/0009/000A/000C/000D→`\b`/`\t`/`\n`/`\f`/`\r`；其余 U+0000..001F 写小写 `\u00xx`；`/` 不转义；非 ASCII UTF-8（中文、emoji、U+2028、U+2029 等）原样保留，不强制 ASCII、不改写为 Unicode 转义。
- 原生两遍扫描：先按实际转义字节数加外围引号求 payload 精确大小，边界检查后一次申请 `header+payload+NUL`；再写出并回填字符串 header 的实际字节长度。NUL 按长度参与转义，不用 C 字符串截断；分配来自产物内 32 MiB arena，超限 `XNAT01`、exit 4、不截断。
- 默认 `native-x64` 直接编码 x86-64/PE，生成与执行不调用 CPython/GCC/g++、不读宿主 JSON、不依赖 CRT；显式 `cpp` 后端对这两个 JSON 额外内建仍明确 `BackendError`，没有静默回退。
- `json.stringify` 和 `json.valid` 均属 `extra_definitions`，不是 `astdio.xh` 的导出；描述符仍 `partial`、实测导出仍 17 项、已登记未实现仍五项。

## 2. 实现与失败留档

- 修改 `xlang/backends/native.py`：新增 `rt_json_stringify`、hex digit 常量、调用分派，并新增/更新相关注释。字符串仅对 quote/backslash、7 个 C0 短转义与其余 C0 做转义；非 ASCII 字节原样复制。输出长度/尾部 NUL/header 回填与原生分配错误路径有明确处理。
- 修改 `xlang/sema.py`：把 `json.valid`/`json.stringify` 统一校验为一参 `str`，返回 `bool`/`str`。`xlang/parser.py` 已有通用 `json.member(...)` 解析能力，本轮不改词法/语法。`xlang/dictionary.py`、`tools/audit_astdio.py`、`lib/astdio.xh` note 同步为两个额外内建；原 `json.valid` 条目的“解码/代理配对”措辞更正为四位十六进制语法。
- 新失败记录（均已修，保留以免夸大过程）：
  1. 首版把立即数 2/6 交给寄存器相加指令编码，输出转义长度错误；改为 `lea R11,R11,2/6`、`lea R8,R8,2/6` 后通过。静态字符用例首先暴露。
  2. 新增字典测试的 compact 字符串漏 `tagline`，断言失败；将 `entry.tagline` 纳入后通过。
  3. 测试最初用 `splitlines()` 解析含原始 U+2028 的输出，Python 把它当额外分行；改 `split("\n")` 并逐字节比较/`json.loads` 回读后通过。这是测试算法的错误，不是序列化行为变更。
  4. 初跑审计前，旧 `json.valid` 字典示例和旧测试保持历史；新 `json.stringify` 首版在真实动态行上的精确输出由定向测试补足。

## 3. 测试与真实产物

| 检查 | 命令/输入 | 结果 |
|---|---|---|
| 原生 JSON 定向 | `D:\\Dev\\Python\\python.exe -B -X utf8 -m unittest tests.test_native_json -v` | 13 条通过；新增 3 条是本轮 |
| 字典 + 审计定向 | 同上，加载 `tests.test_dictionary tests.test_astdio_audit` | 与上合计运行 35 条，OK，exit 0 |
| 全量 | `python -B -X utf8 -m unittest discover -s tests -v`，输出落 `.tmp/json-stringify-full.log` | **Ran 476 tests in 169.250s / OK (skipped=1)**，475 过 + 1 既有 skip、0 失败/错误；`UNITTEST_EXIT=0` |
| 真实示例 | `python -B -X utf8 -m xlang build examples/x_v015_json_stringify.x -o .tmp/x_v015_json_stringify.exe` 后运行 | 原生 PE 14,848 B，exit0，stderr空；stdout 为 `"Aster\\t\\\"X\\\"\\n中文"`（实际是含转义文本的 JSON 串）、`True`、`""` |

`tests/test_native_json.py` 新增内容：

1. 静态 `controls = 所有 U+0000..001F + ' "\\/\\x7fA中😀\\u2028\\u2029'`；`json.stringify(controls)` 与原串的 `json.valid`、`len`、空串序列化。断言输出字节等于 Python `json.dumps(controls, ensure_ascii=False)` + `True` + 长度 + `""` + `True` 并以 `json.loads` 回读原串。另 mock `subprocess.Popen`/`run`/`os.system` 验证 native 生成/运行不调用外部工具。
2. `scunif()` 从 stdin 读取动态大行（重复的 quote/backslash/TAB/中日韩/emoji 等单元），原生 `json.stringify` 后逐字节对照 Python oracle；覆盖原先静态小字符串未覆盖的跨大缓冲区、两遍长度计算和原样 UTF-8 路径。成功运行在定向测试内，没有跳过或回退。
3. 参数个/类型错误的 `XV3210`/`XV3215` 诊断，以及 IR 结果类型为 `str`；显式 `cpp` 继续明确拒绝。

Python `json` 只作测试 oracle，不进入被测 native 程序的生成/执行；已验证 mock 禁止子进程的测试通过。全量日志 `.tmp/json-stringify-full.log` SHA-256 `D7D4C8B46ED373EACDA7C24DA2B6FD705F4B2786F6E916B14332C3C82B6C9B5D`（日志末尾有测试过程子进程输出，unittest 结果和退出标记在上面已核对）。定向日志 `.tmp/json-stringify-targeted.log` SHA-256 `9D5EF31A485BB4350FB4CD4BC9762193CCCF9972A4ABC3571ECB0438F2D89AE7`。

## 4. 审计与兼容性

- 新报告 `docs/evidence/astdio-audit-json-stringify-2026-12-28.json`，38 cases，`manifest_check.passed=true`、mismatches=[]；native_verified 17、cpp_backend_only=[]、frontend_only=[]、not_implemented=`andifs/afts/ifos/rootos/rtos`；额外定义 `json.valid=native_verified`、`json.stringify=native_verified`，其余既有额外项保留。SHA-256 `F46D3262FAC6F71D187416CC7CF9E89749E13E2E665A4D6BBA72096C6AF34AC5`。
- 两个新审计例：`json_stringify_escapes` native stdout `"a\\\"b\\n中"\n`、`json_stringify_roundtrip` native stdout `True\n`；这两个案例显式 cpp 后端均为 unsupported（BackendError），没有把它们算入 cpp 导出。
- 字典 `test_dictionary` 当前 27 条，`tests/test_astdio_audit.py` 断言额外定义扩展与 manifest 一致；示例 `examples/x_v015_json_stringify.x` 是默认 native 真跑，不是借宿主编译。

## 5. 存储、版本与未完成边界

- 写文档前 `.tmp/json-stringify-predoc-xdisk.json`（2026-12-28T17:10:59+08:00）：X used 1,236,370,561 B、D free 155,761,713,152 B、headroom 48,387,530,752 B；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false。写文档后 `.tmp/json-stringify-postdoc-xdisk.json`（17:15:02+08:00）：X used 1,227,171,542 B、D free 155,770,081,280 B、headroom 48,395,898,880 B；均 true、无 experiment；期间测试临时产物清理造成 used 回落，外层 D 盘波动不归项目。收尾/推送后快照另补入证据 JSON 与账本。
- 无新下载、安装、第三方包、付费云调用或长期后台驻留；只写 `D:\office\X`，不改 AsterAI/系统盘。没有独立可信 token 账单读数，不虚报金额/余额。
- `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2` 与旧标签均不动；未重打包，旧 `dist` 不含本轮及以后源码。xseed0.3.0 等未提交 WIP 保留在独立 `wip/paused-basic-library-20261222` 分支，不并入 main、不发布。
- 仍非完整 JSON 库/完整原始库/G4/Studio 完全独立化/自举：缺对象/数组/数字/bool/null 编码、解析树、字段/值访问、数字转换/范围检查、格式化、X 风化或 Unicode 解码语义；没有全面恶意输入安全审计；raw UTF-8 原样保留是协议设计而非对任意消费端互操作的安全保证。
- 早期版本、可执行程序、没有数字证书的显著告知保留。发布回执（GitHub/Gitee main SHA）在本证据 JSON 及历史账本收尾记录中补记。

## 发布回执（2026-12-28 17:23，ADR-0057）

- 功能提交 **`502f0a90afc3069e0cd1b8e25a3c33b05c46ac79`** 已推 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 的 `main`；随后两端 `ls-remote refs/heads/main` 均回该 SHA，与本地一致。仅推进 main；旧标签 `v0.1.0-beta`、`v0.1.1-beta` 未移动，未建新标签/未重打便携包。
- GitHub 使用既有 `D:\office\_keys\github_token.txt` 所载本轮已有授权的本地令牌，仅内存中生成 HTTPS 请求头并显式 `http.sslBackend=openssl`；未打印/复制令牌入仓、未改 remote 或系统 Git 配置。Gitee 用既有 `.tmp/git-ssh-wrapper.cmd` 与已授权密钥。
- 推送后 `.tmp/json-stringify-postpush-xdisk.json`（`2026-12-28T17:23:41+08:00`）：X used **1,227,832,901 B**、D free **155,769,745,408 B**、headroom **48,395,563,008 B**；quota=50,000,000,000 B、floor=107,374,182,400 B，ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、reasons/warnings=[]。增量仅仓内源码/测试/文档/Git对象，无新下载/安装/第三方包/付费云/后台常驻，不改AsterAI/系统盘；无独立可信token账单，不虚报金额/余额。证据JSON已写入功能SHA/两远端SHA/推送后快照；随后仅docs回执同步main。
