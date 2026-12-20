# ADR-0026：X Studio 模式头与 C 头统一为无背景语法着色

- 日期：2026-12-20
- 第一署名：Aster-ded（Aster），项目发起人
- 开发支持：DSH Agent
- 状态：已实现并验证

## 决定

Aster 最新指示（m09740）：解决 X 头问题，让它像 C 头一样，不再需要高亮背景承托。这是编辑器呈现规则，不是语法代变更。

`xlang/gui.py` 的 `mode_header` 由“深色字 + 青绿背景 chip”改为普通预处理器语法着色：前景 `SKY=#38bdf8`、Consolas 12 粗体、无背景色；仍抬到 `comment` 之上。`xlang/multilang.py` 为 C 的整条物理行预处理器指令（在屏蔽字符串/注释后匹配）添加同一个 `mode_header`，并在非 X 重绘时最后抬升，因此 C `#include <stdio.h>` 与 X `#xiflook<>` 的显示规则完全一致。X 仍只对 `header_spans` 返回的合法模式头 token 着色。

## 边界

不改 `#xiflook<>` 拼写、空头默认 `astdio.xh`、C 头用于 X 报 `XV1010`、注释语法、模式、解析、IR、借用后端、版本字符串、标签或 Git 远端；状态仍是 `0.1.1-beta` 工程预览。早期版本、交付可执行程序、没有数字证书的告知不变。

## 验证

- 更新现有 Tk 测试：`mode_header` 的背景为空、前景为 `SKY`，仍优先于注释；新增 C `#include <stdio.h>` 归 `mode_header` 而非 `comment` 的断言。
- 专项 `test_xstudio/test_multilang/test_xlang/test_dictionary/test_xstudio_icon`：79 tests OK，24.259 s。
- 全量 `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests`：`Ran 276 tests in 54.178s / OK (skipped=1)`，0 fail/error。日志 `.tmp\xhdr-full-tests.log`，1,498 B，SHA-256 `297982e959513a1abedf75e47b96028809a52645e77d247280334339133b2c49`。
- 真实 Tk 窗口截图：X 有头 `flow` 首行 `#xiflook<>` 及 C 新模板 `#include <stdio.h>` 均为天空蓝粗体、无背景；两张分别存 `docs/evidence/assets/XStudio-X头统一样式-2026-12-20.png`（139,756 B，SHA-256 `487814289d5ffd8aa2c16ec71ddf3c28de8f889657ac9e3d957342b330cf40b1`）和 `docs/evidence/assets/XStudio-C头统一样式-2026-12-20.png`（95,695 B，SHA-256 `3ddcdd9d393834315975f645ffe65cd0dc083bdb0c242a3162f1cac718ac3449`）。
- 收尾 xdisk（13:31:12）：X used **59,772,031 B**，D free **187,404,361,728 B**（174.53 GiB），headroom 80,030,179,328 B，floor/baseline OK，无超基线实验；仅写 `D:\office\X`。
- 本轮 Aster 给最后额度 **¥1.5**；实际 bili 增幅若未能取得则只如实记“未独立计量”，不拿旧累计重复计费。
