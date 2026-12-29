# 原生闭环算术与不定上限实参求和 · 2026-12-29

- **决定**：ADR-0059（`docs/decisions/0059-原生闭环算术与不定上限实参求和.md`）
- **状态**：源码实现、定向/全量实测、审计已过；功能/证据提交已推 GitHub/Gitee `main`（docs 回执随后补记）
- **第一署名**：Aster-ded（Aster）；**代码开发支持**：DSH Agent
- **边界先行**：这是默认原生 `native-x64` 的闭环算术语义切片，**不是完整第一代基础库，也不是完整 X-0.1.5、全后端一致、G4 或自举完成**。

> **重要告知：早期版本、可执行程序、没有数字证书。** 编译器种子/GUI仍借 CPython/Tk；C/Python 子集外的借用回退与显式 cpp 诊断不是原生独立实现。未下载、安装、增加第三方包或付费云调用，只在 `D:\office\X` 写入。

## 1. 范围与实现

按 Aster m23990 的“先闭环出第一代完整基础库”要求，在不提前宣布整个基础库已完成的前提下，先修两项已确认语义：

1. `int`（L=2^32）和 `loint`（L=2^64）的普通二元 `+ - *` 与一元负号，在闭区间 `[-L,+L]` 按模 `2L+1` 环回。乘、加、减、负号按等比等价值规范到闭区间，避免宿主有符号溢出决定语言结果。
2. 字面量、超极限赋值、除零/取模零、显式缩窄转换和浮点值检查维持各自既有诊断，不把普通表达式闭环误写成“所有溢出都不报错”。
3. `for i in max` 在 `max == INT_MAX` 时，自动步进保留上限为终值后停止，防止控制变量环回为负数导致无限循环；体内赋值规则不变。
4. 旧式 `dif` 求和体至少两个实参，**不设 16 个实参限制**。前两项初始化和以后每项都按普通闭环加。原生后端四个寄存器参数之后，用运行时循环读取调用者栈实参，避免固定槽/固定展开漏项。
5. Python 原生兼容子集调用共用 X `int` 算术，所以 `4294967296 + 1` 的结果是 X 闭环值 `-4294967296`，而不是 Python 任意精度 `4294967297`。

**原生实现与借用边界**：默认 X 生成/运行由自有 `native-x64` 直接生成机器码与 PE，不调用 CPython/GCC/g++ 作为编译器或结果计算器；原生 loint 乘法按无符号 128 位部分积与模规范运算，不调宿主大整数库。自有原生后端并不等于 GUI 种子/全部独立化。显式 `cpp` 仍是旧 checked 算术，未通过本轮闭环 parity；因此不称全部后端已更新。

## 2. 真实失败与修复（留档）

- `loint` 减法借位被 `xor R8,R8` 清掉，导致 `-1 - 1` 等结果错误；改 `mov_ri32(R8,0)` 保留 CF。
- loint 乘法 128 位残差等于 2^65 时误判，先检查高位，大于 1 直接减模；规范负残差映射到 `[-L,L]`。
- 原生变参求和最初只保存 `a,b,__rest_2..15` 并展开到第 15 项。17 实参 `4294967296 + 16×1` 实际输出 `-4294967282`，oracle 为 `-4294967281`，暴露漏项；改为只保留四个寄存器参数、在运行时按栈读取剩余参数后与 oracle 一致。
- 旧溢出测试期待 checked 报错，已按 X-0.1.5 闭环改写。全量首跑还有一条旧 Python 兼容测试期待非零 XRT，实际合法闭环 exit0；修正名称和期待为 stdout `-4294967296\n`、stderr 空后复跑通过。失败日志保留，不将首跑报成全绿。

## 3. 验证

### 定向 / 差分

- 新增 `tests/test_native_cyclic.py` 4 条：int/loint 边界与固定种子随机差分、for 上限终值、任意实参逐步闭环 sum。
- 修复后定向（`tests.test_native_cyclic tests.test_native_backend tests.test_native_loint tests.test_xstudio.StudioSampleTests tests.test_dictionary`）：**42 条 OK，exit0，11.781 s**。
- `tests.test_native_compat` 更新期待后：**10 条 OK，exit0，1.567 s**。
- 与 Python 取模 oracle 差分：`int` **2,748** 个结果，`loint` **2,724** 个结果，**0 不一致**；探针在 `.tmp/probe_cycle.py`，Python 只是测试 oracle，不参与产物生成/运行。

### 全量

- 最终：**`Ran 488 tests in 308.339s / OK (skipped=1)`**，即 487 通过 + 1 条既有 skip + 0 失败/错误，exit0。
- 日志：`.tmp/cyclic-full-final.log`（PowerShell 重定向为 UTF‑16LE BOM），SHA-256 `62D8EC4EC2BF9D0DDB5FFB524C250EEE3D929E1C18A63ED8C068543CDA588479`。
- 首跑失败日志：`.tmp/cyclic-full.log`，SHA-256 `AFC95DEAA5DDF7B1D7CC2BF2E6F134D78AD94A42FB79DE1856A3A06B0A9588B1`。

### 真实示例（默认 native-x64）

- 源：`examples/x_v010_overflow.x`，X Studio 内置 `overflow` 示例同步（标题 `int 闭环 · 无头`、文件 `bounded-wrap.x`，PE 大小测试改用真实 native 产物 >4096，不再沿用 cpp 旧下限）。
- 命令：`python -B -X utf8 -m xlang build examples/x_v010_overflow.x -o .tmp/x_v010_cyclic_overflow.exe`；产物 **16,384 B**，SHA-256 `CC71407DB34A729AF4400AB9195CD36EE0870BBA266B62D2C35C707BBCA3D90B`。
- 运行 exit0、stderr 空；stdout 69 字节：
  ```text
  before wrap: 4294967295
  at limit: 4294967296
  after wrap: -4294967296
  ```
  stdout SHA-256 `78E7189853A54ABA41300B87F92DF4357FC35E2337D375971303E3C838B262E2`。

### 审计

- `tools/audit_astdio.py --workdir .tmp/astdio-audit-cyclic --json docs/evidence/astdio-audit-cyclic-2026-12-29.json`，exit0。
- 审计 JSON SHA-256 `DF54B21C649C311B709CC464C6F4680CB99B01CD67FDC611EBAD7FAAE22DFCE0`；共 39 例，34 例有 native 结果且全部 passed、5 例仅登记未实现；manifest_check passed。
- `native_verified` 仍 **17**：`printif, scunif, ifinput, str, dif, if, ifs, elif, else, while, int, loint, float, floats, dabou, for, list`。`cpp_backend_only=[]`、`frontend_only=[]`、`not_implemented=[andifs, afts, ifos, rootos, rtos]`。审计确认登记/声明一致，**不等于五项目标函数已实现**。
- 字典 28 条（25 READY + 3 REFERENCE），int/loint/for/sum/GUI 文案同步为 X-0.1.5 闭环口径。

## 4. 存储与发布

- 写文档前/本轮收尾预检 `.tmp/cyclic-pre-final-xdisk.json`（2026-12-29T13:38:46+08:00）：X used **1,249,107,408 B**；D free **155,629,080,576 B**；headroom **48,254,898,176 B**；quota 50,000,000,000 B、floor 107,374,182,400 B；ok/floor_ok/baseline_ok=true，experiment/over_baseline=false，reasons/warnings=[]。
- 只改仓内源码/测试/文档/生成物；未重打 `dist`、未发新标签、未动 xseed 0.3.0 WIP 分支。版本仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`。
- 提交/双端推送与写文档后/postpush 存储回执见本文件末尾追加与同名 JSON 的 release/storage 字段。

## 5. 仍留的缺口

显式 cpp 算术语义与 default native 尚未 parity；基础原始库仍缺 `andifs/afts/ifos/rootos/rtos` 的实装/验证；第一代基础库整体没有宣告闭环。JSON 仍只做语法验证/字符串序列化与字符串字面量解码，不是完整 JSON；X/C/Python 协作层与 X Studio GUI 完全独立化未在本切片完成。下一步应继续保持 native 默认，逐项完成确认定义、实跑差异、证据与边界说明，不把切片报告为最终完成。

### 写文档后存储快照（待提交前）

- `.tmp/cyclic-postdoc-xdisk.json`（2026-12-29T13:56:10+08:00）：X used **1,268,652,808 B**；D free **155,609,444,352 B**；headroom **48,235,261,952 B**；quota 50,000,000,000 B、floor 107,374,182,400 B；ok/floor_ok/baseline_ok=true，experiment/over_baseline=false，reasons/warnings=[]。较写文档前 used 增加 19,545,400 B，来自本轮代码/测试及新增文档/证据等仓内落盘；仍低于 50 GB 基线并高于 100 GiB 底线下安全余量。
- 待功能/证据提交与 GitHub/Gitee main 推送后，在此与 JSON 的 `release` 字段追加真实 SHA 与回执；未推送前不声称已上线。

## 6. 功能提交与双端推送回执

- **功能/证据提交：** `02ef5a87ba78b28b609ceb03d487a1f62c3e0e52`（短 `02ef5a8`，`fix(native): implement cyclic int arithmetic and unbounded sum`，22 files）。GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 的 `main` 均已指向该 SHA；本地 HEAD 与两端一致，旧标签未移动，未重打/发新标签，旧 dist 未更新，xseed 0.3.0 WIP 仍在独立分支。
- **推送通道：** Gitee 通过既有 `.tmp/git-ssh-wrapper.cmd` 成功；先误用 `GIT_SSH_COMMAND` 调包装器报 MSYS `couldn't create signal pipe, Win32 error 5`（未推送失败留档），改用 `GIT_SSH` 后成功。GitHub 用既有授权 token 的 `.tmp/github_api_push_json_decode.py` Git Data API：上传修改 blob，创建并校验树 `3324d19a2fff908f4ee6c1502ad011ddff00c485` 与提交 SHA 和本地完全相同，`force=false` 快进 main，API 复查 ref 同 SHA；未输出/复制/修改凭据。
- **推送后存储快照：** `.tmp/cyclic-postpush-xdisk.json`（2026-12-29T13:59:58+08:00）：X used **1,269,208,683 B**；D free **155,608,825,856 B**；headroom **48,234,643,456 B**；quota 50,000,000,000 B、floor 107,374,182,400 B；ok/floor_ok/baseline_ok=true，over_baseline/experiment=false，reasons/warnings=[]。回执 docs 提交随后单独同步两端；不改变版本/能力边界。
