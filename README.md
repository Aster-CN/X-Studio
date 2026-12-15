# X 编程语言

Aster 开源计划第二项目的工作区：`D:\office\X`。

第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
第二署名（代码开发支持）：**DSH Agent**

## 当前状态（2026-12-15）

- **战略：v0.3 · 自主工具链目标稿已写入 [`docs/00-开发策略.md`](docs/00-开发策略.md)。**
  - 总目标：**自己的编译器、自己的库、自己的标准函数**；简单易懂，下能到底层开发，上能到 AI 编程。
  - 路线：统一静态核心 + 有头/无头两副表面；Python 种子 `xcc0`（自有前端/后端/代码生成）→ X 自写的 `xcc1` → 自举 `xcc2/xcc3`。
  - 当前只是**规格设计阶段**：自研编译器、自有运行库和标准函数**尚未实现**。关键取舍 A-01～A-05 已于 2026-12-15 13:41 获 Aster 回复“准了”批准，见策略 §9。
- **X1 第一份规格草案已写入：[`X1 原始标准库与原始函数定义 v0.1-draft`](docs/specs/X1-原始标准库与原始函数定义-v0.1.docx)。** DSH 起草部分为 9 个模块、69 个候选函数（A 档 24、B 档 45），给出逻辑签名、语义契约、错误与档位。**Aster 于 14:28 前已在该 Word 末尾亲手加页，给出第一手《有头模式基本库：astdio.xh》定义；DSH 已保存原文（25 页、107,608 B）并逐字登记到 [ADR-0004](docs/decisions/0004-Aster手工增补有头模式基本库定义.md)，后续以 Aster 原文为最高依据。** Word 文档自检已适配 WPS 规范化并通过；增补前 23 页的 [WPS PDF 阅读副本](docs/specs/X1-原始标准库与原始函数定义-v0.1.pdf) 仍保留作基线。**这是草案，不是冻结标准、不是实现，也未做性能测试。**
- **可运行的是 X0 借宿主原型，不是最终编译器：** 它由 CPython 3.14.2 与 g++ 16.2.0 托管，用来验证双模式表面、命名边界、存储守卫与证据流程。保留为参考原型/行为 oracle。
- 最近一次全量验收（14:33 增补吸收后）：`73` 条中 `72` 通过、`1` 跳过（符号链接权限）；含 WPS 表格列宽回归、Aster 增补逐字保护、WPS 拆 run 覆盖守卫回归。X0 原有基线仍为 `69` 条中 `68` 通过、`1` 跳过；两例实跑输出 `X parity: 5`。X0 证据见 [`docs/evidence/X0-主体开机-2026-12-15.md`](docs/evidence/X0-主体开机-2026-12-15.md)。
- 尚无 `.xc` 库、`.xd` 扩展或可分发 `.exe`/`.apk` 的真实产物；五类后缀的角色与首阶段顺序已随 A-05 获原则批准，具体格式待 X1/G1。

## 目标速览

| 层次 | 目标能力 | 当前状态 |
|---|---|---|
| 自有编译器 | 自有词法/语法/类型/IR/代码生成、自举、本机 `.exe` | 战略与路线，待 X1 规格；X0 只借宿主 |
| 自有库与标准函数 | `core` / `std`，X 实现、有契约/测试、可在无宿主下构建 | DSH 草案已写；Aster 已增补有头基本库首手定义；尚未实现 |
| 底层开发 | 指针、手工内存、布局、ABI、线程、系统调用绑定 | 列为 X5 目标，当前不声称支持 |
| AI 编程 | 高层无头语法 + CPU 数值/张量库、可选 `.xd` 加速/互操作 | 列为 X6 目标，当前没有 AI 库或 GPU 支持 |

路线闸门：X0 借宿主原型（完成）→ X1 规格（进行中：吸收 Aster 亲手增补的 astdio.xh 定义并对齐原草案）→ X2 种子编译器首个自有原生 `.exe` → X3 核心语言/运行时/标准库 → X4 自举 → X5 底层与工具链独立 → X6 高层与 AI。每阶段以命令、输出、测试、测速和证据过闸。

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
│  ├─ x1_spec_content.py    # X1 原始标准库/函数规范数据（Word 的唯一内容源）
│  ├─ build_x1_core_spec.py # 生成 X1 Word 首稿
│  ├─ check_x1_core_spec.py # 对照源数据检查生成的 Word（含 tblGrid）并写证据 JSON
│  ├─ x1_docx_guard.py       # 只读识别 Aster 手工增补；防止旧内容源覆盖用户原文
│  └─ check_x1_wps_pdf.py   # 检查 WPS 导出的 PDF 页数/完整性并写兼容性证据 JSON
├─ examples/
│  ├─ parity_headed.x
│  └─ parity_headless.x
├─ tests/                   # test_xdisk.py / test_xcore.py / test_cli.py / test_x1_spec_docx.py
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
- **存储与并线：** [`docs/STORAGE-LEDGER.md`](docs/STORAGE-LEDGER.md)、[`docs/01-并线协议.md`](docs/01-并线协议.md)。

## 存储红线（始终有效）

- 只写 `D:\office\X`；AsterAI 目录只读，不改系统盘/全局工具链/D 盘根。
- D 盘可用必须始终 ≥ **100GiB（107,374,182,400 B）**；X 常态 ≤ **50GB（50,000,000,000 B，十进制）**。超基线只允许具名实验并登记账本，绝不破 100GiB。
- 当前无新下载、无第三方包、无活跃实验；X0 仍为 CPU-only，GPU 优先 AsterAI。大动作前用 `tools/xdisk.py --need <大小>` 预检。

## 马上做什么

1. **先按 Aster 刚加页的 astdio.xh 定义对齐规格草稿**：DSH 69 函数表暂作背景素材，不覆盖、不改写 Aster 原文；需 Aster 批注的语义空白见 ADR-0004 §4（`scunif/ifinput`、`fulaots/dabou` 的关系，`ifos/rtos` 权限边界与“均通用”的准确范围，以及签名字节级规则）。
2. 把对齐后的原始库目录连同最小自举语法/类型、headed/headless 规则、内存/错误模型、`.xc/.xd/.exe` 最小格式与验收测试清单一起作为 **G1 冻结候选**；冻结前不写大规模编译器代码。
3. G1 过后才写 **X2 `xcc0` 种子编译器**，按垂直切片产出第一个真正由自有代码生成的本机 `.exe`。

> 新目标：**自己的编译器、自己的库、自己的标准函数；简单易懂，下能到底层，上能到 AI。** 在此之前，如实写“目标/进行中”。
