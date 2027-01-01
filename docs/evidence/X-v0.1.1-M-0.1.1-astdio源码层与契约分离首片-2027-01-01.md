# X v0.1.1 / M-0.1.1 证据：`astdio.xh` 源码层与契约分离首片

- 日期：2027-01-01
- 决定：ADR-0080（Aster m29385：“很好，现在先把astdio.xh独立，随后可以开始IDE独立了。”）
- 结论：**首个垂直片已实现、实测，功能提交已发布并核验 Gitee/GitHub `main` 同为 `d06127a`。** 公开 `scunif`/`ifinput` 已是纯 X `dif` 包装并按需装入，机器可读契约分开。不是完整原始库独立，IDE 独立尚未开始；本回执提交只更新文档。

## 范围与归属

- `lib/astdio.contract.json`：原 JSON 契约迁到这里，保持 `kind=experimental-basic-library-descriptor`、`status=partial`、17 exports / 16 cpp_backend_exports / 5 declared_only；新增 `source_file`、`source_backed_exports`、边界说明。`BasicLibrary.path` 指向此契约供审计与发现。
- `lib/astdio.xh`：现在是可解析的纯 X 源码，只含注释和两个公开零参 `dif scunif() -> str` / `dif ifinput() -> str`，体内 `ruturn __astdio_readline_raw()`。不是 C/Python 代码、不是动态库或 ABI。
- `xlang/basiclib.py`、`parser.py`：默认空 X 头仍加载 astdio（现在先读独立 contract）；源码通过 `read_astdio_source` 校验读取。只有 Parser 在一个程序或已加载 X 源库调用公开名时，才从 astdio AST 选取相应 DifFunction，保持声明顺序；普通程序不携带无用包装。`astdio.xh` 不加入 xlkf 聚合、不进入显式 SOURCE_LIBRARY_NAMES。
- `xlang/sema.py`、`backends/native.py`、`backends/cpp.py`：公开名不再被内建特判；它们走普通函数调用 → astdio 的 `IRFunction`。仅私有 `__astdio_readline_raw()` 由编译器/astdio源校验，用户直接写报 `XV3213`；native 映射到已有 `rt_read_line`，显式 cpp 映射到 `xrt_input_line()`。后端的低层行读边界仍是系统运行时/宿主对照，不算完整自有库。
- `xlang/dictionary.py`：条目改为“基本库源码层与契约（实验性）”，说明两输入纯X包装、契约独立、17项原生实测不变、其余编译器/后端承载。总条目仍44 = 41 READY + 3 REFERENCE。
- 默认 X 生成与执行成功路径仍是自有 `native-x64` 直接编码/写 PE，不借 GCC/g++/CPython 生成本切片的包装；编译器种子与 Tk 工作台仍借 CPython/Tk；C/Python兼容回退与显式cpp保持。

## 真实程序与输出

`examples/astdio_source_input.x`：

```text
#xiflook<>
a = scunif()
b = ifinput()
printif("A:" + a)
printif("B:" + b)
```

从 `D:\office\X` 执行 `D:\Dev\Python\python.exe -B -X utf8 -m xlang build examples\astdio_source_input.x -o .tmp\astdio-source-example.exe`，构建 exit0：`BUILT ... (16384 bytes, backend=native-x64, console)`。

给 PE stdin 原始 UTF-8 `hello\n世界\n`：exit0、stderr 空、stdout 原始字节 `A:hello\nB:世界\n`（即 `A:hello\nB:\xe4\xb8\x96\xe7\x95\x8c\n`）。PE 16,384 B，SHA-256 `9a1817a79de3a2baec18f6043008c7d359b2ff3423e7321e310eea8955580d3c`。直接运行日志见 `.tmp/astdio-independent-example-run.log`（SHA-256 `F0300A3BB4DF503A7F3C270FB7E67C4D20AD49F51C831A8EC42AC4F3E64F3052`）。

新 `tests/test_astdio_source_independent.py` mock `subprocess.Popen` 防宿主代码生成后，用 NativeBackend 编译并实际运行两包装的独立探针也得同输出、exit0、stderr空；另验证缺失/按需加载、混用、内部边界与预留名边界。早先单独探针输入 `hello\n` 得 `b'hello\n'`，已保留在 `.tmp`。

## 失败、修正与边界

- 迁移前 `lib/astdio.xh` 是 JSON，两个输入函数是 sema/后端特判；本片是首个真实迁出。最初让 contract `kind` 改成新值导致既有审计失败，后保持原 kind；两个既有 X 源库测试直接 `json.loads(lib/astdio.xh)` 失败，已改为从 `BasicLibrary.path` 读独立 contract，两处是合同位置迁移不是绕过。
- 初版零参包装被通用值返回函数规则报 `XV3108`，已仅对来自 `ASTDIO_SOURCE_PATH` 的零参包装特判；普通用户零参函数仍报 `XV3108`，不扩语法。
- 未实装 `andifs/afts/ifos/rootos/rtos` 仍只有契约登记；printif/类型/控制流等仍由编译器/后端承载。`astdio.xh` 是混合首片，不称完整原始库、G4、技术自举或 IDE 已独立。未做恶意输入的全量安全审计，既有输入边界上限/诊断语义沿用 ADR-0045/0036等。
- 修改仅限 `D:\office\X`，未改 AsterAI、系统盘、旧标签/旧 dist/xseed WIP，不下载/安装/付费云调用。

## 自动化回归

- 新专项 `tests.test_astdio_source_independent`：`Ran 5 tests in 0.404s / OK`。
- 定向输入/逻辑/JSON/审计/多语言/源库/聚合/新专项：`Ran 81 tests in 68.119s / OK`，日志 `.tmp/astdio-independent-targeted2.log` SHA-256 `C9CC1F3F0EF9FB7FA069ED6557651F8BECA1198FB8D961EC4B5064433C7C4BE9`。
- 改字典后 `tests.test_multilang tests.test_dictionary`：`Ran 33 tests in 8.359s / OK`，日志 `.tmp/astdio-independent-dictionary.log` SHA-256 `D51B1CB9C4A4736EAC6773AEDAD7C585627428B7F44DAF3F6D926858A6D94604`。
- 全量：**`Ran 574 tests in 215.081s / OK (skipped=1)`**（573 通过 + 1 既有符号链接权限 skip，0失败/错误），日志 `.tmp/astdio-independent-full.log` SHA-256 `DEBEF51D0130BED0D5F78DDCEDDD55DDF18046D34D60B27EF9FB0D23AE16264C`。
- `D:\Dev\Python\python.exe -B -X utf8 tools\audit_astdio.py --workdir .tmp\astdio-independent-audit-work --json .tmp\astdio-independent-audit.json` exit0；`manifest_check.passed=true,mismatches=[]`，native_verified17、cpp_backend_only/frontend_only空、not_implemented五名。审计输出含既有cpp对额外JSON等不支持的长警告，但最终 manifest 一致；审计JSON归档 `docs/evidence/astdio-audit-source-layer-2027-01-01.json`，136,386 B，SHA-256 `FFEE77EA0329E7E1FBF31522F176FD43CA7FA70D07DD82C11D9EC1C354834CC5`。

## 字典实拍

实际 Tk 字典搜索 `astdio.xh`，截图 `docs/evidence/assets/dictionary-astdio-source.png`（1680×1110），SHA-256 `09C6C79A66269D7F038211C796F71D4FF846003CD5C1F12B6C79E30F57DA03A6`。见到标题“astdio.xh · 基本库源码层与契约（实验性）”、绿色本版已实现、41个本版可用+3个边界/路线、正文说明混合边界。截图脚本第一次把输出名传成 `.tmp/...` 导致工具拼出 `.tmp\.tmp\...` 失败，改传纯文件名后成功，未改产品代码。

## 版本与存储

- 版本保持 `0.1.1-beta` / `X v0.1.1 Beta` / `X v0.1.1` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`；不移动旧标签、不重打包旧 dist，xseed WIP不动。
- 完成代码/full tests后、写最终证据前 `.tmp/astdio-independent-prefinal-xdisk.json`（2027-01-01T18:20:08+08:00）：X used **1,441,160,045 B**、D free **155,421,315,072 B**、headroom **48,047,132,672 B**；quota50,000,000,000 B、floor107,374,182,400 B；ok/floor_ok/baseline_ok 均 true，warnings=[]。更早写代码/测试前 `.tmp/astdio-independent-predoc-xdisk.txt` 显示 used1,420,364,689 B、free155,459,702,784 B，均未破线。
- 文档与证据落盘后 `.tmp/astdio-independent-postdoc-xdisk.json`（2027-01-01T18:24:14+08:00）：X used **1,441,832,176 B**、D free **155,420,618,752 B**、headroom **48,046,436,352 B**；floor/baseline OK、warnings=[]。该快照已追加存储账本。
- 功能提交推送并核验 Gitee/GitHub 后 `.tmp/astdio-independent-postpush-xdisk.json`（2027-01-01T18:28:08+08:00）：X used **1,442,954,578 B**、D free **155,419,443,200 B**、headroom **48,045,260,800 B**；floor/baseline OK、warnings=[]。

## 发布回执

- 功能提交：**`d06127a33580c48ea7d51314c5278e54094e7650`**（`feat(lib): separate astdio contract and pure-X input wrappers`，父 `34398a7f0684f6480d52a023e60d5da5313b01a0`），25 文件、+2080/-43。
- 2027-01-01T18:27:56+08:00 记录：默认 Gitee SSH 走既有 `.tmp/git-ssh-wrapper.cmd`（系统 OpenSSH）推送成功，`34398a7..d06127a main -> main`；`git ls-remote gitee refs/heads/main` 回读同 SHA，日志 `.tmp/astdio-independent-push-gitee.log` SHA-256 `05BED92D6F8AE1AC2899AA28DF19A2AF0AD022385DE556E844CB5A8E5AA41402`，回读 `.tmp/astdio-independent-lsremote-gitee.txt` SHA-256 `D2398E73F27C01841A65BF066734D9EBFF866F106E5108EDA596BBF739D05A7A`。
- GitHub transport 采用只复建精确本地 commit/tree 的 Git Data API：新 tree `c11f0d87…` 与本地一致、远端 commit 与 `d06127a33580c48ea7d51314c5278e54094e7650` 完全一致并快进 `refs/heads/main`，回读 github_main 同 SHA；日志 `.tmp/astdio-independent-push-github.log` SHA-256 `7D46D97887E4F5CD294059208789ABC7BB4D5B563A392008177BF916F4B621CB`。
- 功能提交已推 Gitee `Aster-home/X-Studio` 与 GitHub `Aster-CN/X-Studio` 两条 `main` 并核验同 SHA。旧标签、旧 `dist` 与 xseed 0.3.0 WIP 未动，不重打包。本回执提交只改文档/证据/账本，不改代码；其自身推送记录由收尾回执保留。

## 显著告知

这是早期版本；交付/生成的程序是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），Windows 可能提示未知发布者或安全警告；请核对正式 SHA-256，不要为运行而关闭安全防护。本片不改版本/签名。

## 收尾：回执提交与最终快照

- 回执文档提交：`9343160434cf7d28c5bd06c9ca99275108dd926a`（`docs: record astdio source-layer release receipt`），父为功能提交 `d06127a33580c48ea7d51314c5278e54094e7650`。Gitee push 与 ls-remote 己回读；GitHub Git Data API 回执复建输出 `remote 9343160434cf7d28c5bd06c9ca99275108dd926a`、`already_pushed`。两端 main 一致。
- 最终 `tools/xdisk.py --json` 快照（`checked_at=2027-01-01T18:32:25+08:00`，`.tmp/astdio-independent-postreceipt-xdisk.json`）：X used **1,443,432,670 B**、D free **155,418,935,296 B**、headroom **48,044,752,896 B**；quota 50,000,000,000 B、floor 107,374,182,400 B，ok/floor_ok/baseline_ok=true，warnings=[]。只记录最终文档快照，无重打包、无新依赖或下载。此后仅提交本证据/账本收尾文字，不改代码与产物。
