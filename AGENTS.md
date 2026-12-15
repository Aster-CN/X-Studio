# X 编程语言 · 工作约定（给在本仓库工作的代理）

本仓库是 Aster 开源计划第二项目 X 的工作区：`D:\office\X`。动手前先读本文件、`docs/00-开发策略.md`、`docs/01-并线协议.md`、`docs/history/历史册.md`、最新的 `docs/decisions/`。

## 一、目录边界（先于一切）

1. **只写 `D:\office\X` 内。** 项目代码、文档、测试、缓存、临时产物都在这里；临时目录用 `D:\office\X\.tmp` / `.testtmp`（自己 `os.makedirs`），不要用系统盘。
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

1. 总目标是策略 v0.3（Aster 2026-12-15 13:31 明确）：**自己的编译器、自己的库、自己的标准函数；简单易懂，下能到底层开发，上能到 AI 编程。** 长期路线是统一静态核心（headed C 风格 / headless py 风格共享 AST/HIR、ABI、标准库）→ Python 种子 `xcc0`（自有前端/后端/代码生成）→ X 自写 `xcc1` 自举 → 底层深化与 AI 库。v0.2 的“借宿主原型/不自造编译器”路线已撤回；`docs/00-开发策略.md` v0.3 与 ADR-0003 为准。
2. **当前并行推进 X1 规格与 X2 `xcc0` 的小步纵切；不是大规模铺编译器，更不是已完成。** A-01～A-05 已于 2026-12-15 13:41 获 Aster“准了”；Aster 14:12/14:51 已说“确定后开工”并审定命名。`xcc0.py` 已有真实 **S0 首片**：自有词法/语法/类型检查/线性 IR/x86-64 代码生成，借系统 `as/ld` 生成并运行 Windows x64 原生 `.exe`（证据 `docs/evidence/Xcc0-首片-2026-12-15.md`）。完整自研汇编器/链接器、X 写成的运行时/标准库、无头模式、自举均未实现；不得把探针写成完整编译器或标准库完成，也不得据此一次铺开大语法。Aster 手写增补与命名细节见 rule 10；旧稿在 `docs/specs/X1-原始标准库与原始函数定义-v0.1.docx`，**Aster 14:27 亲手加页的 `astdio.xh` 第一手定义（ADR-0004，保存后 25 页）原文优先，不校正原稿、不拿旧 69 表覆盖；未决签名/权限边界等待 Aster。** 每次只扩可验收的小切片，不下载 LLVM/Android/第三方包。
3. **X0 只是参考原型/oracle；`xcc0` 才是自有种子编译器。** `x.py` / `tools/xcore.py` 由 CPython 与 g++ 托管，不进入自主工具链验收；其 `.x` 模式头 `#x headed|headless` 是工作假设，`.xc/.xd` 仍只分类保留并明确拒绝。`xcc0.py` 的用户程序不交给 g++/CPython 转译：S0 只借系统 GNU `as/ld`，`printif` 转十进制/写 stdout 是编译器发射的汇编种子助手，最终须用 X 重写为自有标准库；不得把借宿主运行说成“自有编译器完成”，也不得把 X0 的 Python 兼容/C++ 编译当作 v0.3 兼容承诺。
4. **五类制品边界：** `.x` 源码、`.xc` 库、`.xd` 扩展与兼容模块、允许的打包输出 `.exe`/`.apk`。v0.3 提议 `.xc` = 自有编译器生成的 X 库容器、`.xd` = 稳定模块 ABI 的动态扩展/兼容模块、`.exe` = 本机可执行分发物、`.apk` = Android 目标可用后的安装包；角色与“Windows x86-64 `.exe`/`.xc` 先行、`.xd`/`.apk`/GPU 后置”已随 A-05 获原则批准，具体格式仍是待 G1 冻结的 X1 规格，**未确认不实现、不造空壳、不假装已能打包**。`.xbuild/*.exe` 是 X0 内部缓存；`examples/xcc0_native_probe.exe` 是 X2 S0 实验产物，二者都不是稳定发布包。
5. **依赖纪律：** 不引入第三方 Python 包、不假设 g++/clang/LLVM 在 PATH（本机 g++ 在 `D:\Dev\C-MSYS\ucrt64\bin\g++.exe`，Python 在 `D:\Dev\Python\python.exe`；系统 `as/ld` 2.47 已由 `xcc0` S0 实际验证可编码/汇编/链接 PE）。种子阶段允许借系统 `as/ld` 并在证据中明示；不允许把转译给 g++/CPython 当作自有编译器替代。GPU/Android/AI 加速器后置且须 Aster 批准，不擅自下载/安装。
6. 新增行为必须带测试；先写可运行的最小垂直切片再扩。测试命令：
   `D:\Dev\Python\python.exe -B -m unittest discover -s tests -v`（从 `D:\office\X` 运行；也可加 `-B` 避免写 `__pycache__`）。
7. 不编造结果。没有跑过的只能说“假设/计划”；性能数字必须写清环境与命令；失败、跳过与不利数据也要进证据包；每个阶段以命令、输出、测试、测速收尾。每组件标注 `自有 / 借宿主（计划退出）/ 系统工具 / OS边界`；G4 自举验收前不能自称“自有编译器/标准库完成”。
8. 不把 Aster 的理论设想改成自己的结论；A-01～A-05 已获批准并有 `docs/decisions/NNNN-*.md` 留痕。尚未冻结的事项（`.xc/.xd` 具体格式、打包、语法变更、原始库 Q-01～Q-06 工程默认、存储口径）仍须 Aster 批注/确认后才能冻结。按 AsterAI 历史册的方法推进：一个变量、冻结回归、版本证据、失败留档、保留胜利火种。
9. 每个阶段更新 `README.md` 状态、`docs/history/历史册.md`、证据包与账本，保持文档与代码一致。X0 原测试基线（69 条中 68 通过、1 跳过）必须仍能复跑；加入 4 条 X1 DOCX 保护/兼容回归后 73 条中 72 通过、1 跳过；再加入 8 条 `xcc0` S0 前后端/原生执行回归后，**全量 81 条中 80 通过、1 跳过（符号链接权限）**。只改文档/规格不冒充新增编译器功能。`tools/x1_spec_content.py` 与 `tools/build_x1_core_spec.py` 只能生成 **Aster 加页前的旧稿**：Aster 已在当前交付 Word 末尾亲手增补第一手 `astdio.xh` 定义（ADR-0004），优先于旧草案，绝不能原地重建覆盖。`tools/x1_docx_guard.py` 只读检测增补，生成器见标记或无法读取现有文件即拒绝写入；要生成新版本须使用新输出路径并把 Aster 原文纳入新内容源。文档自检用 `tools/check_x1_core_spec.py` 重开校验并更新证据 JSON，不手改生成稿的旧正文。**Word 版式验收只以 WPS 为准**（Aster 2026-12-15 要求）：新版须在 WPS 打开/保存/导出，核对页数、无空白孤页、表格列宽正常；`check_x1_wps_pdf.py` 留兼容性证据。LibreOffice 或 python-docx 能打开不代表 WPS 正常；固定布局表格必须保持合法 `tblGrid/gridCol` 宽（回归见 `tests/test_x1_spec_docx.py`）。

10. **命名已由 Aster 审定（最终 2026-12-15 14:51，详见 ADR-0004）。** 仅 `wlier→while`、`fulaot→float`、`ste→str` 三项为 Aster 认可的原意笔误，可改并须在新代码/新文档使用正式名。其余保持 X 风：`printif`、`scunif/ifinput`、`andifs`、`dif`、`int`、`fulaots/dabou`、`if/ifs……elif/else`、`for`、`loint`、`list`、`afts`、`ifos`、`rootos`（完整名，简写 `rtos`）；不得把 `printif`/`dif`/`dabou` 等自动纠正成标准词，也不得因字面与 C/Python 同名就推定宿主语义。原 Word 与原文引用保留来源拼写，新生成内容按审定表。Aster 已说“确定后开工”，允许开展 `xcc0` 的小型垂直切片；不等同 G1 全部冻结，不一次铺大语法。

## 四、署名与权限

- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**；第二署名（代码开发支持）：**DSH Agent**。两个身份不合并、不互相替代，不冒充 Aster 做个人提交或决定。
- AsterAI 的既有 AGENTS 规则（工作区优先实机需申请、红区、额度记账等）只约束 AsterAI 工作；本仓库不复制其预算体系，但对用户 token/费用仍如实说明，不擅自做付费云端调用。
