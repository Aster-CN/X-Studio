# X 自举环境探针与原始字节读写实验补丁 · 证据

- 日期：2027-01-01
- 授权：Aster m30745，专项 ¥2，仅实验补环境
- 状态：实验实现与验证完成；功能提交已双推核验（回执提交题另记）
- 关联：[ADR-0083](../decisions/0083-X自举环境探针与原始字节读写补丁.md)、[ADR-0082](../decisions/0082-X语言完全自举可行性门槛探针.md)

## 1. 结论边界

Stage-0 探针的“当前 X 完全独立自举”结论仍是有界 NO-GO；本轮没有把它篡改成成功。Aster 的 ¥2 授权用于实验补缺口：`str` 可按原始 UTF-8 字节索引、`any` list 元素可显式转整数作数值运算、可读写整个原始字节文件并原样写 stdout。这四项（拆为五个探针）已在默认 native-x64 下由 X 编译器自有前端/后端真实编译运行通过，成功生成与执行不调用 GCC/g++/CPython。

它们仍是实验性的 native-only 自举环境入口，不是冻结标准库、`astdio.xh` 正式导出、完整 X 语言、编译器自举或 G4。编译器种子与 Tk/GUI 仍借 CPython/Tk；显式 cpp 对照没有新增这些 helper，也不静默回退。旧版本、旧标签、旧 dist、xseed 0.3.0 WIP 均未改，未重打包。

## 2. 实现与接口

| 实验入口 | 行为与边界 |
|---|---|
| `s[i]` / `boot_byte_at(s,i)` | `str` 原始 UTF-8 字节下标，返回 int 0..255；只接受合法范围，否 `XNAT08` exit4 |
| `int(x)` | 保留已有转换；新增 `any` 仅接受整数标记 list 元素，非整数 `XNAT09` |
| `boot_read_bytes(path)` | KERNEL32 读全文件到 `list<int 0..255>`；空文件空 list；>2 MiB 或 I/O 失败整体失败 `XNAT12`/`XNAT11` |
| `boot_write_bytes(path,data)` | `list` 元素须 0..255 或 `str` 原 UTF-8 字节；覆盖/截断写全文件；非法 list `XNAT10`、I/O `XNAT11` |
| `boot_write_stdout(data)` | list 或 str 原样写 stdout；不追加 LF、不经 printif 格式化；非法 list `XNAT10` |

- `xlang/sema.py` 给字符串下标/四个显式辅助验型、建类型化 IR 调用；`int(any)` 仅此 any 转换放开。`boot_read_bytes` 返回 list 的表达式须有值上下文，仍不新加独立表达式语句（`XV3215`）。
- `xlang/backends/native_asm.py` 增 KERNEL32 `CreateFileW`/`GetFileSizeEx`/`CloseHandle` 导入。`xlang/backends/native.py` 用自有 arena、栈帧、x64 编码实现，无新增宿主编译器/解释器/CRT 调用。
- 实现调试实记：首版读/写出错把内存 load `mov_rm` 误用为 store `mov_mr`，修复；随后 ReadFile/WriteFile 仅写 DWORD，局部计数槽高 32 位未清导致访问失败，修复为调用前零化槽。失败的两轮未列为成功运行证据，修正后重新默认 native 编译运行通过。
- 不改 `lib/astdio.contract.json`、`lib/astdio.xh` 或版本；helpers 不计入 17 exports。未下载/安装工具或第三方包，未付费云。

## 3. 实际验证

1. 手工二进制探针（默认 native）修正后：字符串 UTF-8 “Aé” `s[i]` stdout 为 `65\n195\n169\n2\n[0, 255, 65]\n`，`boot_write_stdout` list raw 为 `00 ff 41`，str 写 raw 为 `41`，再追加 `tail\n`。文件读写含 `00 5a ff 41 42 43 0a` 原样 roundtrip，且覆盖截断、空文件、错误路径均有原生回归。
2. `bootstrap/probe_selfhost.py` 重写为环境补丁探针 schema `x-selfhost-environment-probe/0.2`、kind `experimental-environment-patch-probe-not-a-compiler`，记录前置 Stage-0 schema/结论。五探针按默认 NativeBackend 编译运行：递归 `fact(6)`→`720\n`；`s[0]`→`97\n`；整数 list 元素算术→`2\n`；原始字节文件 stdout `5\n77\n255\nXY` 且产物输出 `XY`；`printif(list)` 对照仍格式化 `[0, 255, 77, 90]\n`。`all_expectations_met: true`、`rejected_ids: []`；verdict **`can_current_x_fully_self_host: false`**，closed gaps 是本补丁四项，remaining boundary 明说种子/Tk、native-only 实验、非完整自举。机器证据：[selfhost-environment-probe-2027-01-01.json](selfhost-environment-probe-2027-01-01.json)，SHA-256 `1343934DA412BE829FB32ACA4A54A0903A075D749E16EBD47723833231E0EF7F`。
3. `tests/test_selfhost_probe.py` 更新5条期望；新增 `tests/test_bootstrap_env.py` 7条：
   - UTF-8 多字节、结束下标/负下标错误状态及已刷新输出保留；
   - list 中整数标记/非整数标记、`int(any)` 错误 `XNAT09`；
   - list/str/空数据的写法、覆盖截断、非法字节 `XNAT10` 不创建文件、缺失文件 `XNAT11`、超大 `XNAT12`；
   - 默认 native 成功路径 mock 禁止 `subprocess.Popen/run/os.system`。
4. 定向 `python -B -X utf8 -m unittest tests.test_bootstrap_env tests.test_selfhost_probe`：**Ran 12 tests in 4.662s / OK**。旧探针测试第一次更新后曾 1 fail/1 error（仍断言旧拒绝文档），修正探针/测试后通过；失败与初始不完整记录保留。
5. 最终全量 `python -B -X utf8 -m unittest discover -s tests`：**Ran 591 tests in 252.620s / OK (skipped=1)**；即 590 通过、1 条既有符号链接权限测试跳过、0 失败/错误。日志 [`.tmp/boot-env-full.log`](../../.tmp/boot-env-full.log)，SHA-256 `DC2BC5367349B27E7C8346C0FB3716C0624D6B5EC6E64223A179F8AEBF175A96`。
6. `python -B -X utf8 tools/audit_astdio.py --json docs/evidence/astdio-audit-bootstrap-env-2027-01-01.json` exit0：`manifest_check.passed=true`、`mismatches=[]`，`native_verified` 仍17，`cpp_backend_only=[]`、`frontend_only=[]`、`not_implemented=[andifs,afts,ifos,rootos,rtos]`。报告含既有 cpp 对 JSON 的额外警告，未改 astdio/后端来迎合审计。报告 SHA-256 `711D5171CC1DF357A7A5B609D4EE766D871ABBA6AD87A0B9AE2FD701D1269227`。
7. 全量期间仅写仓库内 `.tmp/.testtmp`；测试没有新的下载、安装、外部服务消耗或发布打包。存储写前/写后/推送后快照见 `docs/STORAGE-LEDGER.md`。

## 4. 仍未完成 / 不可误报

- 拥有字节/文件入口不等于拥有纯 X 编译器：尚无用 X 实现完整 x64 汇编器、PE 写入器的全链路，也无完整 AST/类型/代码生成程序表面。
- 实验 helper 是临时底层环境能力，未冻结为正式语言表面/标准函数；不得把它们写成已入 `astdio.xh` 导出或已完全替代宿主。
- 没有完整原始标准库、没有 G4、没有完全独立 IDE、没有 X 自举完成；编译器种子/GUI 继续借用 CPython/Tk，显式 cpp 是借用对照。
- 早期版本、可执行程序、没有数字证书的告知保持；没有重签、重打包或发布新版本。

## 5. 功能提交与远端核验

- 功能提交：`a558b012fc940dfa497f21385360024e365ae1fb`（父 `ba6503b495aff4afb44131b737458989e4d9f738`，`feat: add experimental native bootstrap environment helpers`，17 文件 +2270/-39）。
- Gitee `main`：经已有 `.tmp/git-ssh-wrapper.cmd` 推送 `ba6503b..a558b01`，随后 `git ls-remote gitee refs/heads/main` exit0，回读同 SHA。
- GitHub `main`：经已有 `.tmp/github_api_push_json_decode.py` Git Data API 精确上传同一 tree/commit 并快进，API 回读同 SHA。
- 本地与两端 `main` 同 SHA；旧版本、旧标签、旧 dist 与 xseed 0.3.0 WIP 未动；不回退同片历史 Stage-0 NO-GO 证据，不推 AsterAI。
- 推送后 `.tmp/boot-env-postpush-xdisk.json`（2027-01-01T22:18:31+08:00）：X used **1,470,324,816 B**、D free **155,391,381,504 B**、headroom **48,017,199,104 B**，`ok/floor_ok/baseline_ok=true`；只改仓库内账本与回执，不重打包。
- 回执提交：`308dfaa04f0248865932410051e1e89e004ba878`（`docs: record experimental bootstrap environment patch receipt`）已推 Gitee/GitHub `main`；后续仅同步本 JSON/MD 的状态字，不改功能提交 `a558b01` 或旧标签/旧 dist/xseed WIP。
