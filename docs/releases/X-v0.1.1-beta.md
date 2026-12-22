# X v0.1.1 Beta · 有头 / 无头双模式

发布日期：2026-12-20（Asia/Shanghai）  
标签：`v0.1.1-beta`  
编译器版本：`0.1.1-beta`  
发布通道：`beta`  
显示名：`X v0.1.1 Beta`  
语言核心标识：`X v0.1.1`  
IR 格式：`xcf-ir/0.2`（`language_version = "0.1.1"`，带 `mode`）

## 重要告知：早期版本 · 可执行程序 · 没有数字证书

**X 语言与 X Studio 目前是早期版本，是可执行程序，我们没有数字证书。**

- **早期版本：** 这是一个继续快速迭代的 Beta 工程预览，功能与兼容性不完整，可能有缺陷或发生不兼容变更；不承诺适用于生产、关键或高安全场景，也不代表完整 X 语言或稳定版。
- **可执行程序：** X Studio 原生启动器以及编译器生成的程序是 Windows PE 可执行文件（`.exe`）；请自行评估执行风险，只从独立 X 仓库的正式发布渠道取得，并核对版本与哈希。
- **没有数字证书：** 项目没有 Authenticode 代码签名证书，Windows SmartScreen / 防病毒软件可能提示未知发布者或安全警告。请勿为此关闭安全防护；项目不保证零误报。图标正常显示不是代码签名。

## 发布后维护 · X1-0.1.0 语法代总则与模式头高亮（2026-12-20）

- Aster 宣布“X1-0.1.0语法代成立”：除原始定义已明确声明仅有头可用的函数等类别外，默认视为通用函数，有头 / 无头均可用。该条是模式可用性总则，不改变版本 / IR / 标签，不冻结或实现未答功能。`andifs` 保留明示仅有头例外；`ifos` 既有明确无头限定待 Aster 确认是否调整，当前未实现，不自动改写。
- X Studio 修复有效 `#include<...>` / `#xiflook<...>` 在编辑器里看起来像灰色注释的隐患：真实模式头以亮青绿底深色粗体显示，普通 / 失效注释及字符串不误标。界面徽标、通用总则与实际编译语义保持一致。
- 新增 3 条回归，全量 **252 条中 251 通过、1 条既有符号链接权限 skip、0 FAIL / 0 ERROR**（`Ran 252 tests in 53.388s / OK (skipped=1)`）；真实有头 flow 高亮并运行成功、新模板头高亮，UI 正常退 0。详见 [ADR-0023](../decisions/0023-X1-0.1.0语法代默认通用函数与模式头高亮.md) 与 [证据](../evidence/X-v0.1.1-beta默认通用规则与模式头高亮-2026-12-20.md)。
- 重要告知继续有效：早期版本、可执行程序、没有数字证书；头高亮、AppID 或图标均不是代码签名，仍无标准库 / 自有后端换血 / G4 / 完整自举。

## 发布定位

Aster 要求直接更新到 **v0.1.1 Beta**，不要停留在继续完成 v0.1.0 的欠账中，并确认 X 语言具有**有头 / 无头两种模式**。本版将原本只能通过旧有头入口使用的真实语言核心接到统一双模式上：同一自有前端 / 语义 / 类型化 IR / 借用 C++ 后端同时编译有头与无头源程序。

这仍属于已宣告的“自举原始时代”的早期建设，**不是自举完成，也不是自有标准库或自有后端换血完成**。本版不新增 `loint`、`for`、`list`、返回 / 递归、标准库函数或冻结草案语法。

第一署名 / 发起人：**Aster-ded（Aster）**；代码开发支持：**DSH Agent**。决定与依据见 [ADR-0022](../decisions/0022-Xv0.1.1Beta双模式编码与版本更新.md)。

## 新增与变化

### 1. 有头与无头按源码头判定

- 有头：任一物理行在可选空格 / 制表符缩进后出现 `#include<...>`（C 头）或 `#xiflook<...>`（X 头）；两种写法等价，可以同时出现。
- 无头：源文没有上述任一种头。
- 模式头是标记，不是 C 预处理器或库接口：`#include<...>` **不会**包含文件、加载 C 或 X 库。
- 旧 `#x headed` / `#x headless` **仅作为普通注释**；不再决定模式。旧 `XV2003` 无头拒绝分支已移除。
- `mode` 由 parser 带入 AST、语义、类型化 IR，底层共用相同校验与代码生成，不为无头另造语义或后端。

### 2. 无头首片实际可用

无头已正式接入现有核心子集：变量、有界 `int`、字符串、比较、`ifs/elif/else`、`while`、`dif` 当前固定求和体、`printif`、原型 `uibox`。例如无头 `examples/x_v010_sum.x` 不含任何模式头：

```x
# 无头示例：不使用 C/X 头。dif 是 X 的定义函数，本片只接入求和体。
# 省略号实参按顺序逐个累加，每一步都检查 ±16
dif sum（int/int……）：
    sum=a+b+……
printif("sum(1, 2, 3, 4) = " + str(sum(1, 2, 3, 4)))
printif("sum(-16, 16, 16) = " + str(sum(-16, 16, 16)))
```

真实构建生成 497,314 字节原生 PE，exit 0，stdout：

```text
sum(1, 2, 3, 4) = 10
sum(-16, 16, 16) = 16
```

**边界：**无头接通的是当前已实现核心，不是 `ifos`、`andifs`、`loint`、`for`、`list`、输入输出文件等新表面；`uibox` 仍为原型内建，`printif` 仍借 C++ / CRT 落输出。

### 3. 样例与 X Studio 同步

- 五个官方 / 内置示例按新规则分布：`hello` 使用 `#include<>`；`flow`、`window` 使用 `#xiflook<>`；`sum`、`overflow` 无头。
- 编辑器实时显示 `● 有头 · C 头 #include<>`、`● 有头 · X 头 #xiflook<>`、`● 有头 · C 头 / X 头` 或 `● 无头 · 未用 C/X 头`；侧栏写明“有头 / 无头示例”。
- 新建文件仍创建可直接编译的有头模板（当前为 `#xiflook<>`），提示删去头即无头。
- X Studio 标题与品牌区、启动日志、CLI、字典版本标签均为 v0.1.1 Beta；主窗、字典、任务栏 X 图标与 `/?` / `help` 命令保持。

### 4. 版本与兼容性

- `xlang.__version__ = "0.1.1-beta"`、`RELEASE_CHANNEL = "beta"`、`RELEASE_LABEL = "X v0.1.1 Beta"`、`X_LANGUAGE_VERSION = "X v0.1.1"`。
- `python -B -X utf8 -m xlang version` → `X v0.1.1; compiler 0.1.1-beta; xcf-ir/0.2`。
- IR 结构仍为 `xcf-ir/0.2`；`language_version` 随编译器语言标识改为 `"0.1.1"`，`mode` 为 `"headed"` 或 `"headless"`。
- **旧 `#x headed` 不再作为模式头**，旧脚本若依赖该标记应改用 `#include<>` / `#xiflook<>`（有头）或删掉它（无头，此时它只是注释）。旧发布标签 `v0.1.0-beta` 与其证据保持原状，新版本用新的附注标签 `v0.1.1-beta`。

## 验证摘要

- 全量：`python -B -X utf8 -m unittest discover -s tests -v`
  - `Ran 249 tests in 52.888s`
  - `OK (skipped=1)`：248 通过、1 条既有符号链接权限 skip、0 FAIL / 0 ERROR；UTF-8 日志 SHA-256 `8a7091e08efa0b34be51adfa77bced9a87f4e7c7af2c4037f1e097b309722001`。
- 专项计数：`test_xlang` 28、`test_xstudio` 11、`test_dictionary` 9、`test_xstudio_icon` 4。
- CLI 五示例 `check` 全部 exit0；有头 `flow.x` 原生 PE 499,884 B，输出 `X v0.1.1 · even=6, odd=4` / `add=11` / `precedence=7`，exit0；无头 `sum.x` 原生 PE 497,314 B，两行求和正确，exit0、stderr 空。
- 真实 `bin\XStudio.exe --auto-run`（有头）与 `--sample sum --auto-run`（无头）均显示 `X Studio · X v0.1.1 Beta`，后台构建、运行成功，窗口正常关闭，UI / 启动器 exit0。
- `tests.test_xlang` 首轮版本清扫漏掉 1 个旧 `0.1.0` 断言，已修正并记入证据；Tk 连续实启出现的跨线程资源回收问题已修正（详见证据）。

完整命令、失败与修复、哈希及存储快照见 [v0.1.1 Beta 证据](../evidence/X-v0.1.1-beta有头无头双模式-2026-12-20.md) 与 [JSON](../evidence/X-v0.1.1-beta有头无头双模式-2026-12-20.json)；截图见[有头界面](../evidence/assets/X-v0.1.1-beta-双模式-有头界面-2026-12-20.png)与[无头界面](../evidence/assets/X-v0.1.1-beta-双模式-无头界面-2026-12-20.png)。

## 已知限制与归属

- 尚未实现：`loint`、浮点、`list`、`for`、通用函数返回 / 递归、`andifs` / 逻辑运算、输入 / 文件 / 模块、完整 `astdio.xh` 标准库、更多内核编译库功能、自有后端 / 库换血、自举验收、代码签名。
- `uibox` 是 DSH 原型内建，非 Aster 审定的标准库函数；不把规划或原型包装为已完成标准库。
- Python 3.14.2、Tkinter、g++ 16.2.0、C++ / CRT / UCRT / Win32 API 仍为借用工具 / OS 边界；自有词法、模式、parser / AST / 语义 / IR / C++ 映射、诊断、CLI、字典与 UI 编排为实验代码，不称完整原生化。
- 本版无签名数字证书、无安装包签名、无 SmartScreen 声誉保证；请保留早期版本、可执行程序、没有数字证书的显著告知。

## Git 与回滚

- 独立公开镜像：[GitHub · Aster-CN/X-Studio](https://github.com/Aster-CN/X-Studio) 与 [Gitee · Aster-home/X-Studio](https://gitee.com/Aster-home/X-Studio)；不推 AsterAI。
- `v0.1.1-beta` 为新版本附注标签；不移动旧 `v0.1.0-beta`。实际提交、标签对象、两处推送与远端核验以 [v0.1.1 Beta 证据](../evidence/X-v0.1.1-beta有头无头双模式-2026-12-20.md) 的发布回执为准。
- 回退：通过 Git 回退代码 / 文档或 revert 发布提交，不默认强推改历史；若已公开的标签需要删除 / 重打，应由 Aster 决定后再处理。

## 发布后维护 · 2026-12-20（M-0.1.1 便携交付）

**重要告知继续显著保留：这是早期版本，不是完整 X 或稳定版；X Studio 与生成的程序是可执行程序（Windows PE/.exe）；我们没有数字证书 / Authenticode 签名，SmartScreen 或防病毒软件可能提示未知发布者。不承诺生产、关键或高安全适用，不应关闭安全防护。**

- 软件仍 X v0.1.1 Beta、编译器 0.1.1-beta、语法代 X-0.1.3、IR xcf-ir/0.2；长期 Beta 的兼容代由 M-0.1.0 更新为 **M-0.1.1**，旧 `v0.1.1-beta` 标签不移动、不另打新标签。
- Windows x64 随包借用 CPython 3.14.2/Tk 的 onedir 便携包：`dist\XStudio-v0.1.1-beta-Windows-x64\XStudio.exe`（需保持该目录完整）或同目录名 ZIP。不需要系统安装 Python；随包运行时仍为借用宿主，不是自有库/后端换血、不是代码签名，也不是 onefile 单 EXE/安装器。
- 同一 X Studio 支持 X/C/Python 按各自规则开发；X 生成仍需本机 g++/GCC，C 仍需本机 GCC（包不带），缺失时界面仅可编写、保留源码、不伪造编译；C++ 未实践保证；无统一跨语言 ABI/自动链接或自举完成。
- 详见 [ADR-0031](../decisions/0031-M-0.1.1自携CPython运行时与三语言便携工作台.md)、[证据](../evidence/X-v0.1.1-M-0.1.1自携运行时与三语言便携工作台-2026-12-20.md) 与 CHANGELOG 顶部。

## 发布后维护 · 2026-12-21 晚（原生后端与 C/Python 兼容首片）

**重要告知继续显著保留：这是早期版本，不是完整 X 或稳定版；X Studio 与生成的程序是可执行程序（Windows PE/.exe）；我们没有数字证书 / Authenticode 签名，SmartScreen 或防病毒软件可能提示未知发布者。不承诺生产、关键或高安全适用，不应关闭安全防护。**

- 软件仍 X v0.1.1 Beta / 0.1.1-beta、语言 X v0.1.1、语法代 X-0.1.3、兼容代 M-0.1.1、IR xcf-ir/0.2；不移动任何旧标签、不新建版本标签。
- ADR-0034：默认 X 编译改由自有前端/语义/IR → 自有 native x64 编码 → PE，不再经 g++/GCC 生成或嵌入 CPython/CRT。这是当前语言子集的首片；`loint` 等未接通范围明确 `XNAT9001` 拒绝，不静默回退。
- ADR-0035：同一原生后端新增限域原生 C/Python 兼容首片，native 路径不调用 GCC/CPython 生成或运行；子集外合法输入显式借用本机 GCC（C）或随包 CPython（Python），宿主缺失时仅可编写。解析、X Studio GUI/种子与随包标准库仍借用 CPython/Tk；C++ 未保证。不是完整 C11/Python、统一 ABI、全部去 Python、G4 或自举完成。
- 全量 349 条中 348 通过、1 既有 skip；最终便携包 ZIP SHA-256 `2c0bddf111158c0a909950c144de9f04dd1aca67eddaf01c89bcbec0bc8dbacf`。详见 [ADR-0035](../decisions/0035-原生兼容C与Python首片.md)、[证据](../evidence/X-v0.1.1-M-0.1.1原生兼容C与Python首片-2026-12-21.md) 与 CHANGELOG 顶部。

## 发布后实验 · 独立原生 xseed 编译种子首片（2026-12-22，ADR-0038）

- **告知不变：这是早期实验；xseed 与生成的程序是可执行程序，我们没有数字证书。** 不改变软件 `X v0.1.1 Beta`/语法代 `X-0.1.3`/兼容代 `M-0.1.1`/IR `xcf-ir/0.2`，不重打标签。默认 `xlang` 已用自有 native 后端（ADR-0034），C/Python 原生兼容仅限域首片（ADR-0035）；X Studio 的 CPython/Tk 种子/界面仍借用。
- 新增独立 C 种子 `seed/xseed.c`、`seed/README.md`、`examples/xseed-basic.x`、`tests/test_xseed.py`。种子构建时借本机 GCC/UCRT；之后它自己读 X、检查、编码 x64、写 PE，不调用 Python/GCC/汇编器/链接器，产物只导 KERNEL32。支持顶层整数变量/有界四则与一元负号/`printif` 整数或字符串字面量，闭区间±2^32、XNS0 溢出/除零退出4；不含控制流/`dif`/字符串变量/浮点loint/C/Python，也未接入 Studio。不是完全独立化、完整标准库、全部换血或自举完成。
- 验证：专项 8/8、全量 378 中 377 过+1既有skip；样本 stdout `42\nhello from xseed\n24\n`、exit0；种子 exe 66,695 B SHA-256 `320aebe5619ba1f5dfa9eff879f786559b716174c3d76a779808c49399491391`。详见 [ADR-0038](../decisions/0038-独立原生xseed编译种子首片.md)、[证据](../evidence/xseed-0.1.0-独立原生编译种子首片-2026-12-22.md) 与 CHANGELOG 顶部。

- **发布回执（2026-12-22 13:55）：** 提交 `aa9c5b435e6e6c39aea6972402fde19d8b365289` 已推 GitHub/Gitee `main`，两端 `ls-remote` 同 SHA；旧标签 peel 后未动，未建新标签。推送后 X used 938,368,075 B、D free 184,299,851,776 B、headroom 76,925,669,376 B，floor/baseline OK。详见[证据发布回执](../evidence/xseed-0.1.0-独立原生编译种子首片-2026-12-22.md)。

## 发布后实验 · `xseed` 0.2.0 有界控制流切片（2026-12-22，ADR-0039）

- **告知不变：这是早期实验；xseed 与生成的程序是可执行程序，我们没有数字证书。** 不改变软件 `X v0.1.1 Beta`/语法代 `X-0.1.3`/兼容代 `M-0.1.1`/IR `xcf-ir/0.2`，不重打标签；xseed 0.2.0 只是种子自身实验版本。
- 在 ADR-0038 的独立 C 种子上增加 `int` 关系比较、`true/false` 条件、`if…elif…else`、X 风 `ifs…ifs…else`、`while` 与嵌套缩进块。构建种子时借本机 GCC/UCRT；xseed 自己读 X、检查、编码 x64/写 PE、只用 KERNEL32。**没有** `dif`/任何函数/递归、字符串变量、`loint`/浮点、`list`、输入/文件/库/GUI、C/Python，无宿主回退；仍未接入 X Studio，不是完整 X、G4、Studio 完全独立化或自举完成，也未做恶意输入审计。
- 验证：`tests.test_xseed` 13/13，全量 **383 条中 382 通过、1 条既有 skip、0 失败/错误**（99.715s，`.tmp/xseed-flow-full.log` SHA-256 `5b452eb182c508bb3431ca00a1e0e3559e5f36e209e1f96a3562f258e695809d`）；`examples/xseed-flow.x` 隔离 PATH 实际生成运行 exit0，stdout `6\n9\neven-sum-ok\nodd-small\n`。发布种子 `dist/xseed-0.2.0-flow-win64.exe` 71,399 B SHA-256 `9651f3e4e146110f0f0278d6baa6eaf1274a0c15200d3fd42aa4615c056616bc`，生成物不入 Git；旧 0.1.0 包保留为历史。
- 证据：[ADR-0039](../decisions/0039-xseed-0.2.0有界控制流切片.md)、[证据 MD](../evidence/xseed-0.2.0-独立原生控制流切片-2026-12-22.md)、[证据 JSON](../evidence/xseed-0.2.0-独立原生控制流切片-2026-12-22.json)。文档完成后快照 X used 938,864,654 B、D free 184,299,311,104 B、headroom 76,925,128,704 B，floor/baseline OK；提交推送回执随后补。
- 发布回执（2026-12-22 14:10）：提交 `200aae7eca4c80720ba21246ddeda0fbe6a13304` 已推 GitHub/Gitee `main`，两端 `ls-remote` 同 SHA，旧标签未动；推送后快照 X used 939,151,037 B、D free 184,298,987,520 B、headroom 76,924,805,120 B，floor/baseline OK、无告警。回执以 docs 提交同步两端。
