# X v0.1.1 Beta · 语法代 X-0.1.2 / 兼容代 M-0.1.0：三语言 X Studio、自动补全与实验性 `astdio.xh`

- **日期：** 2026-12-20（Asia/Shanghai）
- **第一署名 / 理论开发者：** Aster-ded（Aster）
- **第二署名 / 代码开发支持：** DSH Agent
- **状态：** 已实现、本地实测、提交并推送 GitHub / Gitee；软件版本仍 `0.1.1-beta` / `X v0.1.1`，既有 `v0.1.0-beta` / `v0.1.1-beta` 标签均不移动，本轮为 `main` 上的语法代/兼容代增量。
- **显著告知：** 这是早期工程预览；交付的程序是 Windows 可执行程序；**我们没有数字证书，未做 Authenticode 代码签名**，Windows SmartScreen/安全软件可能提示未知发布者或风险。本次实验不是稳定版、完整 X、标准库完成或技术自举验收。

## 1. Aster 本轮第一手要求

Aster（2026-12-20 12:35，原文）：

> 很好，现在实验性实装X语言基本库文件，由于我们的X Studio是基于C和Python开发，现在在X Studio中可以同时开发X语言，C语言（C++未实践兼容性，不保证兼容开发）和python语言，允许按各自风格开发，此语法代为X-0.1.2，兼容代M-0.1.0。此代不再允许C头编译X语言，但X头依然允许留空（留空默认包含astdio.xh）其余X库文件严格必须填入。VScode的自动补全功能很方便，可以参照一手

具体化为四个可验收事项：①同一 X Studio 开发 X/C/Python；②实验性装载 `astdio.xh`，禁止 C 头编译 X，空 X 头默认 `astdio.xh`，其余 X 库头必须填写且仅当前已装载库可用；③ X Studio 加 VSCode 风格自动补全；④代名为 `X-0.1.2` 与 `M-0.1.0`。原始引文与逐项整理进入《定义填空录 v0.1-draft》§50、标准库 v0.2-draft 的 X-0.1.2 附记与 ADR-0025；未改 Aster 原 Word、未覆写既有定义。

## 2. 实现范围与诚实边界

### 2.1 版本与代名

`xlang/__init__.py` 区分软件版本、语言版本、语法代和兼容代：

| 项目 | 值 |
|---|---|
| 软件/发布标签 | `0.1.1-beta` / `X v0.1.1 Beta`（本轮不改旧标签） |
| X 语言 | `X v0.1.1` |
| 语法代 | `X-0.1.2` |
| 兼容代 | `M-0.1.0` |
| 自有前端 IR | `xcf-ir/0.2`；`IRModule.language_version = "0.1.1"`，不因代名改 IR 格式 |

### 2.2 实验性基本库描述符（不是完成的标准库）

- 新增 `lib/astdio.xh`，内容为 500 B JSON **描述符**，`kind = experimental-basic-library-descriptor`，`status = partial`，`generation = X-0.1.2`。
- `exports` 只列当前编译器已有载体：`printif`、`str`、`dif`、`if`、`ifs`、`elif`、`else`、`while`、`int`；`declared_only` 明确为第一手已定义但本版尚未实现：`scunif`、`ifinput`、`andifs`、`loint`、`float`、`floats`、`dabou`、`for`、`list`、`afts`、`ifos`、`rootos`。
- `xlang/basiclib.py` 在前端在词法/语法分析前校验 X 源头的模式头/库选择：C 头 `#include` 用于 X → `XV1010`；X 头声明 `.xh` 不存在/不是所要求的 `.xh` → `XV1011`；库未装载/未知 → `XV1013`。空 `< >` 或留空头由解析器默认插入 `astdio.xh`；无头 X 也使用默认 `astdio.xh`。当前只有 `astdio.xh` 可装载；`asdrd.xh`、`asdrt.xh` 仍在字典中只是定义登记/未装载。
- `printif` 仍落生成 C++ 的 CRT 输出，`dif`/控制流/整数等仍是当前编译器子集；`uibox` 仍为 DSH 原型内建，**不导出**为标准库函数。`astdio.xh` 实验是“可审计的描述符装载”，不是原生标准库/自有后端/完整基本库/G4 完成声明。

### 2.3 三语言工作台

`xlang/multilang.py` 及 GUI 接线：

- 工具栏增加“新建 C”“新建 Python”。扩展名决定语言：`.c` → C，`.py` → Python，其他按 X 文件；状态指示器、徽标、对话/控制台输出明确标识语言与“借用宿主”。
- **C：** 按 C11 风格编辑；`gcc -std=c11 -O0 -static` 借用本机 GCC 工具链，临时原生产物由宿主编译/运行；不经过 X 前端、AST 或 IR。真实运行 `untitled.c` 输出 `Hello from C in X Studio!`，退出码 0，PE 38,989 B（本次截图那一次），约 0.50 s UI 报告。
- **Python：** 按 Python 风格编辑；借用 CPython `-B -X utf8` 运行，语法检查/生成使用 `py_compile` 产出 `.pyc`；**“生成 EXE”只是 `.pyc` 字节码，不是原生可执行文件或独立打包**。不经过 X 前端/IR。真实运行 `untitled.py` 输出 `Hello from Python in X Studio!`，退出码 0，约0.05 s。
- **C++：** 未做实践兼容，不提供保证，不把 g++ 是 C++ 编译器等同于 C++ 工作模式已完成。
- 三者共享同一 X Studio 窗口/编辑区/运行反馈，但语言语义、前端/宿主边界严格区分；不把 C/Python 语法当 X，不用宿主语义定义 X。

### 2.4 VSCode 风格便利与自动补全

- X/C/Python 三套词表与注释风格；Ctrl+Space 手动呼出补全，输入 ASCII 标识符前缀时自动显示候选，Enter/Tab 接受、Esc 取消；候选来自固定语言词表与本文档的标识符，最多 80 项，按前缀匹配；并非 LSP、不使用网络或外部 AI 模型。
- `tests/test_multilang.py` 验证按语言隔离：X 补全含 X 关键字与 `printif` 等，不把 Python `def`/`print` 或 C `printf` 混入 X 候选；C/Python 各自候选正确。已将原型中首次补全注入/测试焦点问题修正后通过。
- 当前着色为轻量正则高亮，未宣称括号/引号自动配对；既有行号、模式头高亮、注释规则、编译输出体验保留。

## 3. 验证

### 3.1 最终自动化回归

从 `D:\office\X`：

```text
D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests
Ran 276 tests in 58.115s
OK (skipped=1)
```

- 275 通过、1 条既有符号链接权限 skip、0 fail/error；exit 0。
- 最终原始日志 `.tmp/x012-final-tests.log`：394 B，SHA-256 `9f79fc7b835b37013a810765f123ba07cda7b67215e35f16913515758144c344`。
- 方法数：`test_xlang` 32、`test_xstudio` 16、`test_dictionary` 13、`test_multilang` 15、`test_xstudio_icon` 4；其余为历史与基础设施回归。
- 新增/更新的行为覆盖：三语言模式/模板/输出边界、C 头用于 X 的错误码、X 库头空/合法/不合法/未知/未装载组合、默认 astdio、描述符 exports 与 declared_only 诚实性、自动补全隔离与插入、字典 astdio 实验状态和真实 GUI 新建 C/Python 并运行等。
- `python -B -X utf8 -m compileall -q xlang tests` exit0；`git diff --check` exit0（仅 Git 的 LF→CRLF 信息性警告）；`python -B -X utf8 -m xlang info` 显示 `compiler: 0.1.1-beta`、`grammar-generation: X-0.1.2`、`compatibility-generation: M-0.1.0`。
- 开发过程中的首轮预期与实现不一致已逐项修正并如实保留在测试迭代中；最早一次组合测试因旧断言失败，非产品回归隐瞒；上数为最后文档/源码编辑后重新跑出的最终数。

### 3.2 真实 UI 验收

1. 实际启动 `D:\office\X\bin\XStudio.exe --auto-run`：默认有头 flow 编译运行成功，右侧显示三枚代际/后端徽标，输出退出码 0；启动器 exit0，关闭窗口后 UI 进程 exit0。截图 `X-v0.1.1-X-0.1.2-原生启动器自动运行-2026-12-20.png`。
2. 实际 GUI 新建 C：写入默认 C11 模板→保存临时 `.c`→后台 GCC 编译→原生 PE 运行，输出 `Hello from C in X Studio!`、退出码 0。输出面板明确“借用宿主语言 · C11 · GCC 借用后端 · 不经过 X 前端/IR”“C++ 兼容性未实践、不保证”。
3. 实际 GUI 新建 Python：默认 Python 模板→CPython 运行输出 `Hello from Python in X Studio!`、退出码 0。输出面板明确“Python · CPython 借用运行时 · 不经过 X 前端/IR”，生成时返回 `.pyc` 字节码而非原生独立程序。
4. 三语言自动补全实拍：C 输入 `pri` 出现 `printf` 候选、Python 输入 `pri` 出现 `print`、X 输入 `pri` 出现 `printif`；Enter 插入后无多余残留。四至六号截图见下表。Git 提交后对保存的 PNG 复核哈希一致；未编辑证据像素。

| 截图（`docs/evidence/assets/`） | 字节 | SHA-256 |
|---|---:|---|
| `X-v0.1.1-X-0.1.2-三语言-C运行-2026-12-20.png` | 100,848 | `80f9fcfef688a70f3bbfd9ed64c3abc6a808f4de4c4c3fe7890ab7b819616ede` |
| `X-v0.1.1-X-0.1.2-三语言-Python运行-2026-12-20.png` | 94,839 | `669248e0734cf7b95fdf678fc9038bf447a5153f54a49f5f0bb85e403b02cdf6` |
| `X-v0.1.1-X-0.1.2-原生启动器自动运行-2026-12-20.png` | 135,897 | `2caa0a004543de3d8152a678308698ab65c2874755f56c2093606826ad24c67d` |
| `X-v0.1.1-X-0.1.2-自动补全-C-2026-12-20.png` | 86,075 | `72b1c11891b87ac225c742a9944d0f28db6f447c5702b18a50600eb5624a29a8` |
| `X-v0.1.1-X-0.1.2-自动补全-Python-2026-12-20.png` | 84,918 | `0185280e03a65dcd52b468da285c674617b63f693f70764f2061aa4e849f0884` |
| `X-v0.1.1-X-0.1.2-自动补全-X-2026-12-20.png` | 86,839 | `e2a6b818931c84a48fc12a746ff5f0ab2a3662f8f6bff7eccedffac2cc5b72be` |

### 3.3 关键文件

| 文件 | 作用 / 边界 |
|---|---|
| `xlang/__init__.py` | 软件版本、语言版本、`X_GRAMMAR_GENERATION` / `M_COMPATIBILITY_GENERATION` 分离 |
| `lib/astdio.xh` | 实验性 JSON 描述符：exports 是现有载体、declared_only 是未实现登记，不冒充完整标准库 |
| `xlang/basiclib.py` | 默认 astdio、`XV1010/1011/1013` 校验与描述符装载 |
| `xlang/multilang.py` | C11/Python 借用宿主构建运行、语言识别、词法高亮与固定词表/标识符补全 |
| `xlang/gui.py` | 新建 C/Python、三语言模式标识/模板/补全/徽标、现有 X Studio 工作流 |
| `xlang/parser.py` | X 模式头经库解析与默认注入 |
| `xlang/dictionary.py` | astdio 实验 READY 说明与未装载库参考条目，18条=15 READY+3 REFERENCE |
| `examples/x_v010_hello.x` | 从旧 `#include<>` 迁到 `#xiflook<>`，X-0.1.2 不再允许 C 头编译 X |
| `tests/test_multilang.py` | 三语言/描述符/库头/补全/UI 行为测试，15个方法 |
| `tests/test_xlang.py`, `tests/test_xstudio.py`, `tests/test_dictionary.py` | 库选择错误、UI 入口/补全/徽标/兼容状态与字典更新 |
| `docs/decisions/0025-X-0.1.2语法代三语言工作台与基本库描述符实验.md` | 本轮 ADR |

关键源码/输入快照（Git 提交前 SHA-256）：`lib/astdio.xh` `5aa0d8f5397073349af2ecb6851d7d0235d4dcb1040a9658c69580d82c97f787`；`xlang/__init__.py` `a6b7cd7e222d42241bd868c226a57fe8c5f4ac2999abe1e1a58d2511b583344a`；`xlang/modes.py` `460b6f029a05feec079ca2d253ed7c8506c26aca9f7b7ac0ea9cf39b023b3bb6`；`xlang/parser.py` `bc3654e2e02f4c54e298b51bcf9cac0125ec1d6c480153cc9313bff75df330fa`；`xlang/basiclib.py` `3771f0a5532d2af41d5348f2e8f741fc7d4afb8ff98d7a3ee9eb5b34fe525a47`；`xlang/multilang.py` `eb44d8d9d72b0f8dbe87d82091cd1dce674748772156e77463ae953c8d36d565`；`xlang/gui.py` `7f414cd672202e0e7d9a2bc260b0fb1b2bee667ac9e47f18870c56234f7258d5`；`xlang/dictionary.py` `34280e16463d90703407495d66f4b7a71e9abfb44478cdb47ac58a2795871bc5`；`xlang/__main__.py` `2eeeffe963786cc29b19fbb0dd29f2d33891328719116eb7609b2a1fe8328a6d`；`tests/test_multilang.py` `bc3baec7bf7a8e4bd9d804c722c89a29ebdbe9c69fcd87620c139a57b5e738f3`。

## 4. 存储、费用、署名与未完成边界

- **存储：** 写入/构建后快照 `tools\xdisk.py --json` 于 2026-12-20T12:57:45+08:00 实测：X used **58,263,809 B**，D free **187,406,041,088 B**，headroom **80,031,858,688 B**；推送后复测 2026-12-20T13:00:33+08:00：X used **59,153,302 B**，D free **187,405,045,760 B**，headroom **80,030,863,360 B**；两次均 `ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`，无 warnings/reasons。仅写 `D:\office\X` 及按规则追加共线告知 §四；未下载/安装新依赖、未超50GB常态基线、未改 AsterAI/原Word/系统盘/旧标签。
- **费用（按 bili 13:00:45 +08 快照，6.7 ￥/USD）：** X 累计 2,939 请求 / ¥30.241344；相对上次已报 2,728 请求 / ¥28.141806，本轮增量 +211 请求、输入 +50,686,818、缓存 +50,154,752、输出 +138,483、**+¥2.099538**。今日从基线 ¥26.153192 起算累计已用 **¥4.088152**，**超过 Aster 今日 ¥3 额度 ¥1.088152**；此前 12:21 已报的 ¥1.988614 不得重复计入本轮。如实记入 `D:\office\共线告知.md` §四本轮行；收尾不再开始新功能或付费服务。
- **署名：** 第一署名（理论开发者/发起人）Aster-ded（Aster）；第二署名（代码开发支持）DSH Agent；两者不互相替代或冒充。
- **仍然没有：** 完整 `astdio.xh` 原生库/自有后端换血、C++ 兼容保证、Python 原生打包、`loint`/浮点/`for`/`list` 等新语言语义、真实 root/硬件内核库、完整 X/G4/技术自举。`/` 描述符/补全不是 LSP、不是网络 AI。后续仍按 Aster 第一手定义与简单可编译口径逐项推进，不悄悄冻结未定语义。

## 5. 发布回执（2026-12-20 13:00 +08:00）

- **提交：** `a00d764ceb8850775e936a8ad7865411cbc0d51a`（`a00d764`），`feat(x012): add multilingual studio, completion and astdio descriptor experiment`，31 files changed / +1,575 −123；父提交 `f6b455e`。
- **推送：** `origin`（GitHub `git@github.com:Aster-CN/X-Studio.git`）与 `gitee`（Gitee `git@gitee.com:Aster-home/X-Studio.git`）均推送成功 `f6b455e..a00d764  main -> main`，两个 push exit 0。
- **远端复核：** 推送后分别 `git ls-remote`，两处 `refs/heads/main` 均返回 `a00d764ceb8850775e936a8ad7865411cbc0d51a`，与本地 HEAD 相同；两处既有附注标签 `v0.1.0-beta` / `v0.1.1-beta` 对象及 peeled 提交均仍一致，未移动标签。GitHub/Gitee 均只写本项目独立仓库，不涉及 AsterAI。
- **状态收口：** 实现、自动化验证、真实 UI、本地提交与双远端 main 推送已完成；软件版本仍 `0.1.1-beta`、语言 `X v0.1.1`、IR `xcf-ir/0.2`。本轮未新建 Git Release、未做数字签名。早期版本、Windows 可执行程序、没有数字证书的告知继续显著保留。
