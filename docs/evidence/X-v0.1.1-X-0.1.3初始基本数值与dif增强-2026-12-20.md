# X-0.1.3 初始基本数值、条件族与 `dif` 增强 · 更正验收证据

日期：2026-12-20；软件仍 `X v0.1.1 Beta`，执行语法代 `X-0.1.3`、兼容代 `M-0.1.0`。

## 第一手指示与更正

Aster 的 14:38 指示要求继续增强 `dif`（可借鉴 Python 风）、实装 `int`/`float`/`loint`/`dabou`（按笔误授权更正 `flout`/`debuo` 拼写）、初代基本标准库完整化、更新条件族并指定语法代 0.1.3。初版曾按 `int`/`float`/`floats`/`dabou` ±2^4、`loint` ±2^8 落地；同日 15:06 Aster 更正：

> ifs……else语句已自带包含elif，因写法为ifs……ifs……else，数值极限还是太小，更换为2的32次方和2的64次方

**最终口径（覆盖上面的旧数值/分支表述）：** `int`、`float`、`floats`、`dabou` 闭区间 ±2^32；`loint` 闭区间 ±2^64。`if……elif……else` 的 `elif` 只接到 `if` 链；X 风多分支写作重复 `ifs`：`ifs……ifs……else`，并支持 `if/else`、单独 `if`、`ifs…else`。详见 [ADR-0029](../decisions/0029-X-0.1.3初始基本数值与dif增强.md)。

本轮为实验初始基本子集，不冒称完整标准库、完整浮点规范、自有后端换血或 G4。`float`/`floats` 为单精度风舍入/范围实现，`dabou` 为双精度风范围实现；名称、范围、精度相等不等于完整 IEEE 754。

## 代码与 UI 落地

- 自有前端/IR：`xlang/ir.py`、`parser.py`、`sema.py`、`backends/cpp.py` 等把数值类型改为新闭区间；整型加减乘除/取模、负号、字面量解析、显式转换、返回值边界均检查。运行期错误优先报告 `int` 溢出码 `XRT01` 并提示改用 `loint`，其余数值越界或除零等为 `XRT04`。
- 修复了更正验证时发现的真实负数浮点 bug：`-4294967296` 这类负字面量转浮点曾被内部重复取负，现已由回归覆盖负的 `float`/`floats`/`dabou` 边界。
- 条件语法：`if…elif…else`、`if…else`、`if` 以及 X 风 `ifs…ifs…else`/`ifs…else`。`elif` 后接 `ifs` 链时诊断 `XV2021`（诊断 `XV2020` 归 `if` 链），不把两种引导语法混成同一链。
- `xlang/gui.py`：示例、快捷说明、补全/语法词表与语言速览更新到新范围和 `if / ifs` 分支；`xlang/dictionary.py` 的词条、示例和提示同步。
- `examples/x_v013_initial_stdlib.x`：展示 `ifs…ifs…else` 的 `classify`、`if…elif…else` 的 `grade`、类型化递归 `sumto`、`int` 边界、`loint` 边界及浮点运算。
- 更新测试期望与回归：`tests/test_xlang.py`、`test_xlang_dif.py`、`test_xlang_v013.py`、`test_xstudio.py` 及示例；没有删除检查，只把旧范围/旧错误码/旧语法期望更新为现行口径，并增加边界测试。软件版本、IR、兼容代、旧标签不改。

## 真实运行

命令：

```powershell
cd D:\office\X
& 'D:\Dev\Python\python.exe' -B -X utf8 -m xlang build examples\x_v013_initial_stdlib.x -o .tmp\x013_example.exe
.tmp\x013_example.exe
```

实际输出（exit 0）：

```text
BUILT D:\office\X\.tmp\x013_example.exe (502290 bytes, backend=cpp, console)
4294967296
-4294967296
18446744073709551616
18446744073709551615
15
negative
pass
3.00
3.75
```

- PE：`.tmp/x013_example.exe`，502,290 B，SHA-256 `b26d77689e33976397f8b762fdec03fbf8fc8ac0fb3a3292246c27f1e3409994`。
- stdout 台账：`.tmp/x013-run-final.out`，204 B，SHA-256 `28d876d4fe3c68e15ed44cc0259aee498ac50b5d5531a373da27db88629c179`。
- 真实 X Studio 以同一示例 F5 编译运行成功、退出码 0，并重拍界面。截图已替换为该更正的最终运行画面：
  `docs/evidence/assets/X-v0.1.1-X-0.1.3-初始基本数值与dif-实跑-2026-12-20.png`，151,754 B，SHA-256 `4c616375541a6bbeb78344d7a1dad1e3b8fe30dffddee5c85d4aaef0e8c28300`。

## 回归与失败记录

- 更正过程中，旧测试自然暴露了旧口径断言（±16/±256、`ifs/elif`、旧错误码与旧示例输出）；同步更新了这些断言，而不是隐藏或删除测试。还发现并修复负浮点转换双重取负的编译器 bug，增加了负边界回归。
- 聚焦重跑：`tests.test_xlang tests.test_xlang_dif tests.test_xlang_v013 tests.test_xstudio tests.test_dictionary`，`Ran 77 tests in 39.730s / OK`。
- 最终全量：
  `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests`
  - `Ran 295 tests in 78.024s`
  - `OK (skipped=1)`：294 通过、1 条既有符号链接权限 skip、0 fail/error。
  - 日志 `.tmp/x013-corrected-final.log`，1,536 B，SHA-256 `ddb25b29d90f21cc8d5cf19e104be8dfdc82d4d052be6a575fe8abc12823f752`。
- `git diff --check` 无空白错误；改动文件均为自有前端、借用后端映射、UI/字典、示例、测试及本阶段文档。

## 存储与告知

发布前 `tools\xdisk.py --json`（2026-12-20T15:20:27+08:00）：X used **71,606,884 B**；D free **187,392,094,208 B**；D headroom **80,017,911,808 B**。推送及发布回执落盘后复测（2026-12-20T15:24:42+08:00）：X used **72,753,212 B**；D free **187,390,857,216 B**；D headroom **80,016,674,816 B**；两种时点均 `ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`，无 reasons/warnings。仅本地写入/编译/测试/文档与 Git，无下载、第三方新依赖、后台常驻或付费 API。

对外告知保持显著：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者；请勿关闭安全防护。仍借 Python/Tk 与 g++/C++/CRT/UCRT/Win32，不声称自有库/后端换血/G4/自举验收。

## 发布状态

更正实现、测试、截图与发布前证据已提交为 `947586a8b8b49cc9b2576d2481c2d0e719e85866`（`fix: apply X-0.1.3 numeric limits and ifs-chain corrections`），并从原 `faaf593` 快进推送到 GitHub `origin`（[Aster-CN/X-Studio](https://github.com/Aster-CN/X-Studio)）与 Gitee `gitee`（[Aster-home/X-Studio](https://gitee.com/Aster-home/X-Studio)）。推送后两端 `git ls-remote ... refs/heads/main` 均实测返回同一完整 SHA `947586a8b8b49cc9b2576d2481c2d0e719e85866`。旧 `v0.1.0-beta`、`v0.1.1-beta` 标签保持在原历史点，未新打标签；随后的回执文档提交只维护文档，不改变本验证事实。仍须显著告知：这是早期版本、交付物是可执行程序、没有数字证书。
