# X v0.1.1 Beta / M-0.1.1 · 两操作数链接语句原生与 cpp 首片

- 日期：2026-12-29
- 决定：ADR-0062；第一手依据《X 定义填空录 v0.1-draft》§31b
- 范围：独立两操作数 `&` / `=&=` 语句，已确认的打印链接语义最小切片
- 版本不变：`X v0.1.1 Beta`／`0.1.1-beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2`
- 署名：Aster-ded（Aster）理论开发者/发起人；DSH Agent 代码开发支持

## 实现结果

默认 `native-x64` 与显式 `cpp` 现都实现两拼写。两侧按顺序以现有 `printif` 值格式显示：
整数十进制、loint 十进制、浮点两位小数、str 内容、bool 字面量拼写（动态 True/False）、
list 既有呈现；分隔符固定为全角逗号 `，` (U+FF0C)，本版在独立语句输出末尾补 LF。
native 不调用 Python/GCC/g++ 或宿主标准库，直接由自有机器码调用自有显示例程。

非范围：链接值存储/作实参/返回、括号嵌套、第三个操作数、优先级/结合性、空操作数或尾随分隔符、
转义引号格式、部分输出的事务式回滚。解析边界统一 `XV2031`；返回型 `dif` 内限制为 `XV3403`。
`&` 不是按位与/逻辑 `&&`；`=&=` 不是赋值组合。未改 `astdio.xh` 17 个导出；仍缺五个登记函数。

## 回归与实跑

- 新专项 `python -B -X utf8 -m unittest tests.test_link_operator -v`：7/7 OK。
- 合并 `tests.test_multilang tests.test_link_operator tests.test_dictionary -v`：`Ran 40 tests in 18.156s / OK`，日志 `.tmp/link-operator-targeted-final.log` SHA-256 `468da38fd2eb1b976172bfcd19c5afc9ce61d22c3310961f43b581907f6e8b91`。
- 更新旧逻辑测试对单 `&` 的未知字符预期后，`tests.test_logical_ops tests.test_link_operator -v`：`Ran 18 tests in 19.409s / OK`，日志 `.tmp/link-operator-logical.log` SHA-256 `9e363d6814479bda4cfb0a5e7357a0357e8483d240edaee5539f29cb625924f1`。
- **最终全量**：`python -B -X utf8 -m unittest discover -s tests -v` → `Ran 506 tests in 360.119s / OK (skipped=1)`（505 通过，1 条既有符号链接权限 skip，0 失败/错误）；日志 `.tmp/link-operator-full-final.log` SHA-256 `fe5d06f403afbac6d23e3c0124a1a15000c524480448fcde24f654b8deec7818`。首轮全量旧断言把单 `&` 当未知字符失败已留档 `.tmp/link-operator-full.log`，已更新预期并重跑，不把失败涂成全绿。
- 新示例 `examples/x_v016_link.x` 默认 `python -B -X utf8 -m xlang build ... -o .tmp\x_v016_link.exe` 成功。PE 16,384 B，SHA-256 `06165e62680b150e5612d7e85368483e39361b53b451801598786b05e73ff294`；exit0、stderr空，stdout 四行 `1，2`、`3，4`、`true，false`、`Aster，中文`，UTF-8 stdout SHA-256 `11324c8a751a9262cc1536039ca0f1d5f98c621d621c3bfb77ca6631a311e25d`。
- 本轮审计 `docs/evidence/astdio-audit-link-2026-12-29.json`：42 例，manifest mismatches=[]；native_verified 17；cpp_backend_only/frontend_only=[]；not_implemented 五项不变；extra definitions 新增 `&`/`=&=` 均 native_verified（描述性审计成功路径也检测 cpp）。文件 SHA-256 `da6d706590fa1a306c3380f870eb9a821e01e66be3ef0bbe7f67ebae3fa51b00`。审计只证明本轮列出的已实现行为和边界，不证明完整链接算子或原始库完整。

## 文件与交付状态

实现：`xlang/lexer.py`、`xlang/ast.py`、`xlang/parser.py`、`xlang/ir.py`、`xlang/sema.py`、`xlang/backends/native.py`、`xlang/backends/cpp.py`、`xlang/dictionary.py`、`xlang/gui.py`、`tools/audit_astdio.py`、`lib/astdio.xh`。
测试：新 `tests/test_link_operator.py`；更新 `tests/test_astdio_audit.py`、`tests/test_dictionary.py`、`tests/test_logical_ops.py`、`tests/test_multilang.py`。
示例：`examples/x_v016_link.x`。决定：ADR-0062。生成物不入 Git，不重打旧 zip，不移动旧标签，不触碰 xseed 0.3.0 WIP。

## 存储快照

`tools/xdisk.py --json` 写前（18:45:56）：used 1,292,938,824 B，free 155,584,847,872 B，headroom 48,210,665,472 B；写后（19:02:50，全量后）：used 1,313,792,687 B，free 155,563,847,680 B，headroom 48,189,665,280 B；quota 50,000,000,000 B、floor 107,374,182,400 B，ok/floor_ok/baseline_ok=true，over_baseline/experiment=false，warnings=[]。仅写 `D:\office\X`，无新依赖/下载/付费云调用。

## 公开告知与未完成

**早期版本；X Studio 与生成程序是可执行程序；我们没有数字证书。** 受支持 X 默认由自有 native-x64 生成原生 PE（显式 cpp 仅诊断对照）；X Studio 种子/GUI 仍借用 CPython/Tk，C/Python 兼容子集外仍按规则借用宿主，未完成统一 ABI、完全独立 X Studio、G4 或自举。链接语义剩余未冻结，不擅自扩模型。发布回执附于账本。


## 发布回执

- 功能提交：`8861e9e4232dabf440acb4c4df7b293fc87fc087`，已推送到 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 的 `main`；两端回读及 GitHub API 核对均为 `8861e9e4232dabf440acb4c4df7b293fc87fc087`，旧标签未移动。
- 推送后 xdisk（19:07:24）：used 1,314,415,995 B、free 155,563,147,264 B、headroom 48,188,964,864 B、quota 50,000,000,000 B、floor 107,374,182,400 B；ok/floor_ok/baseline_ok=true、warnings=[]。旧 zip 未重打，xseed 0.3.0 WIP 独立分支未触碰；无新依赖、下载或付费云调用。
