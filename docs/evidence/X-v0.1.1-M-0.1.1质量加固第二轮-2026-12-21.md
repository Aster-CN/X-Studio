# X v0.1.1 · M-0.1.1 质量加固第二轮与最终重建证据

- 证据编号：QA-2026-12-21
- 日期：2026-12-21（Asia/Shanghai）；最终磁盘快照 17:44:37
- 授权与任务：Aster 本轮给 ¥5，要求修复已知问题、更新 X Studio；宣传片在 ADR-0032 已交付，本轮是质量维护与最终重建。
- 第一署名：Aster-ded（Aster）；第二署名（代码开发支持）：DSH Agent。
- 结论：**最终全量 332 条：331 通过、1 条既有 skip、0 失败／错误；最终便携包冻结实测与重新打包均完成。**

## 标识与边界

| 项 | 值 |
|---|---|
| 软件版本 | `X v0.1.1 Beta` / `0.1.1-beta` |
| 语言核心 | `X v0.1.1` |
| 语法代 | `X-0.1.3` |
| 长期 Beta 兼容代 | `M-0.1.1` |
| IR | `xcf-ir/0.2` |
| 标签 | 旧 `v0.1.0-beta`、`v0.1.1-beta` 均不移动；本轮不建新正式标签 |

**告知：这是早期版本；X Studio 与生成物是可执行程序（Windows PE）；我们没有数字证书（无 Authenticode 签名），SmartScreen／防病毒可能提示未知发布者，请勿关闭安全防护。** 随包 CPython 3.14.2／Tk／标准库仍是借用宿主；X 生成仍借本机 g++/GCC，C 仍借本机 GCC 且不随包，C++ 未实践不保证。共用工作台不等于统一 ABI、自动链接、自有库、G4 或技术自举完成。

## 本轮根因与修复

### 编译器与数值

- `xlang/backends/cpp.py`：`xrt_to_int`／`xrt_to_loint` 最终使用 `std::trunc(magnitude)` 后恢复原符号；正负浮点向零截断一次，`2.59 → 2`、`-2.59 → -2`、`15.6 → 15`。移除了曾经使用的小数位启发式，并保持范围错误检查。
- 更新旧 `tests/test_xlang_v013.py`：`int(float(15.6))` 由旧期望 `16` 改为 `15`；`loint(float(-2.6))` 保持向零的 `-2`。补充真实编译运行回归 `float_to_integer_truncates_toward_zero_once`，包含 `15.6` 与 `-2.6`，不再只测恰能命中的常量。
- `xlang/driver.py`：前端捕获 `RecursionError`，扁平超长加法链／过深表达式有界地转为 `XV2014`；大整数字面量 `XV3101`、旧求和 `dif` 忽略返回注解 `XV2026`、参数遮蔽 `XV3301` 保留。

### 借用工具进程清理

- 新 `xlang/proc.py: run_clean`；Windows Job Object 在超时终止整个编译器／子解释器进程树，POSIX 回退。`multilang.py` 的 GCC、CPython `py_compile`、运行与 `backends/cpp.py` 的 g++ 都接入。
- 超时映射到可读 `HostToolError`／`XLANG9101`；不改用户环境、不新装第三方包、不留后台驻留。

### X Studio 多标签与状态一致性

- `xlang/gui.py`：每标签独立文档文本／路径／语言／撤销重做／dirty／查找／补全／后台作业归属。切换标签不会把旧文本、诊断或查找态写进新标签。
- 查找继续输入不改光标或自动选中；Enter／Shift+Enter 从当前命中后开始；编辑、加载、切换标签同步清理或刷新状态。
- 补全只接受当前前缀，失焦即关；Tab/Enter 先替换选中内容，前缀失效时按普通缩进；注释撇号、Python shebang、注释切换、另存为新扩展名恢复正确着色／语言。
- 保存中和写盘失败不丢 dirty 或清输出；失败的另存为回滚；保存后撤销重新 dirty；启动示例同步，取消未保存询问不丢编辑。以上是工作台 UX，不改变三语言语义。
- `tests/test_quality_regressions.py` 21 条（首轮13 + 本轮新增8）；`tests/test_xstudio.py` 亦新增多标签／撤销回归。

## 验证记录（含不利中间结果）

1. 首次全量一条旧期望失败（`tests/test_xlang_v013.py` 中 `-3` 新旧语义不符）；更新为向零值后当时全套通过。随后源码复核发现中间版 `xrt_to_int` 以 `fmod(floor(magnitude*10),10)>5` 启发式加一，实际运行时会把 `15.6` 变 `16`、`-2.6` 变 `-3`，与常量折叠和向零截断不一致；该中间实现判为不合格并弃用，最终替换为 `std::trunc`、修订旧期望并加入真实运行检验。未把中间通过当最终正确。
2. 最终聚焦：`D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_xlang_v013 tests.test_quality_regressions -v` → `Ran 29 tests in 23.038s / OK`。日志 `.tmp/quality2-targeted.log`，10,842 B，SHA-256 `f8810c5e56614ab99303a192d8c9ec15fcadafc7a7462b4c31de5e6ad581e26f`。
3. **最终全量**：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v` → `Ran 332 tests in 101.564s / OK (skipped=1)`，即 **331通过+1既有skip，0失败/错误**。日志 `.tmp/quality3-full.log`，SHA-256 `ac0b1a33f12de38071941938f5620750ac1049fe9e566b745a03f3ceb10cc83a`。跳过项为既有符号链接权限跳过，不是本轮失败。
4. 预检 `tools\xdisk.py --json --need 160000000` 通过后才重建；本机既有 PyInstaller 6.22.3 onedir spec → `.tmp\quality3-dist\XStudio`，再执行 `tools\package_cpython_stdlib.py --bundle` 补随包借用 CPython 标准库（771个纯标准库文件、30个扩展/伴随DLL；与首轮相同来源，无下载安装）。
5. 隔离环境（子进程 PATH 仅系统目录、无 PYTHONHOME/PYTHONPATH）截图脚本首次误把父进程 PATH 也限制导致找不到 powershell 的调用报 WinError2；这是取证脚本环境问题，不是 X Studio 回归。恢复父进程环境、仅在子进程隔离后成功；退出后无残留 XStudio。两次捕获最终都退出0：
   - Python 模式真实截图 `.tmp\quality3-frozen-python-stdlib.png` 1416×939，115,761 B，SHA-256 `53207bde3550b2a206a55db0bdd931fcd33a8bad2ae2b483042b5df3b42f573a`；UI 新多标签出现、状态运行成功，输出 `stdlib-ok 42 7` 与 `{"tool": "json", "works": true}`。归档 [assets PNG](assets/X-v0.1.1-M-0.1.1-质量加固二轮-冻结Python标准库-2026-12-21.png)。
   - X 有头 flow 真实截图 `.tmp\quality3-frozen-xflow.png` 1416×939，138,730 B，SHA-256 `023cd56094480d5a89138cfa2add1105776f448409b803122d9c6070121dc8e0`；状态运行成功，退出码0。归档 [assets PNG](assets/X-v0.1.1-M-0.1.1-质量加固二轮-冻结X流程-2026-12-21.png)。

## 最终交付物

| 产物 | 实测 |
|---|---|
| 便携目录 `dist\XStudio-v0.1.1-beta-Windows-x64\` | 1,750 文件；45,565,572 B；不入 Git |
| `XStudio.exe` | 2,573,779 B；SHA-256 `afa93b2afd4a13f02452745d2c55d2bd0ae52c6fed10a84a06ba031a1e18ddb5` |
| 便携 ZIP `dist\XStudio-v0.1.1-beta-Windows-x64.zip` | 19,176,004 B；SHA-256 `b06df76a952cb84dc1733abbe5120c67d09eeded23cef006276bcc60932df427` |
| ZIP 自检 | 1750 条目；`testzip() is None` |
| 包内 `SHA256SUMS.txt` | 1749 条（不包含自身）；逐条复算坏项 0 |
| 包内 `README-离线便携版.txt` | 含“本次更新 2026-12-21”与三项显著告知；2,381 B |
| 早期预览宣传片（未改） | `dist\AsterAI-x-XStudio-promo-2026-12-20.mp4`，89.32秒/1080p/30fps，见 ADR-0032 |

生成物在 `dist\`，只作为交付下载，不提交 Git；源、测试、ADR、本证据与 JSON 留仓库。早期版本、可执行程序、无数字证书告知继续显著；新包不是新版本号或签名。

## 存储与额度

- `tools\xdisk.py --json`，**2026-12-21T17:44:37+08:00**（`.tmp\quality3-closing-xdisk.json`）：`used_bytes=608,234,416`；`free_bytes=184,592,908,288`；`headroom_bytes=77,218,725,888`；`quota_bytes=50,000,000,000`；`floor_bytes=107,374,182,400`；`ok/floor_ok/baseline_ok=true`，`over_baseline/experiment=false`，`reasons=[]`、`warnings=[]`。D盘仍远高于100GiB红线，X在50GB常态基线内；只写 `D:\office\X`，未动 AsterAI 任何目录、系统盘或全局工具链。
- Aster 本轮额度 **¥5**；无新付费 API、下载、安装。没有独立可信的本轮 bili 起始/结束账单读数，不虚构实际花费、余额或差额；历史账本数字不当作本轮实测。金额以用户侧计量为准。

## 复跑与引用

```powershell
Set-Location D:\office\X
& D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_xlang_v013 tests.test_quality_regressions -v
& D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v
```

代码与规格：`xlang/backends/cpp.py`、`xlang/driver.py`、`xlang/multilang.py`、`xlang/proc.py`、`xlang/gui.py`、`xlang/dictionary.py`、`tests/test_quality_regressions.py`、`tests/test_xstudio.py`、`tests/test_xlang_v013.py`。决策 [ADR-0033](../decisions/0033-M-0.1.1质量加固第二轮与多标签编辑.md)、前序 [ADR-0032](../decisions/0032-M-0.1.1质量加固与AsterAI-XStudio早期预览宣传片.md)、机器可读 [本证据 JSON](X-v0.1.1-M-0.1.1质量加固第二轮-2026-12-21.json)。

## 发布回执（2026-12-21 17:49）

- 实现、测试、文档与截图的提交为 `8398debea09153c9377c40d812670983cbf03875`（`fix: M-0.1.1 quality hardening and multi-tab X Studio`，21 files，+1450/−185）。
- 已推 GitHub `origin`（`Aster-CN/X-Studio`）与 Gitee `gitee`（`Aster-home/X-Studio`）的 `main`；两端 `git ls-remote refs/heads/main` 均返回同一完整 SHA `8398debea09153c9377c40d812670983cbf03875`。沿用既有 `.tmp/git-ssh-wrapper.cmd` + 系统 OpenSSH，无新增下载、依赖或全局配置改动。
- 旧标签未移动：`refs/tags/v0.1.0-beta` = `a960d4ae1cc7859c4752c00e07c202983b326bf1`，`refs/tags/v0.1.1-beta` = `c3bea911d30898ccd364409e82334af98e5768e3`；本轮未建新标签。
- 推送后 `tools\xdisk.py --json`（2026-12-21T17:49:05+08:00）：X used **608,827,308 B**、D free **184,592,150,528 B**、headroom **77,217,968,128 B**；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、无告警。本回执作为后续 docs 提交同步 `main`；提交/推送仅增本仓文本与 Git 对象，无新依赖、下载、付费服务或后台任务。无独立可信 bili 新增读数，不虚报本轮实际花费或余额。
