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

1. 策略是 **双模式、一个主体**（v0.2，Aster 2026-12-15 13:15 定方向）：`.x` 是唯一已实现的源码类，首行显式声明 `#x headed`（有头 C 风格，g++ 托管）或 `#x headless`（无头 Python 风格，CPython 托管）；两种模式先共用 `x.py` / `tools/xcore.py` 的调度主体。`#x headed` / `#x headless` 的具体写法是实现层工作假设，待 Aster 确认，不得写成已由 Aster 拍板。v0.1 的“两方言一焊缝、`.xc` 即 C++20 源文件、先做 DLL/ctypes 焊点”**已撤回**，详见 `docs/decisions/0001-*.md`、`0002-*.md`。
2. 五类语言制品只用 Aster 给定的名字：源码 `.x`、库 `.xc`、扩展与兼容模块 `.xd`；允许的打包输出 `.exe`、`.apk`。X0 只真正运行 `.x`；`.xc/.xd` 仅保留分类并明确拒绝，**不得**假实现、造空壳格式或把 `.xc` 再当 C++ 源文件；`.xbuild` 里的 exe 是内部缓存，不是可分发打包。`.xc/.xd` 的角色定义与打包优先级待 Aster 确认（策略 §9 的 D-01～D-04）。
3. 当前阶段只用 Python 标准库 + g++；不引入第三方 Python 包，不自造 VM/解析器/自举/Android 打包/GPU 功能；不假设 g++ 在 PATH（本机在 `D:\Dev\C-MSYS\ucrt64\bin\g++.exe`，Python 在 `D:\Dev\Python\python.exe`）。先通过当前阶段闸门再做下一阶段；未过 X1 不写 `.xc` ABI/.xd 格式，未过 X0 不扩语法。
4. 新增行为必须带测试；先写可运行的最小实现再扩。测试命令：
   `D:\Dev\Python\python.exe -B -m unittest discover -s tests -v`（从 `D:\office\X` 运行；也可加 `-B` 避免写 `__pycache__`）。
5. 不编造结果。没有跑过的只能说“假设/计划”；性能数字必须写清环境与命令；失败、跳过与不利数据也要进证据包；每个阶段以命令、输出、测试、测速收尾。X0 仍由宿主托管，不叫原生自研/自举。
6. 不把 Aster 的理论设想改成自己的结论；重大取舍（模式形态、`.xc/.xd` 语义、打包方式、引入 X 自有语法/运行时、改变存储口径）待 Aster 确认，并写 `docs/decisions/NNNN-*.md`。按 AsterAI 历史册的方法推进：一个变量、冻结回归、版本证据、失败留档、保留胜利火种。
7. 每个阶段更新 `README.md` 状态、`docs/history/历史册.md`、证据包与账本，保持文档与代码一致。

## 四、署名与权限

- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**；第二署名（代码开发支持）：**DSH Agent**。两个身份不合并、不互相替代，不冒充 Aster 做个人提交或决定。
- AsterAI 的既有 AGENTS 规则（工作区优先实机需申请、红区、额度记账等）只约束 AsterAI 工作；本仓库不复制其预算体系，但对用户 token/费用仍如实说明，不擅自做付费云端调用。
