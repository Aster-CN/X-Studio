# ADR-0046：默认原生接通 `float` / `floats` / `dabou`，同步 `astdio.xh` 实测可用性

- 日期：2026-12-22
- 依据：Aster m17072 的原始库实核任务；Aster 已确认的 X-0.1.3 浮点边界与格式；ADR-0042 审计结论
- 执行：DSH Agent；第一署名理论开发者仍为 Aster-ded（Aster）
- 状态：**默认 `native-x64` 新增三个已实跑通的基础数值类型。默认原生与显式 `cpp` 均实测通过 15 项，`cpp_backend_only` 清零；仍有 7 项未实装，仍不能宣称基础完整原始库属实或可立即全面三语言独立化。**

## 背景与范围

ADR-0042 审计发现 `lib/astdio.xh` 的 `exports` 与默认原生实测不一致；ADR-0043 接通 `loint`，ADR-0044/0045 接通并补全 `scunif`/`ifinput` 后，剩余“两后端均可用”的明确缺口是 `float`、`floats`、`dabou` 仅有显式 `cpp` 对照。本轮只在已有语言定义与现有默认 `NativeBackend` 内补齐，不新增关键字、语法代、软件版本或 IR 格式，不发布新包/标签。

## 实现

- `xlang/backends/native.py`：复用同一 IR 与类型检查，把 `float/floats/dabou` 分别降为 x64 SSE 标量 `float32`/`float64`、`double`；复用 ALU 栈值槽保存位模式，补齐浮点算术、未带符号算术/比较、显式数值转换、`str`/`printif` 格式化及有符号零。全部由自有机器码编码和运行时完成；没有 C++ 运行时、`libgcc`、CRT 或 CPython 调用。
- 运行期按已确认闭区间 `[-2**32, +2**32]` 检查加减乘、除零与结果；失败走自有诊断，`XRT04`、exit4，保留已经 flush 的前缀输出。`float`/`floats`/`dabou` 之间按定义转换；`int`/`loint` 转换向零截断，反向范围检查。
- 字符串化按既有 `cpp` 参考的两位小数规则实现；修复调试中发现的浮点转整二次取负、负数符号/比较、间接移位数与栈对齐问题，保留测试全绿与差异对照。`native_asm.py` 只补充 SSE/转换相关编码能力，无新外部符号/工具链。
- `dif` 的标量返回、局部变量、递归与函数参数纳入 SSR 槽保存；数组/指针/闭包/通用SIMD没有引入，`loint`/`int` 已确认的边界不作为新的语言扩容。

## 清单、字典与审计同步

- `lib/astdio.xh` 仍为 `partial` 的 JSON 描述符，不是二进制库。`exports` 与 `cpp_backend_exports` 均 15 项：`printif/scunif/ifinput/str/dif/if/ifs/elif/else/while/int/loint/float/floats/dabou`；`declared_only` 仍 7 项：`andifs/for/list/afts/ifos/rootos/rtos`。不把 `uibox` 或未实现名称计入导出。
- `xlang/dictionary.py` 清除“浮点仅显式 cpp / 默认 native 不支持”的旧状态，保留诚实限制：三位浮点标量才有界检查，非整套 IEEE 特殊值/字符串解析；字典 READY 仍共 21 条。涉及数值/比较/转换/函数参数与返回的旧条目同步。
- `tests/test_native_float.py` 新增 8 条：各宽度算术/格式化/负号、两位小数舍入对照、显式转换、混合类型比较双向矩阵、±2^32 端点、溢出/除零/转换失败诊断、带浮点参数局部递归与返回值、mock 禁止宿主进程后仍可构建。
- `tests/test_native_backend.py` 的 unsupported 反例不再拿 `float` 当默认拒绝样本，改为确实不支持的 `%` 浮点 IR 形态并断言 `XNAT9001`、不产生产物、不偷偷回退；审计/字典/多语言测试期望同步。

## 验收摘要

- 新增 `tests/test_native_float.py` **8/8**；定向 `tests.test_native_backend tests.test_native_float tests.test_native_input` **20/20**；审计/字典/浮点 **25/25**；多语言 **14/14**。
- 全量 `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`：**`Ran 415 tests in 164.720s / OK (skipped=1)`**，即 414 通过、1 条既有符号链接权限 skip、0 失败/错误，exit0。日志 `.tmp/native-float-full.log` SHA-256 `8453248a55533421eb7a17403eb8aab771b27e3661e55466dacabe5afe19e7d6`；此前基线 407 条保留为历史。
- `tools/audit_astdio.py --workdir .tmp/astdio-audit-float --json .tmp/astdio-audit-float.json` exit0。最终副本 `docs/evidence/astdio-audit-native-float-2026-12-22.json`：`manifest_check.passed=true`、`mismatches=[]`；`native_verified` **15**、`cpp_backend_only` **[]**、`not_implemented` **7**。每个已列表面均有默认原生和 `cpp` 的真实子进程输出对照。
- 独立 CLI 验证：`python -B -X utf8 -m xlang build examples\x_v013_initial_stdlib.x -o .tmp\native-float-standard.exe` exit0，默认 `native-x64`，PE 11264 B SHA-256 `f16c07d3d83e0793091664280d1c751fe9b2a40beac718c6edcfcf935d3346fa`；实跑 exit0，stdout 与显式 `cpp` 对照逐行一致（含 `3.00`、`3.75`）。

## 边界与结论

- 默认原生浮点已补齐是**本轮真实闭合的局部缺口**；`andifs/for/list/afts/ifos/rootos/rtos` 七项仍未实装，`astdio.xh` 仍是部分实验描述符，不能宣布完整原始库属实或立即全面三语言独立化。
- 仅写 `D:\office\X`，无新下载、安装、第三方包、付费 API、后台常驻；不改 AsterAI/不写对方账本。软件仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`，旧标签/旧包不动；未提交的 `xseed 0.3.0` 四文件 WIP 原样保留且不暂存。编译器种子/GUI 仍借 CPython/Tk，显式 `cpp` 对照仍借宿主 C++ 工具链，C/Python 兼容仍有借用回退；不称 G4/自举完成。
- 早期版本、可执行程序、没有数字证书的告知保持显著。存储快照与提交推送回执见本轮证据 MD/JSON 及历史册。
