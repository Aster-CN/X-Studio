# ADR-0047：`len(str)` 按 Unicode 码点数计数的 X-0.1.5 前瞻切片

- 日期：2026-12-22
- 依据：Aster 2026-12-22 m19232 要求按“有头仿 C 风、无头仿 python 风，以 X 语言和 X Studio 为中心”减轻推进压力并定时简报；Aster m17072 要求先实测核对 `astdio.xh` 的真实实现缺口
- 执行：DSH Agent；第一署名/理论开发者仍为 Aster-ded（Aster）
- 状态：**在默认 `native-x64` 与显式 `cpp` 对照后端接通 `len(str)` 前瞻切片。只支持一个 `str` 实参，返回 Unicode 标量值个数；`list` 与 `len(list)` 尚未实现，不能称完整 `len`、完整原始库或 X-0.1.5 已完成。**

## 背景与选择

默认原生在 ADR-0046 后已实测 15 个 `astdio.xh` 导出项；`for/list/andifs/afts/ifos/rootos/rtos` 仍未实装。`len(str)` 是定义补全中新增且门槛小、可验证的内建语义：比 `for/list` 更适合作为下一块垂直切片；它既能验证 UTF-8 码点数语义，也能覆盖编译、运行、诊断、字典、着色和双后端对照。

本轮不启动完整独立化，不实现 `list` 或 `len(list)`，不改软件版本、语法代、兼容代、IR 格式或标签。

## 语义与实现

- `len(str)` 返回 `int`，计 Unicode 标量值/码点数。空串 0；中文、emoji 与组合序列按码点数，不按 UTF-8 字节、UTF-16 码元、字素簇或显示宽度计数，不规范化。
- `xlang/sema.py` 将它作为内建语法入口，必须恰有一个实参且静态类型为 `str`；参数个数不对报 `XV3217`，参数类型不对报 `XV3218`。`parser.py` 将 `len` 纳入保留关键字，用户不能重新定义它。
- `xlang/ir.py` 新增类型化 `IRStrLen`，持有 `str` 操作数、结果类型为 `int`；JSON `kind = ir.str_len`。前端/语义不依赖任何后端。
- `xlang/backends/native.py` 直接编码 `rt_str_len`：遍历严格合法 UTF-8 的原始字节，不把 `10xxxxxx` continuation 字节计数，每个标量起始字节加一；不调用 CPython/C 运行时/宿主库。
- `xlang/backends/cpp.py` 增加仅供显式诊断对照的 `xrt_str_len` 等价实现；默认 native 不需要 g++/GCC。
- `xlang/dictionary.py` 新增 READY `len` 条目（22 条，21 READY + 1 REFERENCE），并为 `X-0.1.5` 前瞻标注限制；`xlang/gui.py` 增加 `len` 着色，`xlang/multilang.py` 的 X 词表加入 `len`。
- `examples/x_v015_len_str.x` 给出可由默认 CLI 直接构建/运行的前瞻示例。

## 验收摘要

- 新增 `tests/test_str_len.py` 5 条：native/cpp 对空串、ASCII、中文、é、组合字符 `e\u0301`、emoji、拼接、`str(4294967296)`、`str(dabou(1.25))`、`scunif()` 动态输入双后端输出相同；headless 同语义；mock 禁止宿主工具后 native 仍可构建运行；类型化 IR 断言；`len()`/两参及非 str 错误码断言。
- 更新 `tests/test_dictionary.py` 的 READY 集合与条目数断言。定向 `tests.test_str_len tests.test_dictionary` 18/18 通过；含 `tests.test_multilang tests.test_native_backend` 的定向 39/39 通过。
- 全量 `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`：**`Ran 420 tests in 165.246s / OK (skipped=1)`**，419 通过、1 条既有符号链接权限 skip、0 失败/错误；日志 `.tmp/len-str-full.log` SHA-256 `3926a9b1af22548bacbe5ef1d7b611d17efb11d041fc9cb64758b0eae48e2a83`。
- `tools/audit_astdio.py` exit0；manifest 仍一致：native_verified 15、cpp_backend_only=[]、not_implemented 7；该审计没有把 `len(str)` 混入 `astdio.xh` 的导出计数（它是语言内建前瞻切片，不是 `astdio.xh` 清单新增导出）。
- 默认 native CLI 构建 `examples/x_v015_len_str.x` 实跑 exit0，输出 `0\n2\n3\n2\n3\n10\n`；PE 10752 B，SHA-256 `f20ca9e016aacb64528cad264b180351cba8af8eb47872e34cc069708baefaa4`。`cpp` 对照仅用于回归，不是 X 默认生成路径。

## 边界与未完成

- `len(str)` 的局部缺口关闭，不代表 `len(list)`、`list`、`for`、`andifs`、`afts`、`ifos`、`rootos`、`rtos` 已实现；不宣布基础原始库已完整属实，不立即启动全面三语言独立化。
- 默认原生 X 用户程序的 `len(str)` 路径无 G++/GCC/CPython 生成或运行调用；编译器种子与 X Studio UI 仍借 CPython/Tk，普通 C/Python native 兼容仍为限域首片，显式 `cpp`/借用回退边界不变。
- 仅写 `D:\office\X`；无下载/安装/新第三方包/付费 API/后台常驻；保留未暂存 `xseed 0.3.0` 四文件 WIP，不将其混入本轮实现提交。
- 早期版本、可执行程序、没有数字证书的显著告知继续保留。额度以用户侧实际账单为准；无独立可信读数时不虚报金额或余额。
