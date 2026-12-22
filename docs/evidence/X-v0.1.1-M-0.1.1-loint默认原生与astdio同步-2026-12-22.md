# X v0.1.1 Beta / M-0.1.1：`loint` 默认原生接通与 `astdio.xh` 可用性同步

- 日期：2026-12-22
- 触发：Aster m17072；承接 [astdio.xh 实装审计](astdio.xh-实装审计-2026-12-22.md)（ADR-0042）中发现的 `loint` 缺口
- 决策：[ADR-0043](../decisions/0043-loint默认原生接通与astdio可用性同步.md)
- 范围：默认 `native-x64` 的 **`loint` 补齐 + 声明/字典/回归同步**；不动语法/软件版本/IR/旧标签；不新增软件包；保留未提交的 `xseed 0.3.0` WIP 四文件

**告知：这是早期版本，X Studio 与生成程序是可执行程序，我们没有数字证书。** 本轮完成一个已定义类型的默认原生缺口，**不是完整原始库、完整语言、全部去宿主、G4 或自举完成**。

## 1. 审计起点与实现结果

ADR-0042 的初轮审计：默认 native 通过9项，`loint` 只经显式 cpp 诊断后端通过，默认 native 报 `XNAT9001` 且无产物；描述符曾把此类未默认接通项混在 exports 中。本轮修改 `xlang/backends/native.py`、`native_asm.py`，让默认原生支持已由前端/类型系统接受的 `loint`：

- 闭区间 `[-2^64,+2^64]`；显式 `loint(...)`、同型算术 `+ - * / %`/一元负号/比较；`int/loint` 双向比较；显式 `int(loint)` 缩窄；`str(loint)`、`printif(loint)`；带注解 `dif` 参数/返回/递归。
- 商/余向零截断，检查溢出/除零/取模零/缩窄越界，走明确 `XRT04` 类错误和非零退出，不静默回绕。`-MIN=MAX`、`-MAX=MIN`、`MAX*-1=MIN`、`MIN*-1=MAX` 合法；混合 `int/loint` 算术仍须显式转换。
- 自有 x86-64 编码/PE 写出与运行期检查继续由 `NativeBackend` 完成；没有把 `loint` 回退到 `cpp` 或宿主解释器。`str(-x)` 负号只写一次；溢出路径在 prologue 后恢复栈对齐再进 `rt_die`。
- **当前内存边界：** `loint` 值与十进制文本使用产物内 arena，不逐次回收；深递归或大量临时值可能报 `XNAT01`。不称生产级运行时/完整标准库。

## 2. 声明与字典同步

| 项目 | 结果 |
|---|---|
| `lib/astdio.xh` `exports` | native 实测 **10**：`printif,str,dif,if,ifs,elif,else,while,int,loint` |
| `cpp_backend_exports` | 仍 **13**，仅多 `float/floats/dabou`；默认 native 对它们诚实 `XNAT9001` |
| `declared_only` | 仍 **9**：`scunif,ifinput,andifs,for,list,afts,ifos,rootos,rtos` |
| `xlang/dictionary.py` | 新增 READY `loint`，共 **19** 条；同步数值说明/示例与实验性库说明 |
| `uibox` | 仍 DSH 原型内建，不列入 `astdio` 导出 |

`lib/astdio.xh` 仍是实验性 JSON 描述符，不提供可独立链接的库二进制；其余9项未实装、3个浮点只在显式 cpp 诊断后端。**完整原始库仍不属实，不能进入无条件的“三语言已完全独立化”声明。**

## 3. 实测与回归

- 新增 `tests/test_native_loint.py` 6条：算术/取余向零、端点/负值/类型转换、字符串与输出、int/loint 双向比较、递归函数、溢出/除零/缩窄报错并断言无宿主调用。混合比较矩阵为 7 个 `loint` 值 × 5 个 `int` 值 × 6 种运算符 = **210** 个断言；另含大端点/商余/递归/9 个运行期错误子例，期望值由测试按 Python 整数运算手算，属确定性边界矩阵，不是随机差分。
- 更新 `tests/test_native_backend.py`：不支持类型探针继续用 `float` 而非已接通的 `loint`；`tests/test_dictionary.py`、`tests/test_multilang.py`、`tests/test_astdio_audit.py` 同步计数/集合/限制；审计工具新增 `loint` 项。
- 定向：`tests.test_native_loint tests.test_native_backend tests.test_xlang_v013` 21条全过（日志 `.tmp/loint-native-targeted.log`，7,690 B，SHA-256 `4bf17e10439922e2954bada5f0adae63dfd7cb5ce6aa118d637de2ae4288d1a7`）；`tests.test_dictionary tests.test_multilang tests.test_astdio_audit` 31条全过（`.tmp/loint-audit-targeted.log`，SHA-256 `69859cb2d21acdd412f356dd1c3bbbf668cf0866962b967ddeeef6b379d0298d`）。
- 全量：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`（workdir `D:\office\X`，`PYTHONUTF8=1`）→ **`Ran 402 tests in 149.596s / OK (skipped=1)`**，即 **401 通过 / 1既有符号链接权限 skip / 0失败错误**。日志 `.tmp/loint-full.log`，SHA-256 `d5a338657958ba106a75251e2e5b421eb37ca4d93269f25eca2aa315f1ecd070`。
- 新鲜审计：`tools/audit_astdio.py --workdir .tmp/astdio-audit-after-loint --json .tmp/astdio-audit-after-loint.json` exit0；`observed.native_verified` 10项、`cpp_backend_only` 3项 `float/floats/dabou`、`not_implemented` 9项；`manifest_check.passed=true`、`mismatches=[]`。其中 `loint_value` 默认 native：`passed=true`、exit0、stdout `3\n`、stderr空、产物 **6656 B**（SHA-256 `5597dcfb7e9808280e9a48de725854c1b0ed2483111ead3487277493301448d5`）。26个审计用例可重跑；JSON SHA-256 `396e4021efa895a0ff119760efc6519dacb4a18d377f0b0a2e8487db187c9002`，17715 B，随附于本证据旁同名 `.json`。

## 4. 结论与下一步

`loint` 已从“只在显式 cpp 对照”变为默认 X 原生真实可运行，并从字典/描述符的准确声明中得到支持。当前准确矩阵是 **native 10 / cpp-only3 / 未实现9**。三语言协作独立化的前置基础仍未完整，不立即宣布可全面独立化；下一步继续按 ADR-0041 逐项处理 `for/list/scunif` 等已登记缺口并逐项实测，不把定义、字典 READY 或描述符计数当作完整库实现。`xseed 0.3.0` WIP 原样保留，不混入本轮提交；无新标签/新包。早期版本、可执行程序、没有数字证书的告知保持显著。

## 5. 提交、推送与收尾

- 实现/测试/证据/文档提交：`1e5e30e7341939847f424797257a719789ae3000`（19 文件，+1729/−71），已推 GitHub `origin` 与 Gitee `gitee` 的 `main`；两端 `git ls-remote refs/heads/main` 均为同 SHA。旧标签 `v0.1.0-beta`（peel `bffa87cccad367939f233cbca9ddc54b4ac45766`）与 `v0.1.1-beta`（peel `b8616d83ea6a77994795ffa1157fe3d915c7b1df`）未移动、无新标签/新包；两端标签复核一致。未提交 xseed0.3.0 四文件仍为未暂存 WIP。
- 推送后收尾快照：`.tmp/loint-closing-xdisk.json`，`checked_at=2026-12-22T17:41:23+08:00`，X used **961,729,823 B**、D free **184,275,968,000 B**、headroom **76,901,785,600 B**；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、reasons/warnings 空；在 50GB 基线、100GiB 底线内。仅本仓源码/测试/文档/Git 对象，无下载/安装/付费 API/后台常驻，不改 AsterAI。授权账单无独立可信本轮读数，不虚报实际花费/余额。
