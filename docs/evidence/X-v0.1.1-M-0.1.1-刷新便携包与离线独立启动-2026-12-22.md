# X Studio 便携包刷新与离线独立启动验证（2026-12-22）

- 版本：`X v0.1.1 Beta` / 语法代 `X-0.1.3` / 兼容代 `M-0.1.1` / IR `xcf-ir/0.2`
- 决议：[ADR-0048](../decisions/0048-刷新当前便携包并验证离线独立启动.md)
- 署名：Aster-ded（Aster）· 理论开发者 / 项目发起人；DSH Agent · 代码开发支持
- **告知：这是早期版本；X Studio 和生成程序是可执行程序；我们没有数字证书。**

## 1. 为什么刷新

Aster 询问当前 Studio 能否独立启动，并要求在既定路线下继续。核对源码与旧包后确认两个不同事实：

1. **源码默认 X 已自研生成**：`xlang/backends/native.py` 从自有前端/IR 直接编码 x64、写 PE，不调用 g++/GCC/clang/MSVC/ld/as/CPython 生成 X，生成物不依赖 C/C++ CRT 或 CPython。
2. **旧 `dist` ZIP 是13:10旧快照**：不含后来提交的原生行输入、三浮点、`loint`、`len(str)`；旧ZIP还多了一层异常 `.tmp/audit-dist` 根。因此本轮不改语言、不改软件/语法/兼容版本、不动旧tag，只重打当前快照与实测。

源码树的 `bin\XStudio.exe` 是 `tools/xstudio_launcher.cpp` 的薄壳：优先启动 `D:\Dev\Python\pythonw.exe`，否则找 PATH 的 `pythonw.exe`。所以它必须依赖兼容 Python/Tk；不能因为它在 bin 下就称独立二进制。冻结便携版携带借用 CPython/Tk/标准库，可在不另装 Python 的 Windows x64 上启动完整 Studio；这仍不等于自有运行时。

## 2. 生成物

- 构建：PyInstaller onedir（构建成功），既有 `tools\package_cpython_stdlib.py --bundle` 补入借用标准库：**stdlib_files=771、stdlib_bytes=15,599,000、extension_files=30、extension_bytes=14,543,736**。
- 清理了验收时在包内 `_internal/.tmp` 产生的临时产物，并无误地把早先误命名的 `dist/XStudio-v0.1.zip` 重命名为最终名。
- 旧目录/ZIP已备份至 `D:\office\X\.tmp\dist-backup-2026-12-22-2100\`；最终交付：

| 项目 | 值 |
|---|---|
| 目录 | `dist\XStudio-v0.1.1-beta-Windows-x64\` |
| 最终目录 | 1,753 文件（含 SHA256SUMS），**45,642,215 B** |
| 最终 ZIP | `dist\XStudio-v0.1.1-beta-Windows-x64.zip`，**19,233,153 B** |
| ZIP SHA-256 | `fe69cc46f1971daae6c2667e028a961bfecab475c3ad9e22cca8e9c8c92a06f7` |
| XStudio.exe | **2,646,061 B**；SHA-256 `8c56055a94e26aff1ecbb2c341c2fcc19fdc7c7f828fd40a15aa2ec49f864c69` |
| 根 README | SHA-256 `61a471c9238b9ab59b443dae0330111a096862d8c8413ba4c5be23d75a379ac2` |
| SHA256SUMS | 1,752 条（不含自身）；SHA-256 `061520f7297033dd26881afbbf638eb802ccc628f67c931538f8611c8e05b468` |

新ZIP的1,753个条目均在唯一根 `XStudio-v0.1.1-beta-Windows-x64/` 下；`zipfile.testzip()` 返回 `None`（CRC全过）。解压到 `.tmp/portable-verify-2026-12-22-2100` 后逐个重算清单，1752条坏0。验证副本、构建临时目录已清理，旧包备份保留用于回滚。

## 3. 不另装 Python 的实测

从最终ZIP解压后的副本中启动，环境将 `PATH` 限制为 Windows 系统目录并移除 `PYTHONHOME`、`PYTHONPATH`：

1. 内部冻结 worker `XStudio.exe --xstudio-python-host ...` exit0；报告 `0.1.1-beta`、`X-0.1.3`、`M-0.1.1`、后端 `NativeBackend`。
2. worker 用当前源码快照构建 `examples\x_v013_initial_stdlib.x`，生成 **11,264 B** PE；再次启动该PE退出0，输出九行：

```text
4294967296
-4294967296
18446744073709551616
18446744073709551615
15
negative
pass
3.00
3.75
```

3. 同样环境启动 GUI `XStudio.exe`：PID35336 三秒后仍存活且 `Responding=True`，标题 `X Studio · X v0.1.1 Beta`，stderr 0 字节；随后只关闭本次启动窗口。证据日志：`.tmp/current-portable-probe-final.log`、`.tmp/current-portable-native-final.out`、`.tmp/current-gui-final-stdout.txt`、`.tmp/current-gui-final-stderr.txt`。

结论：**便携包可独立启动（自携借用CPython/Tk/标准库）**。新包由冻结worker实际证明含 `loint`、`float/floats` 等当前源码能力；不是13:10旧能力。它不是自研GUI运行时，冻结CLI `--xstudio-python-host -m xlang` 的模块入口限制未在本轮修；GUI/internal worker才经实测。

## 4. 回归与边界

- 全量命令：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`；结果 `Ran 420 tests in 137.236s / OK (skipped=1)`，exit0；日志 `.tmp/portable-refresh-full.log`，SHA-256 `407f4dddf806e21e0a922206f55ee19840e6e5ea1f8d835978b514a2d138bee2`。四份既有 `xseed0.3.0` WIP 保留且未暂存/未打包。
- 默认原生 X 生成支持子集无需其他语言编译器/链接器；但编译器种子/GUI仍借CPython/Tk，显式cpp及C/Python限域兼容回退仍是借用路径。这不是纯自有编译器的“从零无种子”证明，不是完整X语言或全部换血。
- `lib/astdio.xh` 仍为实验部分描述符，15项导出已双后端实测；另可用的通用 `len(str)`不是库导出。7项 `andifs/for/list/afts/ifos/rootos/rtos` 仍未实装，所以完整原始库/立即全面三语言独立化仍不成立。
- C/Python原生兼容仅限域首片；便携/原生成功不表示完整C11/Python兼容或统一ABI。`xseed0.3`与 `xstudio_native`是并行历史/实验，不是完整Studio已独立化的证据。
- 安全告知：早期版本、可执行程序、没有数字证书；核对官方SHA-256；不要为了运行程序关闭安全防护。本轮未做安全审计、不承诺无漏洞。

## 5. 存储与授权

- 写盘后（清理副本前）`.tmp/portable-refresh-disk.json`：2026-12-22T21:02:43+08:00，X used **1,164,870,167 B**、D free **184,063,037,440 B**、headroom **76,688,855,040 B**，floor/baseline OK。
- 清理经`Resolve-Path`核对的本轮临时目录后，`.tmp/portable-refresh-closing-disk.json`：2026-12-22T21:04:06+08:00，X used **1,064,325,448 B**、D free **184,169,009,152 B**、headroom **76,794,826,752 B**，`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`。旧包备份保留在 `.tmp` 可回滚。此处X账包含本项目工作区全部缓存/实验备份，不等于新ZIP大小。
- 本轮无下载、安装、新工具链、第三方包、付费API、后台常驻；只写 `D:\office\X`，不改AsterAI。Aster的专项额度不得被虚报为独立可信账单读数；本轮没有独立美元/人民币账单，不虚报实际花费/余额。逐项功能实现提交历史见ADR-0041～0047与既有证据，本证据只声称本轮快照/启动验证。

## 6. 提交与推送回执

- 文档/证据/ADR提交 `a8d7877d3fb453cb902b29baf06115658dd05641`（`docs: verify refreshed portable package and offline startup`，9文件），已推 GitHub `origin` 与 Gitee `gitee` 的 `main`；两端 `git ls-remote --heads` 均返回该SHA。未创建或移动旧标签，生成物没有入Git。
- 推送后 `.tmp/portable-refresh-postpush-xdisk.json`（2026-12-22T21:06:44+08:00）：X used **1,064,637,886 B**、D free **184,169,177,088 B**、headroom **76,794,994,688 B**；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、reasons/warnings为空。唯一工作区改动仍是原四份 `xseed0.3.0` WIP，未暂存、未打包、未发布。回执随后以本文件的小提交同步。
