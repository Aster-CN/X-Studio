# 三引号多行字符串 · 证据包

- 日期：2026-12-29；依据 Aster 已登记第一手《定义填空录》§27d–f；ADR-0064。
- 版本不变：`X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2`；旧标签/旧 dist/xseed0.3 WIP 不动。

## 实现与失败留档

- 改 `xlang/lexer.py`：三单/三双引号跨物理行聚成同一逻辑字符串，保持后续语句行号；正文 LF/缩进/# 保留，转义规则与单行相同；未闭合 XV1002。
- 改 `xlang/modes.py`、`xlang/gui.py`、`xlang/dictionary.py`：头/注释扫描与着色不误判跨行字符串正文，字典改 READY 说明。共享前端让默认 NativeBackend 与显式 CppBackend 同时可用，不改 IR/机器码/导出。
- 新 `tests/test_multiline_strings.py` 5 条：双/单三引号原生实跑、转义/另一引号/拼接、cpp 同值、头注释扫描、未闭合及非法错误。
- 旧 `tests/test_xlang.py` 曾把 `"""x"""` 期待为 XV1002；本特性按已登记定义合法，故把该样本改为真正未闭合三引号，保留错误路径检查。新测试首跑期望长度按实际夹具更正；合并重跑 OK。

## 验证

- `python -B -X utf8 -m unittest tests.test_multiline_strings tests.test_dictionary tests.test_xlang -v`：**Ran 55 tests in 16.176s / OK**。
- `python -B -X utf8 -m unittest discover -s tests -v`：**Ran 512 tests in 225.810s / OK (skipped=1)**；511 过 + 1 既有 skip、0 失败/错误，日志 150,958 B SHA-256 `0A7E309C1BA2032ECEB983DCFE67E56FDF7621EE4B395D03E7DA21F7E229D8DA`。
- 原生示例 `examples/x_v015_multiline_string.x` 真编译运行 exit0、stderr 空、stdout 128 B，输出保留中文换行/缩进/#，len=20，`str(notice)` 转义换行并带外层双引号，等值 True；PE SHA-256 `aa19633e9e922e9c3f3279f43c0f1f27c5d95791de355c7e1f1425909b90511c`。
- 共享前端也过显式 cpp 同值回归；源码内测值确用本机既有原生后端生成，不借宿主生成。

## 存储（字节）

- 文档前快照（测试后）`: used 1,316,110,127 / free 155,561,320,448 / headroom 48,187,138,048`；ok/floor_ok/baseline_ok 均 true。
- 文档后快照：used 1,316,161,390 / free 155,561,271,296 / headroom 48,187,088,896`；quota 50,000,000,000 B、floor 107,374,182,400 B，ok/floor_ok/baseline_ok=true。增量来自文档/证据/ADR，未超基线且 D 可用高于 100GiB。

## 边界与回执

- 三引号只是多行字符串字面量；无插值、无 raw/f 前缀、不改 Unicode 规范化或源码编码；不是注释语法。仍缺第一手未来/五项登记名称，不称完整原始库/G4/Studio完全独立/自举；种子/GUI仍借 CPython/Tk，C/Python 借用边界不变。早期版本/可执行文件/没有数字证书告知保留。
- 功能提交/双端推送回执与推送后 xdisk 见下方追加记录及 JSON release。

## 发布回执（2026-12-29）

- 功能提交：`063c150b96775c0b2d8889049c0a55df5012b859`，已推送 GitHub/Gitee `main`；GitHub 授权 API 逐对象校验通过，Gitee `ls-remote` 返回同一 SHA。
- 旧标签不动，旧 `dist` 未重打；未触碰 `xseed 0.3.0` 独立 WIP 分支。
