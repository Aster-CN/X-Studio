# X 编程语言

Aster 开源计划第二项目的工作区：`D:\office\X`。

第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
第二署名（代码开发支持）：**DSH Agent**

## 当前状态（2026-12-15 16:00 左右）

- **方向更正（[策略 v0.4](docs/00-开发策略.md)、[ADR-0006](docs/decisions/0006-撤回xcc0改走半原最小闭环.md)）：** Aster 15:38 否定“继续给 xcc0 堆小语法”的路线，15:40 指示“删，我们没有那么大的冗余，开始下一次实验”。旧 `xcc0` S0–S2 的代码、测试、示例、证据与临时产物已从当前仓库删除；不保留为当前编译器、自动回归或“火种”。Git 历史仍可查，旧历史册阶段只作教训记录。
- **总目标不变：** 自己的编译器、自己的库、自己的标准函数；简单易懂，下可到底层、上可到 AI；有头/无头共享一个静态核心。**先做半原编译器，再逐个换血；库实验用自家的**（ADR-0005 原则继续有效）。
- **起步路线已获 Aster 批准（15:59）：** “[自举倒推] 好主意，先这样做吧，起步之后才可能有未来规划。” DSH 已形成 [XB1 起步 · 自举倒推需求表](docs/specs/XB1-自举倒推需求表.md) 与 [ADR-0007](docs/decisions/0007-自举倒推起步与XB1需求表.md)：把词法/语法/检查/发射的真实需要，对到 Aster 第一手名字，标清缺的定义；按 **XB1 能计算的 X → XB2 有数据的 X → XB3 能读源码的 X → XB4 能编译自己的 X → XB5 换血** 走。**本步只产出了需求表，未新增编译器功能；XB1 的三项 blocker 见下表 §4，等 Aster 裁定后才写源码。**
- **当前真正新增的是 XB0“半原接线”首片（实验性，不是完整 X）：** `xb0.py` 用 Python 写了一个很小的**自有前端**（词法、AST、静态检查与诊断），识别 Aster 审定名的 `dif` 零参数函数缩进定义、`printif("字符串")`、零参数调用与 `#x headed`；发射自有 C++ 文本，**借用本机 g++ 16.2.0** 生成 Windows x86-64 PE32+ 并实跑。
- **XB0 实测：** `examples/xb0_first.x`（255 B）→ `.tmp/xb0-first.exe`（39,979 B，SHA-256 `9cdd3eca68b7dbbcce5d55928e456490046609f88fb11c058c6569a45953889a`），exit 0；stdout 是两行 UTF-8/ASCII 字节，LF、无 NUL。探针实跑并记哈希后已清理临时 `.exe`/生成 C++，按需可用下方命令重建：
  - `XB0 half-native | dif + printif`
  - `X front end -> borrowed g++ -> native exe`
- **测试：** `tests/test_xb0.py` 21 条全过（含真实 g++→PE→运行、UTF-8/转义、无 g++ 的纯前端 `emit-cpp`、诊断与失败边界）。全量 **94 条中 93 通过、1 条既有符号链接权限跳过**（21.481 s，exit 0）；X0 原基线仍 69 条中 68 通过、1 跳过。
- **XB0 的边界必须说清：** 没有整数/变量/参数/返回/控制流/数组/指针/`ste`/`list`；没有无头模式、没有 X 写的标准库、没有 `.xc/.xd/.apk`、没有自举。`printif` 在 XB0 里由生成 C++ 的 `std::fwrite`+CRT 临时输出，明标 **借宿主（计划退出）/ 宿主脚手架，不是自有 astdio 实现**。XB0 只是新工作方式的第一条接线探针，非完整编译器、非 G2/G4 通过。
- **X1 规格仍在：[`X1 原始标准库与原始函数定义 v0.1-draft`](docs/specs/X1-原始标准库与原始函数定义-v0.1.docx)。** DSH 起草的 9 模块/69 函数表仍是待审草案；**Aster 14:27 在同一 Word 末尾亲手加页的《有头模式基本库：astdio.xh》是第一手原文，优先于 DSH 草案**（25 页；逐字登记 [ADR-0004](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)）。绝不原地重建覆盖 Aster 原文；WPS 是唯一版式验收。它尚未冻结，也不是实现。
- **X0 参考原型还在：** `x.py`/`tools/xcore.py` 由 CPython 与 g++ 托管，只作旧参考/行为 oracle，不是新编译器、不是自有工具链。

## 路线速览

| 层次 | 目标 | 当前事实 |
|---|---|---|
| 编译器 | 自己的前端/语义、后端与自举 | **XB0 半原接线首片**：自有小前端解析 `dif`/`printif` 零参数子集，借 g++ 后端；这是实验，不是完整 X 编译器 |
| 自有库/标准函数 | `core`/`std`、Aster 的 `astdio.xh`，X 实现、有契约测试 | Aster 手写定义已登记；尚无 X 写的可用标准库，XB0 的 `printif` 只是宿主脚手架 |
| 底层开发 | 指针、手工内存、布局、ABI、线程、OS 调用 | 目标（X5 方向）；XB0 不支持，不声称已会 |
| AI 编程 | 高层无头表面、CPU 数值/张量、可选 `.xd` 加速 | 目标（X6 方向）；尚无实现/GPU |

路线台阶：X0 参考原型（已有）→ X1 规格（进行中）→ **XB0 新方式接线实验（首片通过）** → 真实小子集/自举积木 → 半原编译器的更多真实能力 → X 自写编译器自举 → 换血独立 → 底层与 AI。每个切片都先问“为自举哪一步服务、对应哪条 Aster 定义、哪些自有/借用、怎么验收”，不再按 DSH 自己的 C 直觉堆语法。

## XB0 半原接线实验（当前可运行）

```powershell
# 1) 只跑自有前端并看生成的 C++ 文本（不调用 g++）
& 'D:\Dev\Python\python.exe' -B -X utf8 xb0.py emit-cpp examples\xb0_first.x -o .tmp\xb0-first.generated.cpp

# 2) 自有前端 -> 生成的 C++ 文本 -> 借 g++ 编译 -> 原生 exe（只在 D:\office\X\.tmp）
& 'D:\Dev\Python\python.exe' -B -X utf8 xb0.py build examples\xb0_first.x -o .tmp\xb0-first.exe
& '.\.tmp\xb0-first.exe'
# 实跑 exit 0，stdout：
# XB0 half-native | dif + printif
# X front end -> borrowed g++ -> native exe

# 3) XB0 专项回归
& 'D:\Dev\Python\python.exe' -B -X utf8 -m unittest tests.test_xb0 -v
```

**XB0 实验性语法假设（未冻结，不代表 X 完整语法）**：UTF-8 源码；首个非空行必须 `#x headed`（`#x headless` 明确报 `XB1002` 未进入本片）；顶格 `dif name():` 定义零参数函数、函数体缩进一层（只允许空格，禁 tab、缩进须一致、不能嵌套 `dif`）；函数体内只有两种语句：`printif("双引号字面量")`（支持 `\\ \" \n \r \t \0` 转义和 UTF-8 字节，不自动加换行）或零参数函数调用 `name()`；支持整行/行尾 `#` 注释；必须有 `dif main():`。语法错误统一带 `X` 文件定位，CLI 前端错误 exit 2；g++/发射后端失败 exit 3。`emit-cpp` 不需要 g++。

**归属：** 自有=Python 前端/AST/静态检查/C++ 文本发射与回归；借宿主（计划退出）=g++ 编译/ABI/链接、生成的 C++ 运行时 `fwrite`/CRT/Windows 输出边界、Python 解释器驱动；无第三方 Python 包、无新下载、无 GPU。未写/未验证：整数运算、变量、参数、返回、控制流、数据容器、无头、自有标准库、自研后端、自举。

## X0 旧参考原型命令（仍在，只作参考）

```powershell
& 'D:\Dev\Python\python.exe' -B x.py doctor
& 'D:\Dev\Python\python.exe' -B x.py check examples\parity_headed.x
& 'D:\Dev\Python\python.exe' -B x.py run examples\parity_headless.x
& 'D:\Dev\Python\python.exe' -B x.py run examples\parity_headed.x
& 'D:\Dev\Python\python.exe' -B -X utf8 -m unittest discover -s tests -v
```

X0 规则：`.x` 首个非空行显式 `#x headed` 或 `#x headless`（工作假设）；headed 借 g++ C++20 编译到 `.xbuild/*.exe` 内部缓存，headless 由 CPython 直接运行；`.xc/.xd` 只分类保留、`x run` 返回未实现 3；不是安全沙箱。X0 不参与 XB0 的验收，也不得说成本项目新编译器。

## 目录（当前）

```text
X/
├─ xb0.py                     # 新实验：自有小前端 + 借 g++ 后端的半原接线（非完整 X）
├─ x.py                       # X0 旧原型入口（参考）
├─ tools/
│  ├─ xcore.py                # X0 分类/模式/宿主调度/缓存
│  ├─ xdisk.py                # 只读存储守卫：D>=100GiB、X<=50GB
│  ├─ x1_spec_content.py      # DSH 69 函数旧草案规范数据（只可生成 Aster 加页前旧稿）
│  ├─ build_x1_core_spec.py   # 必须走防覆盖守卫；默认拒绝覆盖 Aster 手写原稿
│  ├─ check_x1_core_spec.py   # 重开校验生成稿并写证据 JSON
│  ├─ x1_docx_guard.py        # 只读识别 Aster 手工增补，防旧内容覆盖
│  └─ check_x1_wps_pdf.py     # 校验 WPS 导出 PDF 并写兼容性证据
├─ examples/xb0_first.x       # XB0 真实名字最小接线示例
├─ examples/parity_*.x        # X0 旧参考示例
├─ tests/                     # test_xb0 + test_xdisk/test_xcore/test_cli/test_x1_spec_docx
├─ docs/
│  ├─ 00-开发策略.md          # v0.4 方向更正稿（当前）
│  ├─ 01-并线协议.md          # AsterAI 协调与资源红线
│  ├─ STORAGE-LEDGER.md       # 存储测量与阶段账
│  ├─ decisions/              # ADR-0001..0007（0007 自举倒推起步）
│  ├─ specs/                  # Aster 定义 Word 原文 + WPS PDF；XB1 自举倒推需求表
│  ├─ history/历史册.md       # 阶段事实与教训（旧 xcc0 记录已标明撤回）
│  └─ evidence/               # X0/X1/WPS/XB0 证据
├─ AGENTS.md                  # 当前工作约定
└─ .xbuild/                   # X0 内部缓存（gitignore；不是发布目录）
```

## 文档入口

- **当前策略（先读）：** [开发策略 v0.4](docs/00-开发策略.md)、[ADR-0006 方向更正](docs/decisions/0006-撤回xcc0改走半原最小闭环.md)、[ADR-0007 自举倒推起步](docs/decisions/0007-自举倒推起步与XB1需求表.md)、[XB1 自举倒推需求表](docs/specs/XB1-自举倒推需求表.md)、[XB0 接线证据](docs/evidence/XB0-半原接线首片-2026-12-15.md)。
- **仍有效的边界/定义：** [并线协议](docs/01-并线协议.md)、[ADR-0005 借用与换血原则](docs/decisions/0005-原始阶段先借C族与Python再独立.md)、[ADR-0004 Aster 手写 astdio.xh](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)、[命名/文件角色 ADR-0001/0002](docs/decisions/)。
- **X1 Word：** [原始标准库与原始函数定义 v0.1-draft](docs/specs/X1-原始标准库与原始函数定义-v0.1.docx)；结构/WPS 证据在 `docs/evidence/`。Word 是草案+Aster 原文，不是冻结标准或实现。
- **历史与账本：** [历史册](docs/history/历史册.md)、[存储账本](docs/STORAGE-LEDGER.md)、[X0 主体开机证据](docs/evidence/X0-主体开机-2026-12-15.md)。

## 存储红线（始终有效）

- 只写 `D:\office\X`；AsterAI 目录只读，不改系统盘/全局工具链/D 盘根。
- D 盘可用必须始终 ≥ **100GiB（107,374,182,400 B）**；X 常态 ≤ **50GB（50,000,000,000 B，十进制）**。超基线只允许具名实验并登记，绝不破 100GiB。
- 当前无新下载、无第三方包、无活跃超基线实验；CPU-only。大动作前 `tools/xdisk.py --need <大小>` 预检；最近快照见账本。

## 马上做什么

1. **按已批准的自举倒推表起步：** 先请 Aster 裁定需求表 §4 的三项 XB1 blocker——最小 `dif` 形状（参数/返回/局部）、`int` 的范围与起步运算/溢出/除零口径、`printif` 可输出的类型与换行；获准或修改后只实现 XB1（服务“函数接收数据→计算→返回→调用者使用”）。未获定义不自行补 C/Python 语义、不复活 xcc0、不一次铺数组/指针、不把需求表当语法已冻结。
2. **继续 X1/Spec 对齐但不重复造文档：** Aster 第一手 Word 原文最高，未决的别名/权限/签名等 Aster 批注；DSH 69 表不拿来覆盖。WPS 是唯一版式验收。
3. **库实验用自家 X 实现**并单独留证据；XB0 `printif` 只是临时宿主脚手架，不是标准库。每小步以命令、实际输出、测试、哈希、证据、账本和失败边界收尾。

> 目标不变、路线更正：**先把真实 X 表面接到能工作的半原链路上，再倒推自举积木、逐件换血；不再把手写 x86 的 C 风格玩具说成接近 X。**
