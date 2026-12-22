# `scunif` / `ifinput` 补齐 §71 输入边界 · 验收记录

日期：2026-12-22。版本仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`；无新包/标签。

> **告知：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

## 结论

- 在 ADR-0044 的默认原生初始读行切片上，真正修掉旧 **65534 数据字节限制**：`rt_read_line` 初始 4096 字节数据区，填满时翻倍并复制到新块；实测 **1,000,000 数据字节** 的一行完整读入并回显，下一行仍没有被吞。读入仍按字节进行，无 Python/C/C++ 输入库调用。
- 现在严格区分正常 EOF 与 I/O 失败，且对非空结果做严格 UTF-8 校验。非法序列 `\x80`、`\xc0\xaf`、`\xed\xa0\x80`、`\xf4\x90\x80\x80`、截断的 `ok\xe4\xb8` 均运行期报 `XNAT04`/exit4，不返回部分行；以只读打开文件作 stdin 的 I/O 失败报 `XNAT03`/exit4。正常文件重定向 EOF、管道 EOF 均正常返回。
- **剩余边界必须明说：** 行缓冲和所有临时值使用产物内 32 MiB native arena；超过可用 arena 报 `XNAT01`/exit4，不会截断或返回假成功。旧“固定 65534 行长上限”已移除，但不是 OS 堆上可回收、仅受整机可用内存限制的通用分配器；还不能把 §71 的全部内存口径称为已完成。默认 native 仍缺 `float/floats/dabou` 和 `andifs/for/list/afts/ifos/rootos/rtos`，因此**基础完整原始库仍不属实，尚不能立即全面三语言独立化**。

## 实现与归属

| 文件 | 本轮变更 | 归属 |
|---|---|---|
| `xlang/backends/native.py` | 旧固定65534上限改动态翻倍并复制；ReadFile 失败用 GetLastError 分 EOF/I/O；非空行调用 Win32 MultiByteToWideChar 做严格 UTF-8 验证；错误路径先恢复栈帧再 `rt_die`；保留CRLF/LF/EOF/尾CR/NUL原字节 | 自有x64机器码；KERNEL32 ReadFile/GetLastError/MultiByteToWideChar 为 OS 边界 |
| `xlang/backends/native_asm.py` | KERNEL32 增 GetLastError；已有 ReadFile/MultiByteToWideChar | 自有PE后端 |
| `xlang/dictionary.py` | `scunif`/`ifinput` READY 条目同步新语义、UTF-8/IO诊断、arena总内存限制 | 字典与实测同步 |
| `tests/test_native_input.py` | 初版4条扩为5条：1MB跨旧限/EOF尾CR/重定向/非法UTF8/IO错误等 | 回归 |

未改正式软件版本、语言/语法/兼容代、IR格式或旧标签；无新第三方依赖/下载/付费调用。

## 命令与实跑证据

1. 定向：`D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_native_input -v` → `Ran 5 tests in 2.189s / OK`；日志 `.tmp/native-input-complete-targeted.log` SHA-256 `bfb2f4d2bff83056e86af46d204850d7e44eac6bbbf140c604bf372ac5357fac`。
2. 全量：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v` → `Ran 407 tests in 130.985s / OK (skipped=1)`，即 406 通过、1 条既有符号链接权限 skip、0 失败/错误，退出0。日志 `.tmp/native-input-complete-full.log` SHA-256 `10740edb4355bb0352f7a43f0ba3a1c5bd0b27bec74f96809087f7c5bb67f345`。初版 406 条基线现被新增一条回归取代。
3. `D:\Dev\Python\python.exe -B -X utf8 tools\audit_astdio.py --json .tmp\astdio-audit-native-input.json` → exit0；副本 `docs/evidence/astdio-audit-native-input-complete-2026-12-22.json` SHA-256 `0ad311887a7c4fa03bdf067afcddf827b831a18dc4082916326acf8b27a4bce6`。`manifest_check.passed=true, mismatches=[]`；native_verified 12 项、cpp_backend_only `float/floats/dabou`、not_implemented 7 项；`scunif_input`/`ifinput_input` 默认 native 和 cpp 均 passed exit0。
4. 新增/改写的关键真实断言：
   - `printif(scunif())`：1,000,000 个 `'x'` + `\n` 后紧接 `after-a\n`，再调用同一函数得 `after\n`；断言两次输出总长度 1,000,006，第一段换行前恰 1,000,000，不丢字节、不吞下一行，证明跨过旧 65534 并发生多次扩容。
   - 65535 字节数据 + `\r` 后直接 EOF：完整返回并保留末尾 CR（验证不在 EOF 误剥 CR）。
   - 真实文件重定向 `file-line\r\nlast-without-lf\r\nafter\r\n` 读三行得 `file-line\nlast-without-lf\r\nafter\n`；Windows 文件 EOF 路径不误报。
   - 非法 UTF-8：`\x80`、`\xc0\xaf`、`\xed\xa0\x80`、`\xf4\x90\x80\x80`、`ok\xe4\xb8` 各自 exit4、stdout 空、stderr 精确 `runtime error XNAT04: invalid UTF-8 on standard input\n`；含 `a\x00` 与合法 UTF-8 emoji 的输入保持原始字节。
   - I/O 失败：把只读打开文件作为 stdin 得到 ERROR_ACCESS_DENIED；exit4、stdout空、stderr精确 `runtime error XNAT03: standard input read failed\n`。
   - 两名称同义、LF/CRLF/单独LF/空行/中间CR/EOF；显式 cpp 对照输出一致；零参、返回str、带参XV3210。原生构建时 mock 禁止 `subprocess.Popen/run/os.system` 仍成功，排除生成期借宿主。
5. 源文件/日志 SHA-256：
   - `xlang/backends/native.py` `05b2711d5e8e32669ceb48b05b0a7c8ba7eab42ddb7b0e1723612539b3070eb2`
   - `xlang/backends/native_asm.py` `e6a761f0a360a7839ed3957e2006b70e36b53f2366471970fb7e4ab36e3ce25f`
   - `xlang/dictionary.py` `e6255255cc88755c4765cdf6bed2eece2237e943306af44886a9dc963e6c1935`
   - `tests/test_native_input.py` `4d67895f234cde0c58c95535537c85524423eeb138a75a0f993995fedd66b5d9`
   - 全量日志 `10740edb4355bb0352f7a43f0ba3a1c5bd0b27bec74f96809087f7c5bb67f345`
   - 定向日志 `bfb2f4d2bff83056e86af46d204850d7e44eac6bbbf140c604bf372ac5357fac`

## 失败、修复与不足

- 初版 ADR-0044 的固定上限 65534、未验证 UTF-8、将读错误当 EOF 是明确不对齐 §71 的缺口；旧证据保留为历史，不改写成当时已完整。本轮修掉这些真实缺口，测试把旧 65535 拒绝改为长行/严格错误行为。
- 调试中新增 GetLastError 后须正确登记 KERNEL32 导入；动态扩容新块需要复制旧数据，最后只由成功路径写 `len`/NUL；错误路径先恢复栈再报错，防止 Win32 调用栈失齐。最终定向/全量均通过。
- 未实现、未声称：native 的 32 MiB arena 总限仍非“仅整机可用内存”；`float/floats/dabou` 仍只显式 cpp；7 个库名未实装；没有原生可回收通用分配器、完整标准库/全部去宿主/G4/自举。GUI/seed借CPython/Tk、显式cpp对照借宿主iostream/CRT边界不变。`xseed 0.3.0` WIP四文件保留不暂存。

## 收尾

- 旧版本/旧标签不动、无新包/版本。只写 `D:\office\X`，无下载/安装/第三方包/付费API/后台常驻，不改AsterAI；无可信独立账单起止读数不虚报消费。
- 写盘后存储快照：`.tmp/scunif-complete-postpush-xdisk.json`（2026-12-22T18:55:16+08:00），X used 971,506,201 B、D free 184,265,916,416 B、headroom 76,891,734,016 B，ok/floor_ok/baseline_ok=true，over_baseline/experiment=false。提交 `54caa3915af94e9b353a02d020250b01c8c8ece1` 已推送并经 `ls-remote` 验证 GitHub/Gitee main 同SHA；旧标签未动，四份xseed WIP仍未暂存。首次push因默认Git ssh信号管道Win32 error 5失败，改用仓内已有`.tmp/git-ssh-wrapper.cmd`后成功；失败留档。早期版本、可执行程序、没有数字证书的告知保留。
