# X v0.1.0 Beta

发布日期：2026-12-19（Asia/Shanghai）  
标签：`v0.1.0-beta`  
编译器版本：`0.1.0-beta`  
发布通道：`beta`  
显示名：`X v0.1.0 Beta`

## 重要告知：早期版本 · 可执行程序 · 没有数字证书

**X 语言与 X Studio 目前是早期版本，是可执行程序，我们没有数字证书。**

- 这是早期工程版本，功能与兼容性不完整，可能含缺陷或发生不兼容变更，不承诺适用于生产、关键或高安全场景。
- 交付或编译生成的程序包含 Windows PE 可执行文件（`.exe`）；请自行评估运行风险，仅从独立 X 仓库的正式发布渠道获取。
- 项目没有 Authenticode 数字证书，无法证明“已验证发布者”；Windows SmartScreen、系统或防病毒软件可能提示未知发布者或风险。请勿为运行程序而关闭安全防护。

## 自举原始时代

Aster-ded（Aster）于 2026-12-19 正式宣告：“经过我们的共同合作努力现在起，X 语言（X Studio）正式进入自举原始时代”。这是 Aster 为本阶段命名的方向宣告，不是自举完成证书；当前编译器前端与 UI 仍借 Python/Tk，后端仍借 g++/C++、CRT/UCRT 与 Win32，标准库和自举尚未完成。见 [时代宣言](自举原始时代宣言-2026-12-19.md) 与 [ADR-0019](../decisions/0019-自举原始时代与发布告知.md)。

## 发布定位

这是 X 编程语言的首个 Beta，也是 Aster 开源计划第二项目的第一个可编译、可运行并带桌面编译器界面的发布包。Aster 的指令是：“现在确保最小功能完整，允许发布到git上，版本为beta”。因此本版只冻结已经实测的最小闭环，不借发布之名增加语法或宣称完整。

Aster 仍是理论开发者 / 项目发起人（第一署名）；DSH Agent 为代码开发支持（第二署名）。

## 本版能做什么

- **编译真实 X 源码。** `xlang` 自有词法、语法/AST、静态检查、降级与类型化 IR（`xcf-ir/0.2`），通过可注入的 `Backend` 契约调用当前唯一后端 `cpp`；后者是临时借用的 C++20/g++ 16.2.0，生成 Windows x64 原生 PE。
- **写最小的有头 X 程序。** 有界有符号 `int`（实验闭区间 `[-16,+16]`，静态范围与运行期溢出检查）、`str` 字面量/拼接/`str(int)`、局部变量与算术 `+ - * / %`、比较、`ifs/elif/else`、`while`、固定求和 `dif 名称(int/int……)：`、追加 LF 并刷新的 `printif`。
- **弹出真实的原生窗口。** DSH 原型内建 `uibox(标题,正文)` 编译为 Win32 `MessageBoxW` 的 GUI 子系统 PE；这是原型内建，不是已审定的 `astdio.xh` 标准库函数。
- **使用 X Studio。** 用 `bin\XStudio.exe` 打开桌面编译器工作台（或用 Python 模块入口）：5 个内置示例、编辑器和语法着色、后台编译、输出/诊断面板、打开/保存/另存为、F5 编译并运行、Ctrl+B 生成 EXE、F6 查看 IR。窗口标题与品牌显示 `X v0.1.0 Beta`。
- **查 X 语言字典。** 在 X Studio 右栏底部命令栏输入 `/?` 或 `help`（Aster 把原 `holp` 更正后的标准拼写），打开可搜索的 X 语言字典。15 条词条中 14 条标注“本版可用”，逐条给语法、示例与边界，示例由当前前端验证；第 15 条只列尚未实现的规划边界。字典是工具文档，不是新语言表面，`uibox`/`printif` 的归属边界仍在词条中明示。
- **桌面图标与快捷方式。** 青绿白 X 图标为 16–256px 七帧 ICO；Aster 明确授权的用户级 C 盘图标与桌面 `X Studio.lnk` 已实际验证，从快捷方式启动、主窗与字典标题栏均显示 X 图标。仓库提交图标资产、生成器与测试，本机可执行启动器仍为未签名早期待产物。

## 2026-12-20 发布后 UI 修复（`main`，标签不动）

Aster 试用后报告：UI 没有新建文件按钮；运行时任务栏图标是 AsterAI 样式而不是注册的 X；UI 示例看起来是无头写法。前两项已在 `main` 修复并真实桌面验证，第三项按事实澄清并强化标识：

- **新建文件：** 工具栏“新建”与 `Ctrl+N` 可创建 `untitled.x` 合法有头源文件模板（`#x headed` + 简单 `printif`），新文件未保存状态独立；取消未保存提示保留原内容，首次保存用另存为，不覆写示例。模板经真实 g++ 后端编译运行输出“你好，X！”。
- **任务栏 X 图标：** 原启动器没有 Win32 图标资源、没有显式 AppID，标题栏图标设置不能决定任务栏分组。现在启动器嵌入七帧 ICO，启动器与 GUI 都声明 `Aster.XStudio`；只补既有用户级桌面快捷方式的 AppID 并保留其目标/工作目录/图标位置。修复前后真实任务栏对照显示：原先高亮为宿主/AsterAI 样式，修复后从同一快捷方式启动为青绿白 X。
- **有头示例澄清：** 五条内置样例与官方 `examples/x_v010_*.x` 源码首行均为 `#x headed`，均能由当前有头前端编译运行；当前无头仍以 `XV2003` 拒绝。本轮新增侧栏“有头示例程序”、编辑器“● 有头模式 · #x headed”、新建/初始提示，保留有头示例并加测试，不伪造“改正无头示例”的代码变更。
- **验收：** 最终专项 `test_xstudio` 9、`test_xstudio_icon` 4、`test_dictionary` 8 合计 21/21；全量 **244 条中 243 通过、1 条既有 skip**。真实 `bin\XStudio.exe` 已重建，从桌面 `.lnk` 启动、任务栏截图、关闭退 0 均验证。版本仍 Beta，语言/IR/后端未变；附注标签 `v0.1.0-beta` 固定指向原发布提交 `bffa87c`，不移动。详见 [ADR-0021](../decisions/0021-XStudio新建文件与任务栏身份修复.md) 与[修复证据](../evidence/XStudio-新建与任务栏图标修复-2026-12-20.md)。
- **告知继续有效：** 这仍是早期版本、可执行程序、没有数字证书；上述图标正确只是桌面身份修复，不是 Authenticode 签名或可信发布者证明。生成/交付的 PE 可能触发未知发布者或杀毒提示，请勿关闭安全防护。

## 启动

```powershell
cd D:\office\X
$py = 'D:\Dev\Python\python.exe'

& $py -B -X utf8 -m xlang version
# X v0.1.0; compiler 0.1.0-beta; xcf-ir/0.2

& $py -B -X utf8 -m xlang build examples\x_v010_flow.x -o .tmp\flow.exe
& .\.tmp\flow.exe

# 桌面编译器 UI（若 bin\XStudio.exe 不存在，请按仓库 README 的 g++ 命令重建）
Start-Process .\bin\XStudio.exe
```

要求：Windows x64、Python 3.14.2、本机 MinGW-w64 g++ 16.2.0（`D:\Dev\C-MSYS\ucrt64\bin\g++.exe`，由编译器后端显式定位）。纯 `check`、`ir`、`emit-cpp` 不调用 g++；`build` 与在 X Studio 中生成可执行文件才需要它。详细用法、重建命令和归属边界见 [README](../../README.md)。

## 验收摘要

- `tests.test_xlang` 26 条、`tests.test_xstudio` 7 条、`tests.test_dictionary` 8 条与 `tests.test_xstudio_icon` 3 条全部通过，共 44 条专项。
- 全量 `python -B -X utf8 -m unittest discover -s tests`：**241 条中 240 通过、1 条既有符号链接权限跳过，退出码 0**。
- `bin\XStudio.exe --auto-run` 实际启动 Beta 窗口，自动编译并运行「分支与循环」示例；窗口标题 `X Studio · X v0.1.0 Beta`，右栏显示运行成功、三行 stdout 与退出码 0；关闭窗口后 UI 进程 exit 0。
- 五个官方样例仍全部编译为真实 PE；控制台样例的 stdout/stderr/exit code、GUI 样例的 Windows GUI 子系统以及 X Studio 的实际自动运行流程均有回归。
- 完整命令、结果、哈希与存储快照见 [Beta 发布验收证据](../evidence/X-v0.1.0-beta发布验收-2026-12-19.md) 与 [JSON](../evidence/X-v0.1.0-beta发布验收-2026-12-19.json)（首次冻结的 230 条历史复验）、发布前字典补强证据 [语言字典命令证据](../evidence/X-v0.1.0-beta语言字典命令-2026-12-19.md) / [JSON](../evidence/X-v0.1.0-beta语言字典命令-2026-12-19.json)、图标与快捷方式证据 [Markdown](../evidence/XStudio-桌面图标与快捷方式-2026-12-19.md) / [JSON](../evidence/XStudio-桌面图标与快捷方式-2026-12-19.json)，以及最终 [Git 发布回执](../evidence/X-v0.1.0-beta-GitHub-Gitee发布回执-2026-12-19.md)。截图见 [X Studio Beta 原生工作台](../evidence/assets/X-v0.1.0-beta-XStudio-2026-12-19.png)、[命令栏](../evidence/assets/X-v0.1.0-beta-XStudio-命令栏-2026-12-19.png)、[语言字典](../evidence/assets/X-v0.1.0-beta-X语言字典-2026-12-19.png)、[搜索示例](../evidence/assets/X-v0.1.0-beta-字典搜索-2026-12-19.png)与[快捷方式启动后的标题栏新图标](../evidence/assets/XStudio-titlebar-mark-2026-12-19.png)。

## 已知限制与 Beta 边界

- 只有有头表面。无头模式、`loint`（定义已答但编译器未接入）、浮点、`list`、`for`、通用函数返回/递归、`andifs`/逻辑运算符、输入、文件、模块与完整 `astdio.xh` 标准库尚未实现。
- `printif`、`uibox` 目前经生成 C++/CRT/Win32 脚手架落地，不是自有标准库；X Studio 与编译器实现借用 Python/Tk 与 g++；尚未原生化、自有后端换血、自举或通过 G4。
- 旧的 XB1 `uint64` 模加、XB2 无换行等只是历史实验口径，不代表当前 Beta 的正式语义；未冻结语义不因发布自动冻结。
- Beta 表示“功能仍不完整但最小闭环可试用”，不等于稳定版或完整 X 语言。

## Git 发布

本发布以附注标签 `v0.1.0-beta` 标识，源码和文档随该标签提交。首次 Beta 冻结时仓库没有配置任何 Git remote；Aster 随后授权推出到 GitHub 和 Gitee，并先要求加入 `/?`/语言字典命令（帮助单词更正为标准拼写 `help`，英文标准名 **X Studio**）。Aster 最终确认两端仓库已准备就绪并宣布进入自举原始时代；独立仓库为 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio`，不推 AsterAI。实际远端、提交/标签哈希、推送结果与未完成项以 [Git 发布回执](../evidence/X-v0.1.0-beta-GitHub-Gitee发布回执-2026-12-19.md)、[语言字典命令证据](../evidence/X-v0.1.0-beta语言字典命令-2026-12-19.md) 和最终交付记录为准；未实际核验前不称已推送。

## 沿革

本版接续 [X v0.1.0 工程预览](../decisions/0015-Xv0.1.0编译器与XStudio工程预览.md) 的实测底座，并包含发布前字典命令补强。可读 [ADR-0016](../decisions/0016-Xv0.1.0Beta发布与版本标识.md)、[ADR-0017](../decisions/0017-XStudio语言字典与命令.md)、[CHANGELOG](../../CHANGELOG.md) 与 [历史册](../history/历史册.md)。
