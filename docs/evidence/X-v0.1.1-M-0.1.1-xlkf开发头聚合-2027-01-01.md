# X v0.1.1 / M-0.1.1 证据：`xlkf.xh` 开发头聚合

- 日期：2027-01-01
- 决定：ADR-0079（Aster m28857）
- 结论：**已实现、实测、文档化并推送验证**；默认 X 原生编译/运行成功。

## 范围与归属

- 新增 `lib/xlkf.xh`：纯 X 开发头，只有注释和 `#xiflook<xdif.xh, xalg.xh>`，不复制函数、不是内建/动态库/ABI。
- `xlang/basiclib.py`：`xlkf.xh` 加入白名单元数据并按映射将 `xdif.xh` → `xalg.xh` 排序、去重；只有程序显式请求 `xlkf.xh` 才展开，低层单写 `xalg.xh` 缺 `xdif.xh` 仍 `XV3213`。
- `xlang/dictionary.py`：新增 READY 聚合条目，更新入口说明；总数 44 = 41 READY + 3 REFERENCE。4+13 个函数均来自既有纯 X `dif` 源库，不是新宿主函数或 astdio 导出。
- 默认后端是自有 native-x64：从 IR 编 x86-64 机器码写 PE；种子/Tk 仍借 CPython/Tk，C/Python 兼容子集外仍可借用；未声称完全去宿主/G4/自举。

## 真实程序与输出

命令（从 `D:\office\X`）：

```text
D:\Dev\Python\python.exe -B -X utf8 -m xlang check examples\xlkf_development_header.x
D:\Dev\Python\python.exe -B -X utf8 -m xlang build examples\xlkf_development_header.x -o .tmp\xlkf-smoke.exe
.tmp\xlkf-smoke.exe
```

- `check` exit0：`OK ... X v0.1.1; 17 function(s), 8 top-level statement(s), 0 variable(s), console; xcf-ir/0.2`。
- `build` exit0：`BUILT ... .tmp\xlkf-smoke.exe (21504 bytes, backend=native-x64, console)`。
- run exit0；stdout 8 行：`9 / 6 / ababab / 100 / -7 / 1024 / 120 / 9`；stderr 空。PE SHA-256 `023A8C000A3212A2E1F1250E0E311FE0A4FBA0281932E83BC08581DFEAA16370`。

## 回归

- 新 `tests/test_xlkf_development_header.py` 6 条、`tests/test_dictionary_xlkf.py` 2 条；更新总数/推荐入口期望测试。
- 定向：`Ran 41 tests in 6.334s / OK`（`tests.test_xlkf_development_header`, `tests.test_dictionary_xlkf`, `test_dictionary_current_state`, `test_dictionary_io_headers`, `test_dictionary`, `test_dictionary_xdif_functions`, `test_dictionary_ruturn`）。
- 全量：`Ran 569 tests in 212.687s / OK (skipped=1)`（568 通过 + 1 既有符号链接权限 skip，0 失败/错误）。
- `tools/audit_astdio.py` exit0；manifest_check passed，native_verified 17，`not_implemented=["andifs","afts","ifos","rootos","rtos"]`。这仅核对导出/清单，不代表完整原始库或 cpp 已支持全部 native 表面。
- 首轮新增测试有 3 条断言预期写错（错误码/函数返回对象属性）后按实际公开 API 修正；未改编译器来迎合测试。

## 字典与截图

- 实际 Tk 程序 `python -B -X utf8 .tmp/capture_dictionary_keywords.py dictionary-xlkf.png`；截图存档 `docs/evidence/assets/dictionary-xlkf.png`，1920×1080底层截图界面1680×1110 预览，SHA-256 `F35352676B27234123C4AC07995526BEC1A6DAE40B5FA80F176DE2174598735E`。
- 真实界面：41 个本版可用 · 3 个边界/路线（共44）；搜索 `xlkf`，可见 xlkf / xdif / xalg / program / 四个 xdif 函数；选中聚合条目，正文/语法可见。初始临时截图脚本路径拼接错误已改临时脚本并重试成功，未改产品代码。

## 版本和存储

- 版本保持 `0.1.1-beta` / `X v0.1.1` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`；旧标签/旧 dist/xseed 0.3.0 WIP 不动，未重打包、未下载安装、无付费云调用。
- 写文档前 `.tmp/xlkf-predoc-xdisk.json`（2027-01-01T17:24:20+08:00）：X used 1,418,487,941 B、D free 155,444,195,328 B、headroom 48,070,012,928 B；quota 50,000,000,000 B、floor 107,374,182,400 B；ok/floor_ok/baseline_ok 均 true。
- 发布后 `.tmp/xlkf-postpush-xdisk.json`（2027-01-01T17:38:09+08:00）：X used **1,419,438,085 B**、D free **155,443,163,136 B**、headroom **48,068,980,736 B**；quota 50,000,000,000 B、floor 107,374,182,400 B；ok/floor_ok/baseline_ok=true/true/true，over_baseline=false，warnings=[]。

## 发布回执

- 功能与初稿文档提交 **`934fb3539fc677b5f66fc36af0f4300b450c796b`**（父 `2404afa1198512248b04c38a646490c2d9d5adbd`，主题 `feat: aggregate xdif and xalg through xlkf header`，22 files changed / +672 −35）。
- GitHub `Aster-CN/X-Studio`：Git Data API 重建本地 HEAD 差量，tree/commit 与本地相等后 fast-forward；`refs/heads/main=934fb3539fc677b5f66fc36af0f4300b450c796b`。
- Gitee `Aster-home/X-Studio`：`git push gitee main` exit0（`2404afa..934fb35 main -> main`），独立 `ls-remote` 同完整 SHA。
- 本次回执提交只增加发布记录；不改代码、版本、旧标签、旧 dist、种子或 xseed 0.3.0 WIP。


## 边界

- 这是把已实装的 17 个纯 X `dif` 汇聚为一个显式开发头入口并同步发现/可视化；没有实现新的语法、新库函数、动态 ABI 或完整标准库。
- `astdio.xh` 里 5 个 declared-only 名称仍未实现，其他未定义语义不能猜写；不称全部基础库/全部关键字入典。
- 默认 X 成功路径不调用 GCC/g++/CPython 生成，但编译种子/Tk 仍借 CPython；不称 X Studio 完全去宿主、G4 或技术自举完成。
- 这是早期版本、输出是可执行程序（Windows PE），没有数字证书；不要求关闭安全防护。
