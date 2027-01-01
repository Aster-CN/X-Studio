# ADR-0077：`xdif.xh` 四个纯 X `dif` 函数逐函数入语言字典

## 背景

按 Aster m27298 的“其余关键字、头文件、函数后续逐步闭环入字典”要求，ADR-0076 已校正 `program`、`variables`、`str` 的现势文字。`xdif.xh` 已有整库 READY 条目，但其中四个已实现、默认原生后端实测通过的函数还没有各自的检索页；直接搜索函数名只能命中整库条目。整库说明不能替代逐函数的签名、边界和可运行示例。

## 决定

在 `xlang/dictionary.py` 新增四个 READY 条目，类别均为 `X 源库函数`，不计入 `astdio.xh` 导出，不新增编译器功能：

| 键 | 签名 | 已登记契约 |
|---|---|---|
| `x_abs` | `x_abs(n: int) -> int` | `n < 0` 返回 `-n`，否则返回 `n`；有界 int 闭区间最小值的绝对值仍合法 |
| `x_gcd` | `x_gcd(a: int, b: int) -> int` | 两参数先取非负，再以 X 的 `while`/`%` 求欧几里得 GCD；`x_gcd(0, 0)` 返回 `0` |
| `x_repeat` | `x_repeat(text: str, count: int) -> str` | 用 X 的 `while` 和字符串拼接重复 `count` 次；`count <= 0` 返回空串 |
| `x_clamp` | `x_clamp(value: int, low: int, high: int) -> int` | 按源码顺序先判 `value < low` 返回 `low`，再判 `value > high` 返回 `high`，否则返回 `value`；不校验 `low <= high`，不修改实参变量 |

四个函数仍来自 `lib/xdif.xh`，调用者必须显式写 `#xiflook<xdif.xh>`；它们经现有 X 前端、静态检查、IR 与默认原生 x64 后端编进程序，是纯 X `dif`，不是宿主数学库/内建/C 或 Python ABI，也不是 `astdio.xh` 导出。本轮只把已确认的行为登记到字典，不修改 `lib/xdif.xh` 的语义。

字典条目遵守以下边界：

1. `x_clamp` 的“上下界”按源码检查顺序说明；`low > high` 时不是常见 clamp 的交换/校验语义，不允许按其他语言直觉补写。
2. `x_repeat` 的负数/零计数和空串行为按现实现登记；极大计数的内存与时间成本、空结果的 LF 表现明确说明。
3. `x_abs`/`x_gcd` 的闭区间端点经取负后仍合法，默认原生编译实跑确认；不把 `int` 扩为无界整数。
4. 不把四个函数加入 `astdio.xh` 导出表，不修改关键字、语法、前端、IR、native、cpp、运行时或版本；不宣称 `xalg.xh` 的 13 个函数已逐函数入典，也不宣称其余所有关键字/头文件/函数已入典。

## 验证

- 新增 `tests/test_dictionary_xdif_functions.py` 5 条：四条目状态/搜索、四个可运行示例真实 native 输出、`x_abs`/`x_gcd` 闭区间端点与负参数、`x_repeat` 的零/负数/空串/中文、`x_clamp` 不修改变量及反向边界按源码顺序。
- 同步 `tests/test_dictionary.py`、`tests/test_dictionary_ruturn.py` 的字典总数/状态期望。
- 定向（新文件 + 现有 dictionary/current-state/ruturn）`Ran 29 tests in 11.323s / OK`；全量 `Ran 561 tests in 390.688s / OK (skipped=1)`，即 560 通过、1 既有符号链接权限 skip、0 失败/错误。
- 真实 Tk 字典搜索四个函数：READY 计数 40、REFERENCE 3、总 43；截图在 `docs/evidence/assets/dictionary-x_abs.png`、`dictionary-x_gcd.png`、`dictionary-x_repeat.png`、`dictionary-x_clamp.png`。

## 影响与边界

- 版本仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`；旧标签、旧 dist、`xseed 0.3.0` WIP 未动，未重新打包。
- 编译器种子/Tk 界面仍借 CPython/Tk，随包标准库仍借 CPython；默认 X 生成仍走 native-x64。不称完全独立、G4、自举或完整原始库。
- 这是字典内容增量；仅改字典、测试、文档/截图，保留早期版本、可执行程序、没有数字证书的告知。
- 只写 `D:\office\X`，无下载/安装新依赖/付费云端调用。完整证据见 `docs/evidence/X-v0.1.1-M-0.1.1-xdif四函数逐函数入语言字典-2027-01-01.md/.json`。
