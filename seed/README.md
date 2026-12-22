# xseed 0.1.0 · 独立原生 X 编译种子（首个垂直切片）

`xseed.c` 是 **DSH Agent 的独立种子实验**，不是现行 `xlang` 的替代品，也不是
X Studio 已经完全独立化的验收。它由 C 写成并在构建期借本机 GCC 16.2.0 编译成
Windows x64 的 `xseed.exe`；编译 X 源码及运行产物时不再调用 Python、GCC、汇编器、
链接器或其他编译器，也不依赖 X Studio。

这是早期实验，编译器及生成物是 Windows 可执行程序，没有数字证书。它不是完整 X，
不是自举成功，不是 X 标准库，也不是 C/Python 兼容实现。

## 已实现的可运行子集

- 源码：UTF-8（可带 BOM），支持 CRLF/LF、`##` 单行注释、可选 `#xiflook<...>` 模式头。
  模式头在这里只被忽略，不加载库；不支持块注释与无头专属语义。
- 语句：顶层整数变量赋值 `name = expression`；`printif(expression)` 打印整数并追加 LF；
  `printif("literal")` 打印 UTF-8 字符串字面量并追加 LF。也接受单引号字符串和反斜杠转义。
- 表达式：有界整数变量/字面量、括号、一元负号、`+ - * / %`、通常优先级。
  不支持比较、布尔、字符串变量、字符串拼接、`str()`、`dif`、条件、循环、函数调用、
  浮点、`loint`、输入、文件、模块、库或 C/Python 源码。
- 数值：每个中间结果和赋值值必须在闭区间 `[-2^32, +2^32]`；加减乘溢出、
  除零和取模零经检查后写 stderr 的诊断并退出 4。除法、取模向零截断。
  这个种子没有 `loint`，与完整 `xlang` 的数值覆盖不同。

## 使用

```powershell
# 用仓内示例；产物放在被 Git 忽略的 .tmp 下
& .\dist\xseed-0.1.0-slice-win64.exe build .\examples\xseed-basic.x -o .\.tmp\xseed-demo.exe
& .\.tmp\xseed-demo.exe
# 42
# hello from xseed
# 24
```

从源码重建种子（构建机既有 GCC；这不是 X 产物编译时依赖）：

```powershell
$env:PATH = 'D:\Dev\C-MSYS\ucrt64\bin;' + $env:PATH
& gcc.exe -std=c11 -O2 -Wall -Wextra -Werror .\seed\xseed.c -o .\dist\xseed-0.1.0-slice-win64.exe
```

`xseed.exe` 本身是 C 种子 + 系统 UCRT 导入；它生成的 PE32+ 只导入 `KERNEL32.dll`
（`GetStdHandle`、`WriteFile`、`ExitProcess`），自带机器码输出与诊断，不嵌入
CPython、不使用 C/C++ CRT，也不携带 MinGW 运行时 DLL。

## 证据与边界

- 回归：`tests/test_xseed.py` 8 条，覆盖优先级/截断、UTF-8 与转义、精确边界、
  运行期溢出/除零、导入表、拒绝非法输入、CRLF/注释。
- 运行：`D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_xseed -v`
  → 8/8 OK。
- ADR：`docs/decisions/0038-独立原生xseed编译种子首片.md`；
  证据：`docs/evidence/xseed-0.1.0-独立原生编译种子首片-2026-12-22.md`。
- 后续仍需：X Studio 自身脱离 CPython/Tk、由独立编译器覆盖 Studio 所需的完整 X 子集、
  原生打开/编译 C 与 Python；这些在本切片中均未完成，不能把 `xseed` 称为完整独立化。
- 这是供研究和验证的实验种子，尚未做面向恶意输入的编译器安全审计；不要拿它编译不可信源码。

第一署名（理论开发者 / 项目发起人）：Aster-ded（Aster）。第二署名（代码开发支持）：DSH Agent。
