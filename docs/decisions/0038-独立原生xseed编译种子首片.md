# ADR-0038 · 独立原生 xseed 编译种子首片

- 日期：2026-12-22
- 状态：已实现、实测并回归的**第一垂直切片**；未接入 X Studio、未完成完全独立化
- 版本：`X v0.1.1 Beta` / `0.1.1-beta` / 语法代 `X-0.1.3` / 兼容代 `M-0.1.1` / `xcf-ir/0.2`（均不变）
- 授权：Aster m15238/后续明确要求“完全独立化 X Studio 和 X 语言”，优先原生独立编译 X，再做原生 C/Python 兼容；本轮专项 ¥5。
- 记录：DSH Agent（代码开发支持）；第一署名 / 理论开发者：Aster-ded（Aster）

## 问题与决策

ADR-0034/0035 已把 X、限域 C/Python 的**代码生成**改为自有 x64/PE 后端，但默认
`xlang` 编译器种子及 X Studio 仍借 CPython/Tk；原生兼容 C/Python 的打开/解析也仍借
宿主前端。故那不是“X Studio 完全独立化”。

本轮从最底一层开始验证可行性：新增 **`seed/xseed.c`**，一个独立的 C 种子编译器。
构建阶段借本机既有 GCC 16.2.0 把种子编译成 `xseed.exe`；此后 `xseed.exe` 自己读 X
文本、做词法/语法/静态检查、直接编码 Win64 机器码并写 PE32+。**它编译 X 和运行产物
不调用 Python、GCC、其他编译工具、汇编器、链接器，也不调用 X Studio。**
这里借 C 只在“制造可信种子”的构建步骤，生成的 X 程序不含 C/C++ 运行库。

这是垂直切片，不是 X Studio 的重写或替换，不把局部成功扩大为“完全独立化完成”。

## 已实现子集（逐项）

- 输入：UTF-8、可选 BOM、CRLF/LF、`##` 单行注释、可选 `#xiflook<...>` 模式头。
  此切片不加载头文件/库；不支持 `#… #` 块注释，不提供无头专属语义。
- 语句：顶层整数变量赋值 `name = expression`；`printif(整表达式)`；`printif("字面量")`。
  `printif` 输出后追加 LF；也接受单引号字面量和常见反斜杠转义。
- 表达式：有界整数常量/变量、括号、一元 `-`、`+ - * / %`、普通优先级。
- 引用范围：每个中间结果与赋值后的值须在闭区间 `[-2^32, +2^32]`。除法、取模向零截断；
  加减乘溢出、除零、取模零均写 stderr `XNS0: native overflow or division by zero\n`
  并退出 4，不回绕、不省略已刷新输出。编译期拒绝范围外字面量/不支持的语法且不产生产物。
- **不支持**：字符串变量/拼接/`str()`、`dif`/其他函数、条件、循环、比较、布尔、
  浮点/`loint`、`list`、输入、文件、模块、库、C 或 Python 源码。`xseed` 不读取这些
  文件，不存在宿主回退；以后扩表面须单独立项，不把它们算本切片成果。

## 原生生成与依赖归属

- `seed/xseed.c` 是 DSH 的**构建期借 C 种子**，构建借本机 GCC 16.2.0 及系统 UCRT；
  它自身导入系统 `api-ms-win-crt-*` 与 `KERNEL32.dll`，不是自举产物。
- `xseed.exe` 对 X 的词法/AST/语义、x64 编码、PE 写出、算术检查、十进制/UTF-8 输出
  和诊断均为自有实验代码；不借 `xlang`、CPython、GCC 子进程、汇编器或链接器完成编译。
- 生成程序是 Windows x64 PE32+，导入仅 `KERNEL32.dll`：
  `GetStdHandle`/`WriteFile`/`ExitProcess`，无 CPython、C/C++ CRT、MinGW DLL。
  这证明**生成端**不靠其他语言运行库；编译器自身仍是 C 种子，也没有 X 自举。
- 未修改 `xlang`、X Studio 默认流程、旧版本标签或历史证据；没有把 xseed 说成正式标准库/后端完成。

## 实现中真实故障与修正

1. 首次 C 构建报未使用 helper/字符串长度越界；删未用 helper、用 `strlen` 计诊断长度。
2. 首次生成程序 `0xC0000005`：短条件跳转第二 opcode 被再次加 `0x80`，修正为直接写合法 opcode。
3. 再次 `0xC0000005`：重定位清除 IAT 的循环从 `ilt+24` 起清 32 字节，误抹前三项 thunk；
   `calloc` 的 rdata 已零初始化，删除多余清除循环。随后真实输出 42/字符串/24、exit0。
4. 新增回归首跑两个诊断文案断言失败；实际错误信息更准确，更新测试期望后 8/8 通过。
5. 种子顶部注释曾把支持的字符串字面量输出写成“string variables/C subset”，已改为
   “top-level integer variables / small subset of X source”，并重编译，不把意图当实现。

## 验收

- 命令：`D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_xseed -v`
  → `Ran 8 tests in 2.573s / OK`。测试仅用一次构建的 `xseed.exe`，把输出物在 PATH 仅
  系统目录的隔离环境真实运行；不通过 `xlang`/宿主解释 X 源。
- 例子 `examples/xseed-basic.x`：`xseed build ... -o ...` 生成 PE，
  run exit0，原始 stdout `42\nhello from xseed\n24\n`。
- 全量（新测试计入）：`Ran 378 tests in 99.890s / OK (skipped=1)`，377 通过、1 既有
  symlink 权限 skip、0 失败/错误。日志 `.tmp/xseed-full.log` SHA-256
  `a0c928dfb6001700f3821cc0cd4fc7fc022a693e7a5fd230e77bba7cc5d9d47b`。
- 最终产物（不入 Git）：
  - `dist/xseed-0.1.0-slice-win64.exe`，66,695 B，SHA-256
    `320aebe5619ba1f5dfa9eff879f786559b716174c3d76a779808c49399491391`；
  - `seed/xseed.c` SHA-256 `637721562a91408a10b5c07bae4695a6c5d2dc93f78e40ac4a3925d4178be253`；
  - 例子生成的 basic.exe 2,048 B，SHA-256
    `870267672e952b92afb72599c12c72c58c1626e712edacb4d1ea5c51fc77e19d`（生成物不提交）。
- `objdump -p` 核验：`xseed.exe` 本身仅 `KERNEL32.dll` + 系统 UCRT；生成的
  basic.exe 仅 `KERNEL32.dll` 三项导入，不含 `api-ms-win-crt`/`python`/`libgcc`。

## 边界与未来

- Aster 的目标是“完全独立化 X Studio 和 X 语言”；本轮只证明独立编译的最小种子可工作。
  完整语言（控制流、函数/递归、字符串变量、库/模块等）、足够编译 X Studio 源码、
  让 X Studio 自身运行不借 CPython/Tk、以及原生 C/Python 打开/编译前端仍未完成。
- X Studio 当前仍是早期版本，是可执行程序，没有数字证书；xseed 也是实验可执行程序，
  无签名，未做恶意输入安全审计。用户应只编译可信源码，不因本实验关闭安全防护。
- 尚未做种子自举／X 重写、G4 验收、完整 C11/Python 兼容或统一 ABI；不称“全部换血”。
- 后续若继续：优先为种子补齐可承载 Studio 所需的语言子集并以回归矩阵验证，再讨论
  跨平台/重写自举；在完成前保持 `xseed` 单独实验入口，不冒充独立化验收通过。

证据索引：`docs/evidence/xseed-0.1.0-独立原生编译种子首片-2026-12-22.md/.json`；使用说明：`seed/README.md`。
