# xseed 0.2.0 · 独立原生控制流切片证据（2026-12-22）

**告知：这是早期实验；xseed 与它生成的程序都是 Windows 可执行程序，我们没有数字证书。**
本轮仅增强独立种子，不称 X Studio 已完全独立化，不称 X 自举或 G4 完成。

## 范围

- 修改 `seed/xseed.c`，新增 `examples/xseed-flow.x`，扩充 `tests/test_xseed.py` 8→13 条。
- `xseed 0.2.0` 在 ADR-0038 的有限整数表达式上新增：有符号整数六种关系比较、
  `true/false` 条件、`if/elif/else`、X 风 `ifs…ifs…else`、`while`、嵌套块、
  冒号+缩进语法。无逻辑运算/函数/递归/字符串变量/浮点/`loint`/`list`/输入。
- 未修改 `xlang` 默认流程、X Studio、GUI、正式版本或旧标签；生成物仍不入 Git。
- 组件归属：独立 C11 编译种子、自有原生 x64 机器码编码器、自有 PE32+ 写出、
  自有检查与输出；构建期仅借本机已有 GCC 16.2.0/UCRT。编译 X 及运行生成物
  不借 Python、GCC、汇编器、链接器；生成 PE 只导 KERNEL32。

## 实现和边界核对

- `seed/xseed.c` 现约 1,300 行；新增 `T_COLON/T_LT/T_GT/T_LE/T_GE/T_EQEQ/T_NE/
  T_INDENT/T_DEDENT`、`E_BOOL/E_CMP*`、`S_IF/S_WHILE/S_BLOCK`。
- 缩进：制表符按 4 列计算，空行/注释不改变上下文；DEDENT 必须精确匹配外围缩进；
  不匹配产生 `unindent does not match any outer indentation level`。`elif` 接在
  `ifs` 链后给出 `elif cannot continue an ifs chain`，不静默解释。
- 分支：`if` 链、`ifs` 链、else 与嵌套缩进均生成反向条件跳转/结束跳转标签；
  `true` 恒真、`false` 恒假；布尔仅能用于条件，不可存进变量或当整数运算。
- 循环：`while` 每轮重新求值，循环体内溢出保留此前 stdout 后 `XNS0`/exit4。
- 修复过程：初编译出现控制流可达性警告，补显式 `return;` 后严格
  `-std=c11 -O2 -Wall -Wextra -Werror` 无告警；第一次测试文件有无效占位期望和
  示例误用 `ifs` 接 `elif`，均由失败定位后更正，未放宽编译检查或测试断言。

## 真实运行

构建发布种子（构建机既有 GCC；产物不使用此 GCC 运行时）：

```powershell
$env:PATH = 'D:\Dev\C-MSYS\ucrt64\bin;' + $env:PATH
& gcc.exe -std=c11 -O2 -Wall -Wextra -Werror seed\xseed.c -o dist\xseed-0.2.0-flow-win64.exe
& .\dist\xseed-0.2.0-flow-win64.exe build .\examples\xseed-flow.x -o .\.tmp\xseed-build\flow-example.exe
```

调试期控制流烟测 `.tmp\xseed-flow-smoke.x`（外部 Python 测试壳不含在编译器实现中）在
PATH 仅 `%SystemRoot%\System32` 下输出：`-29\nnegative\nnested-taken\nelif-taken\ndone\n`，exit0。

最终示例 `examples/xseed-flow.x`：偶数之和 `0+2+4=6`，奇数之和 `1+3+5=9`。

```text
xseed: wrote .\.tmp\xseed-build\flow-example.exe (1111 bytes code, 315 bytes rdata, no Python/GCC/assembler invoked)
6
9
even-sum-ok
odd-small
exit=0
```

生成 PE 2,560 B，SHA-256 `7be2b2a554a2ba875f7301252d3046b097422153760fe11f09babbec56396c`；
它只导入 KERNEL32，正文与只读数据不使用 CPython/CRT。

## 哈希与大小（最终验证时）

| 工件 | 字节 | SHA-256 |
|---|---:|---|
| `dist/xseed-0.2.0-flow-win64.exe` | 71,399 | `9651f3e4e146110f0f0278d6baa6eaf1274a0c15200d3fd42aa4615c056616bc` |
| `seed/xseed.c` | — | `f1af0c82966d16a38f080145ab8bb241134aa50c4bb70de30cbb823c776b3c83` |
| `tests/test_xseed.py` | — | `50f21582322602a2cccb0b01d161eb7c0556b11fe40fd77081d2670de927c0a5` |
| `examples/xseed-flow.x` | — | `4090ff66f08797dbd5661a426ac0fed43eee2ebff1d489f80c47932da3b3316b` |
| `.tmp/xseed-build/flow-example.exe` | 2,560 | `7be2b2a554a2ba875f7301252d3046b097422153760fe11f09babbec56396c` |

旧 `dist/xseed-0.1.0-slice-win64.exe` 保持原样作历史首片；本轮新二进制不入 Git。

## 回归

- 专项：`D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_xseed -v`
  → `Ran 13 tests in 3.609s / OK`（13/13；分支矩阵、循环/Fibonacci、循环溢出、
  嵌套绑定、非法流/缩进/条件/布尔赋值拒绝、版本与宿主依赖标记）。
- 全量（最终一次）：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`
  → `Ran 383 tests in 99.715s / OK (skipped=1)`，382 过、1 条既有符号链接权限 skip、0 失败/错误。
  完整日志 `.tmp/xseed-flow-full.log`，SHA-256
  `5b452eb182c508bb3431ca00a1e0e3559e5f36e209e1f96a3562f258e695809d`。
- 旧 0.1.0 首片 8 条回归仍保留（替换了其中已不合法的“flow 不支持”样例为 XOR，
  并更新预期为真实控制流语义）；新增 5 条净测试。

## 存储与边界

文档与证据完成后 `tools\xdisk.py --json`（`.tmp/xseed-build/closing-xdisk-flow-final.json`，
2026-12-22T14:08:17+08:00）：X used **938,864,654 B**、D free **184,299,311,104 B**、
headroom **76,925,128,704 B**；ok/floor_ok/baseline_ok=true、over_baseline=false、
experiment=false、reasons/warnings 空。仅写 `D:\office\X`；未改 AsterAI、未下载安装、
未新增第三方包或全局工具、无付费 API、无常驻服务；授权额度内实际花费无独立可信
bili 差分，不虚报。**仍为 C 种子 xseed 0.2.0 的独立控制流切片，不是 Studio 已独立化、
不是完整 X/标准库/全部换血/G4/自举完成。**

## 发布回执（2026-12-22 14:10）

实现与文档提交 `200aae7eca4c80720ba21246ddeda0fbe6a13304`
（`feat(seed): add independent xseed control-flow slice`）已推 GitHub `origin` 与
Gitee `gitee` 的 `main`；两端 `ls-remote refs/heads/main` 同为该 SHA。旧标签 peel 后
仍为 `v0.1.0-beta` `bffa87cccad367939f233cbca9ddc54b4ac45766`、`v0.1.1-beta`
`b8616d83ea6a77994795ffa1157fe3d915c7b1df`，未移动、未建新标签。推送后
`tools\xdisk.py --json`（`.tmp/xseed-build/closing-xdisk-flow-push.json`，
2026-12-22T14:09:47+08:00）：X used **939,151,037 B**、D free **184,298,987,520 B**、
headroom **76,924,805,120 B**；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、
无告警。只写 `D:\office\X` 与既有仓库 Git 对象；未改 AsterAI、无下载/安装/付费API/常驻。
回执以 docs 提交同步两端 `main`；上述边界与早期版本/可执行程序/没有数字证书告知不变。
