# ADR-0042：`astdio.xh` 实装审计与默认原生可用性更正

- 日期：2026-12-22
- 发起：Aster（m17072）要求“检查 astdio.xh 已实装的附属关键字与函数，确保基础完整原始库属实”
- 执行：DSH Agent；第一署名理论开发者仍为 Aster-ded（Aster）
- 状态：**审计完成；可用性声明已收紧；完整原始库仍未完成**

> 后继更新（2026-12-22）：[ADR-0043](0043-loint默认原生接通与astdio可用性同步.md) 已将 `loint` 接通默认 native-x64 并重新实测，默认原生已测由 9 项增至 10 项；本页“9 项/仅显式 cpp 含 loint”的记录是当时审计历史，不再代表最新可用性。其余 `float/floats/dabou` 仅显式 cpp、9 项未实装等仍有效。

## 背景

`lib/astdio.xh` 是 X-0.1.3 的 JSON 基本库描述符，不是可执行库。其 `exports` 曾把
`loint/float/floats/dabou` 与默认原生已实测的 `int/str/ifs/dif/...` 放在同一列表中；
然而默认 X/ X Studio 走 `native-x64`，只有显式 `--backend cpp` 才能运行前四类数值。
若把描述符中的 `exports` 当作“默认原生都可用”，会夸大当前能力，更不能据此声称“基础完整原始库属实”。

## 审计方法

新增 `tools/astdio_audit.py`：对每个用例先经实际 `Compiler.frontend` 检查，再分别以
全新的 `NativeBackend` 和 `CppBackend` 构建并运行，要求退出码 0、stdout 完全匹配且 stderr 为空。
前端接受不等于某后端可用；显式 cpp 成功不计入默认 native 成功。
同时直接探测四个“仅 cpp”数值类型、旧式求和 `dif`、`-> str` 的 `dif`，并让词典 READY 示例实际走默认原生。

## 实测矩阵（语法代 X-0.1.3；软件仍是 X v0.1.1 Beta）

| 默认 `native-x64` 已实测 | 仅显式 `cpp` 诊断后端已实测 | 两种后端均未实装 |
|---|---|---|
| `printif`、`str`、`dif`（含旧求和体与本轮实测的 `-> str`）、`if`、`ifs`、`elif`、`else`、`while`、`int` | `loint`、`float`、`floats`、`dabou` | `scunif`、`ifinput`、`andifs`、`for`、`list`、`afts`、`ifos`、`rootos`、`rtos` |

- 默认原生 9 项可在支持子集内实际生成并运行；4 个数值类型在前端被接受，但默认原生构建明确报 `XNAT9001`，无产物、无静默回退。
- `scunif/ifinput` 已登记输入语义，`for/break/continue`、`list` 等已有定义答复，但这些是定义，不是实装证明。
- `ifos/rootos/rtos` 属未来内核库线索，不列入本轮 `astdio` 可执行验收；`afts` 仅登记、本版不实装。
- 额外登记但未纳入此 22 名称清单的 `true/false`、`&&`、`^//`，本次没有把它们当作已完成的默认原生函数/关键字；不扩大本轮实现表面。
- `uibox` 是实验原型内建，不属于 `astdio` 导出，不计入上表。

## 决策与修改

1. 将 `lib/astdio.xh` 的 `exports` 收窄为默认 native 已实测的 **9 项**；新增 `cpp_backend_exports` 记录 **4 项仅显式 cpp**；`declared_only` 为 **9 项未实装**（含 `rtos`）。`note` 明说描述符不是原生二进制、不是完整标准库。
2. `xlang/basiclib.py` 的装载类型增加并读取 `cpp_backend_exports`，不改变库解析/默认 `astdio.xh` 行为。
3. `xlang/dictionary.py` 纠正 `int`、`str`、`ifs`、`dif`、`printif`、`str(...)` 与限制说明：默认原生只承诺已实测面，`loint/浮点` 标注仅显式 cpp、X Studio 默认报 `XNAT9001`；`astdio.xh` 条目标题改为实验性基本库描述符，不再看似完整库。
4. 新增 `tests/test_astdio_audit.py` 与 `tools/astdio_audit.py`；更新 `tests/test_dictionary.py`、`tests/test_multilang.py` 的陈旧标题/“实验性实装”断言。实际后端未加新功能，仅纠正声明和加可重跑证据。
5. 版本仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`，旧标签不动；之前的 xseed 0.3.0 工作区阶段成果原样保留，不是本轮发布物。

## 验收与结论

- `tools/audit_astdio.py` 现场生成 26 个用例结果，`manifest_check.passed=true`、失配为空；证据 JSON `docs/evidence/astdio.xh-实装审计-2026-12-22.json`。
- 定向 `test_astdio_audit + test_dictionary + test_multilang`：30 条全过。
- 全量：`Ran 395 tests in 118.507s / OK (skipped=1)`；394 通过、0 失败/错误，唯一 skip 为既有符号链接权限测试。
- **结论：不能称“基础完整原始库属实”或“已经可以立即三语言全面独立化”。** 真实状态是 9 项默认原生可用、4 项仅 cpp、9 项未实装，而且库本身仍是描述符而非独立可链接的二进制标准库；完成度远未达到先补全定义/实现再共同换血的入口条件。本轮只是把声明纠正为可复现实测事实，没有新增库实现、外部依赖、下载或付费 API；无可信本轮独立账单读数，不虚报费用。

## 后继

- 先在默认 native 后端补齐尚未接通的已定义基本函数/关键字并逐项验收，尤其是 `for`、`list`、`scunif/ifinput`；`andifs/afts` 等按定义状态与权限边界处理，`ifos/rootos/rtos` 不越过内核库专项。
- 所有“实装/可用”只能来自实际默认原生运行证据；显式 cpp 对照和实验 `uibox` 不得混入基础库完成计数。
- 之后才按 ADR-0041 由 X、C、Python 协作推进 X Studio 独立化；保留早期版本/可执行程序/没有数字证书的告知。
