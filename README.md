# X 编程语言（X Studio）

Aster 开源计划第二项目的工作区：`D:\office\X`。

- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
- 第二署名（代码开发支持）：**DSH Agent**

## 重要告知：早期版本 · 可执行程序 · 没有数字证书

**X 语言与 X Studio 目前是早期版本，是可执行程序，我们没有数字证书。**

- **早期版本：** 当前是 **X v0.1.1 Beta** 工程预览，功能与兼容性不完整，可能有缺陷或发生不兼容变更；不是稳定版、完整语言、安全审计背书，也不适合直接用于生产、关键或高安全场景。
- **可执行程序：** X Studio 的原生启动器和当前编译器生成的程序是 Windows PE 可执行文件（`.exe`）；执行前请自行评估风险，只从独立 X 仓库的正式渠道取得，并核对版本与哈希。
- **没有数字证书：** 项目没有 Authenticode 代码签名证书，无法证明“已验证发布者”。Windows SmartScreen、系统或防病毒软件可能提示未知发布者或安全警告。请勿为运行软件而关闭安全防护。
- 上述不足是公开告知，不因版本更新、图标显示正常或发布到 Git 托管而消失。

完整口径见 [重要告知与自举原始时代宣言](docs/releases/自举原始时代宣言-2026-12-19.md) 与 [ADR-0019](docs/decisions/0019-自举原始时代与发布告知.md)。

> **自举原始时代已开启。** Aster-ded（Aster）于 2026-12-19 宣告：“经过我们的共同合作努力现在起，X 语言（X Studio）正式进入自举原始时代。”这是 Aster 对发展阶段的正式命名与方向宣告，**不是自举已完成的技术验收**。当前仍借 Python / Tk 实现工具，借 g++ / C++ / CRT / UCRT / Win32 完成后端落地；标准库、自有后端换血与最终自举尚未完成。

## 当前版本：X v0.1.1 Beta · 有头 / 无头双模式

2026-12-20，Aster 指示更新至 v0.1.1 Beta、补齐无头模式并确认 X 语言有头 / 无头两种。本版把模式判定接到已有的同一套自有前端、静态语义、类型化 IR 与借用后端上：

| 项 | 当前值 |
|---|---|
| 发布标签 | `v0.1.1-beta`（旧 `v0.1.0-beta` 不动） |
| 编译器 / 渠道 / 显示名 | `0.1.1-beta` / `beta` / `X v0.1.1 Beta` |
| 语言核心标识 | `X v0.1.1` |
| IR 格式 | `xcf-ir/0.2`；`IRModule.language_version = "0.1.1"`，并带 `mode` |

### 模式规则

- **有头**：任一物理行可带前导空格 / 制表符，出现一个 **C 头 `#include<...>`** 或 **X 头 `#xiflook<...>`**；两者等价，也可同时出现，仍为有头。
- **无头**：全文没有上述两种头。
- 旧 `#x headed` / `#x headless` 现在**只是普通注释，不再切换模式**；旧的无头拒绝分支 `XV2003` 已取消。
- 本版的 `#include<...>` / `#xiflook<...>` **只是模式标记**，不承诺 include 文件、C 预处理器或标准库绑定。
- 两种模式共享同一个 parser、AST、语义检查、lowering、类型化 IR 与 C++ 文本后端；模式不会绕过检查或开启第二套语义。
- “无头已接线”指当前核心子集都可以无头编译运行；**不等于定义稿中所有无头设施均已实现**。`ifos`、`andifs`、`loint`、`for`、通用返回 / 递归、`list`、输入 / 文件、标准库实现仍待后续。
- **X1-0.1.0 语法代 · 默认通用总则（2026-12-20 Aster 第一手）：** Aster 宣布“X1-0.1.0语法代成立”，并明确：除原始定义已声明仅有头模式才可用的函数等类，均视为通用函数。该规则是模式可用性的默认；未定语义、未实现项、版本与标签不变。原始定义明确“无头模式下此函数无效”的 `andifs` 保留为仅有头例外；`ifos` 原有“无头使用，有头待定新函数”的限定尚未被新总则明确改写，标待 Aster 确认，不自动归有头或通用。当前编译器两者都未实现，不因本总则新增语言功能。见 [ADR-0023](docs/decisions/0023-X1-0.1.0语法代默认通用函数与模式头高亮.md)。
- **X1-0.1.1 注释语法代（2026-12-20 Aster 任务）：** `##` 到行尾为推荐单行注释；`#……#` 为推荐多行块注释（可跨行，不嵌套）；单个 `#` 不再吞掉行尾，孤立或未闭合的 `#` 是词法诊断，字符串内的 `#` 不开始注释。模式头仍按独立规则识别。本次只改注释规则及编辑器/字典易用性，不改变 `0.1.1-beta` 版本字符串、IR 或标签。见 [ADR-0024](docs/decisions/0024-X1-0.1.1语法代注释与XStudio便利功能.md)。

### 当前实现表面

- 有界有符号 `int`（实验区间 `[-16,+16]`；字面量静态检查，算术 / 除零 / 取模零检查）；`str` 字面量 / 拼接 / `str(int)`；局部变量、`+ - * / %`、比较、`ifs/elif/else`、`while`。
- 当前 `dif 名称(int/int……)：` / `名称=a+b+……` 固定求和体；`printif` 追加 LF 并刷新。
- DSH 临时原型内建 `uibox(标题,正文)` → Win32 `MessageBoxW`；**不是审定标准库函数**，不写入正式库定义冒充实现。
- `printif` / `uibox` 当前仍由生成的 C++ / CRT / Win32 落地；自有前端和 IR 已完成，后端仍是借用件。没有自有库换血、无头深度语义、代码证书或自举完成声明。

### X Studio

`XStudio.pyw` / `xlang/gui.py` / 本机启动器 `bin\XStudio.exe`（源码在 `tools/`，二进制不入 Git，可按下文重建）。提供深色三栏工作台、语法着色与行号、6 个示例（5 个带文件官方示例 + 1 个无文件片段）、新建 / 打开 / 保存 / 另存为、后台编译、输出与诊断、F5 编译运行、Ctrl+B 生成 EXE、F6 查看 IR。

- 工具栏**新建** / `Ctrl+N` 创建可编译的有头模板（`#xiflook<>`），提示删去模式头即为无头；取消未保存询问不丢编辑。
- 右栏底部命令栏输入 `/?` 或 `help` 打开可搜索的 **X 语言字典**（18 条：14 条本版可用，4 条仅登记未实现/路线，含 `astdio.xh`、`asdrd.xh`、`asdrt.xh` 三个基本库文件条目）。`holp` 是较早笔误，现已不接受。
- 示例按 v0.1.1 重排：`hello` 用 `#include<>`；`flow`、`window` 用 `#xiflook<>`；`sum`、`overflow` 无头。编辑器徽标分别显示 C 头、X 头、双头或无头。
- **编辑与索引便利：** Enter 延续缩进（行尾 `:` 再进一级四空格）；`Ctrl+/` 对当前行或选区多行切换 `##` 注释；示例侧栏按首字母分组开合并明确“带文件/无文件”，新 `无文件片段 · Hello` 可直接 F5 运行。字典空白搜索按首字母分组开合，输入搜索词时按相关度平铺并支持文件名/说明搜索；示例正文明确 `带文件（文件名）` 或 `无文件`。三个基本库条目是 `REFERENCE`，本版未加载，不能据此宣称标准库已实现。
- **有效模式头不再显示成灰色注释：** `#include<...>` / `#xiflook<...>` 的 token 以亮青绿底、深色粗体 `mode_header` 高亮；缩进后的合法头同样生效，失效旧头、普通 `#` 注释、字符串内的头仍按普通文本。模式判定和编译语义不变；头本身仍只是模式标记，不是代码签名或 include 实现。
- 原生启动器嵌入七帧 X 图标并与 GUI 共用 Windows AppID `Aster.XStudio`；主窗与字典标题栏使用同一青绿白 X 图标。图标只是身份呈现，**不是代码签名**。

## 快速开始

环境：Windows x64，Python 3.14.2，本机 MinGW-w64 g++ 16.2.0。`check` / `ir` / `emit-cpp` 只用自有前端，不调用 g++；`build` 与 UI 生成 EXE 才借用 g++。

```powershell
cd D:\office\X
$py = 'D:\Dev\Python\python.exe'

# 版本与归属
& $py -B -X utf8 -m xlang version
# X v0.1.1; compiler 0.1.1-beta; xcf-ir/0.2
& $py -B -X utf8 -m xlang info

# 有头示例：#xiflook<> 或 #include<>
& $py -B -X utf8 -m xlang check examples\x_v010_flow.x
& $py -B -X utf8 -m xlang build examples\x_v010_flow.x -o .tmp\flow.exe
& .\.tmp\flow.exe

# 无头示例：没有任何模式头
& $py -B -X utf8 -m xlang check examples\x_v010_sum.x
& $py -B -X utf8 -m xlang build examples\x_v010_sum.x -o .tmp\sum.exe
& .\.tmp\sum.exe

# 查看类型化 IR / 生成的 C++（纯前端）
& $py -B -X utf8 -m xlang ir examples\x_v010_sum.x -o .tmp\sum-ir.json
& $py -B -X utf8 -m xlang emit-cpp examples\x_v010_flow.x -o .tmp\flow.cpp

# X Studio 桌面工作台
& .\bin\XStudio.exe

# 专项与全量回归
& $py -B -X utf8 -m unittest tests.test_xlang -v
& $py -B -X utf8 -m unittest tests.test_xstudio -v
& $py -B -X utf8 -m unittest discover -s tests
```

v0.1.1 实测：`flow.x` 有头生成 499,884 B PE，stdout 为 `X v0.1.1 · even=6, odd=4` / `add=11` / `precedence=7`，exit 0；无头 `sum.x` 生成 497,314 B PE，stdout 为 `sum(1, 2, 3, 4) = 10` / `sum(-16, 16, 16) = 16`，exit 0。详细结果、哈希、失败修复与边界见 [v0.1.1 证据](docs/evidence/X-v0.1.1-beta有头无头双模式-2026-12-20.md) 与 [JSON](docs/evidence/X-v0.1.1-beta有头无头双模式-2026-12-20.json)。

重建本机原生启动器（`tools/xstudio.rc` 与图标资源在仓；生成的 EXE 不入 Git）：

```powershell
$bin = 'D:\Dev\C-MSYS\ucrt64\bin'
New-Item -ItemType Directory -Path .tmp -Force | Out-Null
& "$bin\windres.exe" -I tools -i tools\xstudio.rc -O coff -o .tmp\xstudio_icon.o
& "$bin\g++.exe" -std=c++20 -O2 -Wall -Wextra -pedantic -static -municode -mwindows `
  tools\xstudio_launcher.cpp .tmp\xstudio_icon.o -o .tmp\XStudio-new.exe
Copy-Item .tmp\XStudio-new.exe bin\XStudio.exe -Force
```

## 验证状态

- 2026-12-20 v0.1.1：`tests.test_xlang` 28、`tests.test_xstudio` 11、`tests.test_dictionary` 9、`tests.test_xstudio_icon` 4；全量 **249 条，248 通过、1 条既有符号链接权限 skip，0 FAIL / 0 ERROR**（`Ran 249 tests in 52.888s / OK (skipped=1)`，日志 SHA-256 `8a7091e08efa0b34be51adfa77bced9a87f4e7c7af2c4037f1e097b309722001`）。
- 2026-12-20 v0.1.1 发布后维护（默认通用总则登记 + 模式头高亮）：`tests.test_xlang` 30、`tests.test_xstudio` 12、`tests.test_dictionary` 9、`tests.test_xstudio_icon` 4；全量 **252 条，251 通过、1 条既有符号链接权限 skip，0 FAIL / 0 ERROR**（`Ran 252 tests in 53.388s / OK (skipped=1)`，日志 SHA-256 `e38f5849a535a74f7c3dc1e046452f16429222ef678d607c5cdb03b12e6a9aaa`）。真实 X Studio 有头 flow 显示亮青绿有效头并运行成功；新建模板有效头同样高亮。版本仍 `0.1.1-beta`、IR `xcf-ir/0.2`、旧 `v0.1.1-beta` 标签不移动。详见 [本轮证据](docs/evidence/X-v0.1.1-beta默认通用规则与模式头高亮-2026-12-20.md)。
- 2026-12-20 X1-0.1.1 注释语法代 + X Studio 便利 + 基本库字典：`tests.test_dictionary` 13、`tests.test_xstudio` 15、`tests.test_xlang` 30（本轮最终全量如下）；全量 **`Ran 262 tests in 51.757s / OK (skipped=1)`**（261 通过、1 既有 skip、0 fail/error；日志 SHA-256 `947a15ad125e6e79e57aa31af30cb98500893253bb313573544bf1a7e33ed34b`）。真实 `bin\XStudio.exe --auto-run` 与真实字典分组/搜索截图留证。版本仍 `0.1.1-beta`、IR `xcf-ir/0.2`、旧标签不移动。详见 [本轮证据](docs/evidence/X-v0.1.1-X1-0.1.1语法代与XStudio便利-2026-12-20.md)。
- 新增覆盖：UTF-8 BOM、C/X 头等价、双头/旧标记注释/无头/仅包含注释的判定、BOM 与词法诊断、`dif` 求和体、五样例头分布与徽标、全部字典 READY 示例过新前端、版本同步。
- 真实启动器 `bin\XStudio.exe --auto-run`（有头 flow）与 `--sample sum --auto-run`（无头 sum）均显示 `X Studio · X v0.1.1 Beta`，后台构建运行成功并正常退出。
- 复现排障：成套连续实启 Tk 时发现交叉线程回收会触发 `_tkinter.Tcl_Obj` / 主线程 Tk 资源错误并导致后续测试占位超时。修为主线程显式销毁 UI 资源、后台只交回纯数据与释放线程；早期临时延长等待已撤回。完整失败与最终结果见证据。

## 归属与尚未完成

**自有实验代码：**词法、模式识别、parser/AST、静态检查、lowering、类型化 IR、IR→C++ 文本映射、诊断、CLI、字典、X Studio 编排。
**借用 / 系统边界：**Python 3.14.2 与 Tkinter（工具运行时）、g++ 16.2.0、C++ / CRT / UCRT、Win32 API；均按阶段如实标识，后端换血是计划而不是已完成。

**未实现：**`loint`、浮点、`list`、`for`、通用函数返回 / 递归、`andifs` / 逻辑运算、输入 / 文件 / 模块、`astdio.xh` 标准库、自有后端、自举验收、代码签名。`uibox` 仍是 DSH 原型内建。**没有 G4，也没有“自有编译器/库已完成”声明。**

## 文档与历史

- [开发策略 v0.4 及后续执行更新](docs/00-开发策略.md)
- [当前 v0.1.1 Beta 发布说明](docs/releases/X-v0.1.1-beta.md) · [CHANGELOG](CHANGELOG.md) · [ADR-0022](docs/decisions/0022-Xv0.1.1Beta双模式编码与版本更新.md) · [默认通用与高亮 ADR-0023](docs/decisions/0023-X1-0.1.0语法代默认通用函数与模式头高亮.md) · [X1-0.1.1 注释与便利 ADR-0024](docs/decisions/0024-X1-0.1.1语法代注释与XStudio便利功能.md)
- [定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md) · [标准库与函数定义 v0.2-draft](docs/specs/X-标准库与函数定义-v0.2.md) · [内核编译库定义 v0.1-draft](docs/specs/X-内核编译库定义-v0.1.md)（Aster 第一手定义原稿不改、未冻结项不自动实现）
- [历史册](docs/history/历史册.md) · [存储账本](docs/STORAGE-LEDGER.md) · [并线协议](docs/01-并线协议.md)
- 历史版本：[v0.1.0-beta 发布说明](docs/releases/X-v0.1.0-beta.md) · [v0.1.0-beta GitHub/Gitee 发布回执](docs/evidence/X-v0.1.0-beta-GitHub-Gitee发布回执-2026-12-19.md)
- 独立公开镜像：[GitHub · Aster-CN/X-Studio](https://github.com/Aster-CN/X-Studio) · [Gitee · Aster-home/X-Studio](https://gitee.com/Aster-home/X-Studio)。推送、标签与远端核验以 [v0.1.1 证据](docs/evidence/X-v0.1.1-beta有头无头双模式-2026-12-20.md) 为准；绝不把 X 推入 AsterAI 仓库。

## 存储与目录边界

只写 `D:\office\X`（唯一历史例外为 Aster 明确授权安装的用户级图标和桌面快捷方式）；AsterAI 目录只读，原 Word 第一手增补不覆盖，不下载 LLVM / Android / 新依赖。D 盘可用始终 ≥ **100GiB（107,374,182,400 B）**，X 常态 ≤ **50GB（50,000,000,000 B）**，所有构建 / 发布 / 回执快照见 [存储账本](docs/STORAGE-LEDGER.md)。

```text
X/
├─ xlang/                 # 自有编译器核心与 X Studio（modes.py 为 v0.1.1 模式规则）
├─ XStudio.pyw            # UI 入口
├─ bin/XStudio.exe        # 本机构建的原生启动器（不入 Git，可重建）
├─ assets/                # X Studio 图标与预览
├─ examples/              # 有头 / 无头官方样例（文件名沿用 x_v010_*，内容版本 0.1.1）
├─ tests/                 # 编译器 / UI / 字典 / 图标与历史回归
├─ xcf/ xb*.py x.py       # 历史框架与实验，保留回归，不冒充当前主线
├─ docs/decisions/        # ADR-0001..0023
├─ docs/releases/         # 当前与历史发布说明、时代宣言
├─ docs/specs/ docs/evidence/ docs/history/
└─ tools/                 # 存储守卫、发布校验、UI 构建辅助
```

**下一步**由 Aster 决定：继续逐项定义并分批实现 `loint` / 返回 / 递归 / `for` / `list` / 输入文件等真实功能，或推进自有后端 / 库换血。当前先守住有头 / 无头双模式真实可用的基线，不自动扩语法、不把规划写成已完成。
