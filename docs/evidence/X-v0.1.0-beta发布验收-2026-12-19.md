# X v0.1.0 Beta 发布验收 · 2026-12-19

**结论：** 在 Aster 授权范围内，现有最小闭环冻结为 **X v0.1.0 Beta**（Git 标签 `v0.1.0-beta`）。版本标识、发布说明与回归已更新，专项 33 条全过、全量 230 条中 229 通过（1 条既有符号链接权限跳过），真实 Beta X Studio 窗口自动编译运行成功，原生控制台与 GUI 样例重新构建实跑通过。**本版不新增语言表面，Beta 不等同完整语言、稳定版、自有库/后端、原生化、自举或 G4。**

## 1. 授权与版本口径

- Aster 原话：“祝贺此刻，现在确保最小功能完整，允许发布到git上，版本为beta”。
- Git 标签/发布名：`v0.1.0-beta` / `X v0.1.0 Beta`。
- 编译器：`xlang.__version__ = "0.1.0-beta"`，`RELEASE_CHANNEL = "beta"`，`RELEASE_LABEL = "X v0.1.0 Beta"`。
- 语言核心标识仍为 `X v0.1.0`；IR 格式 `xcf-ir/0.2`，IR 内 `language_version="0.1.0"` 不变；旧样例输出与旧证据不重写。Beta 是发布通道，不改变语言核心标识或 IR 契约。
- 决策原文见 [ADR-0016](../decisions/0016-Xv0.1.0Beta发布与版本标识.md)，发布说明见 [X v0.1.0 Beta](../releases/X-v0.1.0-beta.md)，变更摘要见 [CHANGELOG](../../CHANGELOG.md)。

## 2. 版本实测

```text
> D:\Dev\Python\python.exe -B -X utf8 -m xlang version
X v0.1.0; compiler 0.1.0-beta; xcf-ir/0.2

> D:\Dev\Python\python.exe -B -X utf8 -m xlang info
language: X v0.1.0
compiler: 0.1.0-beta
backend: cpp; Windows x86-64 PE executable
...
```

X Studio Beta 窗口标题为 `X Studio · X v0.1.0 Beta`；品牌区显示 `X v0.1.0 Beta · 预览` 和 `X v0.1.0 Beta`，启动日志显示 `X Studio / 0.1.0-beta`。这些可见变化与版本常量、测试断言一致。

## 3. 自动化回归

| 检查 | 命令（从 `D:\office\X`） | 实际结果 |
|---|---|---|
| 专项 | `D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_xlang tests.test_xstudio -v` | `Ran 33 tests in 18.087s` · `OK`，exit 0 |
| 全量 | `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v` | `Ran 230 tests in 51.095s` · `OK (skipped=1)`，exit 0 |

230 条中 **229 通过、1 条既有符号链接权限跳过**（不是新失败，也不是本次 Beta 改动引入）。完整日志在忽略的临时目录 `.tmp/release-beta-full-test.log`，SHA-256 `447caba6a752efc479a953653dc889ee5bde71b2085fc8e0ba152886a85060c7`。X Studio 标题回归同时断言含 `Beta`；旧 XB0/XB1/XB2/XB3/XCF/X0 回归继续通过。

## 4. 原生 CLI 样例复验

环境：Windows x64、Python 3.14.2、g++（GNU）16.2.0。下列 exe 为忽略目录 `.tmp` 下的重新构建验证产物，不是正式分发的稳定发布包。

- **控制台样例：** `python -B -X utf8 -m xlang build examples/x_v010_flow.x -o .tmp/X-v0.1.0-beta-flow.exe` → `BUILT ... (499884 bytes, backend=cpp, console)`；运行 exit 0、stderr 空，stdout 为 `X v0.1.0 · even=6, odd=4\nadd=11\nprecedence=7\n`。文件 SHA-256 `c93ffad0238ad4d8d135d8162e0c83bc7e09e75fd3ade7f6e411d1d701a6c302`。
- **原生窗口样例：** 同法构建 `examples/x_v010_window.x` → `.tmp/X-v0.1.0-beta-window.exe`，622,977 B、SHA-256 `12d31dd4dd5960cf5712aa0ad08cf11e34094768875e4effc3f80def31f69765`；PE32+（magic `0x20b`）、subsystem=2（Windows GUI）。真实启动后可找到可见窗口 `X v0.1.0 · 你的第一个 X 窗口`，`WM_CLOSE` 后进程 exit 0。

其余官方样例（`hello`、`sum`、`overflow`）由 `tests.test_xstudio` 逐条编译/运行并检查 stdout、stderr 与退出码；测试同时核对编辑器内置样例与 `examples/` 文件逐字节一致。

## 5. 真实 Beta UI 验收

- 命令：`D:\office\X\bin\XStudio.exe --auto-run`（实际原生启动壳；启动器 exit 0）。
- 时间：2026-12-19 23:06:56–23:07:05，Asia/Shanghai。
- 观察：`PrintWindow` 成功（返回 1、939 行，1416×939）；窗口标题 `X Studio · X v0.1.0 Beta`，自动载入「分支与循环」示例并在后台编译运行成功；右栏显示“运行成功”、三行 stdout（`X v0.1.0 · even=6, odd=4`、`add=11`、`precedence=7`）与 `进程退出码 0`；关闭窗口后 UI 进程 exit 0，无台前残留（验收脚本取得退出码）。
- 截图：[X-v0.1.0-beta-XStudio-2026-12-19.png](assets/X-v0.1.0-beta-XStudio-2026-12-19.png)，1,416×939，130,404 B，SHA-256 `e936b14f98d030605b19e5c53ceb05bf05f13e420c82ec8c91c3e33ef39c98df`，实际打开看图核对 Beta 品牌与运行输出。
- 前一工程预览截图与证据不改，继续作为 22:5x 的历史记录。

## 6. 归属、边界与失败

- 本次改动是发布冻结：只改版本/Beta品牌、版本与标题断言、README/历史/策略/AGENTS/账本、ADR/发布说明/证据。没有新增 `loint`、浮点、`list`、`for`、返回/递归、输入/文件、无头、标准库或后端换血。
- 现行最小闭环仍是：有头变量、有界 `int`（实验闭区间 `[-16,+16]`）、`str` 字面量/拼接/`str(int)`、算术/比较、`ifs/elif/else`、`while`、固定求和 `dif`、`printif`、原型 `uibox`。`uibox` 非 Aster 审定标准库；`printif` 经生成的 C++/CRT 落地，不是自有库；X Studio 与后端仍借 Python/Tk、g++/CRT/Win32。
- 本次专项与全量回归没有失败。唯一 skip 是既有环境符号链接权限限制；不伪称 230 条全部执行通过。样式/Beta 标签改动后已全量重跑，未观察到回归。
- 机器可读证据：[X-v0.1.0-beta发布验收-2026-12-19.json](X-v0.1.0-beta发布验收-2026-12-19.json)。其中记录版本与测试、烟测哈希、截图哈希、环境及 xdisk 快照。

## 7. 存储快照

`tools\xdisk.py --json` 在 2026-12-19T23:07:37+08:00（写入本证据与账本前）的实测：

- X 已用 **23,985,544 B**（约 0.048% 的 50GB 常态基线）。
- D 盘可用 **187,441,541,120 B**；距 100GiB 底线余量 **80,067,358,720 B**。
- `ok / floor_ok / baseline_ok` 均为 true，`over_baseline / experiment` 均为 false，无 reasons/warnings。

随后只写本证据/历史/账本等少量文档字节与本地 Git 对象/标签；无下载、无新第三方包、无后台常驻、无超基线实验。写入范围仅 `D:\office\X`，未改 AsterAI、Aster 原 Word、系统盘或全局工具链。

## 8. Git 发布状态

本地已创建 Beta 发布提交及附注标签 `v0.1.0-beta`。**本仓库当前没有配置任何 Git remote，Aster 尚未指定 X 的独立托管仓库地址；外部推送尚未完成，也没有向 AsterAI 仓库推送。** 本证据不声称已上传到 GitHub/Gitee；取得并确认 X 的准确远端后再推送该提交与标签并更新发布状态。
