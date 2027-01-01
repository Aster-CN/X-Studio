# X v0.1.1 Beta · 语言字典语法示例相对缩进修复

- 日期：2027-01-01
- 决定：ADR-0075
- 版本：`X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2`（均不变，旧标签旧 dist 不动）
- 范围：字典展示修复、测试、文档；不改变编译/运行语义。

## 发现与修复

按 Aster m27298 逐项审计语言字典；真实 Tk 截图显示 `break` 语法区三行同列，`if` 与 `break` 的嵌套层级
不可见。根因是 `xlang/dictionary.py::_entry` 对 `syntax` 的每个字符串调用 `dedent`：控制流/函数等条目
每行是独立字符串，前导空格是唯一公共缩进，因此被全部去掉。可运行 `example` 走 `_block` 对整段做一次
dedent，相对缩进原本保留；两者行为不一致。

修复为 `syntax=tuple(line.strip("\n") for line in syntax)`，只去除外层换行，保留有意前导空格。
共核对出 `program`1、`ifs`6、`while`2、`for`5、`break`2、`continue`4、`dif`4、`ruturn`1=8 个条目
共25行相对缩进行得以恢复。未改条目数量、状态、关键字、lexer/parser/sema/IR/native/cpp、`astdio.xh` 或运行时。

## 验证

- 新 `tests/test_dictionary_syntax_layout.py` 3条：逐行断言相对缩进值；维持搜索/条目计数；真实 Tk 窗口
  `detail` 文本中出现 `    if i == 3:` 和 `        break`。
- 定向 `tests.test_dictionary_syntax_layout tests.test_dictionary tests.test_dictionary_keywords tests.test_dictionary_ruturn`：
  `Ran 27 tests in 10.659s / OK`，日志 `.tmp/dictionary-syntax-indent-targeted.log` SHA-256 `E9D7B566607ADE90FAB89C6DE4B00E552B549EF4EA737512B651656A496689D3`。
- 全量 `unittest discover -s tests -v`：`Ran 553 tests in 371.223s / OK (skipped=1)`，552过+1既有skip、
  0失败/错误；日志 `.tmp/dictionary-syntax-indent-full.log` SHA-256 `336F26ECBEC804CC27B6831B5E7BF4C042AF256FC05759106ABEA84B0E34C098`。
- 真实截图 `docs/evidence/assets/dictionary-break-indent-fixed-2027-01-01.png`（搜索 `break`，匹配 6/39）：
  SHA-256 `ADAAEE88DAF1B42671433E4C49752ADD3CDB4F1AC93243668FB8A787149ED5FE`，图中层级为 `for i in 5:` → `    if i == 3:` → `        break`。右上仍
  36 READY +3 边界/路线；整个字典39条。可运行 example 仍正常保留相对缩进。
- 未重跑编译器审计：此切片未触碰 lexer/parser/sema/IR/backends/`lib/astdio.xh`；上一发布审计仍为
  17 个 native-verified、5 个 declared-only、manifest一致。本次仅布局展示修复，不改能力计数。

## 存储与边界

- 写前 `.tmp/dictionary-indent-predoc-xdisk.json`（2027-01-01T15:06:01+08:00）：X used **1,405,774,162 B**、
  D free **155,457,757,184 B**、headroom **48,083,574,784 B**；quota 50,000,000,000 B /
  floor 107,374,182,400 B；ok/floor_ok/baseline_ok=True/True/True。写后/推送后回执见 JSON 与本文件后续。
- 文档落盘后 `.tmp/dictionary-indent-postdoc-xdisk.json`（2027-01-01T15:16:50+08:00）：X used **1,401,393,565 B**、D free **155,461,636,096 B**、headroom **48,087,453,696 B**；quota 50,000,000,000 B / floor 107,374,182,400 B；ok/floor_ok/baseline_ok=True/True/True，warnings=[]。仅为本地文档落盘快照；推送后回执见后续。
- 早期版本；交付/生成的 Windows PE 是可执行程序；没有数字证书；旧 dist 未重打，旧标签未移动，
  xseed0.3 WIP 分支及未提交阶段成果不动；没有新下载/依赖/付费云/系统修改。
- 默认 native 受支持 X 不调用宿主；X Studio 种子/GUI与 C/Python 回退借用边界不变。不称完整原始库、
  G4、自举或 Studio 完全独立。更漂亮的缩进不是新语言语法。

## 发布

功能提交 `72918b79b6001013d7d561ae5ed9b6bf83e93c3b`（父 `eddfe95c56c1364f166973eb186bfb4c4e783df3`）已推 Gitee／GitHub `main`，两端 `ls-remote`／API 回读核验同 SHA。

- 推送后 `.tmp/dictionary-indent-postpush-xdisk.json`（2027-01-01T15:20:30+08:00）：X used **1,402,124,096 B**、
  D free **155,460,874,240 B**、headroom **48,086,691,840 B**；quota 50,000,000,000 B /
  floor 107,374,182,400 B；ok/floor_ok/baseline_ok=True/True/True，warnings=[]。未重打包，旧标签、旧 dist、
  xseed 0.3.0 WIP 不动。功能回执收据提交见后续。
