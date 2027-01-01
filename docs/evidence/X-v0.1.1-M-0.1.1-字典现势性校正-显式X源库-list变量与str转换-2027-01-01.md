# X v0.1.1 Beta · 字典现势性校正：显式 X 源库、list 变量与 str 转换

- 日期：2027-01-01
- ADR：[ADR-0076](../decisions/0076-字典现势性校正-显式X源库-list变量与str转换.md)
- 范围：仅 `xlang/dictionary.py` 三条已实现条目的文字／语法示例与回归、文档；不改语言行为或版本

## 1. 问题与修改

按 Aster m27298 的逐步入典要求复核 39 条字典（36 READY + 3 REFERENCE），发现：

- `program` 仍写“当前仅实验性实装 astdio.xh”，未提已经可显式使用的纯 X 作者源库 `xdif.xh`／`xalg.xh`；
- `variables` 的类型列表缺已实测可赋值的 `list`；
- `str` 摘要只提数值转换，未列已支持并实测的 bool/str/list 转换。

修改：`program` 更新说明到显式源库与依赖顺序（`xalg.xh` 依赖 `xdif.xh`，当前写前面），补两种 `#xiflook<...>` 语法行；`variables` 的说明补 `list` 并加 `items = [1, "two"]` 示例；`str` 列明闭集 `int/loint/float/floats/double/bool/str/list`。条目总数不变。没有改 lexer/parser/sema/AST/IR/后端/运行时／`astdio.xh`／打包。

## 2. 真实默认 native 探针

用 `Compiler(NativeBackend())` 编译、运行：

| 探针 | 源码要点 | stdout |
|---|---|---|
| 显式 xdif | `#xiflook<xdif.xh>` / `printif(x_abs(-3))` | `3\n` |
| 显式 xdif+xalg | `#xiflook<xdif.xh, xalg.xh>` / `printif(x_min(7,4))` | `4\n` |
| list 变量 | `items = [1, "two"]`; `items.append(3)`; `printif(len(items))` | `3\n` |
| str 转换 | `printif(str(true))`、`str([1,"a"])`、`str("x")`、`str(1<2)` | `"true"\n[1, "a"]\n"x"\n"True"\n` |

最后一项的 `"true"` 是当前直接 bool 字面量经 `str` 保留来源小写；比较结果转出 `"True"`。测试只固定已实测集合，不将其包装为新增语义承诺。

## 3. 回归

- 新 `tests/test_dictionary_current_state.py` 3 条：program 两条语法真编译运行；list 变量 `append/len` 真运行；str 闭集与四转换精确输出。
- 首次定向 28 条中 2 失败：新断言误把带 `←` 注释的说明行当作裸片段；字典实际内容完整。已记录失败并把断言改为 `any(line.startswith(...))`，未删除测试要求。
- 修复后定向：`tests.test_dictionary_current_state tests.test_dictionary_io_headers tests.test_dictionary_syntax_layout tests.test_dictionary` → `Ran 28 tests in 10.754s / OK`，exit0。
- 全量：`python -B -X utf8 -m unittest discover -s tests -v` → **`Ran 556 tests in 386.018s / OK (skipped=1)`**（555 过、1 既有符号链接权限 skip、0 失败/错误）。

哈希（SHA-256）：

- `.tmp/dictionary-current-targeted.log`：`F226231DB6349459DDD24D53938C48692C59A404BC9FD6A00B3644055BA5E088`
- `.tmp/dictionary-current-full.log`：`6B85171F79B88490430446B8DAA378F8EE6708E2F468C8849C59E7AABAC5EC4C`
- `xlang/dictionary.py`：`0D6D1A6363C823765DA1426F9DF6F47EA672E8C5C22936C89AA47A63BBDC0597`
- `tests/test_dictionary_current_state.py`：`30A0C6ED7962FB3CDB1A0DECC66484716959DB6B1B2AE0B10A1894204F3CF4BF`

## 4. 真实 X Studio 字典截图

实际 Tk `XStudio` 以 `help` 打开字典，搜索 `program`，选中项 `program`，可见 39 条（36 READY + 3 REFERENCE），详情显示显式源库、`xdif.xh`/`xalg.xh` 依赖提示和两条新增语法。

截图：`docs/evidence/assets/字典-程序结构-显式X源库-2027-01-01.png`，273,387 B，SHA-256 `F9B21F184CD91C96A36EA760048645078FB13D021BFDB063D1ADE1F7D06B9AF1`。

## 5. 存储与版本

- 写前 xdisk（2027-01-01T15:49:30+08:00）：X used `1,403,273,494` B；D free `155,459,702,784` B；headroom `48,085,520,384` B；quota 50,000,000,000 B／floor 107,374,182,400 B，`ok/floor/baseline=true`、无实验标记、warnings `[]`。
- `git diff --check` exit0；仅写 `D:\office\X`。本轮没有下载、安装依赖、付费云、系统修改、重打包、标签移动或后台驻留。
- 版本仍 `X v0.1.1 Beta`／`0.1.1-beta`／`X v0.1.3`／`M-0.1.1`／`xcf-ir/0.2`；旧标签、旧 `dist`、xseed 0.3.0 WIP 分支不动。

## 6. 发布回执

功能提交与收据提交由后续账本／历史回执记录；两端 `main` 核验结果见同目录 JSON。本文不把字典文字修复称为新增编译器能力、完整原始库、G4、自举或完全独立 X Studio。默认 native 受支持 X 成功路径不调用 GCC/g++/CPython，编译器种子／GUI 仍借 CPython/Tk，C/Python 兼容回退仍按借用披露。早期版本、可执行程序、没有数字证书的告知继续保留。

- 已发布：功能提交 `4b63f56b5a66edb4f500a0f4c674775e86c9f1b0`（父 `e9dc8c8b12fc37ff4e04fe88b0e224b171599aa9`）已推 Gitee 与 GitHub `main` 并用 `git ls-remote`／GitHub Git Data API 重验同 SHA；未移动任何旧标签、未重打包、未动 xseed 0.3.0 WIP。
- 推送后 xdisk（2027-01-01T16:00:26+08:00）：X used **1,404,059,901 B**、D free **155,458,867,200 B**、headroom **48,084,684,800 B**；ok/floor/baseline=true、warnings `[]`。
