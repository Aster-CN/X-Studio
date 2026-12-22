# 默认原生 `float` / `floats` / `dabou` 与 `astdio.xh` 可用性同步 · 验收记录

日期：2026-12-22。版本仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`；无新包/标签。

> **告知：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

## 结论

- 默认 `native-x64` 现在直接生成并运行 `float/floats/dabou` 的 x64/SSE 机器码：同一 IR、自有寄存器/栈发射与运行时，不调用 `g++`、GCC、C++/CRT 浮点库或 CPython。
- `lib/astdio.xh` 宣称的默认原生验证面由 12 项更正为 **15 项**（加入三种浮点），与显式 `cpp` 对照一致：`printif/scunif/ifinput/str/dif/if/ifs/elif/else/while/int/loint/float/floats/dabou`。`cpp_backend_only` 为空。
- **仍未完整：** `andifs/for/list/afts/ifos/rootos/rtos` 七项仍未实装，`status` 仍为 `partial`。因此“基础完整原始库属实”仍不成立，尚不能立即全面三语言独立化；继续按 Aster m17072 的实核顺序推进。

## 实现与证据

| 文件 | 本轮改动 | 归属 |
|---|---|---|
| `xlang/backends/native.py` | SSE 寄存器/编码、三浮点算术/负号/混合比较/转换、两位小数格式、范围/除零检查、函数参数/局部/递归槽 | 自有 x64/PE 与自有运行时；Windows API 为 OS 边界 |
| `xlang/backends/native_asm.py` | 补 SSE/整数互转等编码辅助 | 自有机器码编码器 |
| `xlang/dictionary.py` | 清除默认原生不支持三浮点的旧文案，补实际边界 | 字典与实测同步 |
| `lib/astdio.xh` | native exports、cpp_backend_exports 与 note 同步；仍 partial | 实验描述符 |
| `tests/test_native_float.py` | 新增 8 条真实构建/运行/构建期禁宿主 subprocess/os.system 断言 | 回归 |
| `tests/test_native_backend.py` 等 | unsupported 反例改为真实不支持 `%` 浮点；字典/多语言/审计期望改 15 项 | 回归与清单 |

## 实跑、哈希与失败留档

1. 全量：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v` → `Ran 415 tests in 164.720s / OK (skipped=1)`，414 通过、1 既有符号链接权限 skip、0 失败/错误，exit0。日志 `.tmp/native-float-full.log` SHA-256 `8453248a55533421eb7a17403eb8aab771b27e3661e55466dacabe5afe19e7d6`。此前 407 条为历史基线。
2. 定向：`tests.test_native_backend tests.test_native_float tests.test_native_input` 20/20；`tests.test_astdio_audit tests.test_dictionary tests.test_native_float` 25/25；`tests.test_multilang` 14/14。
3. `tools/audit_astdio.py --workdir .tmp/astdio-audit-float --json .tmp/astdio-audit-float.json` exit0；副本 `docs/evidence/astdio-audit-native-float-2026-12-22.json` SHA-256 `f67361c080f452f112ec2493a5f4ce8b13dc7e774511217fdac1b0aa7b9c6460`。`manifest_check.passed=true, mismatches=[]`；native_verified 15、cpp_backend_only `[]`、not_implemented 7。三浮点用例 native/cpp 两者均 exit0、stdout 同预期。
4. CLI：`python -B -X utf8 -m xlang build examples\x_v013_initial_stdlib.x -o .tmp\native-float-standard.exe` exit0；默认 `native-x64` PE 11264 B SHA-256 `f16c07d3d83e0793091664280d1c751fe9b2a40beac718c6edcfcf935d3346fa`。实跑 exit0，stdout 的 `3.00\n3.75\n` 等全部行与显式 cpp 对照逐行一致。
5. 新 `tests/test_native_float.py`（SHA-256 `06ebeb0fd163454a8e8c6d858cd5e165b1ea2ffe364c448f189578c4363e538f`）覆盖：
   - `float(1.25)*2.0→2.50`、float32/narrow 相加/减/乘/除负号；浮点类型严格同型运算，混合仅显式转换/已定义跨型比较。
   - `1.065` 等两位小数舍入对照既有人工期望，`0.005→0.01`、`-0.004→0.00`、`0.335→0.34`，三种宽度同规则。
   - `int(float(15.6))→15`、`int(floats(-15.6))→-15`、`int(dabou(-2.6))→-2`、`loint(float(-2.6))→-2`，反向 `float(loint(-16))→-16.00` 等；向零截断只发生一次。
   - `0.1` 在 float32 与 double 的近似差、`±2^32`、`2^64 LOINT` 对 `float32` 的边界跨型比较，对每对正反两序六种比较共 84 个条件。
   - ±2^32 两端点与端点相加接受；溢出 `XRT04`、exit4、stderr 精确含操作/类型，例如 `runtime error XRT04: float overflow in +\n`、`floats overflow in division by zero\n`；先输出 `before\n` 后错误，stdout 保留已经 flush 的前缀。转换越界 `loint(4294967297)→float/floats/dabou` exit4 且无 stdout；负零除零也不误判合法。
   - 混合参数/局部/返回值/直接递归 `dif`；`add3, add_dist, avg2, scale_d, tail_sum` 真实输出 `7.25,3.75,1.50,3.00,2.50`。
   - 构建期 mock `subprocess.Popen/run/os.system` 仍成功生成默认 native PE，证明本轮新增浮点路径不借宿主编译器/解释器；PE 用自有运行时。
6. 调试留档：新增浮点编码首次探针发现寄存器方向、间接移位、错误路径栈对齐和负浮点二次取负等偏差；逐项以实际 PE 输出修正。moved immediate 常量不能当寄存器地址；所有边界失败最终由真实 exit4 探针验证。先前 `test_native_backend` 把 float 当 unsupported 的旧断言已改为真实 `%` 浮点 unsupported，以免旧测试阻止新能力又保留拒绝语义。

## 收尾与限制

- 仅写 `D:\office\X`；无下载/安装/第三方包/付费 API/后台常驻；不改 AsterAI/不写对方账本。四份 `xseed 0.3.0` WIP 保持未暂存。软件/语法/兼容/IR 版本和旧标签都不动，不发布新 ZIP。
- **未完成：** `andifs/for/list/afts/ifos/rootos/rtos` 七项；`astdio.xh` JSON 描述符不是链接库，`uibox` 是原型内建不计导出；完整原始库、全部去宿主、三语言统一 ABI、G4/自举均不宣称。编译器种子/GUI 仍借 CPython/Tk，显式 cpp 对照与 C/Python 兼容回退仍可能借宿主，xseed0.3 未集成。
- 存储与提交推送回执见证据 JSON 与历史册。授权额度不凭无独立读数虚报。

## 提交、推送与收尾回执

- 实现、测试、审计、清单和首版文档提交 `07d8fb56492943d3b5f082a0aa2f652cd80ff295`（`feat(native): implement float, floats and dabou`）已推送 `origin`/`gitee` 的 `main`，两端 `git ls-remote --heads` 均返回该 SHA。仅推 `main`，旧标签 `v0.1.0-beta`/`v0.1.1-beta` 未移动，无新标签/新 ZIP/版本。默认 Git ssh 先前出现 `couldn't create signal pipe, Win32 error 5`，改用仓内既有 `.tmp/git-ssh-wrapper.cmd` 后 push exit0 并校验远端。
- 推送后 `tools/xdisk.py --need 0 --json` 快照 `.tmp/native-float-postpush-xdisk.json`（2026-12-22T19:44:49+08:00）：X used **986,208,022 B**、D free **184,250,974,208 B**、headroom **76,876,791,808 B**，ok/floor_ok/baseline_ok=true，over_baseline/experiment=false，reasons/warnings=[]。工作区只剩原本四份未暂存 xseed0.3.0 WIP；本回执文档另提交同一 `main`。
- 这仍只是局部浮点缺口闭合的证据，不是完整原始库、全部去宿主、统一 ABI、G4 或自举完成，也不替代三语言独立化后续任务。
