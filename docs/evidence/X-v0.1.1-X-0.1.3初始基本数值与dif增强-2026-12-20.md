# X-0.1.3 初始基本数值、条件族与 `dif` 增强 · 验收证据

日期：2026-12-20；软件仍 `X v0.1.1 Beta`，执行语法代 `X-0.1.3`。

## 原始指示与范围

Aster 指示（14:38）：继续增强 `dif`（可借鉴 Python 风）、实装 `int`/`float`/`loint`/`dabou`（按笔误授权更正 `flout`/`debuo` 拼写）、初代基本标准库完整化、条件更新为 `if……elif……else` / `ifs……else` / `if……else`，除 `loint` 上下限为 ±2^8 外均 ±2^4，本次语法代 0.1.3。详见 [ADR-0029](../decisions/0029-X-0.1.3初始基本数值与dif增强.md)。

本轮为实验初始基本子集，不冒称完整标准库、完整浮点规范、自有后端换血或 G4。`dabou` 当前按 ±16 范围；`float`/`floats` 为单精度风舍入/范围实现。

## 代码落地

- `xlang/`：版本代名 `X-0.1.3`；`lexer`/`parser`/`ast`/`sema`/`ir`/`backends/cpp.py` 接入数值类型、转换/算术/范围检查、Python 风命名类型参数和返回类型、`if/elif/else` 与 `ifs` 兼容形式及递归值返回。
- `lib/astdio.xh`：描述符 `exports` 增已承载的初始基本入口，仍未实现项留 `declared_only`；`xlang/basiclib.py` 同步说明。
- `xlang/dictionary.py`、`xlang/gui.py`：字典/模板/提示/顶栏 `X-0.1.3`；初代数值与条件不再列为未实现。
- 新增 `examples/x_v013_initial_stdlib.x` 与 `tests/test_xlang_v013.py`（7 项，覆盖数值/转换/范围/浮点、`dif` 类型化多参数与递归、条件族、运行期错误、静态边界）；旧测试期望随新能力更新（`test_xlang`、`test_multilang`、`test_xlang_dif`）。
- 新增 ADR-0029、本证据、截图；更新 README/CHANGELOG/AGENTS/历史/账本。软件版本、IR、兼容代、旧标签不改。

## 真实运行

命令：

```powershell
cd D:\office\X
& 'D:\Dev\Python\python.exe' -B -X utf8 -m xlang build examples\x_v013_initial_stdlib.x -o .tmp\x013_example.exe
.tmp\x013_example.exe
```

实际输出：

```text
BUILT D:\office\X\.tmp\x013_example.exe (499425 bytes, backend=cpp, console)
15
negative
83
3.00
3.75
run_exit=0
```

PE SHA-256：`3793146b001792505d5e56b164087759dc4b8196e3268be4ed27cfdf043e8cfe`（499,425 B）。真实 X Studio 载入同文件并 F5 运行成功（输出同样五项、退出码0），截图：

![X-0.1.3 初始基本数值与 dif 在真实 X Studio 运行](assets/X-v0.1.1-X-0.1.3-初始基本数值与dif-实跑-2026-12-20.png)

截图 SHA-256：`1ad719112e7b210ad4b57a742a69e6297e7e23781f1952e3ff7cefa85e7763af`。界面仍显示软件 `X v0.1.1 Beta`，顶栏语法代 `X-0.1.3`。

## 回归

- 聚焦：`tests.test_xlang tests.test_xlang_v013 tests.test_xlang_dif tests.test_multilang tests.test_dictionary` 首跑 74 项仅 1 个旧期望失败（`dif f(int/int/int)` 预期 `XV3104`，新规则旧无名形式超参改以 `XV3108` 报错）；将该旧断言更新后通过。无隐藏跳过。
- 全量：`& 'D:\Dev\Python\python.exe' -B -X utf8 -m unittest discover -s tests > .tmp\x013-full-tests.log 2>&1`
  - `Ran 294 tests in 107.798s`
  - `OK (skipped=1)`（293 通过、1 条既有符号链接权限 skip、0 fail/error）
  - 日志 1,536 B，SHA-256 `a7553be39ed54e78e09112cb2aa7ddeb8c86aef044155be2887c148a6dac3e11`。

测试发生在最终示例/文档追加之前，代码回归基线即所测工作树；示例与文档新增不再改变编译器语义。曾见旧 `test_xlang_dif` 一处失败，已作为规则演进的预期更新，不删弱旧测试，仅把旧无名超参的错误码断言更新到现行 `XV3108`。

## 存储与告知

`tools\xdisk.py --json`（2026-12-20T15:00:08+08:00）：X used **65,869,073 B**；D free **187,397,967,872 B**；headroom **80,023,785,472 B**；`ok/floor_ok/baseline_ok=true`，无超基线实验、无 warnings/reasons。文档与证据落盘后的收尾快照（2026-12-20T15:01:02+08:00）：X used **66,022,696 B**；D free **187,397,799,936 B**；headroom **80,023,617,536 B**，仍全部 `ok/floor_ok/baseline_ok=true`。仅本地写入/编译/测试，无下载、第三方新依赖、后台常驻或付费 API。

对外告知保持显著：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者；请勿关闭安全防护。仍借 Python/Tk 与 g++/C++/CRT/UCRT/Win32，不声称自有库/后端换血/G4/自举验收。

## Git 发布回执

提交 `404567cfe06c7af13812de5c5d34cb411f794a89`（`feat: implement X-0.1.3 initial numeric stdlib and enhanced dif`，26 文件 +1012/-172）已推送 GitHub `origin`（`Aster-CN/X-Studio`，`https://github.com/Aster-CN/X-Studio`）和 Gitee `gitee`（`Aster-home/X-Studio`，`https://gitee.com/Aster-home/X-Studio`）的 `main`。推送后 `git ls-remote origin refs/heads/main` 与 `git ls-remote gitee refs/heads/main` 均返回该完整 SHA。旧 `v0.1.0-beta`/`v0.1.1-beta` 标签未移动，没有创建新标签；回执文档以随后 docs 提交同步，不改变已验证提交内容。
