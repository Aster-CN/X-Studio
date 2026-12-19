# X v0.1.0 Beta

发布日期：2026-12-19（Asia/Shanghai）  
标签：`v0.1.0-beta`  
编译器版本：`0.1.0-beta`  
发布通道：`beta`  
显示名：`X v0.1.0 Beta`

## 发布定位

这是 X 编程语言的首个 Beta，也是 Aster 开源计划第二项目的第一个可编译、可运行并带桌面编译器界面的发布包。Aster 的指令是：“现在确保最小功能完整，允许发布到git上，版本为beta”。因此本版只冻结已经实测的最小闭环，不借发布之名增加语法或宣称完整。

Aster 仍是理论开发者 / 项目发起人（第一署名）；DSH Agent 为代码开发支持（第二署名）。

## 本版能做什么

- **编译真实 X 源码。** `xlang` 自有词法、语法/AST、静态检查、降级与类型化 IR（`xcf-ir/0.2`），通过可注入的 `Backend` 契约调用当前唯一后端 `cpp`；后者是临时借用的 C++20/g++ 16.2.0，生成 Windows x64 原生 PE。
- **写最小的有头 X 程序。** 有界有符号 `int`（实验闭区间 `[-16,+16]`，静态范围与运行期溢出检查）、`str` 字面量/拼接/`str(int)`、局部变量与算术 `+ - * / %`、比较、`ifs/elif/else`、`while`、固定求和 `dif 名称(int/int……)：`、追加 LF 并刷新的 `printif`。
- **弹出真实的原生窗口。** DSH 原型内建 `uibox(标题,正文)` 编译为 Win32 `MessageBoxW` 的 GUI 子系统 PE；这是原型内建，不是已审定的 `astdio.xh` 标准库函数。
- **使用 X Studio。** 用 `bin\XStudio.exe` 打开桌面编译器工作台（或用 Python 模块入口）：5 个内置示例、编辑器和语法着色、后台编译、输出/诊断面板、打开/保存/另存为、F5 编译并运行、Ctrl+B 生成 EXE、F6 查看 IR。窗口标题与品牌显示 `X v0.1.0 Beta`。
- **查 X 语言字典。** 在 X Studio 右栏底部命令栏输入 `/?` 或 `help`（Aster 把原 `holp` 更正后的标准拼写），打开可搜索的 X 语言字典。15 条词条中 14 条标注“本版可用”，逐条给语法、示例与边界，示例由当前前端验证；第 15 条只列尚未实现的规划边界。字典是工具文档，不是新语言表面，`uibox`/`printif` 的归属边界仍在词条中明示。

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

- `tests.test_xlang` 26 条、`tests.test_xstudio` 7 条与 `tests.test_dictionary` 8 条全部通过，共 41 条专项。
- 全量 `python -B -X utf8 -m unittest discover -s tests`：**238 条中 237 通过、1 条既有符号链接权限跳过，退出码 0**。
- `bin\XStudio.exe --auto-run` 实际启动 Beta 窗口，自动编译并运行「分支与循环」示例；窗口标题 `X Studio · X v0.1.0 Beta`，右栏显示运行成功、三行 stdout 与退出码 0；关闭窗口后 UI 进程 exit 0。
- 五个官方样例仍全部编译为真实 PE；控制台样例的 stdout/stderr/exit code、GUI 样例的 Windows GUI 子系统以及 X Studio 的实际自动运行流程均有回归。
- 完整命令、结果、哈希与存储快照见 [Beta 发布验收证据](../evidence/X-v0.1.0-beta发布验收-2026-12-19.md) 与 [JSON](../evidence/X-v0.1.0-beta发布验收-2026-12-19.json)（首次冻结的 230 条历史复验）；发布前字典补强的最终复验见 [语言字典命令证据](../evidence/X-v0.1.0-beta语言字典命令-2026-12-19.md) / [JSON](../evidence/X-v0.1.0-beta语言字典命令-2026-12-19.json)。截图见 [X Studio Beta 原生工作台](../evidence/assets/X-v0.1.0-beta-XStudio-2026-12-19.png)、[命令栏](../evidence/assets/X-v0.1.0-beta-XStudio-命令栏-2026-12-19.png)、[语言字典](../evidence/assets/X-v0.1.0-beta-X语言字典-2026-12-19.png)与[搜索示例](../evidence/assets/X-v0.1.0-beta-字典搜索-2026-12-19.png)。

## 已知限制与 Beta 边界

- 只有有头表面。无头模式、`loint`（定义已答但编译器未接入）、浮点、`list`、`for`、通用函数返回/递归、`andifs`/逻辑运算符、输入、文件、模块与完整 `astdio.xh` 标准库尚未实现。
- `printif`、`uibox` 目前经生成 C++/CRT/Win32 脚手架落地，不是自有标准库；X Studio 与编译器实现借用 Python/Tk 与 g++；尚未原生化、自有后端换血、自举或通过 G4。
- 旧的 XB1 `uint64` 模加、XB2 无换行等只是历史实验口径，不代表当前 Beta 的正式语义；未冻结语义不因发布自动冻结。
- Beta 表示“功能仍不完整但最小闭环可试用”，不等于稳定版或完整 X 语言。

## Git 发布

本发布以附注标签 `v0.1.0-beta` 标识，源码和文档随该标签提交。首次 Beta 冻结时仓库没有配置任何 Git remote；Aster 随后明确授权推出到 GitHub 和 Gitee，但要求在之前先加入 `/?` 与语言字典命令——该补强已纳入本标签的最终 commit。Aster 后来指出帮助单词可能是笔误并要求修改，最终命令为 `help`；X 语言的英文标准名为 **X Studio**。X 使用独立的 X 仓库，不把 X 推到 AsterAI 仓库；实际远端、推送结果与标签哈希以 [语言字典命令证据](../evidence/X-v0.1.0-beta语言字典命令-2026-12-19.md) 和最终交付记录为准。

## 沿革

本版接续 [X v0.1.0 工程预览](../decisions/0015-Xv0.1.0编译器与XStudio工程预览.md) 的实测底座，并包含发布前字典命令补强。可读 [ADR-0016](../decisions/0016-Xv0.1.0Beta发布与版本标识.md)、[ADR-0017](../decisions/0017-XStudio语言字典与命令.md)、[CHANGELOG](../../CHANGELOG.md) 与 [历史册](../history/历史册.md)。
