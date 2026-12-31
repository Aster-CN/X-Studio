# X v0.1.1 Beta · 数值类型与布尔入字典（ADR-0072）

日期：2027-01-01（Asia/Shanghai）。状态：已实现并验证，功能提交已推 Gitee/GitHub main 并核验两端同 SHA；收据提交 `a26f003f95e719e38e94f269397cb8b0e469552e` 已推两端并核验。

## 范围

本轮是遵循 Aster m27298“其余关键字、头文件、函数慢慢闭环写入字典”的文档／
字典增量。新增 `float`、`floats`、`double`、`bool` 四个 READY 类型条目和可
默认原生实跑的示例；新增 3 条回归并更新总条目计数。未改编译器、运行时、
关键字、`lib/astdio.xh` 或标准库导出，未新增依赖，未重打包。

## 实际修改

- `xlang/dictionary.py`：在 `int`、`loint` 后补四个独立条目；保留已确认拼写
  `ruturn`、`floats`、`double`，把旧 `dabou` 只写为历史停用名。
- `tests/test_dictionary_numeric_bool_types.py`（新）：3 条。
- `tests/test_dictionary.py`：总条目断言 31→35。
- 同步 README、CHANGELOG、`docs/00-开发策略.md`、历史册、存储账本、AGENTS。

## 验证结果

- 目标命令：
  `D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_dictionary_numeric_bool_types tests.test_dictionary tests.test_astdio_audit tests.test_dictionary_io_headers -v`
  → `Ran 31 tests in 52.847s` / `OK`，exit 0。
  日志 `.tmp/dictionary-types-targeted.log`，SHA-256
  `EB9260C62E6AD2E145912B26F07D85F580EA2585245B72EEDF8B9C07BE9C32EC`。
- 全量命令：
  `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`
  → `Ran 544 tests in 229.220s` / `OK (skipped=1)`，exit 0；543 过、1 既有
  符号链接权限 skip、0 失败／错误。日志 `.tmp/dictionary-types-full.log`，
  SHA-256 `4693008AC98F61DBF2DFCD88926145FD12CF726C471534868D0BC37D4D068D8F`。
- 字典程序化核验：总 35，`Counter({'ready': 32, 'reference': 3})`；四新条目均
  分类“类型”、状态 ready；顺序为 `int, loint, float, floats, double, bool, str`。
- 四个示例真实 native-x64 编译运行输出：
  - float：`2.50\n0.33\n-2\n`
  - floats：`2.75\n-1.25\n-15\n`
  - double：`0.34\n-3.50\n-2\n`
  - bool：`False\n"False"\nTrue\n`
  全部退出码 0、stderr 空，命令由回归实际执行。

## 失败留档／未采用证据

- 第一次截图辅助实际生成了 `.tmp/dictionary-double-header.png`，但 `ImageGrab`
  抓到无关桌面窗口；仅状态 JSON 说明选中 `double`，此图未纳入资产、未当作
  UI 通过证据。没有为截图修改生产程序。相关 UI 行为已有真实 Tk 回归覆盖。
- 本轮无编译／测试失败；早先全量测试不影响本轮结果。未对未知缺口猜测实现。

## 存储

写文档前 `tools/xdisk.py --json`（`.tmp/dictionary-types-predoc-xdisk.json`，
checked_at 2027-01-01T00:22:01+08:00）：
X used 1,353,036,473 B；D free 155,465,981,952 B；headroom 48,091,799,552 B；
quota 50,000,000,000 B／floor 107,374,182,400 B；`ok=true`、`floor_ok=true`、
`baseline_ok=true`、over_baseline=false、experiment=false、warnings=[]。

## 版本、借用与发布边界

版本仍 `X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2`；旧标签、旧 dist、
xseed 0.3.0 WIP 独立分支不动。默认受支持 X 由自有 native-x64 编译运行，不调用
GCC/g++/CPython；编译器种子/界面仍借 CPython/Tk，显式 cpp 与 C/Python 兼容
回退的借用边界不变。未重打包、未新增下载/依赖/付费云。早期版本、可执行程序、
没有数字证书的告知保留；不称完整原始库、Studio 完全独立、G4 或自举。

## 发布回执

- 功能提交：`b23c48cd8d1e1a171eb76d7e86ba721760f93976`（父 `68f33f430f4e231777b4bd7088e8439e8748d895`）。
- GitHub / Gitee `main`：均已核验为 `b23c48cd8d1e1a171eb76d7e86ba721760f93976`；Gitee `git ls-remote` 与 GitHub 授权接口回读一致。
- 推送后 `.tmp/dictionary-types-postpush-xdisk.json`（2027-01-01T00:26:23+08:00）：X used **1,355,356,418 B**、D free **155,465,416,704 B**、headroom **48,091,234,304 B**；quota/floor 不变，ok/floor_ok/baseline_ok=true、warnings=[]。
- 收据提交：`a26f003f95e719e38e94f269397cb8b0e469552e` 已推 Gitee/GitHub `main`，两端回读同 SHA；功能与收据提交均已推送。
