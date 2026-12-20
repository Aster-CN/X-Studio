# X Studio 查找条与 `dif` 值返回能力 · 验收证据

日期：2026-12-20（Asia/Shanghai）  
授权：Aster “当前粮仓8.83￥，再给你1￥额度，任务为完善UI和dif函数能力”  
决定：[ADR-0027](../decisions/0027-XStudio查找与dif值返回扩展.md)  
结论：已实现并通过专项/全量回归及真实 X Studio、原生启动器实跑；未改变版本、语法代、兼容代、IR 格式或标签。

## 重要告知

**X 语言和 X Studio 仍是早期版本；是可执行程序（Windows PE/.exe）；我们没有数字证书，Windows SmartScreen/杀毒软件可能提示未知发布者或安全警告。请勿关闭安全防护，不承诺生产、关键或高安全场景适用。** 本轮是功能增强，不是稳定版、完整 X、自有库、自有后端或自举验收。

## 1. 本轮改动

### 1.1 `dif` 值返回体

保留旧的固定求和形式：

```x
dif add(int/int……)：
    add=a+b+……
```

新增显式 `ruturn` 的固定参数函数体：

```x
#xiflook<>
dif sumto(int):
    ifs a == 0:
        ruturn 0
    ruturn a + sumto(a - 1)

dif fib(int):
    ifs a == 0:
        ruturn 0
    elif a == 1:
        ruturn 1
    ruturn fib(a - 1) + fib(a - 2)

printif("sumto(5) = " + str(sumto(5)))
printif("fib(6) = " + str(fib(6)))
```

| 项 | 本轮实现边界 |
|---|---|
| 参数 | 固定 1～2 个，名依次 `a`、`b`，类型 `int` 或 `str` |
| 返回 | 仅 `int`；每条可达控制流路径必须以 `ruturn <表达式>` 结束 |
| 函数体 | 局部变量、既有有界 int 运算/比较、`ifs/elif/else`、`while`、调用已有函数、直接递归 |
| 调用顺序 | 必须先定义后调用；名称在解析自身函数体前登记，允许直接递归；不实现前向调用/互递归 |
| 纯计算 | 值返回体内禁 `printif`（`XV3403`）与 `uibox`（`XV3404`）；在调用处输出 |
| 诊断 | 空返回 `XV2025`，裸顶层返回 `XV3400`，缺返回路径 `XV3401`，返回非 int `XV3402`；参数/调用错误沿用/细化为 `XV3104`、`XV3213`、`XV3214`、`XV3215` |
| 有界语义 | int 仍为当前实验范围 `[-16,+16]`；溢出/除零/取模零由现有运行期检查负责，不借用宿主溢出语义 |
| 归因 | 词法/语法/AST/静态检查/IR/后端映射均为自有实现；最终机器码仍由借用 g++/C++/CRT/UCRT 生成，不是自有后端换血 |

接线文件：`xlang/ast.py`、`xlang/ir.py`、`xlang/parser.py`、`xlang/sema.py`、`xlang/backends/cpp.py`；旧求和 IR 和生成路径保留。IR 格式字符串、软件/Beta/语法代/兼容代均未改。

### 1.2 X Studio 查找与辅助

- 工具栏增“查找 Ctrl+F”；底栏查找条在打开前隐藏。`Ctrl+F` 打开并聚焦，`Enter` 下一条，`Shift+Enter` 上一条，`Esc` 关闭。
- 不区分大小写的字面量查找，不是正则；全部命中以琥珀底高亮，当前命中更亮并自动滚入可见区域；计数 `1 / N`，无命中/空输入分别提示。
- 有选中文本时作为初始查询。编辑、载入示例/文件后重算并清除失效高亮；关闭查找条清除标记，不影响编译、保存、运行。
- `ruturn` 加入 X 关键字着色与补全词表；`dif` 字典条目更新为“固定求和体 / ruturn 值返回体”并提供递归示例与边界。

## 2. 自动化验证

工具链：Windows x64、Python `D:\Dev\Python\python.exe` 3.14.2、借用 GNU g++ 16.2.0（`D:\Dev\C-MSYS\ucrt64\bin`）。仅按项目既有测试方式运行，无付费云端调用或新第三方包。

- 新增 `tests/test_xlang_dif.py` 8 项：IR 递归形状、1/2/`str` 参数、旧求和回归、空返回/缺返回/返回类型/函数体内 I/O/生命周期/参数与调用诊断、真实原生构建与运行（`sumto(5)=15`、`fib(6)=8`、`add2(3,4)=7`、分支返回、`str` 参数、有界溢出 stderr/exit4）。
- 新增 `tests/test_xstudio_find.py` 3 项：工具栏/快捷键与选区种子，大小写无关字面量搜索与上下循环计数，编辑后刷新及 Esc/重开清理。
- 保留既有测试文件；最终 `test_xlang` 仍 32、`test_xstudio` 16、新增 `test_xstudio_find` 3、`test_dictionary` 13、`test_multilang` 15、`test_xstudio_icon` 4、新增 `test_xlang_dif` 8。
- 聚焦：`python -B -X utf8 -m unittest tests.test_xlang tests.test_xstudio tests.test_xstudio_find tests.test_dictionary tests.test_multilang tests.test_xlang_dif` → **Ran 86 tests in 29.224s / OK**。
- 全量：`python -B -X utf8 -m unittest discover -s tests -v` → **Ran 287 tests in 63.053s / OK (skipped=1)**；286 通过、1 项既有符号链接权限 skip、0 failed/error，exit 0。UTF-8 日志 `.tmp/dif-full-tests.log`，77,556 B，SHA-256 `65D1CA9CED209C78FA2F83E6C6A59B910D85A2BC118CB493CB5F6B77C3084D0F`。此前旧基线 276 更新为 287。

### 失败留档

1. 初次测试有 4 个预期不一致（非编译器放宽）：IR 中返回的是 `IRBinary.right` 的 `IRCall` 而非整个 binary；裸 `ruturn` 必须按“无非空表达式”判断；新函数溢出走通用 `XRT01` 而非旧 XB2 的 `XBRT01`；测试把 `twice(2)` 的返回值写错。逐项核对真实语义后更正断言或 parser 判断，8 项最终通过。
2. 字典旧断言要求 notes 包含“不等同于完整 dif”；补回该边界用语并补充“固定求和体/值返回体”说明后通过，没有删弱旧断言。

## 3. 真实界面与启动器

1. 真实 Tk X Studio 加载上面的 `sumto`/`fib` 源码，F5 对应后台编译/运行路径执行成功；输出面板显示：

```text
sumto(5) = 15
fib(6) = 8
```

编译摘要为自有前端/IR、借用 g++ 已生成原生 PE（497,968 B），进程退出码 0、空 stderr；未宣称自有库/后端。

2. 打开 `Ctrl+F` 查找 `ruturn`，真实界面显示 6 处高亮、计数 `1 / 6`，新查找条及上/下一个/关闭按钮/提示均在 1400×900 抓图内。
3. `bin\XStudio.exe --auto-run` 启动器 exit0，窗口 `X Studio · X v0.1.1 Beta`，真实自动编译/运行 `branch-and-loop.x` 后退出0；抓图包含新“查找 Ctrl+F”工具栏及底栏查找尚未打开的状态。

| 归档截图（真实 GDI 抓图，非设计稿） | 字节 | SHA-256 |
|---|---:|---|
| [dif 递归运行](assets/X-v0.1.1-dif递归与ruturn-实际运行-2026-12-20.png) | 117,012 | `28BE58D8F88E0152E6FF1BC96FEC9D092CFA98F5BEFE6CCF21ED13112A65520C` |
| [查找条](assets/X-v0.1.1-XStudio-查找条-2026-12-20.png) | 120,764 | `F206CCB1340A60087A29C6FD4370BEC878C126D39DFEA1C5BBC2638D5B5B7666` |
| [原生启动器](assets/X-v0.1.1-XStudio-查找与dif-原生启动器-2026-12-20.png) | 136,423 | `3B265022D4431BD9022B5EC2D18EBF73A14FD98009757771B08A16AFD33F3A98` |

注：编辑器查找高亮为运行时 Tk 文本标签，抓图真实；当前窗口底部查找条打开时也真实渲染。测试截图为 `.tmp` 生成后复制归档，不参与运行时导入。

## 4. 实现文件哈希（SHA-256）

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `xlang/ast.py` | 5,627 | `683E2A66752B280D23430E6074467F1B9543282B2C853132DC40D5AAABD1ED08` |
| `xlang/ir.py` | 7,348 | `CFAE1E8E3B7481A1F16EF2D95EA0469AA2C247472283D701B762B661E9ECD450` |
| `xlang/parser.py` | 17,238 | `0C9659C8F2EE2D01B9683EF66E827AEC29B9207C49BF99A7D4206503808DCD69` |
| `xlang/sema.py` | 19,089 | `E2206971A208FD905FEEA060B0D1A4D35325B5648417DC1898E002AD73816FFA` |
| `xlang/backends/cpp.py` | 17,459 | `8B51FE9D33E25D0D9B58A2738A00124A352AC920FA3AEB80D45E8CA478F406E2` |
| `xlang/gui.py` | 79,735 | `3EC3E9F0D53788CFDB63745A7258178DC90AEA7B0BE88C129E0E6CBAE0847B35` |
| `xlang/dictionary.py` | 47,036 | `C6CA5D26BC6A9E887005F8AB485992773A127DDEA3A1697C1D0F162E4A745FDD` |
| `xlang/multilang.py` | 9,995 | `C1F14D80CAE502163A87810EBD32A5D6CCA58FB6FE7FEF71540D59EB4F45B474` |
| `tests/test_xlang_dif.py` | 7,507 | `D759D10700869A6CFEAB6A99AFE0CF94BBA5677AAC52301560210A05290C483F` |
| `tests/test_xstudio_find.py` | 4,686 | `362AA585D71DCBA0EE5426564468F8953FEC11E6797D8B19488F0E33D2CCF062` |

哈希对应最终源码；文档编辑不回写源代码。

## 5. 未完成/明确未承诺

- 无自有标准库实现、无自有后端换血、无独立工具链、无 G4、无完整自举；`printif`/`uibox` 继续借用 CRT/UCRT/Win32/C++；有头/无头共享前端的边界沿用上一轮，本轮没有改模式规则或版本。
- 无数字证书、未做代码签名；没有创建新发布标签，没有声称新版本；`v0.1.1-beta` 标签保持原提交。Git 推送回执在提交后补入同名 JSON/回执节。
- 额度：Aster 本轮给 ¥1；只做本地代码/测试/文档，无新依赖、下载、付费外部服务或后台常驻。实际用量以账本/可用计费读数为准，不虚报。

## 6. 存储快照

`D:\Dev\Python\python.exe -B -X utf8 tools\xdisk.py --json`（2026-12-20T14:24:13+08:00，写文档前）：X used **61,990,390 B**，D free **187,401,973,760 B**，headroom **80,027,791,360 B**；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、reasons/warnings 为空。

写文档、截图及最终验证后重跑（2026-12-20T14:26:38+08:00）：X used **62,430,462 B**，D free **187,401,515,008 B**，headroom **80,027,332,608 B**；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`、reasons/warnings 为空。仅写 `D:\office\X`；本证据自身和最终 Git 收讫字节以本 JSON/账本随附快照为准。

## 7. Git 发布回执（2026-12-20）

- 代码/测试/文档增量提交：`d7cb4a1aaad078ba6ccd29996f2393ef35d778bb`（`feat: add dif value returns and studio find`，22 个文件，+1197 / −35 相对 `ddf28b8`）。
- GitHub：<https://github.com/Aster-CN/X-Studio>，`main` 从 `ddf28b8` 快进到 `d7cb4a1`，推送后 `git ls-remote origin refs/heads/main` 核对为同一完整 SHA。
- Gitee：<https://gitee.com/Aster-home/X-Studio>，`main` 从 `ddf28b8` 快进到 `d7cb4a1`，推送后 `git ls-remote gitee refs/heads/main` 核对为同一完整 SHA。
- 2026-12-20 14:28（Asia/Shanghai）Git 发布已核对：两边仅更新独立 X-Studio 仓库的 `main`，没有向 AsterAI 推送，没有移动 `v0.1.0-beta` / `v0.1.1-beta`，本提交不在任何发布标签上。回执/账本收尾以随后一个 docs 提交发布，不改变上述代码提交与测试结论。
