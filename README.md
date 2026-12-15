# X 编程语言

Aster 开源计划第二项目的工作区：`D:\office\X`。

第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
第二署名（代码开发支持）：**DSH Agent**

## 当前状态（2026-12-15 17:44 左右）

- **方向（[策略 v0.4](docs/00-开发策略.md)、[ADR-0006](docs/decisions/0006-撤回xcc0改走半原最小闭环.md)）：** 自己的编译器、自己的库、自己的标准函数是终点；当前先做半原——自有语言前端/语义边界，借已获准的 C 族 g++ 后端和 Python 工具，以后再逐个换血、走向自举。库实验必须由 X 自己实现。旧 `xcc0` 已按 Aster“删”的要求删除，不恢复为参考/火种。
- **XB1 能计算的 X · 第一片已实现（16:19–16:23）：** Aster 对 DSH 提交的完整最小程序回复 **“合法，输出结果应为6，此仅为示例”**。该样本现在由 [`xb1.py`](xb1.py) 的自有小前端解析，发射受限 C++20 模板折叠文本，借本机 g++ 16.2.0 生成 Windows x64 PE32+ 并实跑：**exit 0，stdout 原始字节 `36`（仅 ASCII `6`），stderr 空**。
- **XB1 实测：** `tests/test_xb1.py` **22 条全过**（4.292 s）。全量 **116 条中 115 通过、1 条既有符号链接权限跳过**（26.412 s，OK）。XB0 原 21 条与 X0 旧基线仍被全量回归覆盖。完整证据：[XB1 首片证据](docs/evidence/XB1-首片-int变参求和-2026-12-15.md) 与 [JSON](docs/evidence/XB1-首片-int变参求和-2026-12-15.json)、[ADR-0008](docs/decisions/0008-XB1首片-int变参与printif整数输出.md)。
- **XB1 当前的边界（实验口径，未冻结）：** 只支持可选的 `#x headed`；`dif 名称（int/int……）：` + 一行缩进体 `名称=a+b+……`；`printif(整型表达式)`。只接受非负 64 位整数字面量，结果按无符号模 2^64 求和（避免借来 C++ 的有符号溢出 UB），`printif` 输出无符号十进制、不自动换行、无返回值。实参最少 2 个、不限量；支持嵌套调用和多函数。支持 `#` 注释；全角 `（）：，……` 与 ASCII `()`, `...` 两种标点输入等价；不做拼写纠正，`falot`/`fulaot`/`float` 不偷换为 `int`。**尚无**负数、减法/乘法/除法/取余/比较、变量与局部规则、显式返回/递归、`str`/`list`/条件/循环、输入/文件/OS 权限、无头表面、自有标准库、`.xc/.xd/.apk`、自举或 G4。**不是完整 X、不是完整半原编译器、不是库实验成果。**
- **XB0 半原接线首片保留：** [`xb0.py`](xb0.py) 只解析 `#x headed`、零参数 `dif`、`printif("字符串")` 与零参数调用，证明更小的接线也能实跑；21 条专项仍全过。`printif` 在 XB0/XB1 中目前都借生成 C++ 的宿主输出/CRT 脚手架，**不是自有 `astdio.xh` 实现**。
- **X1 规格仍在：** [《X1 原始标准库与原始函数定义 v0.1-draft》](docs/specs/X1-原始标准库与原始函数定义-v0.1.docx)。DSH 的 9 模块/69 函数表仍是待审草案；**Aster 14:27 在同一 Word 末尾亲手加页的《有头模式基本库：astdio.xh》是第一手原文，优先于 DSH 草案**（25 页；逐字登记 [ADR-0004](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)）。绝不原地重建覆盖原文；WPS 为唯一版式验收，尚未冻结、不是实现。
- **标准库与函数定义第一版已成稿（16:29–16:32）：** Aster 指示“先把标准库和函数定义出来”。新增独立草案 [《X 标准库与函数定义 v0.1-draft》](docs/specs/X-标准库与函数定义-v0.1.md) 与 [ADR-0009](docs/decisions/0009-标准库与函数定义第一版.md)：把第一手 `astdio.xh` 的 16 项（`XSTD-001…016`）按名称/角色/证据等级编目，分开记类型、控制、定义机制与可调用入口；把 Aster 已确认的 `sum` 定为第一个标准函数种子 `XFN-0001`；`printif`、`scunif/ifinput`、`andifs`、`afts`、`ifos`、`rootos` 登记为角色级接口 `XFN-B01…B06`，签名/语义未定不强写。**这是定义草案，不是冻结规格或实现声明：未新增代码/函数名；除 `sum` 的 XB1 种子外，没有新的可运行标准函数，`printif` 仍借宿主脚手架，没有自有 `astdio` 实现。** 未改 Aster 原 Word。
- **标准库与函数定义 v0.2-draft（16:33–17:44）：** Aster 以填空方式逐项补答，原文逐条存入 [定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md)，整理为 [《X 标准库与函数定义 v0.2-draft》](docs/specs/X-标准库与函数定义-v0.2.md) 与 [ADR-0010](docs/decisions/0010-逐项补空与标准库定义v0.2.md)。已获第一手口径：通用函数＝可在有头和无头使用；`dif (定义体；参数):` 一般模板；`sum` 为和函数、表达式 `sum（a+b）`；省略号沿用“不限参数”旧定义；`int` 上下限 `+-2**4`、溢出报错或提示改用 `loint`；`loint` 为 `+-2**8`；其余非 `lo` 前缀整数定义 `+-2**4`；`fulaots` 更正 `floats`，`dabou` 由 C 引入且不可与 `floats` 混用；`ifos` 按新答归无头用途、有头待新函数；基本运算按编程通用定义，另录 `<==`/`==>`、`===`、`&`/`=&=` 原文例子。**仍是定义草案、未冻结、未新增实现或函数；XB1 的 uint64 模加与新版 int 边界不一致，仅保留历史实验，不是符合 v0.2 的实现。**
- **X0 旧参考原型仍在：** [`x.py`](x.py)/[`tools/xcore.py`](tools/xcore.py) 由 CPython 与 g++ 托管，只作旧参考/行为 oracle，不是新编译器或自有工具链。

## 路线速览

| 台阶 | 自举要回答的问题 | 当前事实 |
|---|---|---|
| XB0 · 真实名字接线 | 真名字能否走通自有前端 → 借 g++ → 原生实跑？ | 零参 `dif` + `printif` 字符串首片完成；21 条专项 |
| **XB1 · 能计算的 X** | 函数能否接收数据、计算、返回，结果再被调用者使用？ | **首片完成：** Aster 确认的 `int` 变参求和与 `printif` 整数显示；仅此范围，不是完整 XB1 |
| XB2 · 有数据的 X | 没有 `str`/`list`、条件、循环，能写扫描器吗？ | 尚未开工；标准库定义 v0.2 已收到一轮第一手补答，仍未冻结，细节留白继续与 Aster 对齐 |
| XB3 · 能读源码的 X | X 写的程序能否直接读完整源文件/输入？ | 尚未；输入、文件与 OS 权限待定 |
| XB4 · X 写编译器 | 编译器核心能否由 X 写成并经半原链编译？ | 目标；当前未做到 |
| XB5 · 换血/自举 | g++/Python/运行时能否逐件退出、固定点运行？ | 目标；借用不算自有，达 G4 才称独立/自举 |
| 底层 / AI | headed 底层安全通道与高层 AI 编程 | 长期方向；当前未实现 GPU/Android/AI |

## XB1 当前可运行命令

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
├─ xb1.py                         # 当前：XB1 首片自有小前端 + 借 g++ 后端的实验
├─ xb0.py                         # 先前首片：仅零参函数/字符串的最小接线
├─ x.py                           # X0 旧原型入口（参考）
├─ examples/
│  ├─ xb1_sum.x                   # Aster 16:19 确认的最小示例
│  ├─ xb0_first.x                 # XB0 探针
│  └─ parity_*.x                  # X0 旧参考
├─ tests/                         # test_xb1(22) + test_xb0(21) + X0/xdisk/spec 回归，共116
├─ tools/                         # X0 xcore、xdisk 存储守卫、X1 Word 自检/防覆盖工具
├─ docs/
│  ├─ 00-开发策略.md              # v0.4 方向更正 + XB1 执行更新
│  ├─ 01-并线协议.md              # AsterAI 协调与资源红线
│  ├─ STORAGE-LEDGER.md           # 存储测量与阶段账
│  ├─ decisions/                  # ADR-0001..0010（0010 是逐项补空汇入标准库定义 v0.2）
│  ├─ specs/                      # Aster Word 原文 + WPS PDF；XB1 需求表 v0.2；填空录；标准库定义 v0.1/v0.2
│  ├─ history/历史册.md           # 阶段事实与教训（旧 xcc0 记录已标明撤回）
│  └─ evidence/                   # X0/X1/WPS/XB0/XB1 证据
├─ AGENTS.md                      # 当前工作约定
├─ .tmp/                          # 临时构建/实验产物（gitignore）
└─ .xbuild/                       # X0 旧内部缓存（gitignore；不是发布目录）
```

## 文档入口

- **当前执行先读：** [策略 v0.4](docs/00-开发策略.md)、[ADR-0006 方向更正](docs/decisions/0006-撤回xcc0改走半原最小闭环.md)、[ADR-0007 自举倒推](docs/decisions/0007-自举倒推起步与XB1需求表.md)、[ADR-0008 XB1 首片](docs/decisions/0008-XB1首片-int变参与printif整数输出.md)、[ADR-0009 标准库定义第一版](docs/decisions/0009-标准库与函数定义第一版.md)、[ADR-0010 逐项补空汇入 v0.2](docs/decisions/0010-逐项补空与标准库定义v0.2.md)、[XB1 倒推需求表 v0.2](docs/specs/XB1-自举倒推需求表.md)、[标准库与函数定义 v0.2-draft](docs/specs/X-标准库与函数定义-v0.2.md)、[定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md)。
- **证据：** [XB1 首片](docs/evidence/XB1-首片-int变参求和-2026-12-15.md)（含 JSON）、[XB0 半原接线](docs/evidence/XB0-半原接线首片-2026-12-15.md)。
- **仍有效的边界/定义：** [并线协议](docs/01-并线协议.md)、[ADR-0005 借用与换血原则](docs/decisions/0005-原始阶段先借C族与Python再独立.md)、[ADR-0004 Aster 手写 astdio.xh](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)、[命名/文件角色 ADR-0001/0002](docs/decisions/)。
- **X1 Word：** [原始标准库与原始函数定义 v0.1-draft](docs/specs/X1-原始标准库与原始函数定义-v0.1.docx)；结构/WPS 证据在 `docs/evidence/`。是草案+Aster 原文，不是冻结标准或实现。
- **历史与账本：** [历史册](docs/history/历史册.md)、[存储账本](docs/STORAGE-LEDGER.md)。

## 存储红线（始终有效）

- 只写 `D:\office\X`；AsterAI 目录只读，不改系统盘/全局工具链/D 盘根。Aster Word 原稿只读，绝不原地重建覆盖。
- D 盘可用必须始终 ≥ **100GiB（107,374,182,400 B）**；X 常态 ≤ **50GB（50,000,000,000 B，十进制）**。超基线只允许具名实验并登记，绝不破 100 GiB。
- 17:45:01 快照（v0.2 文档落盘、基线复跑后，终补账本/提交前）：X `4,145,593 B≈3.9535 MiB`；D 可用 `199,654,227,968 B≈185.9425 GiB`，高出 100 GiB 底线约 `85.9425 GiB`；ok/floor/baseline 全 true，无活跃超基线实验。本轮只更新文档，无新下载、无第三方 Python 包、无新构建，CPU-only。

## 下一步

1. **继续把标准库/函数定义的留白逐个问清：** 以 [标准库与函数定义 v0.2-draft](docs/specs/X-标准库与函数定义-v0.2.md) §5 的 U 清单为下一轮填空底稿（端点开闭、溢出表现、浮点/`ruturn`/运算符细节等）；收到回答先原文进 [填空录](docs/specs/X-定义填空录-v0.1.md)，整理时保留冲突裁决与证据等级。未获明确前不新增第一手之外的名字、不伪造未定函数体、不冻结。
2. **保留 XB1 为历史实验，不称它符合 v0.2。** `xb1.py`/22 条旧测试/证据原样在仓库；其 `uint64` 模加/无换行/标点别名是 O 级旧实验口径，与新版 `int` 上下限不一致。Aster 明确下一项实现口径后再按 ADR 留痕，不在本轮改代码。唯一有确认样本与运行观察的标准函数种子仍是 `sum`，不是完整标准库。
3. **继续 X1/Spec 对齐：** Aster 第一手 Word 原文最高；未决别名/权限/签名待批注；DSH 69 表不覆盖它；WPS 唯一版式验收。
4. **库实验用自家 X 实现并单独留证；** XB1 `printif` 仍只是借宿主脚手架，不是标准库。每小步记录命令、原始字节、退出码、版本哈希、测试/失败与存储快照。

> 目标不变：先把真实 X 表面接到能工作的半原链路，再依自举需要逐片扩展、逐件换血；不把“能过自定义测试的小语法”冒充接近完整 X。
