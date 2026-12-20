# X Studio：X 头与 C 头统一为无背景语法着色（2026-12-20）

**告知不变：这是早期工程预览；交付物是 Windows 可执行程序（`.exe`/PE）；没有数字证书、没有 Authenticode 签名；SmartScreen 或防病毒可能提示未知发布者。**

## 指示与实现

- Aster m09740（当日最后 ¥1.5 额度）：解决 X 头问题，让它像 C 头一样，不再需要高亮背景承托。
- `xlang/gui.py`：`mode_header` 取消 `background=ACCENT` 与深色字，改为 `foreground=SKY`、`font=self.font_code_bold`；无背景，仍作为最高注释相关标签。非 X 重绘亦抬升 `mode_header`。
- `xlang/multilang.py`：C 高亮在已屏蔽字符串/注释的 `visible` 上匹配整条行首预处理器指令，标记 `mode_header`。X 头定位继续由 `modes.header_spans` 唯一提供。
- 仅编辑器显示改动。`X-0.1.2` / `M-0.1.0`、软件 `0.1.1-beta`、IR、模式规则、标签、`#xiflook<>`/`#include` 语义全部不变。

## 验证

- 定向：`Ran 79 tests in 24.259s / OK`（`test_xstudio`、`test_multilang`、`test_xlang`、`test_dictionary`、`test_xstudio_icon`）。
- 全量：`Ran 276 tests in 54.178s / OK (skipped=1)`，即 275 通过、1 既有符号链接权限 skip、0 fail/error。日志 `.tmp\xhdr-full-tests.log`，1,498 B，SHA-256 `297982e959513a1abedf75e47b96028809a52645e77d247280334339133b2c49`。
- 真 Tk 图像（GDI PrintWindow，非设计稿）：

| 界面 | 结果 | 文件 / 字节 / SHA-256 |
|---|---|---|
| X 有头 `branch-and-loop.x` | 首行 `#xiflook<>` 天空蓝粗体、无背景、非灰斜体注释；注释仍灰斜体 | `docs/evidence/assets/XStudio-X头统一样式-2026-12-20.png` / 139,756 B / `487814289d5ffd8aa2c16ec71ddf3c28de8f889657ac9e3d957342b330cf40b1` |
| C 新模板 `untitled.c` | `#include <stdio.h>` 同天空蓝粗体、无背景；`int/return` 等仍各自着色 | `docs/evidence/assets/XStudio-C头统一样式-2026-12-20.png` / 95,695 B / `3ddcdd9d393834315975f645ffe65cd0dc083bdb0c242a3162f1cac718ac3449` |

## 存储与费用

- 收尾 `tools/xdisk.py --json`（2026-12-20T13:31:12+08:00）：X used **59,772,031 B**，D free **187,404,361,728 B**（174.53 GiB），headroom 80,030,179,328 B，`ok/floor_ok/baseline_ok=true`；高于 100GiB 底线、低于 50GB 常态基线；无新增依赖/下载/后台驻留，仅写 `D:\office\X`。
- Aster 本轮明确给最后 **¥1.5** 额度；本轮未新增付费服务，实际 bili 金额如无可靠读数不作猜测。此前已报超限保持不变。
