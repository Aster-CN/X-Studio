# X v0.1.1 Beta · M-0.1.1 自携运行时与三语言便携工作台：证据

日期：2026-12-20（Asia/Shanghai）

第一署名：Aster-ded（Aster）· 理论开发者 / 项目发起人。第二署名：DSH Agent · 代码开发支持。

## 重要告知

**这是早期版本，不是稳定版或完整 X；X Studio 与生成的程序是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen / 防病毒软件可能提示未知发布者或安全警告。不承诺生产、关键或高安全适用，不应关闭安全防护。** 图标、AppID 与随包运行时都不是代码签名。

## Aster 指示与执行口径

本轮起因是 Aster 要求 X Studio 自身能够启动，并指出早期 X 语言仍允许借用 C / Python；长期 Beta 的兼容代采用 **M-0.1.1**，三语言在同一工作台按各自规则协同开发。软件保持 `X v0.1.1 Beta` / `0.1.1-beta` / `X v0.1.1`，语法代 `X-0.1.3`，IR `xcf-ir/0.2`；不移动旧标签，不新增语言表面。

## 实现与边界

| 组件 | 本轮实现 | 归属 / 边界 |
|---|---|---|
| X Studio 启动 | Windows x64 onedir 包携带 CPython 3.14.2 与 Tk；隔离环境双击/直接启动不依赖外部 python.exe | 自携的是**借用宿主**，不是自有运行时 |
| Python 模式 | 打包后同一 `XStudio.exe` 的内部 `--xstudio-python-host` worker；自带解释器执行脚本、语法检查、产生 `.pyc`；`.pyc` 不是独立原生发布物 | 借 CPython；脚本不经过 X 前端/IR |
| X 模式 | 打包 GUI 内 F5 编译运行当前 flow 示例成功，输出 `even=6, odd=4 / add=11 / precedence=7` | 自有 frontend/IR；生成仍借本机 g++/GCC/CRT/Win32 |
| C 模式 | 打包 GUI 调用本机 GCC 运行小 C 程序，输出 `frozen-c-ok 42`；C++ 未实践兼容、不保证 | 借本机 GCC，便携包不带 GCC；独立宿主模式 |
| 缺 C 编译器 | `XSTUDIO_GCC` 指向不存在文件，界面显示“GCC不可用·仅可编写”；仍保留 C 编辑文本，不生成编译产物 | 不伪造运行/编译成功；XStudio自身仍可开 |
| 协同 | 一个 X Studio 工作台、三种语言各自的语法/着色/词表/补全/运行与诊断 | 尚无跨语言统一 ABI、自动链接、自有库换血或自举验收 |

### 内部 worker

- 新增 `xlang/frozen_host.py`：冻结应用时，Python 模式用 `sys.executable` 的专用内部入口；源码工作树继续使用开发环境 Python。该入口在 `XStudio.pyw` 初始化 GUI 前分发，不是公开用户命令。
- Windows windowed 构建的控制台标准流不可用时，worker 在入口重新打开继承的 fd 0/1/2 并采用 UTF-8，打不开的流退回 `os.devnull`；支持 `-c`、`-m`、脚本、`py_compile` 与语法检查，转交非零退出码；系统性失败写回调用方诊断。
- `xlang/multilang.py` 借用依赖探测保持有效：本机 GCC 与 CPython为 READY；冻结时 Python host 指向随包 CPython。界面说明“CPython 3.14.2（随便携包附带，仍是借用宿主）”，没有称已内置/自有。
- `xlang/__init__.py` 仅将兼容代更新为 `M-0.1.1`；`xlang/gui.py` 顶栏、帮助与依赖提示同步；`xlang/multilang.py` 增加冻结态 Python argv。

## 打包过程与产物

1. 使用本机既有 PyInstaller（已有工具，未安装新包、未下载语言工具链）生成 onedir。先尝试 onefile：在隔离环境启动后静默退出 -1、没有可验收窗口，**失败留档并弃用**，不在正式交付中冒充可用。
2. 正式构建 `.tmp\final-dist\XStudio\XStudio.exe`，复制到 `dist\XStudio-v0.1.1-beta-Windows-x64\`；目录入口同 GUI、资源含 `_internal` 自带运行时与资产。构建/打包脚本与产物在 `.tmp` / `dist`，不入 Git。
3. 随包新增 `README-离线便携版.txt`：显著告知早期版本、可执行程序、没有数字证书，并写明版本、启动、借用边界与 GCC 缺失行为。`SHA256SUMS.txt` UTF-8，覆盖 972 个文件（不含自身）；首次因误用 ASCII 写中文名失败，改 UTF-8 后生成并核验。
4. 最终 ZIP 重新生成并 `testzip()` 通过，包含 973 个文件。

| 产物 | 大小（B） | SHA-256 |
|---|---:|---|
| `dist\XStudio-v0.1.1-beta-Windows-x64.zip` | 12,260,821 | `914619bfed17a308e1039ff15ed41e93bf510a5bc6c09cd9c816f48fd6882c9f` |
| `dist\XStudio-v0.1.1-beta-Windows-x64\XStudio.exe` | 2,548,008 | `f74eed00f32ef0c3b6a154aa3c751fa8746810f5c9ef3b4c11e5ec68f3a89b2f` |
| `dist\XStudio-v0.1.1-beta-Windows-x64\SHA256SUMS.txt` | 103,494 | `644818bc5a4ffc46d59ed0f193c1d1a3614cecae93ac05d1febbc9b29840a347` |

## 实测

环境：Windows x64；借用宿主 GCC 16.2.0、CPython 3.14.2；冻结交付为 onedir。隔离启动清空 `PYTHONHOME` / `PYTHONPATH`，PATH 只留系统必要目录，避免误取开发机 Python。**这不等于整机从未装 Python/所有卸载场景的证明，也不等于 C 所需 GCC 已内置。**

- 启动截图：打包 `XStudio.exe` 在隔离环境自身启动，顶栏 `X v0.1.1 Beta · X-0.1.3`；兼容代 M-0.1.1 由版本输出与自动化断言确认，截图不代替该断言。初始启动不依赖外部 Python。
- 自带 worker：`XStudio.exe --xstudio-python-host` 实测为 bundled CPython 3.14.2，UTF-8 输出/异常退出码、`-m py_compile` 小脚本产生 `.pyc` 通过。
- Python GUI：打包应用打开 `.tmp\frozen_smoke.py`（`print("frozen-python-ok", 6 * 7)`），F5 输出 `frozen-python-ok 42`、退出码 0；输出说明 Python 借用 CPython、不经过 X 前端/IR。
- C GUI：打包应用打开 `.tmp\frozen_smoke.c`；本机 GCC 可用时输出 `frozen-c-ok 42`、退出码 0。将 `XSTUDIO_GCC` 指向不存在路径再次启动，界面显示“GCC不可用·仅可编写”，编辑文本保留、无编译成功伪造；截图为 mock 依赖缺失，不是实机卸载 GCC。
- X GUI：默认有头 flow 经打包应用编译运行成功，输出三行与旧基线一致；确认原 X 工作模式和打包态 Python/C 未相互覆盖。
- 一次全量测试初次有 1 个旧断言仍等待“尚未内置”文案；界面已按实际区分“随便携包附带、仍借用 / 本机未内置”，故更新 `tests/test_host_dependencies.py:140` 为“暂为借用宿主”，重跑通过。失败日志保留在 `.tmp\frozen-full.log` 的最终被重写前过程记录；不改旧语义/依赖守卫。

### 最终自动化结果

命令（在工作区 `D:\office\X`，UTF-8）：

```powershell
& 'D:\Dev\Python\python.exe' -B -X utf8 -m unittest discover -s tests
```

`Ran 308 tests in 99.472s / OK (skipped=1)`：307 通过、1 条既有符号链接权限 skip、0 失败/错误。日志 `.tmp\frozen-full.log` 1,562 B（PowerShell 重定向产生的 UTF-16LE BOM，按原始字节哈希），SHA-256 `0cef6fd0fc0db3a98ecc39c89348970f5466d98204341e26f33971fdf1c9a272`。

新增 `tests/test_frozen_host.py` 7 条（兼容代/版本、冻结态 host、隔离 worker 输出/编码/退出码、C 探针、GUI worker 子进程、源码不回归、原 launcher 契约等）；更新宿主依赖文案断言、三语言兼容代断言。测试源为真实 worker/后台线程/子进程，不以日志字符串代替实跑。

## 截图与哈希

全部为真实 Tk/Windows 窗口截图，存 `docs/evidence/assets/`；只展示结果，不是设计稿。

| 截图 | 字节 | SHA-256 |
|---|---:|---|
| `X-v0.1.1-M-0.1.1-自携运行时-启动-2026-12-20.png` | 146,612 | `5f7a78fe1ef2ad015269f6e0ae18ebe5a572fde961f65812742a2a7176b5d20e` |
| `X-v0.1.1-M-0.1.1-自携运行时-Python模式-2026-12-20.png` | 90,711 | `e559451b91df807e7f9cc560bc353c12eae50a6ecc560770abe003d7c2da1adb` |
| `X-v0.1.1-M-0.1.1-自携运行时-C模式-2026-12-20.png` | 95,667 | `05d6ce1cedcc99cf97703dd56923f3f673fc64967f792df36069ade0ad0ae1c9` |
| `X-v0.1.1-M-0.1.1-自携运行时-C缺失仅编写-2026-12-20.png` | 95,859 | `4fd3a6ad834fa92be2378a9befd0d93a1f39de8621ae931678d351619fc83e8c` |

## 诚实边界与存储

- Python/Tk 随包但仍是借用；X 生成借 g++/GCC，C 仍需安装 GCC；C++ 不保证；无跨语言统一 ABI、无自有标准库完成、无后端换血、无 G4/自举完成。早期版本、可执行程序、没有数字证书的告知在 README、CHANGELOG、包内 README 显著保留。
- 构建和复制只在 `D:\office\X\.tmp` / `dist`，未写 AsterAI、C 盘或系统全局工具链；未下载/安装新第三方运行时/编译器，仅使用本机既有 PyInstaller 与资源/工具。产物不入 Git，发布 main 仅代码/文档/截图；旧 tags 不移动。
- 存储检查（本文档/JSON定稿前的 `tools\xdisk.py --json`，时间与数值见配套 JSON）：`ok/floor_ok/baseline_ok=true`，`used_bytes=246,091,464`，`free_bytes=187,213,447,168`（约 174.36 GiB），`headroom_bytes=79,839,264,768`，高于 100 GiB 底线且在 X 50GB 常态基线内。后续少量文档/Git对象字节见账本与配套 JSON。
- 费用：本轮任务由 Aster 在 14:14 给 ¥1，并在后续明确授权本次交付；无付费云端API/下载/训练。DSH 未独立取得新的可信 bili 累计差额，不虚构实际人民币金额或剩余，最终以用户侧粮仓实测为准。

## 交付回执（2026-12-20 16:07，Asia/Shanghai）

- 实现+ADR/证据/四截图提交：`068dbc0188a7f64f93cfaf1be52af1299df86fe0`（`feat: bundle borrowed CPython runtime for M-0.1.1`，26 文件，+593/-21）；提交前 `git diff --check` 通过，Python 核验关键 UTF-8 文件可读、证据 JSON 可解析、本轮修改的 Markdown 本地链接目标存在。
- 已推 `main`：`origin` = `git@github.com:Aster-CN/X-Studio.git`、`gitee` = `git@gitee.com:Aster-home/X-Studio.git`。两条 `git ls-remote` 回执均为 `refs/heads/main = 068dbc0188a7f64f93cfaf1be52af1299df86fe0`。首次直接 Git SSH 通道报 Win32 signal pipe 错误，改用本项目既有 `.tmp\git-ssh-wrapper.cmd` + 原生 Windows OpenSSH `GIT_SSH` 后两处推送成功；不是凭据缺失或代码失败。
- 远端与本地标签均未动：`v0.1.0-beta` 对象 `a960d4ae1cc7859c4752c00e07c202983b326bf1`；`v0.1.1-beta` 附注对象 `c3bea911d30898ccd364409e82334af98e5768e3`、指向 `b8616d83ea6a77994795ffa1157fe3d915c7b1df`；GitHub/Gitee 回执一致，不另打新标签。
- 交付目录/ZIP 是 `dist/` 下不入 Git 的本地生成物（ZIP 校验值见上）。账本16:07:21快照：X used **246,797,821 B**、D free **187,212,632,064 B**、headroom **79,838,449,664 B**，ok/floor_ok/baseline_ok=true、无超基线/告警。此回执落账作为后继纯文档提交；不改代码、测试结果或运行时边界。
