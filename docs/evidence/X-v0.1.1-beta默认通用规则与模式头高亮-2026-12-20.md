# X v0.1.1 Beta 证据：X1-0.1.0 语法代·默认通用总则与模式头高亮

- 日期：2026-12-20（Asia/Shanghai）
- 第一手规则者：**Aster-ded（Aster）**；代码开发支持、记录：**DSH Agent**
- 决策：[ADR-0023](../decisions/0023-X1-0.1.0语法代默认通用函数与模式头高亮.md)
- 基线：干净 `main`，HEAD `0cbc62f`（X v0.1.1 Beta，标签 `v0.1.1-beta` 仍固定于实现提交 `b8616d8`）
- 性质：**规格总则登记 + UI 呈现缺陷修复**；不新增语言功能、不改编译器语义/IR/版本/旧标签。

## 1. 重要告知

**这是早期版本；X Studio 启动器与编译生成物是可执行程序（Windows PE，`.exe`）；我们没有数字证书（无 Authenticode 签名）。** SmartScreen / 防病毒可能提示未知发布者或安全警告；不要求关闭安全防护，不承诺生产、关键或高安全场景适用。本轮模式头高亮只是 UI 提示，不是代码签名。

## 2. 用户第一手原文

> X1-0.1.0语法代成立，新变动，除原始定义已声明仅有头模式才可用的函数等类，均视为通用函数

> 补充，#号头在UI成灰色状态，可能会被误判为注释，需要解决此隐患

原文已追加到 [定义填空录 §49](../specs/X-定义填空录-v0.1.md)；总则与例外说明见 [标准库与函数定义 v0.2-draft 顶部附记](../specs/X-标准库与函数定义-v0.2.md)。旧原文保留，不重建 Word。

## 3. 规则核对

- **默认通用：** Aster 宣布 X1-0.1.0 语法代成立，原始定义没有明确说仅有头可用的函数等类别按通用函数处理，两种模式都可以使用。该条是模式可用性的规范默认，不把未定语义变成已冻结，不把未实现变成已实现。
- **明确例外：** `andifs` 原文明确“无头模式下此函数无效”，仍是仅有头例外；本轮没有任何把它用于无头的代码路径。
- **无头限定：** `ifos` 既有第一手为“此函数为无头函数使用”，有头对应“待定新函数”。它是无头专属、不是仅有头例外；新总则未明示是否改动该限定，已标记待 Aster 确认，不自行把它改成有头/通用。当前前端没有实现 `ifos`；无行为变化。
- **当前实现子集：** 实际存在的通用表面（`printif`、`str` 及 `str(int)`、`dif` 当前固定求和体、原型 `uibox`，以及共享的变量/有界 int/控制流）没有按模式禁用的分支；新增测试核对它们无头与两种有头头生成同一 C++。`andifs`、`ifos`、`rootos`、`loint`、`for`、`list`、标准库等未实现/未冻结项没有因本总则被写进实现。
- 版本仍 `0.1.1-beta`、显示 `X v0.1.1 Beta`、语言标识 `X v0.1.1`、IR `xcf-ir/0.2` / `language_version=0.1.1`，最新已有标签仍 `v0.1.1-beta`，不移动。

## 4. 代码修复

### 4.1 共用模式头定位

[xlang/modes.py](../../xlang/modes.py) 新增：

- `@dataclass(frozen=True, slots=True) class HeaderSpan: start:int; end:int; kind:str; line:int`
- `header_spans(text:str)->tuple[HeaderSpan,...]`：沿用唯一 `_HEADER` 正则；规范化 CRLF/CR 为 LF；首行 BOM 计入偏移；`start` 从实际 `#` 开始（不含缩进），`end` 紧接匹配的 `>`，不含尾随内容；`inspect_source` 改为消费该函数，避免模式判定与着色判定不一致。

### 4.2 X Studio 高亮

[xlang/gui.py](../../xlang/gui.py) 新增 `mode_header` 样式：前景 `#032f2b`、背景 `#2dd4bf`、Consolas 12 粗体；配置与重绘均将其抬到 `comment` 之上，重绘前先清除。只对 `header_spans` 返回的 token 着色，因此：

- `#include<>`、`#xiflook<...>` 以及缩进后的合法头显示为亮青绿 chip，不再是灰色斜体注释；
- 普通 `#` 注释、失效 `#x headed`、`#x headless`、字符串里的 `#include<>` 不变；
- `#xiflook<>` 行内之后若跟普通注释，token 结束于 `>`，尾部仍是注释；
- 不改诊断、解析、语义、IR、后端或语言表面。

## 5. 回归测试与真实 UI

命令（工作目录 `D:\office\X`）：

```text
D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v
```

最终结果：`Ran 252 tests in 53.388s` / `OK (skipped=1)`，即 **251 通过、1 条既有符号链接权限 skip、0 FAIL / 0 ERROR / exit 0**。日志 `.tmp/v0.1.1-header-highlight-tests-2026-12-20.log`，66,592 B，SHA-256：

```text
e38f5849a535a74f7c3dc1e046452f16429222ef678d607c5cdb03b12e6a9aaa
```

新增 3 条：

1. `tests.test_xlang.FrontendTests.test_currently_implemented_general_surface_is_mode_neutral`：当前已实现的 `printif + str`、`dif`、`uibox` 无头与 C/X 头有头模式均通过同一前端，生成相同 C++，IR `mode` 各自正确。
2. `tests.test_xlang.FrontendTests.test_header_spans_cover_only_valid_mode_header_tokens`：BOM、CRLF、缩进、C/X头、尾随文字、普通/失效注释与字符串内头的精确 token 范围。
3. `tests.test_xstudio.StudioTkTests.test_valid_mode_headers_are_highlighted_above_comments`：真实 Tk 中仅合法头得到 `mode_header`，其 `tag_names` 顺序在 `comment` 后（优先级更高），前景/字体与灰色斜体 comment 不同；旧头和字符串不误标；编辑后重新高亮。

过程留档：第一次运行定向用例时把 `tests.test_xstudio` 的测试类误写为 `XStudioTests`（实际 `StudioTkTests`），unittest 报 `AttributeError: module 'tests.test_xstudio' has no attribute 'XStudioTests'`；改用正确类名后三条 Tk 定向用例及全量均通过。这是测试调用选择器错误，不是产品代码失败；没有为掩盖它修改结果。

真实窗口由本机 `bin\XStudio.exe` 原生启动器启动，使用 GDI 抓取实际窗口并发送正常关闭：

| 实拍 | 结果 | 文件 / SHA-256 |
|---|---|---|
| `flow` 有头界面 | `branch-and-loop.x` 首行 `#xiflook<>` 为青绿底高亮，下一行 `#` 说明为灰色斜体注释；右侧“运行成功”，退出码 0，输出 `X v0.1.1 · even=6, odd=4` / `add=11` / `precedence=7` | `docs/evidence/assets/X-v0.1.1-模式头高亮-实际运行-2026-12-20.png`，130,688 B，`9c0737524a1cd2881beb81b27f305e80807a69884018a9fa3192809ebfe0c211` |
| 新建模板 `untitled.x` | 模板 `#xiflook<>` 为亮青绿头；下一行普通注释灰色；窗口版本 `X Studio · X v0.1.1 Beta` | `docs/evidence/assets/X-v0.1.1-新模板模式头高亮-2026-12-20.png`，85,715 B，`cd6080b1f2075c5d0dd502cd2f924fa1f71d057d53720ed558cd9dcfcc6e6713` |

两次通过启动器实启的 UI 进程均 `ui_exit 0`。截图为真实窗口像素，不是设计稿。

## 6. 变更文件（预提交）

| 文件 | 字节 | SHA-256（改动后） |
|---|---:|---|
| `xlang/modes.py` | 3,401 | `5472d842dd8e99e7dc02f9d87025519210649bf8e02dc30f0a8997223a445e1c` |
| `xlang/gui.py` | 55,128 | `577e3d8f8cf9154ded5ea4e89b8a5be94651ee171b5a326c55c1421b9073dd59` |
| `tests/test_xlang.py` | 24,483 | `9bb55ceac91a493ddf2826649505df15ce8c9047d34e9877bacfb34bab2937c6` |
| `tests/test_xstudio.py` | 15,774 | `01002b8e7db0460fc1a9d25668fa7aabc41ee30a21bb3d429247d24d1bf7fa0f` |

以上为代码文件最终字节；本次还同步更新规范、ADR、README、CHANGELOG、策略、AGENTS、历史册、账本与 JSON 证据（后者记录机器可读结果）。

## 7. 存储与边界

2026-12-20T01:42:06+08:00 `tools\xdisk.py --json` 预检：X used **50,060,169 B**，D free **187,413,897,216 B**，headroom **80,039,714,816 B**；`ok / floor_ok / baseline_ok=true`，`over_baseline / experiment=false`，`reasons=[]`、`warnings=[]`。本轮只在 `D:\office\X` 写代码、测试、日志、截图与文档；无下载/安装新依赖、无构建大缓存、无 C 盘或 AsterAI 写入、无超基线实验。借用 Python/Tk、g++/C++/CRT/UCRT/Win32 身份未改；无代码证书，无 G4/标准库/后端换血/完整自举声明。

## 8. Git 发布回执（本轮）

- 基线：`main` = `0cbc62f540f8bf0d2ea1efd14485091443789648`；实现与首轮文档/证据提交：**`a4509fbce457dfc3509447f0a0667d7260ab8df7`**（短 `a4509fb`，`fix(ui): highlight valid mode headers and record general-function rule`）。未创建新版本、未移动或强推标签；`v0.1.1-beta` 仍指实现提交 `b8616d8`。
- SSH：Git Bash 自带 SSH 在初始直连核验报 `fatal error - couldn't create signal pipe, Win32 error 5`；改用仓库既有的只读包装 `.tmp/git-ssh-wrapper.cmd`，指向系统 OpenSSH、`D:/office/_keys/aster_release`（只读身份）及 `D:/office/_keys/known_hosts` 后，两处 `git ls-remote --heads` 成功，均显示旧 main `0cbc62f540f8bf0d2ea1efd14485091443789648`。
- `git push origin main`：exit 0，`0cbc62f..a4509fb  main -> main`，目标 `github.com:Aster-CN/X-Studio.git`。
- `git push gitee main`：exit 0，`0cbc62f..a4509fb  main -> main`，目标 `gitee.com:Aster-home/X-Studio.git`。
- 推后两处 `git ls-remote --heads origin main` / `gitee main` 均 exit 0，返回 `a4509fbce457dfc3509447f0a0667d7260ab8df7 refs/heads/main`。回执/账本等文档维护提交随后推进 main，仍不改标签；未推 AsterAI、未创建网页 Release、未签名。
- 推送后快照（2026-12-20T01:45:27+08:00，`tools\xdisk.py --json` exit0）：X used **50,444,694 B**、D free **187,413,458,944 B**、headroom **80,039,276,544 B**；`ok / floor_ok / baseline_ok=true`、`over_baseline / experiment=false`、无 reasons/warnings。最终 JSON 记录机器可读的提交、两处远端与快照；其写入后的哈希见提交/最终报告，避免在自身中嵌入自身哈希。
