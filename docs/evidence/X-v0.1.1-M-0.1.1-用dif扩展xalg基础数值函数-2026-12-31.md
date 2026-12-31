# 纯 X `dif` 基础数值扩展切片（2026-12-31）

- 决策：[ADR-0069](../decisions/0069-纯X-dif数值基础扩展切片.md)
- 基线：`74511c3fca9262ad5c06965c434ff2a5eaad2c91`；不改版本、旧标签、旧包或 xseed WIP
- 结论：**本切片实现并经默认 native-x64、真实 X Studio、定向与全量回归验证。**
  这是实验作者源库的数值基础扩展，不是完整第一代标准库/完全独立 Studio/G4/自举。

## 1. 范围与来源

Aster m27009 指定先用已闭环 `dif` 去完整 X 语言基本标准库，然后独立化，并随时
检查 `dif` 仍完好。本切片只在显式 `lib/xalg.xh` 中增加：

- `x_factorial(n: int) -> int`
- `x_fibonacci(n: int) -> int`
- `x_is_prime(n: int) -> int`
- `x_digit_sum(n: int) -> int`

全部是 X 源 `dif`、仅调用已存在 `while/if/return`、有界 `int` 运算与 `xdif.xh`
的 `x_abs`；没有 C/Python 源码嵌入、宿主数值调用、新关键字、编译器内建、AST/IR
节点、后端修改或 `astdio.xh` 导出。官方描述符仍 `partial`；本切片未更改其清单。

## 2. 实现边界与失败留档

- `x_factorial`：负数约定返回 0；循环上界 `i<=n` 对 `n=4294967296` 不保证及时
  终止；大于有界 int 的结果按当前环比算术环回，不承诺数学阶乘。
- `x_fibonacci`：负数约定返回 0；只保存相邻两项，仍受有界 int 环回。
- `x_is_prime`：试除 `d*d<=n`，返回 `int` 1/0。对闭区间上界附近 n，试除最大只
  到 65536，`d*d` 不会越过 int 上限；负数/0/1 返回 0。不是通用质因数分解或大数算法。
- `x_digit_sum`：调用 `x_abs` 后十进制数位累加；`-4294967296` 的绝对值在上界内，
  数位和为 58；0 返回 0。不是 Unicode 数字分类。

**首跑未直接通过，保留如下：**

1. 初版 `x_is_prime` 以 `bool` 为返回类型，测试还直接用其返回作为 `if` 条件。
   实际 `tests.test_dif_source_library_numeric` 与既有组合测试在源码加载阶段失败：
   `XV3104: dif 返回类型仅支持数值类型或 str`；后续条件错误为
   `XV2020: ifs/while 的条件需要 bool 值或比较表达式（== != < <= > >=）`。
2. 核对现行闭环（ADR-0066）仅数值/str 可作为值返回类型；本轮不擅自扩 `bool`
   返回，只把函数改回 `int` 1/0，并把条件回归写为 `== 1`。源码注释明确此边界。
3. 修正后定向 22 条全部通过；既有 dif 闭环 8 条也在其中通过。没有改任何既有测试
   期望来掩盖失败（`test_dif_source_library_composition.py` 仅把新增四个函数加入
   函数清单断言）。

## 3. 回归与真实运行

定向命令（工作目录 `D:\office\X`，日志 UTF-8）：

```powershell
D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_dif_source_library_numeric tests.test_dif_source_library_composition tests.test_dif_source_library tests.test_xlang_dif_closure -v
```

结果 `Ran 22 tests in 4.227s / OK`。日志 `.tmp/xalg-numeric-targeted.log`，8920 B，
SHA-256 `535ca5843e3c6af52ceb36f95881deb11c5eaa94dbe22ac3acdc40dfbee6599c`。
其中新增 numeric 3 条、既有组合 4 条、既有 xdif 7 条、既有 dif 闭环 8 条；闭环的
推断返回值、裸 `ruturn`/无值函数、重载、double、两后端行为回归全部保留通过。

全量：

```powershell
D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v
```

结果 `Ran 534 tests in 248.689s / OK (skipped=1)`：533 通过、1 条既有符号链接权限
skip、0 失败/错误；日志 `.tmp/xalg-numeric-full.log`，158676 B，SHA-256
`92d06121b45492865a9dfbb5bfc5dc6fa17139c485bd351f43a15a7289f4c736`。

原生示例 `examples/xalg_numeric_extensions.x`：

```powershell
D:\Dev\Python\python.exe -B -X utf8 -m xlang build examples\xalg_numeric_extensions.x -o .tmp\xalg_numeric_extensions.exe
.tmp\xalg_numeric_extensions.exe
```

默认 `native-x64` 直接生成 console PE **19,456 B**，SHA-256
`a32c4e2bed08f4001522731fe77ada0e358fa6484b5f0b2e7220996363757d9d`；退出码
0，stderr 0 B，stdout **12 B** `120\n55\n1\n24\n`，SHA-256
`6f8838714968934995f40d275db774bf1f736f54a6bbcd35f6314a72c7b00da0`。
与数学手算：`5! = 120`，`F10 = 55`，97 为素数，`digit_sum(-987)=24`。
测试 mock `subprocess.Popen` 禁止宿主调用时仍能由 native 后端生成，证明编译路径
没有借 g++/GCC/CPython；这是源码/后端路径约束，不等于应用完全脱离宿主。

截图：`docs/evidence/assets/XStudio-xalg数值基础扩展-2026-12-31.png`，1400×900，
273,565 B，SHA-256 `24b4624a9175adc8e571023a9a9baea7f1c0e3f73174c645a7c1d1259f514ff1`。
真实 X Studio 显示已保存的 `xalg_numeric_extensions.x`、运行成功、12 条顶层
语句的 native 流程输出、PE 19,456 B、`未调用 g++、GCC 或 Python 宿主编译 X`、
四行 stdout 与退出码 0。截图工具仅做离线验收，不属运行时依赖。

## 4. 存储与边界

写文档前 `xdisk --json`（`.tmp/xalg-numeric-xdisk.json`，2026-12-31T21:56:21+08:00）：
X used **1,360,008,753 B**，D free **155,459,162,112 B**（144.78 GiB），
headroom **48,084,979,712 B**；quota 50,000,000,000 B、floor 107,374,182,400 B；
`ok/floor_ok/baseline_ok=true`，warnings=[]，无超基线实验。

写文档及截图表归档后 `.tmp/xalg-numeric-postdoc-xdisk.json`（2026-12-31T22:02:11+08:00）：
X used **1,347,321,480 B**，D free **155,471,896,576 B**，headroom **48,097,714,176 B**；
`ok/floor_ok/baseline_ok=true`，warnings=[]。较写前 used 下降来自测试临时目录清理，
不应当作本轮文档的净占用变化。

仍为早期版本；X Studio 与生成程序是可执行程序；没有数字证书。后续仅写
`D:\office\X`，没有新下载、第三方包、付费云、系统盘修改或常驻后台；旧标签、
旧 dist、xseed 0.3.0 WIP 不动，未重打包。默认 native 受支持子集不调用宿主生成，
但编译器种子/GUI仍借 CPython/Tk，C/Python 兼容回退/借用边界不变；这不是完整
原始标准库、统一 ABI、G4、自举或 X Studio 完全独立化。

## 5. 发布回执

功能提交 `ffa4f21ee3ea6e37e284ba017438439ca51f16fc`（父
`74511c3fca9262ad5c06965c434ff2a5eaad2c91`）已推 Gitee 与 GitHub `main`：
Gitee `git ls-remote` 回读同 SHA；GitHub 授权接口回读 `github_main` 同 SHA。
推送后 `.tmp/xalg-numeric-postpush-xdisk.json`（2026-12-31T22:05:58+08:00）：
X used **1,348,039,368 B**，D free **155,471,142,912 B**，headroom **48,096,960,512 B**，
`ok/floor_ok/baseline_ok=true`。旧标签、旧 dist、xseed 0.3.0 WIP 未动，未重打包。

回执提交 `75707298c220bef592f1c04849542cd715d7dc4f` 已推 Gitee/GitHub `main`，
两端回读同 SHA、父为 `ffa4f21ee3ea6e37e284ba017438439ca51f16fc`。收据推送后
`.tmp/xalg-numeric-postreceipt-xdisk.json`（2026-12-31T22:07:47+08:00）：
X used **1,348,309,758 B**，D free **155,470,864,384 B**，headroom **48,096,681,984 B**，
`ok/floor_ok/baseline_ok=true`。
