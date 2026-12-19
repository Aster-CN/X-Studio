# X v0.1.1 Beta 有头 / 无头双模式 · 验收与发布证据

- 日期：2026-12-20（Asia/Shanghai）
- 依据：Aster 指示更新至 v0.1.1 Beta、补齐无头模式、确认有头 / 无头两种并直接向 v0.1.1 出发
- 第一署名 / 发起人：Aster-ded（Aster）；代码开发支持：DSH Agent
- 决定：[ADR-0022](../decisions/0022-Xv0.1.1Beta双模式编码与版本更新.md)、[发布说明](../releases/X-v0.1.1-beta.md)
- 开工基线：`main` `7988a68dd8a35561b8370932e913c63a490d3973`（2026-12-20 00:44:43 +08:00，`docs: record shipped UI fix and verification`）；旧附注标签 `v0.1.0-beta` 指向更早的发布提交 `bffa87c`，本版不移动它
- 结论：本地实现、自动化、CLI 原生构建 / 运行、真实 X Studio 双模式均通过；本版仍为早期未签名 Beta，不是完整 X 或自举验收。

## 1. 重要告知

**这是早期版本；X Studio 启动器与编译生成的程序是可执行程序（Windows PE `.exe`）；我们没有数字证书。** 未做 Authenticode 签名，Windows SmartScreen / 防病毒可能提示未知发布者或安全风险；不要求关闭安全防护，不承诺生产 / 关键 / 高安全适用。本版版本号提升、图标正常、推送到 GitHub / Gitee 均不改变这三项不足。见 [README](../../README.md#重要告知早期版本--可执行程序--没有数字证书)、[ADR-0019](../decisions/0019-自举原始时代与发布告知.md) 与 v0.1.1 发布说明。

## 2. 实现摘要

| 项 | 实现 / 证据 |
|---|---|
| 模式规则 | 新增 `xlang/modes.py`；任一物理行可选缩进后出现 `#include<...>`（C 头）或 `#xiflook<...>`（X 头）即有头；两种头等价可同时出现；都无则无头。头是模式标记，不实现 include / 标准库。旧 `#x headed` / `#x headless` 只作普通注释；旧 `XV2003` 拒绝取消。 |
| 统一编译链 | `lexer.py` 支持 UTF-8 BOM；parser 不再按旧头拒绝，生成 `Program.mode`；`IRModule.mode` 序列化并由 lowerer 从 AST 带入；两模式共享 parser / AST / sema / lowerer / 类型化 `xcf-ir/0.2` / 借用 C++ 后端。 |
| 无头真实表面 | 无头接通的是既有核心子集：局部变量、有界 `int`、`str` / 拼接 / `str(int)`、算术和比较、`ifs/elif/else`、`while`、`dif` 求和体、`printif`、原型 `uibox`。没有实现 `ifos` / `andifs` / `loint` / `for` / `list` / 输入文件 / 标准库。 |
| 版本 | `xlang.__version__ = "0.1.1-beta"`、`RELEASE_CHANNEL = "beta"`、`RELEASE_LABEL = "X v0.1.1 Beta"`、`X_LANGUAGE_VERSION = "X v0.1.1"`；IR `format = "xcf-ir/0.2"`、`language_version = "0.1.1"`、`mode`。CLI version 实测见下。 |
| 五示例 | `hello`：`#include<>`；`flow` / `window`：`#xiflook<>`；`sum` / `overflow`：无头。`hello` / `flow` / `window` 可读输出更新为 `X v0.1.1`；`sum` 为当前 `dif sum（int/int……）：` / `sum=a+b+……`。仍保留 `examples/x_v010_*.x` 路径兼容。 |
| X Studio | 示例栏“有头 / 无头示例 · 按 F5 运行”；编辑器实时徽标：`● 有头 · C 头 #include<>`、`● 有头 · X 头 #xiflook<>`、`● 有头 · C 头 + X 头`、`● 无头 · 未用 C/X 头`。新建文件模板改为有头 `#xiflook<>` 并说明删头即无头；版本、品牌区、状态、字典内容同步。保留已有新建 / 打开 / 保存 / 编译 / 字典 `/?` / `help` / 图标 / AppID。 |
| 借用边界 | 自有：词法 / 模式 / parser / AST / 静态语义 / lowerer / 类型化 IR / IR→C++ 映射 / CLI / 字典 / UI 编排。借用：Python 3.14.2、Tkinter、g++ 16.2.0、C++ / CRT / UCRT、Win32。`uibox` 仍 DSH 原型，`printif` 仍经 CRT；无自有库 / 后端换血 / G4 / 自举完成声明。 |

## 3. 全量自动化

命令（工作区根 `D:\office\X`）：

```powershell
D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v
```

最终干净 UTF-8 日志：`.tmp/full-suite-v0.1.1.log`，32,212 B，SHA-256 `8a7091e08efa0b34be51adfa77bced9a87f4e7c7af2c4037f1e097b309722001`，exit code 0。末尾原文：

```text
----------------------------------------------------------------------
Ran 249 tests in 52.888s

OK (skipped=1)
```

- 249 条中 **248 通过、1 条既有符号链接权限 skip、0 FAIL、0 ERROR**。
- 当前专项计数：`tests.test_xlang` **28**、`tests.test_xstudio` **11**、`tests.test_dictionary` **9**、`tests.test_xstudio_icon` **4**。
- 本轮新增 / 修正覆盖：UTF-8 BOM；仅注释空程序不误判有头；仅 `#include<foo>` 有头；仅 `#xiflook<...>` 有头；双头仍是有头；被注释掉的头不生效；旧 `#x headed` / `#x headless` 作为普通注释（旧头存在时为无头，只有普通代码与注释时也为无头）及旧 `XV2003` 不再出现；C 头与 X 头语义等价且生成相同 C++；`#include<>` 不会跳过后续真实语句；无头首片共享同一类型化核心、IR `mode=headless` / `language_version=0.1.1`；无头错误诊断带当前版本；五样例头分布与徽标；字典 READY 示例、`dif` 显示名和版本同步。
- 旧 XB0/XB1/XB2/XB3/XCF/X0 与 UI 发布后修复回归仍全部被收集并保持通过。

### 本轮失败与修复留档

1. **版本清扫漏一个旧断言。** 首次 v0.1.1 全量 `Ran 249 tests in 52.182s` 仅 1 个失败：`AssertionError: '0.1.1' != '0.1.0'`。定位是测试仍断言旧 IR `language_version`；同步剩余测试与诊断中的小写 `v0.1.0` 后重跑通过。这是测试 / 文案迁移遗漏，不是后端语义失败。
2. **连续真实 Tk 启动下出现跨线程 Tk 资源回收问题。** 单项和首次组合通过后，全量套件中 `test_xstudio` 出现后台任务占位不结束，测试在 5s、随后 20s 超时；扩大等待没有解决。定位为后台线程在解析 / 构造任务对象时触发 Python GC，回收此前主线程创建的 Tk 字体 / `StringVar` 等对象并在非主线程析构，引发 Tk 线程错误或使事件处理失效。修复：主线程显式释放定时器与 UI 资源；后台线程不持有 / 返回 Tk 对象，只交回纯数据后释放线程引用；测试在销毁主窗后清理引用并 `gc.collect()`。不靠延长超时掩盖。修复后全量最终通过。曾试过的临时 20s / 45s 等待已还原为合理上限。

## 4. CLI、IR 与原生输出

验证记录：`.tmp/v011-validation.log`，4,864 B，SHA-256 `a0c8611c639ebb9b4754b3c8681b5a3f9673ec14446c394e8ff76cfa563e5f36`。

```text
$ xlang version -> exit 0
X v0.1.1; compiler 0.1.1-beta; xcf-ir/0.2

$ xlang info -> exit 0
language: X v0.1.1
compiler: 0.1.1-beta
backend: cpp; Windows x86-64 PE executable
borrowed: GNU g++ 16.2.0 (codegen/linker, planned exit); CRT stdout/stderr/exit; Win32 MessageBoxW UI boundary
owned-by-project: front-end; static semantics; typed IR lowering; IR-to-C++ mapping
```

五官方示例 `check` 均 exit0、均报告 `X v0.1.1` 与 `xcf-ir/0.2`。实际原生构建 / 运行：

| 示例 | 模式 / 来源头 | 构建结果 | stdout（原文） | 退出 |
|---|---|---|---|---|
| `examples/x_v010_flow.x` | 有头，`#xiflook<>` | `.tmp/v011_headed_flow.exe`，499,884 B，exit0 | `X v0.1.1 · even=6, odd=4` / `add=11` / `precedence=7` | 0，stderr 空 |
| `examples/x_v010_sum.x` | 无头，无模式头 | `.tmp/v011_headless_sum.exe`，497,314 B，exit0 | `sum(1, 2, 3, 4) = 10` / `sum(-16, 16, 16) = 16` | 0，stderr 空 |

无头 IR 实测字段：`format=xcf-ir/0.2 language_version=0.1.1 mode=headless`；由同一 `ir.sum_function` / `ir.print` / `ir.binary` / `ir.int_to_str` 等类型化节点组成并交由同一后端。`hello` / `overflow` / `window` 的 check 通过；老测试对窗口 / 溢出的真实行为回归继续通过，本版没有新增或删减这些语义。

## 5. X Studio 真实双模式验收

用实际 `bin\XStudio.exe` 启动（进程截图用窗口 DC `PrintWindow`，不是网页 / 拼图），启动器与 UI 关闭均 exit0：

| 启动参数 | 窗口标题 / 输出头 | 实际运行结果 |
|---|---|---|
| `--auto-run`（默认有头 flow） | `X Studio · X v0.1.1 Beta`；右侧 `X Studio / 0.1.1-beta` | 徽标 `● 有头 · X 头 #xiflook<>`；右栏“运行成功”，生成 499,884 B PE，显示 `X v0.1.1 · even=6, odd=4` / `add=11` / `precedence=7`，进程退出码 0；窗口关闭 UI exit0。 |
| `--sample sum --auto-run`（无头） | 同上 | 徽标 `● 无头 · 未用 C/X 头`；运行成功，生成 497,314 B PE，显示 `sum(1, 2, 3, 4) = 10` / `sum(-16, 16, 16) = 16`，进程退出码 0；窗口关闭 UI exit0。 |

归档截图：

- [有头 X Studio 截图](assets/X-v0.1.1-beta-双模式-有头界面-2026-12-20.png)：132,718 B，SHA-256 `0bf5ddcb6bc0c4616b72ba29f06c6d50e8f46c020c5a9e64e6dcd0fafa79a681`。
- [无头 X Studio 截图](assets/X-v0.1.1-beta-双模式-无头界面-2026-12-20.png)：108,515 B，SHA-256 `b7f883e7db791052b35f167995225a0b773db0606075fd7f4ef19979c4fdc91f`。

## 6. 版本与文件边界

- 修改代码：`xlang/__init__.py`、`__main__.py`、`ast.py`、`driver.py`、`ir.py`、`lexer.py`、`lower.py`、`parser.py`、`sema.py`、`tokens.py`、`backends/__init__.py`、`backends/cpp.py`、`dictionary.py`、`gui.py`，新增 `xlang/modes.py`。
- 修改样例 / 测试：`examples/x_v010_{hello,flow,sum,window,overflow}.x`；`tests/test_xlang.py`、`tests/test_xstudio.py`、`tests/test_dictionary.py`。`tests/test_xstudio_icon.py` 计数 4 来自前轮图标修复回归。
- 修改文档：`README.md`、`CHANGELOG.md`、`docs/00-开发策略.md`、`AGENTS.md`、`docs/history/历史册.md`、`docs/STORAGE-LEDGER.md`；新增本证据、发布说明、ADR-0022、两张正式截图。
- **不改历史口径：** 旧 `docs/evidence/*v0.1.0*`、`X-v0.1.0-beta` 发布 / 回执、旧标签与旧样例历史截图不重写；旧 Beta 仍借有头环境，那是历史事实。新 `v0.1.1-beta` 是新发布。
- **版权 / 署名：** 理论开发者 / 项目发起人 Aster-ded（Aster），代码开发支持 DSH Agent。未改 Aster 的 Word 第一手定义稿、未改 AsterAI、未下载安装依赖、未购买 / 生成代码证书。

## 7. 存储快照

`D:\Dev\Python\python.exe -B -X utf8 tools\xdisk.py --json`（2026-12-20T01:23:11+08:00，文档回执生成前）：

- `ok=true`、`floor_ok=true`、`baseline_ok=true`、`over_baseline=false`、`experiment=false`；
- X 已用 **48,046,251 B**（约 0.096% 的 50GB 常态基线）；
- D 盘可用 **187,416,027,136 B ≈ 174.54 GiB**，高出 100GiB 底线 **80,041,844,736 B ≈ 74.54 GiB**；
- 无实验、无超基线、无 reasons / warnings；本轮无下载 / 新依赖 / 系统工具链修改 / C 盘写入。

## 8. Git 发布回执

**已发布并核验。** 2026-12-20（Asia/Shanghai），Aster 要求直接更新到 v0.1.1 Beta；独立公开仓库为 GitHub `Aster-CN/X-Studio`（remote `origin`，`git@github.com:Aster-CN/X-Studio.git`）与 Gitee `Aster-home/X-Studio`（remote `gitee`，`git@gitee.com:Aster-home/X-Studio.git`）。

| 对象 | 实际值 |
|---|---|
| v0.1.1 发布提交 | `b8616d83ea6a77994795ffa1157fe3d915c7b1df`（短 `b8616d8`），`feat: release X v0.1.1 Beta with headed and headless modes`；33 files changed, 1180 insertions(+), 235 deletions(-) |
| v0.1.1 附注标签 | `v0.1.1-beta` → 标签对象 `c3bea911d30898ccd364409e82334af98e5768e3` → peeled 提交 `b8616d83ea6a77994795ffa1157fe3d915c7b1df` |
| 发布前 `main` | `7988a68dd8a35561b8370932e913c63a490d3973`（旧 v0.1.0 发布后 UI 修复与回执） |
| GitHub 推送 | `7988a68..b8616d8 main -> main`，exit 0；`[new tag] v0.1.1-beta -> v0.1.1-beta` |
| Gitee 推送 | `7988a68..b8616d8 main -> main`，exit 0；`[new tag] v0.1.1-beta -> v0.1.1-beta` |
| 旧 v0.1.0-beta 标签 | 标签对象 `a960d4ae1cc7859c4752c00e07c202983b326bf1`，peeled 提交 `bffa87cccad367939f233cbca9ddc54b4ac45766`，原样保留、不移动、不覆盖 |

两端分别执行 `git ls-remote <remote> refs/heads/main 'refs/tags/v0.1.1-beta*' 'refs/tags/v0.1.0-beta*'` 均 exit0，返回完全一致：

```text
b8616d83ea6a77994795ffa1157fe3d915c7b1df        refs/heads/main
a960d4ae1cc7859c4752c00e07c202983b326bf1        refs/tags/v0.1.0-beta
bffa87cccad367939f233cbca9ddc54b4ac45766        refs/tags/v0.1.0-beta^{}
c3bea911d30898ccd364409e82334af98e5768e3        refs/tags/v0.1.1-beta
b8616d83ea6a77994795ffa1157fe3d915c7b1df        refs/tags/v0.1.1-beta^{}
```

- 本次实际推送使用工作区已有 SSH 包装脚本，仅推 X 的 GitHub / Gitee 独立仓库；**没有推或改 AsterAI、没有强推、没有删除旧标签**。
- `v0.1.1-beta` 固定在发布提交 `b8616d8`。本回执、证据、历史册与账本的补记文档提交可在其后推进 `main`；最终远端 `main` 尖端以补记后的 `git ls-remote` 为准，发布标签不移动。
