# 输入输出入口复核与已闭环源库头文件写入语言字典（2026-12-31）

- 决策：ADR-0071；依据 Aster m27298“先闭环输入输出函数和头文件吧，其余的关键字，头文件，函数慢慢闭环并写入字典”。
- 状态：实现/定向及全量回归已证实，已发布并核验远端。
- 基底：`2c7d0dc5b2c2f005756b64059662dc744adf2c6d`；版本保持 `X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2`，旧标签/旧 dist/xseed WIP 未动。
- 署名：Aster-ded（Aster）理论开发者/项目发起人；DSH Agent 代码开发支持。

## 1. 输入输出函数复核

字典中分类“输入输出”的可用条目恰为 `printif`、`scunif`、`ifinput`：
- `printif`：一个实参，将值写标准输出并追加 LF 后刷新；默认原生实核 int/loint/float/floats/double/str/bool/list，含浮点两位/负号、bool True/False、字符串转义与列表显示。未改实际输出实现。
- `scunif` / `ifinput`：同义无参读一行返回 str；LF/EOF 分行，CRLF 去 CR+LF，末行无 LF 返回，EOF 无字节空串，非法 UTF‑8 XNAT04、IO XNAT03，行缓冲动态增长；现有 `tests.test_native_input` 5 条复核通过。
- 未发现需新增命名/改实现的缺口；未添加 printf/scanf/格式解析/文件库/新副作用。I/O 未改代码，仅核实原实现/说明/测试并在字典可检索。

## 2. 新入字典的两个已闭环源库头

`xlang/dictionary.py` 新增 READY `X 源库文件` 条目，总数29→31，READY 26→28（3个边界/路线不变）：
- `xdif.xh`：显式 `#xiflook<xdif.xh>`，4个纯X dif：x_abs/x_gcd/x_repeat/x_clamp；给出真示例和边界（负次数空串、大重复受内存、不是astdio导出/动态ABI）。
- `xalg.xh`：显式 `#xiflook<xdif.xh, xalg.xh>`，13个纯X dif：x_min/x_max/x_lcm/x_power/x_factorial/x_fibonacci/x_is_prime/x_digit_sum/x_sign/x_is_even/x_digit_count/x_isqrt/x_is_perfect_square；谓词int 1/0不是bool返回；大阶乘/指数按当前有界算术口径环回；x_isqrt不是浮点sqrt。
- 不修改 lib 源函数、examples 或 astdio 导出。其他未入字典的关键字/函数/头文件仍待逐项闭环，不冒称全量。

## 3. 测试与界面证据

- 定向命令 `D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_dictionary tests.test_dictionary_io_headers tests.test_native_input -q` → `Ran 27 tests in 7.192s / OK`。
- 新文件 `tests/test_dictionary_io_headers.py` 4条：I/O恰三项 READY；两源库头可搜索、example_file存在；字典签名逐行对照 lib/xdif.xh 与 lib/xalg.xh；内嵌示例经真实默认 native 编译运行，stdout `9\n6\nababab\n100\n` 与 `-7\n12\n1024\n120\n1\n`，exit0/stderr空。既有 test_dictionary.py 仅更新计数。
- 全量命令 `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v` → **Ran 541 tests in 239.924s / OK (skipped=1)**，540过、1既有符号链接权限skip、0失败/错误。日志 `.tmp/dictionary-io-headers-full.log` SHA-256 `2E04175C58746F24234ECA98625ACFA9E7BF24230EC902372FEC7BE159C17592`。
- 真实 X 语言字典 Tk 窗口截图 `docs/evidence/assets/XStudio-字典-输入输出与源库头文件-2026-12-31.png`（1680×1110，245,280B，SHA-256 `4E7D5BE668AED7C5CB984CFF8B95E546A43A448F46507DF6071FCE82CA0160F1`）：搜索xalg，匹配1/31，条目READY，页头“28个本版可用·3个边界/路线”，展示13函数签名与显式两库头。是从真实工作区代码启动的X Studio字典窗口，不是静态示意图。

## 4. 存储与发布

写文档前 `.tmp/dictionary-io-headers-predoc-xdisk.json`（2026-12-31T23:59:43+08:00）：X used **1,351,584,972 B**，D free **155,467,481,088 B**，headroom **48,093,298,688 B**；quota 50,000,000,000 B、floor 107,374,182,400 B；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、warnings=[]。未下载/安装依赖、未付费云调用，仅写 `D:\office\X`。实现提交/推送回执及文档后/推送后快照由 release/storage 字段与后续追加记录。

文档落盘后 `.tmp/dictionary-io-headers-postdoc-xdisk.json`（2027-01-01T00:01:16+08:00）：X used **1,351,600,307 B**，D free **155,467,460,608 B**，headroom **48,093,278,208 B**；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、warnings=[]。此快照与写文档前分别保留，不能把差额误当作净文档体积。功能提交 `f2daf84955142b4f4af5b928d56971c18ef629c9` 已推 Gitee 与 GitHub，两端 `main` 均核验同 SHA；父提交 `2c7d0dc5b2c2f005756b64059662dc744adf2c6d`。

推送后 `.tmp/dictionary-io-headers-postpush-xdisk.json`（2027-01-01T00:03:07+08:00）：X used **1,352,320,648 B**，D free **155,466,711,040 B**，headroom **48,092,528,640 B**；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、warnings=[]。回执文档另提交并更新 JSON release 字段。

发布回执文档提交 `4296dc9cbaa11bff6cff93565741c920016436c0` 已推 Gitee/GitHub 并核验两端同 SHA；最后仅把该回执 SHA 写回证据 JSON。旧标签、旧 dist 与 xseed 0.3.0 WIP 未改。
