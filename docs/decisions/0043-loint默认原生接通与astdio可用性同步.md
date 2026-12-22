# ADR-0043：`loint` 接通默认原生与 `astdio.xh` 可用性同步

- 日期：2026-12-22
- 依据：Aster m17072 要求逐项检查 `astdio.xh` 已实装的关键字/函数，确保基础原始库的声明属实，为三语言协作独立化准备条件；本轮继续该审计的缺口修复
- 执行：DSH Agent；第一署名理论开发者仍为 Aster-ded（Aster）
- 状态：**`loint` 已接通默认 native-x64 并通过实测；描述符/字典已同步。基础原始库仍不完整，不能称“完整原始库属实”**

## 背景与范围

ADR-0042 的现场审计发现：`astdio.xh` 的 `exports` 曾把 `loint` 与 `float/floats/dabou` 一并只留给显式 `cpp` 后端，默认 X/Studio 的 native-x64 实际对 `loint` 报 `XNAT9001`。这不是基础库应已有的缺口。本轮先补齐已经被前端、IR、语法代 X-0.1.3 接受的 `loint`，让默认 X Studio 不需要 C++ 后端即可处理这一已定义类型；不扩展到未接通的浮点，也不扩语法、不改软件/语法/IR 版本。

## 实现口径（X-0.1.3，默认 `native-x64`）

- `loint` 为闭区间 `[-2^64, +2^64]` 的有符号有界整数；由 `NativeBackend` 直接编码 x86-64/写 PE，运行时使用自有有符号 128 位域（不用宿主大整数库、不调用 C/Python 编译器）。
- 已接通：显式 `loint(...)` 转换、同型 `+ - * / %`、一元负号、`== != < <= > >=` 比较（包含合法混合 `int/loint` 双向比较）、带类型注解的 `dif` 参数/返回值/直接递归、局部变量、`printif`、`str(loint)`、有界 `int(loint)` 缩窄。
- 边界严格检查：闭区间端点可表示；`-MIN=MAX`、`-MAX=MIN`、`MAX*-1=MIN`、`MIN*-1=MAX` 合法；商/余向零截断。`+ - *` 溢出、除零/取模零、缩窄超 int 范围走明确运行期错误与非零退出，不静默回绕。混合 `int/loint` 算术仍拒绝，须显式转换；不隐式提升。
- 实现细节：`xlang/backends/native.py` 的 `loint` 栈槽/比较/真假与 helper 输出路径修正；带 prologue 的溢出路径先恢复栈再进入 `rt_die`，保证 Win64 ABI 的 16 字节栈对齐；`str(-x)` 的负数符号字节只写一次。`native_asm.py` 配套编码。
- 不复用 C++/CRT/宿主运行时。当前 `loint` 值与文本缓冲使用编译产物内 arena，不逐次回收；大量临时值/深递归可能耗尽并报 `XNAT01`。这是当前首片的内存边界，不称完整标准库或生产级运行时。

## 描述符、字典与声明同步

- `lib/astdio.xh` 的 `exports` 增列 `loint`，即默认原生已实测 **10 项**：`printif/str/dif/if/ifs/elif/else/while/int/loint`。`cpp_backend_exports` 保留 13 项，其中比 native 多出的仅 `float/floats/dabou`（仍只在显式 cpp 诊断后端通过）。`declared_only` 仍 9 项：`scunif/ifinput/andifs/for/list/afts/ifos/rootos/rtos`。`uibox` 仍为 DSH 原型内建，不列入 `astdio` 导出。
- `xlang/dictionary.py` 新增 READY 条目 `loint`（共 19 条目），同步 `int/operators/ifs/dif/printif/str/str-call/limits/planned/astdio.xh` 的说明；默认原生已接通的 `loint` 与仍只在显式 cpp 的浮点明确分开。字典全部 READY 示例由测试用真实默认原生运行。
- `tools/audit_astdio.py` 复核 `manifest_check.passed=true`、失配为空；`observed.native_verified` 为 10 项、`cpp_backend_only` 为 3 项浮点、`frontend_only=[]`、`not_implemented` 仍 9 项。
- 版本仍 `X v0.1.1 Beta` / 语法代 `X-0.1.3` / 兼容代 `M-0.1.1` / `xcf-ir/0.2`；旧标签不动，无新软件包/标签。未提交的 `xseed 0.3.0` 四个 WIP 文件继续保留，不混入本次提交。

## 验收

- 新增 `tests/test_native_loint.py` 6 条：算术/取余向零、最大最小/负值/边界、`str/printif/int` 转换、混合比较双向（7 个 `loint` 值 × 5 个 `int` 值 × 6 种运算符=210 个比较断言）、类型注解 `dif` 递归、溢出/除零/缩窄错误路径及无宿主调用；原生运行结果与测试手算的 Python 整数期望值一致。测试是确定性的边界矩阵，不宣称做了随机差分。
- 更新 `tests/test_native_backend.py` 的“未支持类型”仍用浮点 `float` 报 `XNAT9001`；`tests/test_astdio_audit.py` 现 4 条；`tests/test_dictionary.py`/`tests/test_multilang.py` 同步 10 项与 19 条目。
- 最终全量：`Ran 402 tests in 149.596s / OK (skipped=1)`，即 **402 条中 401 通过、1 条既有符号链接权限 skip、0 失败/错误**；日志 `.tmp/loint-full.log` SHA-256 `d5a338657958ba106a75251e2e5b421eb37ca4d93269f25eca2aa315f1ecd070`。
- 新鲜审计报告 `.tmp/astdio-audit-after-loint.json` SHA-256 `396e4021efa895a0ff119760efc6519dacb4a18d377f0b0a2e8487db187c9002`；`loint_value` 默认原生 `passed`、stdout `3\n`、exit0、stderr空、artifact 6656B。定向 `tests.test_dictionary tests.test_multilang tests.test_astdio_audit` 31 条全过（日志 `.tmp/loint-audit-targeted.log` SHA-256 `69859cb2d21acdd412f356dd1c3bbbf668cf0866962b967ddeeef6b379d0298d`）。

## 结论与后继

本轮只补齐 `loint` 这个此前“已接受但默认原生未接通”的缺口；`astdio.xh` 仍是实验性 JSON 描述符而非独立可链接原生二进制库，仍缺 9 项声明函数和 3 个浮点默认原生类型。因此**不能说基础完整原始库属实，也不能立即宣称三语言已可完全独立化**；但默认 X 的 `loint` 现已真实可运行，为后续补齐 `for/list/scunif` 等与三语言协作独立化减少了一个缺口。下一步继续按 ADR-0041 的定义先行与逐项实测推进，不把计划/描述符当实现，不把显式 cpp 对照计作默认原生。早期版本、可执行程序、没有数字证书的告知保持显著。
