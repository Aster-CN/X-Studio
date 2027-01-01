# ADR-0079：`xlkf.xh` 开发头聚合——把 `xdif.xh` 与 `xalg.xh` 的 17 个纯 X `dif` 汇聚到一个入口

- 日期：2027-01-01
- 来源：Aster m28857：“将xdif头和xalg归入xlkf开发头，完成最后都完整语言基础库闭环，随后按既定计划继续推进”
- 性质：在 ADR-0078 的命名/角色登记之后，落地开发头聚合入口、X 源库依赖排序、字典与实测证据；不改语言语法或后端

## 决定

1. **`lib/xlkf.xh` 是纯 X 开发头聚合入口。** 它只含说明注释与一条 `#xiflook<xdif.xh, xalg.xh>` 依赖声明，不复制函数体，不新增编译器内建，不冒充 `astdio.xh` 导出、动态库或 ABI。
2. **显式使用才会展开。** 程序写 `#xiflook<xlkf.xh>` 时，`xlang/basiclib.py` 按聚合映射把 `xdif.xh` 排在 `xalg.xh` 前并去重；混写旧头不重复加载。单独写 `xalg.xh` 仍必须写 `xdif.xh`，不悄悄补依赖。白名单仍只接受仓库 `lib/` 里的明确源库。
3. **入口覆盖 17 个纯 X `dif`。** 4 个来自 `xdif.xh`：`x_abs`、`x_gcd`、`x_repeat`、`x_clamp`；13 个来自 `xalg.xh`：`x_min`、`x_max`、`x_lcm`、`x_power`、`x_factorial`、`x_fibonacci`、`x_is_prime`、`x_digit_sum`、`x_sign`、`x_is_even`、`x_digit_count`、`x_isqrt`、`x_is_perfect_square`。它们是既有源码函数，不宣称新增标准库实现或全部基础库完成。
4. **字典同步。** 新增 READY `xlkf.xh` 条目并更新 `program`、`xdif.xh`、四个 xdif 函数与 `xalg.xh` 的推荐入口/低层入口说明。总数 43→44：**41 READY + 3 REFERENCE**。`astdio.xh` 的 17 个 native 导出与 5 个 `declared_only` 不变。
5. **边界保持。** 默认 X 仍由自有 native-x64 后端生成 PE；编译器种子/Tk 与随包 CPython 标准库仍借，C/Python 兼容子集外仍可明示借宿主。`andifs`、`afts`、`ifos`、`rootos`、`rtos` 仍只是已登记未实装，不能因 xlkf 聚合就称完整原始库、G4、自举或所有宿主依赖清零。

## 实测与验收

- `examples/xlkf_development_header.x` 用 `#xiflook<xlkf.xh>`，默认 `check/build/run` 全 exit0；原生 PE 21,504 B，SHA-256 `023a8c000a3212a2e1f1250e0e311fe0a4fba0281932e83bc08581dfeaa16370`，stdout：`9\n6\nababab\n100\n-7\n1024\n120\n9\n`。
- 新增 `tests/test_xlkf_development_header.py` 6 条、`tests/test_dictionary_xlkf.py` 2 条及既有字典/xdif 回归：定向 41 条全过（6.334s）。全量 **569 条中 568 通过、1 条既有 skip、0 失败/错误**（212.687s）。
- 实际 Tk X 语言字典截图显示 41 个本版可用 + 3 个边界/路线，搜索 `xlkf` 选中聚合条目。`tools/audit_astdio.py` 退出 0，清单一致（native_verified 仍 17；cpp_only/frontend_only 均空；not_implemented 仍 5）。
- 不改软件 `X v0.1.1 Beta` / 语法代 `X-0.1.3` / 兼容代 `M-0.1.1` / IR `xcf-ir/0.2`、旧标签、旧 dist 或 `xseed 0.3.0` WIP，不下载、不安装依赖、不重打包、不付费调用。

## 发布记录

- 功能与初始文档提交 **`934fb3539fc677b5f66fc36af0f4300b450c796b`**（短 `934fb35`，父 `2404afa1198512248b04c38a646490c2d9d5adbd`，22 files，+672/−35）已推 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 的 `main`。GitHub 经精确 Git Data API 构建同 tree/commit 后 fast-forward，Gitee `2404afa..934fb35 main -> main` exit0；两端实读 `refs/heads/main` 均为上述完整 SHA。
- 推送后 `.tmp/xlkf-postpush-xdisk.json`（2027-01-01T17:38:09+08:00）：X used **1,419,438,085 B**、D free **155,443,163,136 B**、headroom **48,068,980,736 B**；quota 50,000,000,000 B / floor 107,374,182,400 B；ok/floor_ok/baseline_ok 均 true。
- 本次回执只补文档，不改代码、版本、旧标签、旧 dist 或 `xseed 0.3.0` WIP；证据见 [xlkf 开发头聚合证据](../evidence/X-v0.1.1-M-0.1.1-xlkf开发头聚合-2027-01-01.md)。
