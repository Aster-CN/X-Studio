# X v0.1.1 Beta / M-0.1.1 · 原生兼容 C 与 Python 首片验收

日期：2026-12-21（+08:00）；授权：Aster m13232 本轮专项 ¥5。第一署名：Aster-ded（Aster）；开发支持：DSH Agent。决定见 [ADR-0035](../decisions/0035-原生兼容C与Python首片.md)。前置 [ADR-0034](../decisions/0034-原生x64后端首片与默认编译器自研化.md) 的原生 X 默认后端保留。

> **重要告知：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书，Windows 可能提示未知发布者，请勿关闭安全防护。** 本轮不重打标签：仍 X v0.1.1 Beta / 语法代 X-0.1.3 / 兼容代 M-0.1.1 / IR xcf-ir/0.2。生成物不入 Git。

## 做了什么

1. 新增 `xlang/native_compat.py`：把明确限域 C / Python 源码降为同一自有 `xcf-ir/0.2` 类型化 IR，交给 `NativeBackend` 直接生成 PE。不是用 g++/GCC/CPython 生成或解释用户程序，也不是调用外部库伪造 native 产物。
2. 接入 `xlang/multilang.py`、`xlang/__main__.py`、`xlang/gui.py`：X Studio 的 C/Python 模式先试 native 子集；成功明确标“自有原生 x64”，失败只有在语法合法且对应借用宿主可用时回退并在 UI/结果中标明借用归属；native 成功不走宿主。`native-compat {c,python} SOURCE -o OUTPUT` 为该首片新增 CLI。
3. 保持边界：子集外 C 借本机 GCC、Python 借随包 CPython；解析/GUI 仍是借用 CPython/Tk 种子；未实现完整 C11/Python、统一 ABI、全部工具链去 Python、自有库完成、G4 或自举。版本不变。

## 已接通与明确未接通

| 对象 | 当前真实可做 | 明确未做/拒绝 |
|---|---|---|
| C 首片 | `#include <stdio.h>`（作为允许标记，不读头文件）、`int main()`/`int main(void)`、`printf("...\n")` 单字符串实参或无格式 `puts("...")`、`return 0` | `%` 格式、多实参、无换行 printf、return 后不可达语句、变量/普通表达式、控制流、函数/数组/指针/结构、真实 include 等；`XNC1101/1102/1103` 拒绝，不产生产物 |
| Python 首片 | 顶层 int/str 变量、int `+ - *`/一元负号、str `+`/`+=`、整数六种比较、同型 str `==/!=`、if/elif/else、while、`+= -= *=`、print(int/str)；int ±2^32 运行期检查 | 任意精度大整数、float/bool 变量、list/dict、def/class/import、for、除法/取模、文件/异常/模块、完整 Python 语义等；产生 `XNC2001/2101/2102/2103/2107` 等可读拒绝 |
| 归属 | native 子集直接写 PE，控制台例不带 CPython 运行时不依赖 GCC；环境无 GCC 的 C 子集仍工作 | 种子 Python/Tk 仍用于 X Studio 与解析；Python/大多数 X 子集仍借用 CPython，绝大多数 C 仍借用 GCC；没有统一跨语言 ABI/自动互操作 |

## 真实验收

- **最终全量：** `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`，`Ran 349 tests in 102.094s / OK (skipped=1)`：348 通过、1 既有符号链接权限 skip、0 失败/错误。日志 `.tmp/native-compat-final-full.log` 98,504 B，SHA-256 `0d682d5187a3e8a59c43a7c4c20986a8046d68c606953d5a4c585613f68d7b4b`。
- **原生兼容专项：** 新 `tests/test_native_compat.py` 10/10，含无宿主编译/运行、C printf/puts/拒绝诊断、Python 循环/算术/分支/字符串、溢出、借用回退区分、CLI PE；`tests.test_multilang` + 专项合并 24/24；`tests.test_host_dependencies` 6/6（缺 GCC 仍可原生跑 C 首片，子集外仅可编写）。中间旧断言失败、C 诊断顺序/不可达语句及 GUI 旧徽标残留均修复后复验，不报假全绿。
- **隔离冻结 GUI 实测（最终临时包，随后复制到正式 dist）：** 子进程 PATH 仅 `C:\Windows\System32`，移除 PYTHONHOME/PYTHONPATH/PYTHONSTARTUP/XSTUDIO_*：
  - C：`.tmp/nativecompat-dist/XStudio/XStudio.exe --file .tmp/native-compat-smoke/c.c --auto-run`；界面显示源、`● C11 兼容首片 · 自有原生后端（无 GCC 生成）`，输出 `✓ C11 兼容首片编译成功 · 自有原生 x64`、`未调用 GCC 或 CPython 宿主编译器生成此 PE`、`Hello from C in X Studio!`、exit0；截图 `assets/X-v0.1.1-M-0.1.1原生兼容C首片-2026-12-21.png`，1416×939、109,901 B、SHA-256 `020a0b0185297fb0e4886e6f7c138a2e62a2561af00153c0af93abc1c4533be6`。
  - Python：同一冻结包 `.tmp/native-compat-smoke/py-loop.py`；界面显示 `● Python 兼容首片 · 原生 x64（产物不运行 CPython）`，自有 IR→native-x64→Windows PE、未调用 GCC/CPython、输出 `sum 15` / `14`、exit0；截图 `assets/X-v0.1.1-M-0.1.1原生兼容Python首片-2026-12-21.png`，1416×939、108,468 B、SHA-256 `3d7873098284f99ab458fcb3edbb09d563d1893ebcf59f23c7d0e9497eeaf7e9`。
- **未验证/不宣称：** 不是完整 C11/Python 标准兼容或完整测试套件；未完成 X 自己编译自己；未运行 G4；未增加代码签名/发布包内 GCC；旧 `--backend cpp` 仅历史诊断；旧特性/旧标签不改。

## 最终交付物（取代 ADR-0034 的历史包）

- 目录 `D:\office\X\dist\XStudio-v0.1.1-beta-Windows-x64\`：1750 文件，**45,617,355 B**（README 更新为原生 C/Python 首片及回退边界；保留三大告知）；UTF-8 `SHA256SUMS.txt` 1749 条逐项重新计算，坏0；验收时 `_internal\.tmp` 临时目录已从交付复制前清理（只清具名缓存）。
- ZIP `D:\office\X\dist\XStudio-v0.1.1-beta-Windows-x64.zip`：**19,205,427 B**，SHA-256 `2c0bddf111158c0a909950c144de9f04dd1aca67eddaf01c89bcbec0bc8dbacf`；entries 1750、testzip None；读取清单复算坏0。`XStudio.exe` **2,623,321 B**，SHA-256 `6006b4a90341b6d875618e006b97dc58bdb9a67b4182778d1086e1e6b0e0f0c9`。
- 旧宣传片 `dist\AsterAI-x-XStudio-promo-2026-12-20.mp4` 未改未重做；旧 native X 首片包哈希是历史。产物/临时脚本不入 Git。源码变更：新增 `xlang/native_compat.py`、`tests/test_native_compat.py`；改 `xlang/multilang.py`、`xlang/__main__.py`、`xlang/gui.py`、`tests/test_multilang.py`、`tests/test_host_dependencies.py`。

## 存储、预算与借用边界

- 写盘仅 `D:\office\X`；未改 AsterAI、系统盘或全局工具链，未下载/安装新包，无付费云 API/后台常驻。使用本机既有 Python/PyInstaller/Pillow 与旧借用标准库复制工具；重打包到 `.tmp\nativecompat-dist`，最终经安全路径核对后替换 dist 同名包，临时取证脚本与日志不入 Git。
- 写前预检 22:03:04：X used 776,330,139 B、D free 184,468,254,720 B，planned +160 MB 后仍 floor/baseline OK。最终 `tools\xdisk.py --json`（`.tmp\native-compat-final-xdisk.json`，2026-12-21T22:12:29+08:00）：X used **850,520,377 B**，D free **184,391,073,792 B**，headroom **77,016,891,392 B**，quota 50,000,000,000 B，floor 107,374,182,400 B，`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、reasons/warnings 空。仍低于 50 GB 基线、远高于 100 GiB 底线。
- 本轮 Aster 授权 ¥5；没有独立可信 bili 本轮起止差分，不虚报实际金额/余额，用户侧计量为准。
- 自有：前端/静态语义/类型化 IR（本轮新增 C/Python 限域降级）、native-x64/PE 首片及其运行时整合。借用：CPython/Tk 种子与 GUI、随包 CPython 标准库/子集外 Python 借用回退、本机 GCC（子集外 C）；OS 边界：Windows PE 加载器/kernel32/user32。未称完整 C/Python/G4/自举。

## 发布回执

推送后实测（2026-12-21 22:23–22:24）：实现/文档提交 **`fc499ed6eedfbcf6113e35ebe2e9de381808de5f`** 已推 GitHub origin 与 Gitee gitee 的 `main`，两端 `ls-remote refs/heads/main` 均为该 SHA。推送使用既有仓内 `.tmp/git-ssh-wrapper.cmd` + 系统 OpenSSH，未降低主机密钥校验、未改全局配置。旧标签两端相同且未移动：`v0.1.0-beta`=`a960d4ae1cc7859c4752c00e07c202983b326bf1`（解引用 `bffa87cccad367939f233cbca9ddc54b4ac45766`）、`v0.1.1-beta`=`c3bea911d30898ccd364409e82334af98e5768e3`（解引用 `b8616d83ea6a77994795ffa1157fe3d915c7b1df`）；不建新标签。推送后 `tools\xdisk.py --json`（2026-12-21T22:24:10+08:00）：X used **851,294,900 B**、D free **184,390,217,728 B**、headroom **77,016,035,328 B**，ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、reasons/warnings空。本回执随后以 docs 提交同步两端。
