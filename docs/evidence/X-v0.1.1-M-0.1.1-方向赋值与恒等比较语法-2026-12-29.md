# 第一手方向赋值与恒等比较语法：实现与证据（2026-12-29）

- 决策：[ADR-0060](../decisions/0060-第一手方向赋值与恒等比较语法.md)
- 依据：[《X 定义填空录 v0.1-draft》](../specs/X-定义填空录-v0.1.md) §23、§31 中 Aster 的第一手确认
- 基线提交：`24da03f911dfa3878775bcda973f3c44c25c1648`
- 版本不变：`X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`

## 本轮目标与发现

基础 `astdio.xh` 清单审计仍为默认 native 实测 17 项，未实现五项只登记/延期；不把已登记但语义未备的函数猜写成实现。继续审计已确认定义时发现 `===`、`<==`、`==>` 只在定义填空录里，没有词法/语法/字典/测试落地。按第一手原文先补这三种通用、低风险语法；它们降低到已有 `Assignment` / `Compare`，不需要新后端代码或宿主工具。未定语义保持不动。

## 修改点

- `xlang/lexer.py`：最长匹配 `===`→规范化 `EQ`（值 `==`）；`==>`→`ASSIGN_RIGHT`；`<==`→`ASSIGN_LEFT`。普通 `==`、`<=`、`=` 保留。
- `xlang/parser.py`：`表达式 ==> 变量` 解析左侧整式并要求箭头右侧为单个普通变量，转为既有 `Assignment`；`变量 <== 表达式` 与 `=` 共走赋值分支。不合法方向/接收方 `XV2001`；类型与作用域复用原检查。
- `xlang/gui.py`：X 运算符着色优先匹配新增长记号；C/Python 词表不改。
- `xlang/dictionary.py`：变量/运算条目写明方向赋值、箭头接收方、`===` 非 JS 严格类型检查。
- `tools/audit_astdio.py` + `tests/test_astdio_audit.py`：将三种写法作为额外定义探针登记；审计仍验证 astdio 17 项导出，清单等式不混入额外语法。字典示例及当前 40 用例审计通过。
- 新 `tests/test_defined_operator_syntax.py` 6 条、示例 `examples/x_v015_directional_identity.x`。

## 证伪、失败与修复

新测试首跑真实失败已留档于工具结果：`Token` 字段为 `value` 而非 `text`；测试期望 `value+3` 得 13 忘了闭环语义得到 10（随后用 `+6` 验证 13，并另保留闭环的独立套件）；类型错误预期 `XV3102` 实为 `XV3302`，非法方向样例把 `y ==> 4` 写错后在测试中修为 `4 ==> y`。这些是测试预期/样例修正，不是放宽实现。最初一次多文件 patch 因字典尾 hunk 不匹配整批拒绝、无改动，拆出准确 hunk 后落地。审计登记首次误写键 `"<==,"` 已立即修为 `"<=="`，重跑生成最终审计 JSON 并核对键/结果。默认 native 示例首次用 PowerShell `Start-Process` 被拒绝未取得退出码；随后用 Python `subprocess.run` 得到可信 exit0、stderr 空、stdout hash，未据失败工具调用推断成功。

## 真实验收

- 语法专项：`tests.test_defined_operator_syntax` **6 条 OK**。原生实际输出 `7 / 13 / True / False / True / identity-ok`（该套件）；显式 cpp `nine / True` 与 native 一致。
- 合并定向：operator + dictionary + xlang + native_backend + native_cyclic **66 条 OK**（日志 `.tmp/defined-operators-targeted.log`，SHA-256 `D6E09B087DB538352FD041A3DFA8CA335CD0242E00876D20B111B785C4E00A69`）。
- 审计专项最终 **6 条 OK**（约46.557s）。新 case `directional_assignment_and_identity` 在默认 native 与显式 cpp 都 exit0、stdout `True\n8\n`、matches_expected=true。新审计 `docs/evidence/astdio-audit-directional-identity-2026-12-29.json`：40 用例、`manifest_check.passed=true`、native_verified 17、cpp_backend_only[]、not_implemented 仍五项；extra 中 `<==`/`==>`/`===` 均 native_verified。SHA-256 `5C68484715E247D79D9C98D61C5D53727C6B0A7156BBCAE433CF89F1A28C6102`。
- **最终全量**（更新审计注册/测试后重跑）：`Ran 494 tests in 219.156s / OK (skipped=1)` = 493通过、1既有skip、0失败/错误，exit0。日志 `.tmp/defined-operators-full.log`，SHA-256 `5CF06ED4138ECE66A9E8E53BB108E157B174EADD31BE3B5D9B6E2326A33C866A`。首轮全量（审计注册新增前）也494条全过，最终轮覆盖新注册后状态。
- 真实示例：`python -B -X utf8 -m xlang build examples/x_v015_directional_identity.x -o .tmp/x_v015_directional_identity.exe`，生成原生 PE **16,384 B** SHA-256 `AB198F282972EAEB2BF66E4042E7C3252954A7D928AC7FD8318BAAF073143BA7`；Python subprocess 实跑 exit0、stderr 0字节、stdout 28字节 `7\n13\nTrue\nFalse\nidentity-ok\n`，stdout SHA-256 `06F7A10CC5463BCA812E3F599D99066AE317EADCD1DFF96C266EE91C35BA06C2`；stderr SHA-256 `E3B0C442...`（空）。源文件 269字节 SHA-256 `83786012E6FAA51B03D3AEECC2DD6E5994152FACA630840420653D91E8A3277C`。

## 存储与边界

- 写文档前 `.tmp/directional-predoc-xdisk.json`（2026-12-29T14:23:39+08:00）：X used **1,288,927,589 B**，D free **155,589,009,408 B**，headroom **48,214,827,008 B**；quota 50,000,000,000 B、floor 107,374,182,400 B，ok/floor_ok/baseline_ok=true、over_baseline=false、reasons/warnings=[]。仅写 `D:\office\X`；无新下载、安装、第三方包、付费云或后台常驻。
- `===` 与 `==` 共用现有普通相等规则，**不是 JS 严格类型检查**；跨数值等尚未单独冻结的比较细节不改。方向赋值不新增 AST/IR，不实现尚未确认的链式赋值或 `&`/`=&=` 等未完整冻结的链接语义。
- `astdio.xh` 仍 `partial`：native_verified 17、未实现五项 `andifs/afts/ifos/rootos/rtos`；本轮三种语法不占其导出。不能把语法补齐说成第一代原始库完整、统一 ABI、三语言全面独立化、G4 或自举完成。软件/语法/兼容/IR 版本、旧标签、旧 dist、xseed0.3.0 WIP 均不动、未重打包；种子/GUI 仍借 CPython/Tk，默认 native 受支持路径不借宿主。早期版本、可执行程序、没有数字证书的告知继续保留。

提交/双端推送回执待后续追加到历史册、账本、证据 JSON；功能完成不等于已发布。


## 2026-12-29 · 第一手方向赋值与恒等比较语法提交/推送回执（ADR-0060）

- 功能/测试/审计/证据提交 **`596a755e504a1cbd05e75bc2d4f98190a3863aa5`**（`feat(xlang): implement first-hand directional assignment and identity syntax`，18文件，树 `365c2270682bd8e5bf7e4e20e416f848a4caa3d7`）已推 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 的 main；本地 HEAD 与两端核验同为该 SHA。Gitee 经既有 `.tmp/git-ssh-wrapper.cmd` 推送；GitHub 本机 SSH 公钥被拒后，使用既有授权 Git Data API 上传与本地相同的 blob/tree/commit，校验树/提交 SHA 完全一致并 `force=false` 快进，API 复读 ref 同 SHA；未输出或修改凭据。
- 推送后 `.tmp/directional-postpush-xdisk.json`（2026-12-29T14:39:32+08:00）：X used **1,289,993,438 B**、D free **155,587,874,816 B**、headroom **48,213,692,416 B**，quota 50,000,000,000 B、floor 107,374,182,400 B；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、reasons/warnings=[]。只写 `D:\office\X`，无新下载/安装/第三方包/付费云/后台常驻；旧标签、旧 dist、xseed0.3.0 WIP 均不动，版本/能力边界不变。回执 docs 提交随后单独同步两端；仍只是已确认方向赋值/恒等比较拼写的 X 原生前端接通，不是完整原始库/G4/Studio 完全独立化/自举，早期版本/可执行程序/没有数字证书告知保留。
