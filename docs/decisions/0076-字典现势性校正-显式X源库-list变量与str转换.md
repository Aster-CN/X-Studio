# ADR-0076：字典现势性校正——显式 X 源库、`list` 变量与 `str` 转换

- 日期：2027-01-01
- 状态：已实现、回归通过并发布；回执见证据包
- 署名：Aster-ded（Aster）为理论开发者／项目发起人；DSH Agent 为代码开发支持
- 版本：不改 `X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2`，旧标签、旧 `dist`、xseed 0.3.0 WIP 不动

## 背景

延续 Aster m27298 的“其余关键字、头文件、函数逐步闭环并写入字典”，本轮不改
语言或编译器，只检查字典是否还停留在早期状态。39 条字典条目中，三条已实现
条目的现势说明落后于真实 native-x64 能力：

1. `program` 仍写“当前仅实验性实装 astdio.xh”，未说明显式 `xdif.xh`／`xalg.xh` 源库及依赖顺序；
2. `variables` 的类型说明只列 `int/loint/float/floats/double/bool/str`，漏 `list`；
3. `str` 摘要只列数值转换，漏已有 `bool`／`str`／`list` 转换，也没有列出闭集。

## 修改

仅修改 `xlang/dictionary.py` 三条文字与语法示例，条目总数仍 39（36 READY + 3 REFERENCE）。

- `program`：说明空 X 头默认 `astdio.xh`，纯 X 源库 `xdif.xh`／`xalg.xh` 必须显式写；
  `xalg.xh` 依赖 `xdif.xh`，当前须把 `xdif.xh` 写在前面。新增
  `#xiflook<xdif.xh>` 与 `#xiflook<xdif.xh, xalg.xh>` 两行语法示例，并保留
  `#include` 已禁用的说明及未注册库 `XV1013`、`#include` `XV1010`。
- `variables`：类型清单补 `list`；语法示例加
  `items = [1, "two"]`，说明列表也是变量类型并默认原生已实测。
- `str`：摘要列明当前闭集 `int/loint/float/floats/double/bool/str/list`，`str(表达式)`
  生成文本值，数值按各自类型规则格式化，布尔得到 `True/False`（直接 bool 字面量
  经 `str` 时保留字面量来源大小写，这是本轮实测边界）。

没有新增关键字、函数、AST/IR 节点、后端、运行时、导出、依赖或打包。`xdif.xh`／`xalg.xh`
仍是显式实验作者源库，不是动态库、自动 ABI 或 `astdio.xh` 导出；默认 native 受支持
X 仍直接生成 x64 PE，但 X Studio 种子／GUI 仍借 CPython/Tk。

## 验证

- 新增 `tests/test_dictionary_current_state.py` 3 条：两条程序头语法实际由默认
  `Compiler(NativeBackend())` 编译运行（`x_abs(-3)`→`3`，`x_min(7,4)`→`4`），
  `list` 变量 `append` 后 `len`→`3`，以及 `str` 的 bool/list/str/比较结果转换输出。
- 首轮定向 28 中 2 失败：测试断言把带 `←` 注释的语法行当作裸片段，实际字典数据完整；
  失败已留档，改 `any(line.startswith(...))` 后 `Ran 28 tests in 10.754s / OK`。
- 全量 `Ran 556 tests in 386.018s / OK (skipped=1)`（555 过、1 既有 skip、0 失败/错误）。
- 真实 Tk 字典截图搜索 `program`，显示显式源库与两行语法、36 READY + 3 REFERENCE。

## 边界与后续

这是文字／证据现势性修复，不表示所有关键字、头文件、函数已入典，更不等于完整
原始库、全后端等价、统一 ABI、G4、自举或完全独立 X Studio。`andifs/afts/ifos/rootos/rtos`
仍按第一手口径登记但未实现。早期版本、可执行程序、没有数字证书的告知继续保留。
后续继续逐项审计其它字典条目与实际能力，不自动冻结未定语义。
