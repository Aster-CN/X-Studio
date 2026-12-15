# X 编程语言

Aster 开源计划第二项目的工作区：`D:\office\X`。

第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
第二署名（代码开发支持）：**DSH Agent**

## 当前状态（2026-12-15）

- **战略：v0.3 · 自主工具链目标稿已写入 [`docs/00-开发策略.md`](docs/00-开发策略.md)。**
  - 总目标：**自己的编译器、自己的库、自己的标准函数**；简单易懂，下能到底层开发，上能到 AI 编程。
  - 路线：统一静态核心 + 有头/无头两副表面；Python 种子 `xcc0`（自有前端/后端/代码生成）→ X 自写的 `xcc1` → 自举 `xcc2/xcc3`。
  - 当前处于 **X1 规格 + X2 小步纵切**：A-01～A-05 已于 13:41 获 Aster 回复“准了”；Aster 14:27 亲手加页 `astdio.xh` 定义、14:51 审定命名并已说“确定后开工”，15:08 要求“开始研发，先把编译器做出来”。**`xcc0` 的自有前端/IR/代码生成已先后跑通 S0 最小原生探针、S1 多函数/递归纵切与 S2 循环/复合运算前端**；仍只是 headed `int` 小切片，完整语言、标准库和自举都还没完成，见策略 §9 与下方说明。
- **X1 第一份规格草案已写入：[`X1 原始标准库与原始函数定义 v0.1-draft`](docs/specs/X1-原始标准库与原始函数定义-v0.1.docx)。** DSH 起草部分为 9 个模块、69 个候选函数（A 档 24、B 档 45），给出逻辑签名、语义契约、错误与档位。**Aster 于 14:28 前已在该 Word 末尾亲手加页，给出第一手《有头模式基本库：astdio.xh》定义；DSH 已保存原文（25 页、107,608 B）并逐字登记到 [ADR-0004](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)，后续以 Aster 原文为最高依据。** Word 文档自检已适配 WPS 规范化并通过；增补前 23 页的 [WPS PDF 阅读副本](docs/specs/X1-原始标准库与原始函数定义-v0.1.pdf) 仍保留作基线。**这是草案，不是冻结标准、不是实现，也未做性能测试。**
- **可运行的有两层，不可混淆：**
  - **X0 旧原型**由 CPython 3.14.2 与 g++ 16.2.0 托管，保留为参考原型/行为 oracle；
  - **`xcc0` 种子 S0（保留，自有代码生成）**：`xcc0.py` 自有词法/语法/类型检查/线性 IR/x86-64 代码生成，只借系统 GNU `as`/`ld` 汇编链接，已生成并运行真实 PE32+ `.exe`（6,078 B），实测输出 `X xcc0 native: 60 (own codegen)`、退出码 0；另一回归实测输出 `X native: 60`、退出码 7；`if/elif/else` 与 `int` 边界 −2147483648 回归通过。证据见 [`Xcc0 首片证据`](docs/evidence/Xcc0-首片-2026-12-15.md)。
  - **`xcc0` S1（新，同一自有前端/IR/代码生成链）**：新增多个 `int` 函数、最多 4 个参数、调用/前向调用/递归/互递归；`examples/xcc0_s1_functions.x` 生成原生 PE32+ `.exe`（6,754 B），真实输出 `fib(10)=55`、`factorial(6)=720`、`gcd(84,30)=6`、`nested=53`、`bump:41`，退出码 0。证据见 [`Xcc0 S1 证据`](docs/evidence/Xcc0-S1-多函数递归-2026-12-15.md)。**仍是实验纵切，不是完整编译器。**
  - **`xcc0` S2（新，同一自有前端/IR/代码生成链）**：补上 C 式 `for`、`break`/`continue`、语句形式 `++`/`--`、`+= -= *= /= %=` 复合赋值，以及带除零/有符号最小值溢出的显式致命检查的 `/`、`%`。`examples/xcc0_s2_frontend.x` 生成原生 PE32+ `.exe`（6,637 B），实跑输出 `even_sum=20`、`mix=1`、`divmod=-3,-1`、`digits=5`，退出码 0。证据见 [`Xcc0 S2 证据`](docs/evidence/Xcc0-S2-循环与复合运算-2026-12-15.md)。**这是编译器前端的下一小片，不是完整编译器或标准库。**
- 最近一次全量验收（xcc0 S2 加入后）：`96` 条中 `95` 通过、`1` 跳过（符号链接权限）；含 X0 基线、WPS 表格列宽/Aster 增补保护、xcc0 S0/S1/S2 前后端与真实原生运行回归。X0 原有基线仍为 `69` 条中 `68` 通过、`1` 跳过。
- **原始阶段简化口径（Aster 15:03，15:06 收束，[ADR-0005](docs/decisions/0005-原始阶段先借C族与Python再独立.md)）：** **先做半原编译器，再逐个换血。** 现在允许自有部分 + 借 C 族（本机 g++/GCC）/Python/系统工具先跑通，不做整体重写，`xcc0` S0 的代码生成保留；之后把借用件逐个换成自己的，最终独立、自举。**库/运行库实验只用自家 X 实现**，不借 libc/第三方库冒充；`printif` 汇编助手只是过渡脚手架，不算自有库。
- **尚未实现**：自研汇编器/链接器、完整 X 语法、无头模式、`float`/`str` 类型代码生成、全局变量/数组/指针、完整标准库（`xcc0` 的 `printif` 目前是编译器发射的汇编种子运行时助手，不是 X 标准库已完成）、`.xc` 库、`.xd` 模块、`.apk`。S2 的 `/`、`%` 只是有符号 `int` 子集内的语义，不是完整数值系统；当前 `.exe` 是 X2 探针产物，不是稳定分发格式。五类后缀角色已随 A-05 原则批准，具体格式待 X1/G1。

## 目标速览

| 层次 | 目标能力 | 当前状态 |
|---|---|---|
| 自有编译器 | 自有词法/语法/类型/IR/代码生成、自举、本机 `.exe` | **xcc0 S0、S1 与 S2 已跑通**（小型 headed int 子集：多函数/参数/递归 + for/循环控制/复合赋值/有符号除法取模；自有代码生成 + 系统 as/ld）；非完整编译器、无自举、无头未实现 |
| 自有库与标准函数 | `core` / `std`，X 实现、有契约/测试、可在无宿主下构建 | DSH 草案 + Aster 第一手 `astdio.xh` 定义已登记；命名已审定。尚无 X 写成的标准库；xcc0 的 printif 只是汇编种子助手 |
| 底层开发 | 指针、手工内存、布局、ABI、线程、系统调用绑定 | 列为 X5 目标，当前不声称支持 |
| AI 编程 | 高层无头语法 + CPU 数值/张量库、可选 `.xd` 加速/互操作 | 列为 X6 目标，当前没有 AI 库或 GPU 支持 |

路线闸门：X0 借宿主原型（完成）→ X1 规格（进行中：命名已审定；完整规格待收束）→ X2 种子编译器（**S0 首片、S1 多函数/递归与 S2 循环/复合运算前端纵切已跑通，仍是实验小切片**）→ X3 核心语言/运行时/标准库 → X4 自举 → X5 底层与工具链独立 → X6 高层与 AI。每阶段以命令、输出、测试、测速和证据过闸；一处探针不等于 G1/G2 全过。

## xcc0 S0／S1／S2 原生探针（实验性纵切）

正式用名按 Aster 14:51 审定：`while`、`float`、`str` 三项认可更正；其余保持 X 风（如 `printif`、`dif`、`scunif/ifinput`、`fulaots/dabou`、`rootos`/`rtos`）。**`float`/`str` 已定名但尚未在本片实现。**

```powershell
# 自有前端/IR/代码生成 -> 系统 as/ld -> Windows x86-64 PE（仅写 D:\office\X）
& 'D:\Dev\Python\python.exe' -B xcc0.py build examples\xcc0_native_probe.x -o examples\xcc0_native_probe.exe
& '.\examples\xcc0_native_probe.exe'
# 输出：X xcc0 native: 60 (own codegen)

# S1：多函数、参数、前向调用、递归与互递归（仍是同一自有代码生成链）
& 'D:\Dev\Python\python.exe' -B xcc0.py build examples\xcc0_s1_functions.x -o examples\xcc0_s1_functions.exe
& '.\examples\xcc0_s1_functions.exe'
# 输出：fib(10)=55 / factorial(6)=720 / gcd(84,30)=6 / nested=53 / bump:41

# S2：C 式 for、break/continue、++/--、复合赋值、有符号 int 除法/取模
& 'D:\Dev\Python\python.exe' -B xcc0.py build examples\xcc0_s2_frontend.x -o examples\xcc0_s2_frontend.exe
& '.\examples\xcc0_s2_frontend.exe'
# 输出：even_sum=20 / mix=1 / divmod=-3,-1 / digits=5

# 23 条 xcc0 回归（8 条 S0 + 8 条 S1 + 7 条 S2，含真实原生执行、负向诊断）；全量见 README 上文
& 'D:\Dev\Python\python.exe' -B -m unittest tests.test_xcc0 -v
```

**S0 支持（DSH 实现性语法假设，未冻结）**：首行 `#x headed`；函数 `int main() { ... }`；`int` 局部变量声明/赋值（有符号 32 位，溢出按硬件回绕、尚未实现 Q-01 检查）、`printif(int表达式)` / `printif(字符串字面量)`（不自动换行）、`while`、`if/elif/else`（花括号/单条语句）、`return int`（退出码）；表达式 `+ - *`、一元 `+ - !`、比较 `== != < <= > >=`、`&& ||`。`printif` 的转十进制/输出由编译器发射的汇编种子助手 `xcc_print_int`/`xcc_write` 实现，最终需用 X 重写为自有标准库。

**S1 新增（DSH 实现性假设，未冻结）**：一个程序可有多个 `int` 函数，每个函数最多 4 个 `int` 参数；支持函数调用（含前向调用、递归、互递归），调用可作表达式或独立语句；返回值经 `%eax` 传回。参数实参按从左到右求值、被调函数最多借 Windows x64 前四个整数参数寄存器并保存到自己的栈槽。`main` 必须无参，`xcc_` 前缀保留给运行时助手；显式 `return` 可提前返回，函数末尾缺省返回 0。S1 当时已知边界中的 `/`、`%`、`for` 已由 S2 扩入，其余仍未实现。`&&`/`||` 仍按两边都求值的种子实现，**不是** C/Python 的短路保证；整数溢出仍按硬件回绕，未实现 Q-01 检查。不要把它当稳定语言标准。

**S2 新增（DSH 实现性假设，未冻结）**：支持 C 式 `for (init; cond; post) body`，三个子句都可省略；`init` 可为 `int` 声明、赋值、复合赋值或 `++`/`--` 语句，`post` 可为赋值、复合赋值、`++`/`--` 或函数调用（`post` 后不带分号）。`break`、`continue` 只能位于 `while`/`for` 内；在 `for` 中 `continue` 先执行 `post` 再检验条件，`break` 直接结束最内层循环。支持语句形式 `x++`、`x--`、`+= -= *= /= %=`；它们不是一般表达式，不能写进 `printif(x++)`，也不支持前缀 `++x`。`/`、`%` 做有符号 `int` 向零截断除法，余数符号随被除数；运行到除数为 0、`INT_MIN / -1` 或 `INT_MIN % -1` 时显式走致命检查并以退出码 `255` 结束，不打印诊断文本、不返回部分结果；没执行到的错误运算不触发。仍不支持 `do`/`switch`/`goto`、短路 `&&`/`||`、`float`/`str` 变量、全局变量、数组/指针/结构体、无头模式、库/扩展/打包；整数 `+ - *` 溢出仍按硬件回绕，未实现 Q-01。不要把它当稳定语言标准。

## 现在能运行的 X0 原型命令

环境：`D:\Dev\Python\python.exe`（3.14.2）、`D:\Dev\C-MSYS\ucrt64\bin\g++.exe`（16.2.0，不在默认 PATH，主体会显式定位）。从仓库根目录：

```powershell
# 只读检查环境与存储
& 'D:\Dev\Python\python.exe' -B x.py doctor

# 只读分类一个文件
& 'D:\Dev\Python\python.exe' -B x.py check examples\parity_headed.x

# 两种模式各跑一次，均输出 X parity: 5
& 'D:\Dev\Python\python.exe' -B x.py run examples\parity_headless.x
& 'D:\Dev\Python\python.exe' -B x.py run examples\parity_headed.x

# 运行全量测试
& 'D:\Dev\Python\python.exe' -B -m unittest discover -s tests -v
```

X0 规则：

- `.x` 第一个非空行必须显式写模式头：`#x headed` 或 `#x headless`（工作假设，待 Aster 确认）。
- X0 headed 用 g++ 按 C++20 编译成 `.xbuild/<name>-<key>.exe` 内部缓存后运行；headless 由 CPython 直接运行。
- `.xc`、`.xd` 当前只分类保留，`x run` 明确返回退出码 3“未实现”；`.exe` 分类为包类型但当前仅内部缓存；`.apk` 未生成。
- 退出码：`0` 成功；`1` 原生编译/构建失败；`2` 类型/模式/用法错误；`3` 已保留但未实现；`4` 环境或存储预检失败；用户程序退出码原样回传。
- X0 不是安全沙箱，只运行可信代码。

## 目录

```text
X/
├─ x.py                     # X0 主体入口（Python，仅原型）
├─ tools/
│  ├─ xcore.py              # X0 分类/模式/宿主调度/缓存/manifest
│  ├─ xdisk.py              # 只读存储守卫：D>=100GiB、X<=50GB
│  ├─ x1_spec_content.py    # DSH 69 函数草案规范数据（只可生成 Aster 加页前的旧稿）
│  ├─ build_x1_core_spec.py # 生成旧稿须走 x1_docx_guard；默认拒绝覆盖 Aster 手写原稿
│  ├─ check_x1_core_spec.py # 对照源数据检查生成的 Word（含 tblGrid）并写证据 JSON
│  ├─ x1_docx_guard.py       # 只读识别 Aster 手工增补；防止旧内容源覆盖用户原文
│  └─ check_x1_wps_pdf.py   # 检查 WPS 导出的 PDF 页数/完整性并写兼容性证据 JSON
├─ examples/
│  ├─ parity_headed.x
│  ├─ parity_headless.x
│  ├─ xcc0_native_probe.x   # xcc0 S0 原生探针源码
│  ├─ xcc0_s1_functions.x   # xcc0 S1 多函数/递归原生探针源码
│  └─ xcc0_s2_frontend.x    # xcc0 S2 循环/复合运算前端探针源码
├─ xcc0.py                  # 种子编译器 S0/S1/S2：自有词法/语法/类型/IR/x86-64 代码生成
├─ tests/                   # test_xdisk/test_xcore/test_cli/test_x1_spec_docx + test_xcc0
├─ docs/
│  ├─ 00-开发策略.md         # v0.3 自主工具链战略（当前）
│  ├─ 01-并线协议.md         # AsterAI 协调与资源红线
│  ├─ STORAGE-LEDGER.md      # 存储测量与阶段账
│  ├─ decisions/             # ADR-0001 / 0002 / 0003 / 0004
│  ├─ specs/                 # X1 规格草案（原始标准库与原始函数定义 Word + WPS 导出 PDF）
│  ├─ history/历史册.md       # 按阶段：事实、失败、转折、下一步
│  └─ evidence/              # 各阶段证据包
├─ AGENTS.md                 # 本仓库工作约定
└─ .xbuild/                  # 本机构建缓存（gitignore；不是发布目录）
```

## 文档入口

- **战略（必读）：** [`docs/00-开发策略.md`](docs/00-开发策略.md) v0.3 —— 三自定义、语言双模式、编译器/自举架构、标准库分层、五类制品、X1–X6 路线、闸门与待确认事项。
- **X1 原始标准库与函数首稿：** [`X1 原始标准库与原始函数定义 v0.1-draft`](docs/specs/X1-原始标准库与原始函数定义-v0.1.docx)；结构自检见 [`Word自检证据`](docs/evidence/X1-原始标准库Word自检-2026-12-15.json)，WPS 实测见 [`WPS导出兼容性证据`](docs/evidence/X1-WPS导出兼容性-2026-12-15.json)。Word 的版式验收工具是 **WPS**（不再用 LibreOffice 渲染结果作发布验收）。
- **Aster 亲手增补（第一手）：** [`0004-Aster手工增补有头模式基本库定义.md`](docs/decisions/0004-Aster手工增补有头模式基本库定义.md) 逐字保存 `astdio.xh` 的 16 项定义、来源、别名/模式范围未决项；修改生成器不得覆盖 Word 增补。
- **为何转向：** [`docs/decisions/0003-自有编译器库与标准函数.md`](docs/decisions/0003-自有编译器库与标准函数.md)。
- **双模式与命名：** [`0001-双模式与主体先行.md`](docs/decisions/0001-双模式与主体先行.md)、[`0002-文件命名与保留类型.md`](docs/decisions/0002-文件命名与保留类型.md)。
- **历程与证据：** [`docs/history/历史册.md`](docs/history/历史册.md)、[`docs/evidence/X0-主体开机-2026-12-15.md`](docs/evidence/X0-主体开机-2026-12-15.md)。
- **xcc0 首片证据：** [`docs/evidence/Xcc0-首片-2026-12-15.md`](docs/evidence/Xcc0-首片-2026-12-15.md)；S1 多函数/递归证据：[`docs/evidence/Xcc0-S1-多函数递归-2026-12-15.md`](docs/evidence/Xcc0-S1-多函数递归-2026-12-15.md)；S2 循环/复合运算证据：[`docs/evidence/Xcc0-S2-循环与复合运算-2026-12-15.md`](docs/evidence/Xcc0-S2-循环与复合运算-2026-12-15.md)。含工具链、命令、原生输出、测试数、失败留档与诚实边界。
- **存储与并线：** [`docs/STORAGE-LEDGER.md`](docs/STORAGE-LEDGER.md)、[`docs/01-并线协议.md`](docs/01-并线协议.md)。

## 存储红线（始终有效）

- 只写 `D:\office\X`；AsterAI 目录只读，不改系统盘/全局工具链/D 盘根。
- D 盘可用必须始终 ≥ **100GiB（107,374,182,400 B）**；X 常态 ≤ **50GB（50,000,000,000 B，十进制）**。超基线只允许具名实验并登记账本，绝不破 100GiB。
- 当前无新下载、无第三方包、无活跃实验；X0 仍为 CPU-only，GPU 优先 AsterAI。大动作前用 `tools/xdisk.py --need <大小>` 预检。

## 马上做什么

1. **继续 xcc0 的小步纵切，不一次铺大语法**：S2 的循环/复合运算前端已完成并留证据；下一步仍按可独立验收的小切片扩展类型、表达式、语句与数据/内存能力（优先候选：局部数组/指针与索引、字符串/字符数据、更多基础类型），再逐段靠近能写起编译器所需的最小语言。`float`、`str` 的 X 形式与语义若要落代码生成须先和 Aster 对齐实现假设。S2 的除零/溢出检查是 DSH 实现性假设，待 Aster 审阅；保留每次原生产物的哈希、命令、输出、回归与失败记录。
2. **规格与实现并行对齐**：以 ADR-0004 的 16 项第一手定义与最终拼写为源；原 Word 保持第一手原样，需重做新 Word 版本时另起输出路径并纳入审定更正，不能旧生成器覆盖。仍需 Aster 明确的语义：`scunif/ifinput`、`fulaots/dabou` 的别名关系，`ifos/rootos` 权限边界与“均通用”的范围，精确签名、内存/错误模型、`.xc/.xd/.exe` 格式。未确认的写成实现假设，不冒充规范。
3. **标准库必须用 X 自写并有契约测试**；`printif` 的汇编种子助手是过渡，不是完成。完整 X 写成的运行时/库、无头模式、自举和 G1/G2 全闸门验收尚未达成，继续按证据推进。

> 新目标：**自己的编译器、自己的库、自己的标准函数；简单易懂，下能到底层，上能到 AI。** 在此之前，如实写“目标/进行中”。
