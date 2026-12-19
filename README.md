# X 编程语言

Aster 开源计划第二项目的工作区：`D:\office\X`。

第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
第二署名（代码开发支持）：**DSH Agent**

## 当前状态（2026-12-19 15:37）

- **方向（[策略 v0.4](docs/00-开发策略.md)、[ADR-0006](docs/decisions/0006-撤回xcc0改走半原最小闭环.md)）：** 自己的编译器、自己的库、自己的标准函数是终点；当前先做半原——自有语言前端/语义边界，借已获准的 C 族 g++ 后端和 Python 工具，以后再逐个换血、走向自举。库实验必须由 X 自己实现。旧 `xcc0` 已按 Aster“删”的要求删除，不恢复为参考/火种。
- **内核编译库定义 v0.1-draft 准备（2026-12-19 12:38 起，Aster 第一手）：** Aster 指示“准备定义全量内核库文件”，并点名 `asdrd.xh`（一般权限内核编译库）、`asdrt.xh`（最高 root 权限内核编译库），以及 `asdrt.xh` 可使用定义函数线索 `drdit（）`（“转为受限权限编译”）。随后 Aster 补答 `drdit（）` 的“办法与参数”：`drt` 办法——“转为一般模式”；`rtif` 办法——“设定受限编译范围”（原文注明 X1 语法暂定为以上参数与办法）。再补两种写法 `drdit(drt)` / `drdit.drt`（`rtif` 同样），`rtif` 允许范围为 `cpu`、`gpu`、`汇编底层`、`软件内核`、`硬件内核`；若为成品文件以操作系统指令为主，若为调试则编译调试完成即失效。再答 DSH 所举 `drdit(rtif, cpu)` / `drdit.rtif(cpu)` 两种范围值写法在当前 X1 语法合法可用，可用 `rtifs（参数，参数，……）` 形式多写，并给多范围完整示例 `drdit.rtifs(cpu，gpu，……）` / `drdit（rtifs：cpu，gpu，……)`。25e 又答范围数量“不限制”，但 `drdit.rtifs(cpu，cpu)` 因重复引用相同名称非法；25f 答至少一个参数，`drdit.rtifs(cpu)` 合法，但通常更推荐单参数使用 `rtif`；25g 答一般模式仍在 `asdrt.xh` 内、只解除 `rtif`/`rtifs` 的范围限制，不切换到 `asdrd.xh`；25h 答成品文件（包括已编译打包为系统文件的）以操作系统指令为准，调试则运行完成后失效；25i 原答“仅允许局参包含，其余均无效”，其中“局参包含”未释；25j 对其文字举例澄清原答“简单文字例子为，若之前已使用引用定义，再次调用时若相同名称，则不允许，若相同功能，也不允许”已照录：之前已使用引用定义，再次调用时若相同名称则不允许，若相同功能也不允许，不外推。25k 对具体追问的三答：已调用 `drdit.rtif(cpu)` 后再调同名 `drdit.rtif(gpu)` 选“允许（范围不同）”；已调用 `drdit.rtif(cpu)` 后再调异名 `drdit.rtifs(gpu)` 选“允许（名称不同）”；其余重复情形自定义答“若功能和名称重复，则不允许，但单参数依旧默认推荐rtif”。25j 字面与 25k 后答的逻辑关系仍有张力，已另向 Aster 追问；25l Aster 自定义原答“允许：rtif（cpu）（单文件）rtifs（cpu）非法：若前N列有rtif（cpu）或rtifs（cpu）即为功能重复非法”；25m 对三问选答：“前N列”指同一源文件中此前任意N条drdit调用（N不限）；此前有 `rtif(cpu)`/`rtifs(cpu)` 后再写 `rtif(cpu)` 也非法；此前是 `gpu` 时后写 `rtifs(cpu)` 不非法（按同一范围词判断）。25n 跨文件选答“不非法（只看当前文件）”：各源文件分别判断，其他文件用过不影响本文件。25o 对同源文件内功能重复选答“编译时报错，不生成可执行文件”。25p 选答“只看本源文件，不限制程序文件数”：整个程序仍可由多个源文件组成，只要求当前文件此前没有同范围调用；25q 选答：正常编译成 `.exe`、未连接调试器、命令行直接运行一次的，算成品文件、以操作系统指令为准；直接运行的已编译 `.exe` 不属于此处“在调试”，不因运行一次失效。原文逐字见 [定义填空录内核编译库专项 §25、§25a、§25b、§25c、§25d、§25e、§25f、§25g、§25h、§25i、§25j、§25k、§25l、§25m、§25n、§25o、§25p、§25q](docs/specs/X-定义填空录-v0.1.md)，新增 [《X 内核编译库定义 v0.1-draft》](docs/specs/X-内核编译库定义-v0.1.md) 与 [ADR-0012](docs/decisions/0012-内核编译库定义起步.md)。**当前只登记两个库角色、`drdit（）` 线索与暂定写法/范围/时效/多写名称/多范围示例及数量/重复口径，并列出留白；尚未完整、未冻结。Aster 于15:31原话“术语暂时终止”：术语补问已暂停，不再主动逐项提问或自行补全未答术语，仅在 Aster 重新发起或明确要求时继续。不虚构成员/签名/权限，不新建空 `.xh` 或假实现，不把名称当真实 root/安全隔离。**
- **XB2 · 有界 `int` 与输出口径（2026-12-19，本轮最新）：** Aster 于 11:56 回复 **“批准，引导且合作完成开发任务”**。新实验 [`xb2.py`](xb2.py) 仍是自有的小前端/静态检查/文本发射，借 g++ 16.2.0 把受限 C++20 编成原生 Windows x64 PE32+。它接受形式 `dif 名称（int/int……）：` 加一行缩进体 `名称=a+b+……`：第一、第二实参绑定 `a`、`b`，其余 0～14 个实参逐个从左到右追加求和；每次加法由生成代码按 v0.2 的 `int` 上下限 `±2**4` 检查（本实验解释为闭区间 `[-16,+16]`），越界立即向 stderr 写固定诊断并退出 4，不回绕、不饱和、不撤回已 flush 的 stdout。顶层 `printif(...)` 的实参只可是范围内整数字面量（可带紧邻负号）或已定义函数调用（可嵌套）；它输出最短有符号十进制，无空格、分隔符或自动换行并 flush。示例 [`examples/xb2_bounded_sum.x`](examples/xb2_bounded_sum.x) 实跑 **exit 0，stdout 原始字节 `362d313631363135`（`6-161615`），stderr 空**；单独探针 `printif(sum(16,1))` 为 exit 4、stdout 空、stderr `runtime error XBRT01: int overflow in + (16 + 1 = 17); use loint\n`。完整记录：[XB2 证据（Markdown）](docs/evidence/XB2-有界int与输出口径-2026-12-19.md) / [原始机器证据 JSON](docs/evidence/XB2-有界int与输出口径-2026-12-19.json)、[ADR-0011](docs/decisions/0011-XB2有界int与输出口径.md)。
- **XB2 实测与边界：** 专项 `tests.test_xb2` **29 条全过**（5.749 s）；全量 **145 条中 144 通过、1 条既有符号链接权限跳过**（19.967 s，OK；文档/证据落盘后最终复跑 21.014 s，同样 OK），最终日志 `.tmp/xb2-full-final.log`。首跑暴露的 9 个失败已修：`#x headless` 被普通注释跳过器吞掉（真缺陷）、Windows CRT 将 stderr 的 LF 变 CRLF（生成程序启动时只把 stderr 设二进制模式），以及测试中 4 处列号期望写错；失败与重跑都留档。**边界：** 可选 `#x headed`；顶层只有固定求和形状的 `dif`（两个 `int` 声明参数 + 省略号，Arity 2～16）与 `printif`；普通表达式只含字面量或调用，**没有变量声明、通用赋值、一般二元表达式、字符串字面量或字符串输出、返回语句、条件、循环、输入/文件、浮点、`str`/`list`、模块、无头表面或自有标准库**；也没有 `loint` 实现。静态拒绝范围外字面量（退出 2、不调用后端）。`±16` 端点在实验内按闭区间检查，正式端点开闭、溢出正式表现等仍留白；**不是完整 X、不是 G2/G4，是“有界 int 与输出口径”的首片，不是任意可运行多参语言或库实验成果**。
- **XB1 保留为历史实验：** [`xb1.py`](xb1.py)、22 条专项及其原证据未改；它把整数按无符号 64 位模加，仅代表 12-15 的旧实验口径，不满足 v0.2 的 `int` 上下限，不是本轮验收依据。XB1 用受限 C++ 模板折叠演示当初的“有参计算”；XB2 才是当前有界整数口径。XB1 证据仍在 [首片证据 Markdown](docs/evidence/XB1-首片-int变参求和-2026-12-15.md) / [JSON](docs/evidence/XB1-首片-int变参求和-2026-12-15.json)。
- **XB0 半原接线首片保留：** [`xb0.py`](xb0.py) 只解析 `#x headed`、零参数 `dif`、`printif("字符串")` 与零参数调用，21 条专项仍全过，只作接线回归。`printif` 在 XB0/XB1/XB2 中都借宿主输出/CRT，**不是自有 `astdio.xh` 实现，也不是库实验**。
- **X1 规格仍在：** [《X1 原始标准库与原始函数定义 v0.1-draft》](docs/specs/X1-原始标准库与原始函数定义-v0.1.docx)。DSH 的 9 模块/69 函数表仍是待审草案；**Aster 14:27 在同一 Word 末尾亲手加页的《有头模式基本库：astdio.xh》是第一手原文，优先于 DSH 草案**（25 页；逐字登记 [ADR-0004](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)）。绝不原地重建覆盖原文；WPS 为唯一版式验收，尚未冻结、不是实现。
- **标准库与函数定义第一版已成稿（16:29–16:32）：** Aster 指示“先把标准库和函数定义出来”。新增独立草案 [《X 标准库与函数定义 v0.1-draft》](docs/specs/X-标准库与函数定义-v0.1.md) 与 [ADR-0009](docs/decisions/0009-标准库与函数定义第一版.md)：把第一手 `astdio.xh` 的 16 项（`XSTD-001…016`）按名称/角色/证据等级编目，分开记类型、控制、定义机制与可调用入口；把 Aster 已确认的 `sum` 定为第一个标准函数种子 `XFN-0001`；`printif`、`scunif/ifinput`、`andifs`、`afts`、`ifos`、`rootos` 登记为角色级接口 `XFN-B01…B06`，签名/语义未定不强写。**这是定义草案，不是冻结规格或实现声明：未新增代码/函数名；除 `sum` 的 XB1 种子外，没有新的可运行标准函数，`printif` 仍借宿主脚手架，没有自有 `astdio` 实现。** 未改 Aster 原 Word。
- **标准库与函数定义 v0.2-draft（16:33–17:44）：** Aster 以填空方式逐项补答，原文逐条存入 [定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md)，整理为 [《X 标准库与函数定义 v0.2-draft》](docs/specs/X-标准库与函数定义-v0.2.md) 与 [ADR-0010](docs/decisions/0010-逐项补空与标准库定义v0.2.md)。已获第一手口径：通用函数＝可在有头和无头使用；`dif (定义体；参数):` 一般模板；`sum` 为和函数、表达式 `sum（a+b）`；省略号沿用“不限参数”旧定义；`int` 上下限 `+-2**4`、溢出报错或提示改用 `loint`；`loint` 为 `+-2**8`；其余非 `lo` 前缀整数定义 `+-2**4`；`fulaots` 更正 `floats`，`dabou` 由 C 引入且不可与 `floats` 混用；`ifos` 按新答归无头用途、有头待新函数；基本运算按编程通用定义，另录 `<==`/`==>`、`===`、`&`/`=&=` 原文例子。**仍是定义草案、未冻结、未新增实现或函数；XB1 的 uint64 模加与新版 int 边界不一致，仅保留历史实验，不是符合 v0.2 的实现。**
- **X0 旧参考原型仍在：** [`x.py`](x.py)/[`tools/xcore.py`](tools/xcore.py) 由 CPython 与 g++ 托管，只作旧参考/行为 oracle，不是新编译器或自有工具链。

## 路线速览

| 台阶 | 自举要回答的问题 | 当前事实 |
|---|---|---|
| XB0 · 真实名字接线 | 真名字能否走通自有前端 → 借 g++ → 原生实跑？ | 零参 `dif` + `printif` 字符串首片完成；21 条专项 |
| XB1 · 能计算的 X | 函数能否接收数据、计算、返回，结果再被调用者使用？ | 历史实验：22 条专项仍过；仅旧样例口径，`uint64` 模加与 v0.2 `int` 不一致，不当作最新语义 |
| **XB2 · 有界的 `int`** | 整数运算在定义边界内可预测吗？越界能否显式停止而不是静默回绕？ | **本轮首片：** 固定求和 `dif` 参数绑定（2～16 实参）、有界字面量检查、逐步加法检查、溢出固定诊断/退出4、`printif` 的整数与无分隔输出；29 条专项全过，仍非完整 XB2 |
| XB3 · 能读源码的 X | X 写的程序能否直接读完整源文件/输入？ | 尚未；输入、文件与 OS 权限待定 |
| XB4 · X 写编译器 | 编译器核心能否由 X 写成并经半原链编译？ | 目标；当前未做到 |
| XB5 · 换血/自举 | g++/Python/运行时能否逐件退出、固定点运行？ | 目标；借用不算自有，达 G4 才称独立/自举 |
| 底层 / AI | headed 底层安全通道与高层 AI 编程 | 长期方向；当前未实现 GPU/Android/AI |

## XB2 当前可运行命令（2026-12-19）

```powershell
# 1) 自有前端 + 借 g++ 生成原生 exe（只写 .tmp）
& 'D:\Dev\Python\python.exe' -B -X utf8 xb2.py build examples\xb2_bounded_sum.x -o .tmp\xb2-bounded-sum.exe

# 2) 实跑：本样例 stdout 为 6-161615（无分隔、无换行），exit 0
& 'D:\Dev\Python\python.exe' -B -X utf8 -c "import subprocess; r=subprocess.run([r'.tmp\xb2-bounded-sum.exe'],capture_output=True); print(r.returncode, r.stdout, r.stdout.hex(), r.stderr)"

# 3) XB2 专项 / 全量回归
& 'D:\Dev\Python\python.exe' -B -X utf8 -m unittest tests.test_xb2 -v
& 'D:\Dev\Python\python.exe' -B -X utf8 -m unittest discover -s tests
```

`examples/xb2_bounded_sum.x` 全部在范围内：依次输出 `sum(1,2,3)=6`、`-16`、`16`、`sum(sum(1,2),sum(3,4),5)=15`，连成原始字节 `6-161615`。它的定义使用固定形状 `dif sum（int/int……）：` / `　　sum=a+b+……`，`printif` 调用来读取结果。溢出是单独的反例探针：`sum(16,1)` 与 `sum(-16,-1)` 在逐步求和时立刻诊断、退出4；不是用任意表达式写 `16+1`。

- 归属：词法、缩进/固定函数形状解析、名称与参数个数检查、字面量静态范围检查、参数绑定/调用求值顺序、溢出诊断文本和有界加法生成逻辑是自有实验代码；**借宿主（计划退出）**=CPython、g++ 16.2.0、受限 C++20 中间文本、CRT 的 stdout/stderr 通道与进程退出。生成的 `xb2_add` 在每一步加法前用范围检查保护；不让 C++ 有符号溢出定义 X 语义。
- 溢出：stderr 一行固定 `runtime error XBRT01: int overflow in + (<left> + <right> = <result>); use loint\n`，退出 4；在溢出前已输出的 stdout 保留，不补写、不回滚。Windows 下仅 stderr 显式二进制模式以固定 LF；printif 仍不自动换行。
- 版本证据（12:07 最终采集）：`xb2.py` 26,901 B / 770 行 SHA-256 `445ed932740720f57401268d4dacaedf6c50bacdc4a0841939f6d0558136c85e`；示例 257 B `a99b45a6774e62dfb7ed0a90ac65b69e75b977220c14959823bc8e76599d0df1`；`.tmp/xb2-bounded-sum.exe` 75,725 B `73df811d105f3fcbc4b9df75fc0a5a9fc604ecab44e0abbf4b186388a563c3bf`（实验产物，不是发布包；与官方证据 JSON 一致）。

### XB1 历史实验命令（仍作回归）

```powershell
# 1) 只跑自有前端并看生成的 C++20 文本（不调用 g++）
& 'D:\Dev\Python\python.exe' -B -X utf8 xb1.py emit-cpp examples\xb1_sum.x

# 2) 自有前端 -> 生成的 C++ 文本 -> 借 g++ 编译 -> 原生 exe（只写 .tmp）
& 'D:\Dev\Python\python.exe' -B -X utf8 xb1.py build examples\xb1_sum.x -o .tmp\xb1-sum.exe
& '.\.tmp\xb1-sum.exe'   # 输出 6，exit 0（没有自动换行）

# 3) 看原始 stdout 字节（PowerShell 的 > 重定向可能写 UTF-16/CRLF，不作证据）
& 'D:\Dev\Python\python.exe' -B -X utf8 -c "import subprocess; r=subprocess.run([r'.tmp\xb1-sum.exe'],capture_output=True); print(r.returncode, r.stdout.hex(' '), r.stderr)"

# 4) XB1 专项 / 全量回归
& 'D:\Dev\Python\python.exe' -B -X utf8 -m unittest tests.test_xb1 -v
& 'D:\Dev\Python\python.exe' -B -X utf8 -m unittest discover -s tests
```

`examples/xb1_sum.x`（Aster 确认的最小例，81 B）：

```text
dif sum（int/int……）：
    sum=a+b+……
printif（sum（1，2，3））
```

- 归属：`xb1.py` 的 Python 前端/AST/静态检查/诊断/C++ 文本发射/驱动是自有实验工具；**借宿主（计划退出）**=CPython 3.14.2、GNU g++ 16.2.0、生成文本里的 `std::to_chars`/`std::fwrite`/CRT。系统工具/OS=命令行、Windows x64 运行边界。
- 诊断：自有前端错误带 `文件:行:列` 和 `XB****`，CLI 退出 2；借后端失败或项目外输出为 `BackendError`，CLI 退出 3；不会把后端失败报成成功。
- 版本证据（16:22:40 快照）：`xb1.py` 22,211 B SHA-256 `c0badcbd274a3e819d3b55404fe427c62cd19b8b3671fa6824315506d63e684a`；示例 81 B `379d8fa71c7040197fff5954c69cf863ea0173dc765cb10a1a13d3ce9aac29c2`；`.tmp/xb1-sum.exe` 38,982 B `38daf8e0c07d9622b8ed3539149507de54865faaae1f9d354eef56c37eebca6a`（实验产物，非发布包）。
- 测试覆盖：AST/被确认示例；全半角/ASCII/CRLF/可选头等价；C++ 模板折叠发射；嵌套/多函数/整数输出；无 `iostream/cout/printf`；错误字面量/类型/语法/非法 header/body/重复/未知调用/参数不足/保留名与退出码；真实 g++→PE32+→运行 `b"6"`；2/3/10 参嵌套 `b"355217"`；`uint64_max+1` 回绕 `b"0"`；后端失败不留输出、项目外输出拒绝。

## XB0 半原接线实验（先前首片，仍可运行）

```powershell
& 'D:\Dev\Python\python.exe' -B -X utf8 xb0.py emit-cpp examples\xb0_first.x -o .tmp\xb0-first.generated.cpp
& 'D:\Dev\Python\python.exe' -B -X utf8 xb0.py build examples\xb0_first.x -o .tmp\xb0-first.exe
& '.\.tmp\xb0-first.exe'
& 'D:\Dev\Python\python.exe' -B -X utf8 -m unittest tests.test_xb0 -v
```

XB0 仅支持 `#x headed`+零参数 `dif name():` 缩进体+`printif("字符串")`/零参调用、`dif main():`、字符串转义和注释；没有整数/参数/返回/控制流。详见 [XB0 证据](docs/evidence/XB0-半原接线首片-2026-12-15.md)。现全量 94 条旧基线已被 116 条新基线包含（旧 94 + XB1 22），不是两个独立全量。

## X0 旧参考原型命令（仍在，只作参考）

```powershell
& 'D:\Dev\Python\python.exe' -B x.py doctor
& 'D:\Dev\Python\python.exe' -B x.py run examples\parity_headed.x
& 'D:\Dev\Python\python.exe' -B x.py run examples\parity_headless.x
```

X0 `.x` 模式头 `#x headed|headless` 是工作假设；headed 借 g++ 编译到 `.xbuild/*.exe` 内部缓存，headless 由 CPython 执行；`.xc/.xd` 仅分类保留并拒绝运行。不是 XB1 的验收依据。

## 目录（当前）

```text
X/
├─ xb2.py                         # 当前：XB2 有界 int 首片自有小前端 + 借 g++ 后端
├─ xb1.py                         # 历史实验：XB1 uint64 求和；仍作回归，不满足 v0.2 int 口径
├─ xb0.py                         # 先前首片：仅零参函数/字符串的最小接线
├─ x.py                           # X0 旧原型入口（参考）
├─ examples/
│  ├─ xb2_bounded_sum.x           # XB2 有界 int 示例
│  ├─ xb1_sum.x                   # Aster 16:19 确认的最小示例
│  ├─ xb0_first.x                 # XB0 探针
│  └─ parity_*.x                  # X0 旧参考
├─ tests/                         # test_xb2(29) + test_xb1(22) + test_xb0(21) + X0/xdisk/spec 回归，共145
├─ tools/                         # X0 xcore、xdisk 存储守卫、X1 Word 自检/防覆盖工具
├─ docs/
│  ├─ 00-开发策略.md              # v0.4 方向更正 + XB2/内核编译库定义准备更新
│  ├─ 01-并线协议.md              # AsterAI 协调与资源红线
│  ├─ STORAGE-LEDGER.md           # 存储测量与阶段账
│  ├─ decisions/                  # ADR-0001..0012（0012 是内核编译库定义起步）
│  ├─ specs/                      # Aster Word 原文 + WPS PDF；XB1 需求表 v0.2；填空录；标准库定义 v0.1/v0.2；内核编译库定义 v0.1
│  ├─ history/历史册.md           # 阶段事实与教训（旧 xcc0 记录已标明撤回）
│  └─ evidence/                   # X0/X1/WPS/XB0/XB1/XB2 证据
├─ AGENTS.md                      # 当前工作约定
├─ .tmp/                          # 临时构建/实验产物（gitignore）
└─ .xbuild/                       # X0 旧内部缓存（gitignore；不是发布目录）
```

## 文档入口

- **当前执行先读：** [策略 v0.4](docs/00-开发策略.md)、[ADR-0006 方向更正](docs/decisions/0006-撤回xcc0改走半原最小闭环.md)、[ADR-0007 自举倒推](docs/decisions/0007-自举倒推起步与XB1需求表.md)、[ADR-0008 XB1 历史实验](docs/decisions/0008-XB1首片-int变参与printif整数输出.md)、[ADR-0011 XB2 有界 int 与输出口径](docs/decisions/0011-XB2有界int与输出口径.md)、[ADR-0009 标准库定义第一版](docs/decisions/0009-标准库与函数定义第一版.md)、[ADR-0010 逐项补空汇入 v0.2](docs/decisions/0010-逐项补空与标准库定义v0.2.md)、[ADR-0012 内核编译库定义起步](docs/decisions/0012-内核编译库定义起步.md)、[XB1 倒推需求表 v0.2](docs/specs/XB1-自举倒推需求表.md)、[标准库与函数定义 v0.2-draft](docs/specs/X-标准库与函数定义-v0.2.md)、[定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md)、[内核编译库定义 v0.1-draft](docs/specs/X-内核编译库定义-v0.1.md)。
- **证据：** [XB2 有界 int 与输出口径](docs/evidence/XB2-有界int与输出口径-2026-12-19.md)（含 [JSON](docs/evidence/XB2-有界int与输出口径-2026-12-19.json)）、[XB1 历史首片](docs/evidence/XB1-首片-int变参求和-2026-12-15.md)、[XB0 半原接线](docs/evidence/XB0-半原接线首片-2026-12-15.md)。
- **仍有效的边界/定义：** [并线协议](docs/01-并线协议.md)、[ADR-0005 借用与换血原则](docs/decisions/0005-原始阶段先借C族与Python再独立.md)、[ADR-0004 Aster 手写 astdio.xh](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)、[命名/文件角色 ADR-0001/0002](docs/decisions/)。
- **X1 Word：** [原始标准库与原始函数定义 v0.1-draft](docs/specs/X1-原始标准库与原始函数定义-v0.1.docx)；结构/WPS 证据在 `docs/evidence/`。是草案+Aster 原文，不是冻结标准或实现。
- **历史与账本：** [历史册](docs/history/历史册.md)、[存储账本](docs/STORAGE-LEDGER.md)。

## 存储红线（始终有效）

- 只写 `D:\office\X`；AsterAI 目录只读，不改系统盘/全局工具链/D 盘根。Aster Word 原稿只读，绝不原地重建覆盖。
- D 盘可用必须始终 ≥ **100GiB（107,374,182,400 B）**；X 常态 ≤ **50GB（50,000,000,000 B，十进制）**。超基线只允许具名实验并登记，绝不破 100 GiB。
- 最近快照（`2026-12-19T12:41:44+08:00`，内核库定义准备文档落盘后、提交前终检；`tools/xdisk.py --json`）：X 已用 `5,144,312 B≈4.9060 MiB`；D 盘可用 `188,402,851,840 B≈175.4638 GiB`，距 100 GiB 底线余量 `81,028,669,440 B≈75.4638 GiB`；ok/floor/baseline 全 true，无活跃超基线实验。该阶段仅文档与旧基线复跑（145 条中 144 通过、1 既有跳过），无新下载、无第三方 Python 包、CPU-only；详细记录见 [存储账本](docs/STORAGE-LEDGER.md)。

## 下一步：当前还缺什么（2026-12-19 15:40）

**Aster 于15:39明确“提问式补全，若存在争议，优先以简单编译方式补全”：恢复逐项提问；遇到争议优先给简单、直接可编译的选项，由 Aster 确认。下列是待补缺口，不自行代答。**

1. **语言合同未冻结。** 标准库/函数只有 `v0.2-draft`，内核编译库只有 `v0.1-draft`；语法尚无完整 BNF，`headed/headless` 共享核心、类型系统、作用域/生命周期、模块/导入、错误模型仍未冻结。标准库重要 U 包括：`int/loint` 端点开闭与溢出精确表现，`floats/dabou/float` 位宽与规则，`sum` 与多参样本关系，`ruturn/rututn`、`for i in`、`printif` 换行/返回值、`scunif/ifinput`、`andifs/afts`、`ifos/rootos` 权限边界、`===`/`&`/`=&=` 精确语义、`astdio.xh` 格式/导入。
2. **内核编译库几乎没有成员定义。** 当前只有 `asdrd.xh`/`asdrt.xh` 文件角色与 `drdit` 暂定办法/范围/部分重复规则；缺成员全集、完整签名/返回/错误、五范围词精义、权限模型与边界、一般/受限/root 关系、`drt` 与 `rtif` 组合、25i“局参包含”等未释口径；不把这些名称当可用权限实现。
3. **编译器实现很小，离自举很远。** 最新仅 `xb2.py` 固定求和形状：有界 `int` 字面量/固定参数 `sum`/嵌套调用/`printif` 整数输出与溢出诊断。尚无一般变量/赋值/一般表达式、返回、条件、循环、字符串、`list`、浮点、`loint`、输入、文件、模块/库、无头表面或递归/任意函数。旧 XB0/XB1 仅历史接线/旧口径回归。
4. **没有自有标准库或内核实现。** `printif`/诊断仍借生成 C++/CRT；无自有 `astdio` 函数/库文件，`asdrd.xh`/`asdrt.xh` 未实现；库实验必须由 X 自己写，借用不能冒称完成。
5. **没有自举链与工具链收尾。** 没有能编译自身源码的 X 编译器、没有 X 写的 xcc、没有自有后端/运行时；`.xc/.xd/.exe/.apk` 的具体格式/打包/ABI、跨平台、Android/GPU/AI 都未定义或未实现。当前 145 条测试（144 过、1 既有跳过）只证明小实验和旧回归，不是完整语言/标准库一致性。
6. **补问顺序与简单编译原则：** 先问直接阻碍最小编译器/验收的语义，再问外围库与打包；每题给出推荐（优先简单、直接可编译）与必要备选，由 Aster 确认。已确认条目转成“定义→验收用例→实现位置→证据”的覆盖矩阵；未获确认的新语法/库/权限仍不擅自实现。
