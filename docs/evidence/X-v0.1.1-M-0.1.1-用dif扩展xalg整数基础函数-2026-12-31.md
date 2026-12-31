# 用闭环纯 X `dif` 扩展 xalg 整数基础函数（2026-12-31）

- 决策：[ADR-0070](../decisions/0070-纯X-dif整数基础补充切片.md)
- 基线：`6d5a280f0cd58675552c11be3e729787f496cb75`；不改版本、旧标签、旧包或 xseed WIP
- 结论：**五个函数已实现，并通过默认 native-x64、真实 X Studio、定向与全量回归。**
  这是显式实验源库的纯 X 扩展，不是完整第一代标准库、完全独立 Studio、G4 或自举。

## 1. 范围

只在 `lib/xalg.xh` 中新增 `x_sign`、`x_is_even`、`x_digit_count`、`x_isqrt`、
`x_is_perfect_square`。全部由 X 源 `dif` 写成，只调用已存在 `while/if/return`、
有界 `int` 比较与算术、以及同库的 `x_abs/x_isqrt`。没有新关键字、内建、AST/IR 节点、
编译器/后端/运行时修改、`astdio.xh` 导出、C/Python 源码嵌入或宿主数学库调用。

`tests/test_dif_source_library_integer_foundations.py`（3 条）还检查：
`lib/xalg.xh` 仍全是 `dif`，五个函数唯一出现；`astdio.xh` 的 exports/declared_only 不变。
编译/运行测试用 mock `subprocess.Popen` 禁止任何宿主启动，实际默认 native 产物仍然
执行。默认 native 受支持 X 不借 CPython/GCC，编译器种子与 Tk GUI 仍借 CPython/Tk。

## 2. 函数契约与边界

| 函数 | 实现要点 | 已验证示例 |
|---|---|---|
| `x_sign(n:int)->int` | 先 n<0，后 n>0，否则 0；返回 -1/1/0 | -10→-1，0→0，7→1，±4294967296→±1 |
| `x_is_even(n:int)->int` | `n%2==0` 返回 1，否则 0 | -4→1，-3→0，0→1，4294967296→1 |
| `x_digit_count(n:int)->int` | 0→1；`value=x_abs(n)`，while value>0 除十计数 | 0→1，-987→3，±4294967296→10 |
| `x_isqrt(n:int)->int` | n≤0→0；low=1/high=65536，二分 `mid<=n/mid` 保下界，return answer | 2→1，99→9，4294967295→65535，4294967296→65536 |
| `x_is_perfect_square(n:int)->int` | root=x_isqrt(n)，`root*root==n` 返回 1/0 | -4→0，0→1，15→0，4294967296→1 |

- 当前 `dif` 值返回仅数值/str、布尔不是返回类型，条件也要求 bool/比较；未擅扩语义。
  五个谓词返回 int 1/0，条件测试显式与 1/-1 比较；这是源码库约定，不是新 bool 规则。
- `x_isqrt` 用除法避免 `mid*mid` 溢出；high=65536 覆盖 `int` 闭区间上界。`root*root`
  最大 2^32 也在有界范围，乘法不会因溢出产生假阳性；不是浮点 `^//` 或通用大数根。
- `x_digit_count` 不把负号算作数位；`x_sign` 在闭区间两端保持 −1/+1。
- 整个库仍是有界 `int`（±2^32）的算法：乘法/累加溢出沿用当前 XRT01 环回口径，
  大循环不保证及时终止；不保证数学上超界结果、任意精度或性能等级。
- `xalg` 是 DSH Agent 编写的实验源库候选，非 Aster 冻结的完整标准库/动态 ABI；
  `astdio.xh` 继续 `partial`、17 个 native 已实现导出、5 个明确未实现登记名。

## 3. 测试

定向（工作目录 `D:\office\X`，UTF-8 日志）：

```powershell
D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_dif_source_library_integer_foundations tests.test_dif_source_library_numeric tests.test_dif_source_library_composition tests.test_dif_source_library tests.test_xlang_dif_closure -v
```

结果 **Ran 25 tests / OK**（新 3、旧 numeric 3、组合 4、xdif 7、dif 闭环 8）。
日志 `.tmp/xalg-integer-foundations-targeted.log`，10152 B，SHA-256
`11cb7061db849e19c435d159e63db23a71f2d6214873cd32350cb0f3ed860e88`。一次
PowerShell 管道 `Tee-Object` 误用未产生测试结果，不是语言或代码失败；直接调用后通过。

全量：

```powershell
D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v
```

结果 **Ran 537 tests in 237.465s / OK (skipped=1)**：536 通过、1 条既有符号链接权限 skip、
0 失败/错误；日志 `.tmp/xalg-integer-foundations-full.log`，159872 B，SHA-256
`c7af01dc0e2813a329c79daba4d6aed24505471f523c8c66ecf01944de2ee945`。

## 4. 默认原生示例与真实 X Studio

`examples/xalg_integer_foundations.x` 显式 `#xiflook<xdif.xh, xalg.xh>`，打印
`x_sign(-12)`、`x_is_even(-4)`、`x_digit_count(-4294967296)`、`x_digit_count(0)`、
`x_isqrt(2)`、`x_isqrt(99)`、`x_isqrt(4294967295)`、`x_isqrt(4294967296)`、
`x_is_perfect_square(4294967295)`、`x_is_perfect_square(4294967296)`。

```powershell
D:\Dev\Python\python.exe -B -X utf8 -m xlang build examples\xalg_integer_foundations.x -o .tmp\xalg_integer_foundations.exe
```

输出 `BUILT ... 21504 bytes, backend=native-x64, console`（exit 0）。PE
`.tmp/xalg_integer_foundations.exe` 21504 B，SHA-256
`5284ac84172d142f41aa3909baa02739094e16b71baf1528d2a16b198331bf07`；构建日志
`.tmp/xalg-integer-foundations-build.log`，95 B，SHA-256
`2e6258a0976ecd28ce0647196b5148491d28a683f5c5eecb6cac0c6dfbac0d0b`。
真实运行记录 `.tmp/xalg-integer-foundations-run.json`：returncode 0、stderr 空、
stdout 27 B：

```text
-1
1
10
1
1
9
65535
65536
0
1
```

stdout SHA-256 `5c9b0fd912a41a128f169d4f81b7043eac127add1a37f9ee5f030dc73e3a3423`。
真实 `XStudio` 执行 `tools` 捕获路径的状态“✓ 运行成功”、tab `xalg_integer_foundations.x`、
10 顶层语句、原生 PE 21504 bytes、进程退出码 0、约 0.18 s，界面输出同十行。
截图 `docs/evidence/assets/XStudio-xalg整数基础补充-2026-12-31.png`，1400×900、
321271 B、SHA-256 `46eff21111e1dd5b8f5ededa5bad49f5ab737d6d42f1ac00060bbe924bf54033`。
捕获转录 `.tmp/xalg-integer-foundations-studio.json`（1058 B）。这是真实文件与原生运行的
界面证据，不是脱离 CPython/Tk 的独立 Studio 声明。

## 5. 存储与发布边界

文档前快照 `.tmp/xalg-integer-foundations-xdisk.json`（全量测试结束后重采，
2026-12-31T22:17:14+08:00）：X used **1,349,838,350 B**，D free
**155,469,299,712 B**，headroom **48,095,117,312 B**；quota 50,000,000,000 B、
floor 107,374,182,400 B；`ok/floor_ok/baseline_ok=true`，`over_baseline/experiment=false`，
`warnings=[]`。未下载、安装新依赖、付费云调用、写 AsterAI/系统盘或修改 D 根。

版本仍 `X v0.1.1 Beta`／`0.1.1-beta`／`X v0.1.1`／`X-0.1.3`／`M-0.1.1`／
`xcf-ir/0.2`，旧标签不动、未重打包、xseed 0.3.0 WIP 继续隔离。此切片文档/提交/推送
回执及文档后/推送后存储快照在本文件与同名 JSON 的 `release`/`storage` 字段如实记录。

**早期版本、可执行程序、没有数字证书**的告知不变。本次不将新增实验源库函数宣称为
完整第一代标准库、完全独立 X Studio、统一 ABI、G4 或自举完成。

文档写入后 `.tmp/xalg-integer-foundations-postdoc-xdisk.json`（2026-12-31T22:21:58+08:00）：
X used **1,349,864,530 B**、D free **155,469,266,944 B**、headroom **48,095,084,544 B**；
quota 50,000,000,000 B、floor 107,374,182,400 B；ok/floor/baseline=true，warnings=[]。
used 变化含测试临时目录清理，不当作文档净增量。

实际发布回执：功能提交 `7e7e578aebe816b3fd64cbb5fbbc03563a9934ef` 已推送 Gitee 与 GitHub `main`（父 `6d5a280`）。Gitee `git ls-remote` 与 GitHub API 回读均为同 SHA；未移动任何旧标签、未重打包、未改 xseed WIP。推送后 `.tmp/xalg-integer-foundations-postpush-xdisk.json`（2026-12-31T23:47:00+08:00）：X used **1,350,636,074 B**、D free **155,468,460,032 B**、headroom **48,094,277,632 B**，ok/floor_ok/baseline_ok=true。
