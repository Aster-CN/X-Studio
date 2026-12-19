# X 编程语言 · 工作约定（给在本仓库工作的代理）

本仓库是 Aster 开源计划第二项目 X 的工作区：`D:\office\X`。动手前先读本文件、`docs/00-开发策略.md`（当前 v0.4 更正稿）、`docs/01-并线协议.md`、`docs/history/历史册.md`、最新 `docs/decisions/`（尤其 ADR-0006、ADR-0008、ADR-0009、ADR-0010）、[定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md) 与 [标准库与函数定义 v0.2-draft](docs/specs/X-标准库与函数定义-v0.2.md)。

## 一、目录边界（先于一切）

1. **只写 `D:\office\X` 内。** 代码、文档、测试、缓存、临时产物都在这里；临时目录用 `D:\office\X\.tmp` / `.testtmp`（自己 `os.makedirs`），不要用系统盘。
2. **绝不写、删、移动 AsterAI 的任何目录或文件**：`D:\AsterAI`、`D:\AsterAI-git`、`D:\AserAI-ZDF`、`D:\office\AsterAI` 等。只允许只读测量（例如统计大小）。需要对方改动 → 记录到 `docs/01-并线协议.md` 的待协调事项，由 Aster 决定。
3. **不改系统盘（C:）**、不改系统/全局工具链、不改 D 盘根；不建运行区/快照区/发布区，除非 Aster 明确批准。
4. 危险命令（递归删除、移动、覆盖）执行前必须 `Resolve-Path` 核对真实绝对路径，并确认目标在 `D:\office\X` 内且属于本仓库。

## 二、存储红线

1. **D 盘可用空间必须始终 ≥ 100GiB（107,374,182,400 B）**；任何会让它低于此线的写入都停止。这条高于所有项目额度与实验许可。
2. **X 基线 50GB = 50,000,000,000 B（十进制）。** 常态不能超基线；超基线只允许具名实验，且须在 `docs/STORAGE-LEDGER.md` 登记（目的、预估峰值、清理计划、会话），实验仍绝不能破 100GiB 底线。
3. 大动作（下载、安装、>100MB 缓存/构建、拉取语料等）之前先预检：
   `D:\Dev\Python\python.exe D:\office\X\tools\xdisk.py --need <大小>`；退出码非 0 不得继续。实验才可加 `--experiment <名字>`（命令只做预检，不代替记账）。
4. 不把超基线实验记到 AsterAI 账上，不跨线借额度；不长期后台驻留；X 当前为 CPU-only，GPU 归 AsterAI 优先。
5. 每次写盘/构建/实验后在 `docs/STORAGE-LEDGER.md` 记实际用量与结论。

## 三、开发规则

1. **总目标不变：自己的编译器、自己的库、自己的标准函数；简单易懂，下能到底层开发，上能到 AI 编程。** 长期是 headed/headless 共享一个静态核心。**当前执行以策略 v0.4 与 ADR-0006 为准；ADR-0003/0005 中保留并扩建 xcc0 的旧实施条款已撤回。** Aster 15:38 指出方向可能错了，15:40 命令“删，我们没有那么大的冗余，开始下一次实验”。不要恢复已删除的 xcc0，不要以“火种/参考/封存”名义绕过删除。
2. **当前最新实现是 XB2 有界 `int` 首片（2026-12-19，[ADR-0011](docs/decisions/0011-XB2有界int与输出口径.md)）；XB1 保留为历史实验。** Aster 于 11:56 回复“批准，引导且合作完成开发任务”，据此做 `xb2.py`：仍由 Python 小前端/静态检查/文本发射→受限 C++20→借 g++ 16.2.0 生成原生 PE。它接受可选 `#x headed`、固定签名 `dif 名称（int/int……）：` 与一行缩进体 `名称=a+b+……`；函数实参 2～16 个，前两个绑定 `a`、`b`，其余逐个从左到右追加求和；每次 `xb2_add` 按 v0.2 的 `int` 上下限 `±2**4` 检查（实验内解释为闭区间 `[-16,+16]`，正式端点开闭仍留白），越界立即向 stderr 写固定 `runtime error XBRT01: int overflow in + (...)` 文本并以 4 停止，不回绕、不饱和、不撤回已 flush 的 stdout。`printif` 只接受范围内整数字面量（可带紧邻负号）或已定义函数调用（可嵌套）；输出最短有符号十进制，无空格、分隔符或自动换行并 flush；**不接收字符串，也不存在变量、通用赋值或一般二元表达式**。原生实测：`examples/xb2_bounded_sum.x` exit0、stdout `6-161615`、stderr空；单独 `sum(16,1)`/`sum(-16,-1)` 探针 exit4、stdout空、stderr固定 LF；溢出的嵌套参数调用前已写 stdout 的字节保留。`tests.test_xb2` 29 全过、全量 **145 条中 144 通过、1 既有 skip**。首跑9失败已留档并修（模式头被注释跳过器吞、CRT CRLF、测试列号写错）。**边界：只支持可选 `#x headed`、固定求和形状的 `dif`（声明参数 2 个 `int` + 省略号，调用实参 2～16）、`int` 字面量静态范围、运行期逐步加法范围检查、`printif` 整数输出；没有普通用户变量/赋值、一般运算符表达式、字符串、显式返回、`loint`、条件、循环、输入、文件、浮点、`str`/`list`、模块、无头、自有库或自举，不称完整 X/G2/G4。** XB1 保留旧 22 专项/证据原貌，其 uint64 模加与 v0.2 `int` 范围不一致，不当作最新合规口径；继续不自动扩语法，下一刀待 Aster 明示并另立 ADR。
3. **X0 只是旧参考/prototype。** `x.py`/`tools/xcore.py` 由 CPython 与 g++ 托管，不进入新编译器验收；其 `.x` 模式头是工作假设，`.xc/.xd` 仍只分类保留并明确拒绝。X0 原测试 69 条中 68 通过、1 跳过仍要保持。
4. **五类制品边界：** `.x` 源码、`.xc` 库、`.xd` 扩展/兼容模块、允许的打包输出 `.exe`/`.apk`。`.xc/.xd/.exe/.apk` 具体格式仍是待冻结的 X1 规格，未确认不实现空壳、不假装能打包；`.xbuild/*.exe` 是 X0 内部缓存，`.tmp/xb0-first.exe`/`.tmp/xb1-sum.exe`/`.tmp/xb2-*.exe` 是实验产物，都不是稳定发布包。
5. **依赖纪律：不引入第三方 Python 包、不下载 LLVM/Android/新工具链。** 本机 Python `D:\Dev\Python\python.exe` 3.14.2，g++ `D:\Dev\C-MSYS\ucrt64\bin\g++.exe` 16.2.0（不在默认 PATH；`xb0.py`/`xb1.py`/`xb2.py` 为 g++ 子进程临时前置 PATH/TMP，不改系统/用户环境）。Aster 已批准原始阶段借 C 族（GNU g++/GCC，不另起 clang/LLVM）与 Python；借用逐项标 `借宿主（计划退出）`，不算自有/独立/G4。GPU/Android 后置且须 Aster 批准。
6. **新增行为必须带测试；先写可运行的最小垂直切片再扩。** 命令：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`（在 `D:\office\X`）。专项 `tests.test_xb2`（29 条，当前）、`tests.test_xb1`（22 条，历史回归）与 `tests.test_xb0`（21 条，接线回归）。
7. **不编造结果。** 没跑过只能说假设/计划；性能数字写清环境与命令；失败、跳过、不利数据也进证据包；每个阶段以命令、真实输出、测试、哈希、存储快照收尾。组件标 `自有 / 借宿主（计划退出）/ 系统工具 / OS边界`。XB0/XB1/XB2 的 `printif` 与 XB2 的溢出诊断当前经生成 C++/CRT 完成，是临时脚手架，**不是自有标准库完成**；库实验用自家的 X 实现。XB2 对固定求和函数的每一步加法结果做范围检查、不让宿主有符号溢出定义 X；XB1 历史 uint64 模2^64 的旧口径不得当作正式 `int` 规范。
8. **不把 Aster 的理论设想改成自己的结论；命名按第一手与 Aster 明示更正。** 已认可更正：`wlier→while`、`fulaot→float`、`ste→str`，以及补答明确 `fulaots→floats`；`dabou` 保留且由 C 语言引入、不可与 `floats` 混用。其余保持 X 风：`printif`、`scunif/ifinput`、`andifs`、`dif`、`int`、`if/ifs……elif/else`、`for`、`loint`、`list`、`afts`、`ifos`、`rootos`（全称；`rtos` 简写）。`rututn`（原 for 例）与 Aster 补答 `ruturn` 并存待确认，不自动纠正为 `return`；也不得因与 C/Python 同名就推定宿主语义。第一手后答冲突按 Aster 裁决（如 `ifos` 归无头、有头待定新函数），旧 Word 原文不改。
9. **每个阶段更新 README、历史册、证据、账本并复跑基线。** 当前全量 **145 条中 144 通过、1 旧 skip**（既有 116 中115过+新 XB2 29全过）；X0 原69中68过1skip、XB0 21、XB1 22历史口径与XB2 29均仍被覆盖；旧 test_xcc0 及 23 条回归已随删除取消，不得引用为当前基线。XB2 证据为 `docs/evidence/XB2-有界int与输出口径-2026-12-19.md/.json`。`tools/x1_spec_content.py` 与 `tools/build_x1_core_spec.py` 只能生成 **Aster 加页前的旧稿**：Aster 已在当前 Word 末尾亲手增补第一手 `astdio.xh`（ADR-0004，25 页），绝不能原地重建覆盖。`x1_docx_guard.py` 只读检测增补，生成器见标记/不能读取即拒写；要生成新版须新输出路径并将 Aster 原文纳入新内容源。检查器用 `check_x1_core_spec.py` 重开校验/写证据。**Word 版式验收只以 WPS 为准**；LibreOffice/python-docx 能打开不代表 WPS 正常；固定表须合法 `tblGrid/gridCol`（回归 `tests/test_x1_spec_docx.py`）。
10. **先做半原再换血，库实验用自家（Aster 15:03/15:06，ADR-0005 的有效部分）。** 自有优先投入语言前端/语义边界，把昂贵后端先借 g++；之后逐个替换借用件、最终自举，借用阶段不称自有完成。Aster 15:38 的更正否定的是“继续为 xcc0 堆 C 风格小语法、只借 as/ld”的旧方向，不是取消借用许可；反而要求把借来的 C 族用在正确的地方。不要再以纯自有为理由拒绝借后端，也不要让借来的 C 语义定义 X。
11. **用自举倒推，不按“还能加什么特性”推进。** 每次新实验先说明：服务自举哪一步；对应 Aster 哪条明确定义；自有/借用边界；验收的真实 X 程序、失败与边界。当前以 [《XB1 起步 · 自举倒推需求表》v0.2](docs/specs/XB1-自举倒推需求表.md)、[ADR-0007](docs/decisions/0007-自举倒推起步与XB1需求表.md)、[ADR-0008](docs/decisions/0008-XB1首片-int变参与printif整数输出.md) 与 [ADR-0011](docs/decisions/0011-XB2有界int与输出口径.md) 为口径；XB2 的正式 `int` 范围来自 v0.2 补答，端点开闭/报错具体格式/函数返回/类型扩展仍待 Aster 明示，不自动冻结/扩语法。已有 XB2 首片只是「有界 int 与输出口径」实验，不是完整 XB2。错误留档，但不要把失败写成“胜利火种”而保留冗余代码；Aster 已明确要求删就真删（Git 历史可查，不改历史）。不要先写大语法再等定义。
12. **标准库定义先行，逐项填空、原文为准（ADR-0009、ADR-0010）。** 当前底稿是 [《X 标准库与函数定义 v0.2-draft》](docs/specs/X-标准库与函数定义-v0.2.md)，Aster 每个补答原文先进 [定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md) 并以 `ask_user_question` 逐项确认；整理成定义时才分 A/B/O/U，不按 DSH 的 C/Python 直觉补齐未答。v0.2 已收录：通用函数＝有头/无头均可用；`dif (定义体；参数):` 模板与 `sum` 样本；省略号维持旧“不限参数”口径；`int` 上下限 `+-2**4` 溢出报错/提示 `loint`；`loint` `+-2**8`，其余非 `lo` 前缀整数定义 `+-2**4`；`floats` 与 C 引入的 `dabou` 不混用；`ifos` 按新答为无头、有头待新函数；以及运算符/方向赋值/恒等/链接的原始口径。仍 U 的端点开闭、溢出表现、类型细节、`ruturn`、完整 BNF/权限等继续问，不冻结、不把文字定义当实现。**没有新增第一手之外的函数名/函数体/可运行标准函数/自有 `astdio` 实现；`printif` CRT 脚手架不算库实验。** Aster 原 Word 不改、不重建覆盖；本稿用 Markdown 新版本文件，保存原稿完整。

13. **内核编译库定义准备（2026-12-19 12:38，Aster 第一手，ADR-0012）。** 新草稿是 [《X 内核编译库定义 v0.1-draft》](docs/specs/X-内核编译库定义-v0.1.md)，与标准库定义并列，原 `astdio.xh`/标准库 v0.2-draft 不改。Aster 已点名 `asdrd.xh`（一般权限内核编译库）、`asdrt.xh`（最高 root 权限内核编译库），以及 `asdrt.xh` 可使用定义函数线索 `drdit（）`“转为受限权限编译”；原文见 [定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md) §25、[ADR-0012](docs/decisions/0012-内核编译库定义起步.md)。**“准备定义全量内核库文件”是正在逐项填空的目标，草稿当前仅登记三项已知；不虚构成员、签名、函数体、权限等级或 OS 内核语义，不新建空 `.xh`/假实现，不把名字当真实 root/隔离能力。** 后续 Aster 每答一项先原文入填空录、更新草稿版本并留痕；不自动冻结或扩范围。

## 四、署名与权限

- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**；第二署名（代码开发支持）：**DSH Agent**。两个身份不合并、不互相替代，不冒充 Aster 做个人提交或决定。
- AsterAI 的既有 AGENTS 规则（工作区优先实机需申请、红区、额度记账等）只约束 AsterAI 工作；本仓库不复制其预算体系，但对用户 token/费用仍如实说明，不擅自做付费云端调用。
