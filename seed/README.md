# xseed 0.2.0 · 独立原生 X 编译种子（有界控制流切片）

`xseed.c` 是 **DSH Agent 的独立种子实验**，不是现行 `xlang` 的替代品，也不是
X Studio 已经完全独立化的验收。它由 C 写成，并在构建期借本机 GCC 16.2.0
编译成 Windows x64 的 `xseed.exe`；编译受支持 X 源码及运行产物时不再调用 Python、
GCC、汇编器、链接器或其他编译器。它自己读 X、检查、直接编码 x86-64 机器码并写
PE32+，没有宿主回退。自 ADR-0040 起，`xseed.exe` 也作为额外实验性原生预览界面
`xstudio_native.c` 的编译核心；该界面由 C 种子在构建期编成 Win32 窗口，**并非 X
自写 GUI，也尚不是旧完整 Tk X Studio 的替代**，运行时只覆盖本文的 0.2.0 子集。

这是早期实验，编译器及生成物是 Windows 可执行程序，没有数字证书。它不是完整 X，
不是自举成功，不是 X 标准库，也不是 C/Python 兼容实现。

## 已实现的可运行子集（0.2.0 增量）

- 源码：UTF-8（可带 BOM），支持 CRLF/LF、`##` 单行注释、可选 `#xiflook<...>` 模式头。
  模式头在这里只被忽略，不加载库；不支持块注释与 X 库语义。
- 语句：顶层整数变量赋值 `name = expression`；`printif(expression)` 打印整数并追加 LF；
  `printif("literal")` 打印 UTF-8 字符串字面量并追加 LF。也接受单引号字符串和反斜杠转义。
- 表达式：有界整数变量/字面量、括号、一元负号、`+ - * / %`、通常优先级；0.2.0 新增
  `== != < <= > >=` 关系比较，结果为布尔，只可用在条件位置。`true`/`false` 是布尔字面量，
  不接受布尔变量/算术或逻辑运算。
- 控制流（0.2.0）：`if … elif … else`、X 风 `ifs … ifs … else`（独立条件链，`elif`
  不接在 `ifs` 后）、`while 条件:` 与嵌套。块用冒号 + 换行 + 更深缩进；tab 按 4 列，
  DEDENT 必须回到已有外围缩进层级，暂不支持单行 suite、`for`、`break`、`continue`。
- 仍不支持：字符串变量/拼接、`str()`、`dif`/任何用户函数/递归、`loint`/浮点、`list`、
  输入、文件、模块、标准库、原生 GUI、C/Python 源码。
- 数值：每个中间结果和赋值值必须在闭区间 `[-2^32, +2^32]`；加减乘溢出、除零和取模零
  经检查后写 stderr 的 `XNS0` 诊断并退出 4，保留已写出的 stdout。除法、取模向零截断。
  这个种子没有 `loint`，与完整 `xlang` 的数值覆盖不同。

## 使用

```powershell
# 用仓内示例；产物放在被 Git 忽略的 .tmp 下
& .\dist\xseed-0.2.0-flow-win64.exe build .\examples\xseed-flow.x -o .\.tmp\xseed-flow-demo.exe
& .\.tmp\xseed-flow-demo.exe
# 6
# 9
# even-sum-ok
# odd-small
& .\dist\xseed-0.2.0-flow-win64.exe --version
# xseed 0.2.0
```

从源码重建种子（构建机既有 GCC；这不是 X 产物编译时依赖）：

```powershell
$env:PATH = 'D:\Dev\C-MSYS\ucrt64\bin;' + $env:PATH
& gcc.exe -std=c11 -O2 -Wall -Wextra -Werror .\seed\xseed.c -o .\dist\xseed-0.2.0-flow-win64.exe
```

`xseed.exe` 本身是 C 种子 + 系统 UCRT 导入；它生成的 PE32+ 只导入 `KERNEL32.dll`
（`GetStdHandle`、`WriteFile`、`ExitProcess`），自带机器码输出与诊断，不嵌入
CPython、不使用 C/C++ CRT，也不携带 MinGW 运行时 DLL。`xseed 0.2.0` 仅是种子实验版本，
不改变正式软件 `X v0.1.1 Beta` 等版本/旧标签。

## 证据与边界

- 回归：`tests/test_xseed.py` 13 条，覆盖原算术/输出/导入表，以及本次分支矩阵、
  `if`/`elif`/`ifs`、while 求和、循环溢出与除零、嵌套/非法缩进、非法控制流拒绝、版本/宿主标记。
- 运行：`D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_xseed -v` → 13/13 OK；
  全量最终 **383 条中 382 通过、1 条既有 skip、0 失败/错误**。
- ADR：`docs/decisions/0039-xseed-0.2.0有界控制流切片.md`；证据：
  `docs/evidence/xseed-0.2.0-独立原生控制流切片-2026-12-22.md/.json`。旧 0.1.0 包与
  首片证据保留为历史，不冒称当前读数。
- 后续仍需：X Studio 自身脱离 CPython/Tk、由独立编译器覆盖 Studio 所需的完整 X 子集、
  原生打开/编译 C 与 Python、把种子扩展为真正独立的整套工具链与自举；本切片均未完成。
- ADR-0040 的原生预览首片（`seed/xstudio_native.c`）把 xseed 0.2.0 接入了真实 Win32
  编辑/输出窗口，可对当前编辑缓冲按 F5 编译运行。它支持原有 int/比较/if/ifs/while/
  printif 子集，**仍没有**函数/dif/字符串变量/浮点/loint/list/文件/GUI库/C或Python
  支持；预览程序的界面是构建期 C 种子，不是 X 写出来的，因此不是完整 Studio 换血、
  完整语言、全部独立化或自举。证据见
  `docs/evidence/XStudio原生预览首片-2026-12-22.md/.json`，ADR-0040。
- 这是供研究和验证的实验种子，尚未做面向恶意输入的编译器安全审计；不要拿它编译不可信源码。
  用户写的 `while(true)` 可能不终止，这不等于编译错误。

第一署名（理论开发者 / 项目发起人）：Aster-ded（Aster）。第二署名（代码开发支持）：DSH Agent。
