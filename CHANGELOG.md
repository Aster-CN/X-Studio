# X 编程语言 · 变更录

本文件记录面向使用者的版本变化。定义原文、逐项填空、实验证据和历史过程仍分别保存在 `docs/specs/`、`docs/evidence/` 与 `docs/history/`。


## 自举环境探针与原始字节读写实验补丁 · 2027-01-01（ADR-0083；实现与验证，版本不变）

- 按 Aster m30745 的 ¥2 专项实验授权，在 Stage-0 NO-GO 后补最小自举环境缺口；只支持默认 native-x64，不冻结为 astdio 导出或完整语言表面。
- 新增 `s[i]` / `boot_byte_at(str,int)->int` 原始 UTF-8 字节索引（0..255，越界 `XNAT08`）；`int(any)` 接受整数标记 list 元素（否则 `XNAT09`）；`boot_read_bytes(path)->list`、`boot_write_bytes(path,list|str)->()` 和 `boot_write_stdout(list|str)->()` 以自有 x64 runtime 调用 KERNEL32 的原始文件/标准输出字节能力。非法字节 list `XNAT10`、I/O `XNAT11`、超2 MiB `XNAT12`，均 exit4；不静默回退 GCC/g++/CPython/CRT。
- `bootstrap/probe_selfhost.py` schema0.2 的5探针全满足但自举结论仍 `false`；历史 Stage-0 schema0.1 NO-GO 证据保留。新增 `tests/test_bootstrap_env.py` 7 条，更新 `tests/test_selfhost_probe.py` 5条；定向12条 OK，最终全量 **`Ran 591 tests in 252.620s / OK (skipped=1)`**（590通过、1既有skip、0失败/错误）；`tools/audit_astdio.py` exit0、manifest一致、native_verified17、declared_only5未实装。
- 这是实验补丁，不是完整编译器自举、完整原始标准库、G4 或 IDE 完全独立。编译器种子/Tk 仍借 CPython/Tk，显式 cpp 对照不具这些能力；旧标签/旧dist/xseed0.3 WIP不动、未重打包、无新依赖/下载/付费云。策略文档仍 v0.1.4，软件仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`。早期版本、可执行程序、没有数字证书的告知保留。

## 完全独立自举可行性：Stage-0 门槛探针 · 2027-01-01（ADR-0082；仅实验，有界 NO-GO，版本不变）

- 按 Aster m30552，仅检验当前 X 已公开语言表面能否完全独立完成自举；新增 `bootstrap/probe_selfhost.py`、`bootstrap/README.md` 与 `tests/test_selfhost_probe.py`，Python 只作观察台，借真正默认 `NativeBackend` 编译/运行。
- 正面对照递归 `fact(6)` 原生 PE 输出 `720\n`；但 `s[0]` 报 `XV3219`、list 的 ANY 元素转 int 报 `XV3211`、`std.fs.write_bytes(...)` 报 `XV2001`、`printif([0,255,77,90])` 只是格式化文本而非原始字节。结论：当前 X-0.1.3 不能完全独立完成自举，这是有限范围实验的 NO-GO，不是永久否定。
- 5 条新测试通过；最终全量 `Ran 584 tests in 271.129s / OK (skipped=1)`。不改产品实现、语言/IR/后端/库导出、版本、旧标签、旧 dist、xseed 0.3.0 WIP；无下载/安装/付费云/重打包。

## astdio.xh 独立的第二垂直片：数值/文本 str 六重载迁入纯 X 源码层 · 2027-01-01（ADR-0081；实现，版本不变）

- `lib/astdio.xh` 新增六个普通 `dif str(v: T) -> str` 包装（`int`、`loint`、`float`、`floats`、`double`、`str`），体内 `ruturn __astdio_str_value(v)`；`bool`/`any`/`list` 三种旧路径仍由编译器承载。
- 公开 `str` 调用按需装入源码重载并通过普通 `IRFunction`；受信任 astdio 源码可调用私有边界并落到既有类型化转换节点，用户直调私有名、重定义保留名或错误参数数仍分别诊断。未改 native/cpp 生成逻辑、语法、IR 结构、版本，也未新增宿主调用。
- `lib/astdio.contract.json` 仍 `experimental-basic-library-descriptor` / `partial` / 17 exports / 16 cpp_backend_exports / 5 declared_only；`source_backed_exports` 仍只列 `scunif`、`ifinput`，新增 `source_backed_overloads.str` 六项与 `compiler_retained_str_overloads` 三项，明确 `str` 只是部分重载源化，不能整体列作 fully source-backed。
- 真实 `examples/astdio_str_wrappers.x` 以默认原生 native-x64 构建：PE 16,896 B，exit0、stderr 空，输出八行 `-42 / 4294967297 / 3.75 / -1.25 / 2.67 / "A\"B" / "true" / [1, "a"]`。六重载的 native 与显式 cpp 对照通过；bool/any/list 旧路径、私有边界与源码计数回归通过。
- 新增5条专项；旧断言修正后最终全量 **`Ran 579 tests in 278.894s / OK (skipped=1)`**（578 通过、1 既有 skip、0 失败/错误）；`tools/audit_astdio.py` exit0，manifest 一致、native_verified 17、declared_only 5 未实装。X Studio 字典同步 astdio 标签/摘要/notes，仍 44 条 = 41 READY + 3 REFERENCE，真实 Tk 截图已归档。
- 只算六个数值/文本 `str` 壳层源化的第二个垂直片；内部格式化/转义边界仍由编译器/后端生成，不是完整原始库独立、全部换血、G4、自举或 IDE 独立。策略**文档**版本升为 v0.1.4（旧 v0.4 原文归档保留）；软件仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`，旧标签、旧 dist、xseed 0.3.0 WIP 不动，未重打包、无新依赖/下载/付费云；早期版本、可执行程序、没有数字证书的告知保留。发布回执随后追加。

- **2027-01-01 · astdio 六重载源码层发布回执：** 功能提交 `17ff67024d2368555a96e203f5ebe7ce7e082f67`（父 `622d0f5`）已推 Gitee/GitHub `main` 并核验两端同 SHA；Gitee `622d0f5..17ff670 main -> main`，GitHub 用既有 Git Data API 精确复建同 tree/commit 并快进，均成功回读同一 SHA。推送后 `.tmp/astdio-str-postpush-xdisk.json`（20:33:23）：X used 1,467,740,223 B、D free 155,394,416,640 B、headroom 48,020,234,240 B，ok/floor_ok/baseline_ok=true、warnings=[]。回执仅改文档/证据/账本，不改代码/产物/标签，不重打包；旧标签、旧 dist、xseed 0.3.0 WIP 未动，早期版本/可执行程序/没有数字证书告知保留。

## astdio.xh 公开输入迁入纯 X 源码层与契约分离首片 · 2027-01-01（ADR-0080；实现，版本不变）

- 原机器契约移到 `lib/astdio.contract.json`，保留原 `partial` 分类、17 exports / 16 cpp_backend_exports / 5 declared_only 与审计清单；`lib/astdio.xh` 变为可解析的纯 X 源码，只含公开 `scunif()`、`ifinput()` 两个零参 `dif` 包装及注释。
- 两公开输入名退出编译内建特判，按调用需要装入纯 X 包装并生成普通 IR 函数；私有行读边界仍由 native `rt_read_line` 或显式 cpp `xrt_input_line` 承担。其余 15 项仍由编译器/后端承载，五个 declared-only 仍未实现。
- `examples/astdio_source_input.x` 默认 native 实跑 exit0：stdin `hello\n世界\n` → stdout `A:hello\nB:世界\n`，stderr 空，PE 16,384 B。新增5条专项、81条定向通过，最终全量574条中573过+1既有skip、0失败/错误；审计 manifest 一致、native_verified 17。
- 字典的 astdio 条目同步为“基本库源码层与契约（实验性）”，仍44条=41 READY+3 REFERENCE。只算首个源码层垂直片，不是完整原始库独立、全部换血、G4、自举或 IDE 独立。版本/旧标签/旧dist/xseed 0.3 WIP不变，不重打包；早期版本、可执行程序、没有数字证书的告知保留。
- **2027-01-01 · astdio 源码层与契约分离首片发布回执：** 功能提交 `d06127a33580c48ea7d51314c5278e54094e7650`（父 `34398a7`）已推 Gitee/GitHub `main` 并核验两端同 SHA；Gitee `34398a7..d06127a main -> main`，GitHub 用 Git Data API 精确复建同 tree/commit 并快进，均为 exit0/远端同 SHA。推送后 X used 1,442,954,578 B、D free 155,419,443,200 B、headroom 48,045,260,800 B，floor/baseline OK、warnings=[]。回执仅改文档/证据/账本，不改代码/产物/标签，不重打包；旧标签/旧dist/xseed WIP未动。

## `xlkf.xh` 开发头聚合 xdif 与 xalg 的 17 个纯 X dif · 2027-01-01（ADR-0079；版本不变）

- 新增显式开发头 `lib/xlkf.xh`，只声明对 `xdif.xh`、`xalg.xh` 的依赖；`#xiflook<xlkf.xh>` 展开到既有 17 个纯 X `dif`，不复制函数体、不增加宿主内建、不改 astdio 导出。
- `xlkf.xh` 在调用方明确选择时按 `xdif → xalg` 排序去重；单写 `xalg.xh` 仍要求显式 `xdif.xh`（否则 XV3213）。旧直接包含有效。
- X Studio 字典新增 READY `xlkf.xh` 并更新入口说明；总条目 43→44（41 READY + 3 REFERENCE），仍有 5 个 declared-only 未实装。
- 原生示例 check/build/run 全 exit0（PE 21,504 B，8 行输出）；新增 8 条测试，定向 41 条 OK、全量 569 条中 568 通过 + 1 既有 skip、0 失败/错误。
- 不改版本 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`、旧标签、旧 dist、`xseed 0.3.0` WIP；不称完整原始库或 Studio 完全独立。没有数字证书，输出是可执行程序。

## xdif 四个纯 X dif 函数逐函数入字典 · 2027-01-01（ADR-0077；版本不变）

- 为 `lib/xdif.xh` 已有的 `x_abs`、`x_gcd`、`x_repeat`、`x_clamp` 各新增 READY “X 源库函数”检索页，明示须显式 `#xiflook<xdif.xh>`，并登记有界整数、负数/零计数、`x_clamp` 不校验反向边界的实际契约。
- 新增5条默认 native 回归并同步总数断言：字典43条（40 READY +3 REFERENCE）；定向29条OK；全量561条中560过、1既有skip、0失败/错误。纯 X `dif` 函数条目，不计入 astdio 导出；不改语言、库源、后端、版本或旧标签/dist，仍非全部入典或完整原始库。

## 语言字典现势性校正 · 2027-01-01（ADR-0076；版本不变）

- 修正 `program` 的显式 `xdif.xh`/`xalg.xh` 源库与当前顺序说明；`variables` 补 `list` 类型和赋值示例；`str` 列明实际支持的转换类型闭集。
- 新增3条字典与真实默认 native 回归，定向28条OK；全量556条中555过、1既有skip、0失败/错误。不改语言/后端/运行时/导出/版本；真实字典截图留档，仍不是全部入典或完整原始库。

## 语言字典语法示例保留相对缩进 · 2027-01-01（ADR-0075；版本不变）

- 修复 `xlang/dictionary.py::_entry` 对语法条目逐条 `dedent` 导致嵌套示例缩进丢失的问题，保留作者写入的相对缩进和 `example` 的整段去公共缩进。
- 影响 `program`/`ifs`/`while`/`for`/`break`/`continue`/`dif`/`ruturn` 8 个条目共 25 行；不改关键字、解析、语义、IR、后端、运行时、导出或版本。
- 新3条布局/真实 Tk 回归，合并定向27条OK；全量553中552过+1既有skip、0失败/错误。旧标签、旧dist、xseed 0.3.0 WIP 未动。

## `ruturn` 与 `dif` 推断、无值返回、重载制入 X Studio 字典 · 2027-01-01（ADR-0074；版本不变）

- 新增 READY 函数条目 `ruturn`：唯一返回关键字；`ruturn 表达式` 立即返回，无值函数可裸 `ruturn` 提前结束；`return`/`rututn` 均非法；unit 不能作为值。示例由默认 native 真编译运行，输出 `14\nnegative\nnonnegative\n`。
- 修正 `dif` 条目：无返回注解时推断统一返回类型或 unit，无注解不可混用裸/带值 ruturn；同名 dif 按实参个数与精确参数类型重载，不按返回类型；当前显式 `-> void` 仍不支持（XV3104）。
- 仅改字典/测试/文档，不改语言实现/IR/后端/运行时/astdio导出或版本。新测试3条，定向24条通过；全量550条中549过+1既有skip、0失败/错误。真实Tk截图、审计与旧标签/旧dist/xseed WIP边界保留。

## `break`、`continue` 与 `^//` 入 X Studio 字典 · 2027-01-01（ADR-0073；版本不变）

- 按 Aster 逐步闭环入典：新增 READY 的 `break`、`continue`（循环流程控制）与 `^//`（固定√2字面量，默认 float；floats/double 为 binary64）条目，均给真实默认可运行示例。
- 条目总数35→38（35 READY +3边界）；空白搜索按首字符分组，`^//` 的 `#` 组位于字母组前。只改字典/测试/文档，未改编译器、运行时、导出或版本。
- 新3条测试覆盖入典与三例原生编译运行；合并定向43条通过。全量547条中546过+1既有skip、0失败/错误。三张真实字典截图与审计仍17原生覆盖/5项延期；不称完整原始库、G4或Studio完全独立。
- 旧标签/旧dist/xseed0.3 WIP未动，未重打包；种子/GUI仍借CPython/Tk。早期版本、可执行程序、没有数字证书告知保留。

## 数值类型与布尔条目写入语言字典 · 2027-01-01（ADR-0072；版本不变）

- 按 Aster 的逐步闭环方向，在 `xlang/dictionary.py` 新增四个独立 READY 类型条目：
  - `float`：binary32，闭区间 ±2^32，两位小数显示与向零截断；
  - `floats`：binary64，闭区间 ±2^32，并标注与 float 的实测舍入差异；
  - `double`：Aster 更名后的标准英文类型名，旧 `dabou` 已停用；
  - `bool`：四种字面量拼写、bool 条件、计算显示与 `str(bool)` 可见引号口径。
- 字典总数 31→35（32 READY + 3 REFERENCE）；四个内嵌示例默认 native-x64 实跑通过。新测试 3 条，合并定向 31 条 OK；全量 544 条中 543 过 + 1 既有 skip、0 失败/错误。
- 功能提交 `b23c48c` 已推 Gitee/GitHub `main` 并核验同 SHA。只补字典/测试/文档，不改语言表面或运行时。仍为早期版本；种子/GUI 借 CPython/Tk，不是完整原始库、独立 Studio、G4 或自举。旧标签/旧 dist/xseed 0.3.0 WIP 未动，未重打包。

## 输入输出复核与已闭环源库头入字典 · 2026-12-31（ADR-0071；版本不变）

- 按 Aster 先闭环输入输出函数和头文件。确认 printif/scunif/ifinput 三个 READY 入口与实现/说明一致，不改 I/O 运行时。
- 语言字典新增 READY 的 xdif.xh、xalg.xh 源库头条目，展示完整签名、显式头写法、可运行内嵌示例与边界；总条目29→31，本版可用26→28。
- 新4条测试校验 I/O分类、头文件可搜、签名不漂移及真实默认原生运行。定向27 OK，全量541中540过+1既有skip、0失败/错误；真实字典截图见证据。
- 仍为早期版本/可执行程序/没有数字证书；种子/GUI借CPython/Tk，默认受支持X走自有native-x64；不称完整原始库或完全独立Studio；其余关键字/头文件/函数慢慢闭环入典。

## 纯 X `dif` 组合源库 `xalg.xh` · 2026-12-31（ADR-0068；默认原生与 X Studio 实跑，版本不变）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- **第二个实验源库：** `lib/xalg.xh` 全用 X 自身 `dif` 写 `x_min`/`x_max`/`x_lcm`/`x_power`；`x_lcm` 调 `xdif.xh` 的 `x_abs`/`x_gcd`，`x_power` 用 `while` 累乘。负指数返回0、0次返回1是实验算法约定；有界 int 乘法溢出按X运行期检查。无新关键字、内建、宿主代码或 astdio 导出。
- **显式组合：** 调用方须同时写 `#xiflook<xdif.xh, xalg.xh>`；白名单登记的依赖仅对已请求名字做稳定排序，不自动补依赖；缺 `xdif.xh` 仍 XV3213 且定位 `xalg.xh`。不是动态库/ABI或通用包系统。
- **实跑：** 默认 native-x64 示例 PE18,432B，exit0/stderr空，stdout23B `-7/3/12/42/0/1024/1/-8`；真实 X Studio 脱离只测后端，输出八行并显示原生成功。
- **验证与失败：** 新组合测试4条，与xdif7条共11条通过。首轮全量531条中1既有 Alt+C 取消测试因高负载0.25秒未及输出失败，日志保留；延长调度等待后三轮定向通过，最终全量531条中530过、1既有skip、0失败/错误。
- **边界：** 实验组合源库切片，不是完整原始库/统一ABI/G4/自举或Studio完全独立；种子/GUI仍借CPython/Tk；旧版本/标签/旧dist/xseed0.3 WIP未动。详见 [ADR-0068](docs/decisions/0068-纯X源dif组合库xalg与显式依赖排序.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-用dif编写的组合源函数库xalg-2026-12-31.md)。

## 用 `dif` 编写的原生源函数库首片 `xdif.xh` · 2026-12-29（ADR-0067；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- **首个 X 源函数库：** `lib/xdif.xh` 只包含用现有 `dif` 定义的 `x_abs`、`x_gcd`、`x_repeat`、`x_clamp`，无新关键字/内建/宿主代码；`examples/xdif_native_library.x` 显式写 `#xiflook<xdif.xh>` 后调用四函数。
- **装载边界：** 只允许显式请求且名字在仓库白名单中的 `xdif.xh`（2 MiB、UTF-8），库内只能含 `dif`；无隐式加载、第三方搜索路径、动态库或网络。`astdio.xh` 的17项原导出保持不变，本库四函数不计入其描述符。
- **编译路径：** 同一自有前端/语义/`xcf-ir/0.2`，默认 native-x64 直接编码 PE；真实样例 exit0、stderr空、五行输出 `9/6/6/ababab/100`；在 mock 禁止 `subprocess.Popen` 时仍构建成功。真实 X Studio 同样显示原生运行成功。
- **验证：** 新 `tests/test_dif_source_library.py` 7条；全量 **`Ran 527 tests in 227.201s / OK (skipped=1)`**（526过、1既有skip、0失败/错误）。首跑测试误读无此字段的 IRFunction 已修，不属编译器失败。
- **边界：** 是实验性 X-authored 源库首片，不是完整模块/动态库/标准库、不是自举或 Studio 独立。种子/GUI仍借 CPython/Tk；旧版本标识、标签、旧便携包与 xseed0.3 WIP不动，未重打包。见 [ADR-0067](docs/decisions/0067-用dif编写的原生源函数库首片xdif.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-用dif编写的原生源函数库首片xdif-2026-12-29.md)。


## 用闭环纯 X `dif` 补充 xalg 整数基础函数 · 2026-12-31（ADR-0070；默认原生与 X Studio 实跑，版本不变）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- **纯 X 源库增量：** 在显式实验源库 `lib/xalg.xh` 加 `x_sign(n:int)->int`、`x_is_even(n:int)->int`、`x_digit_count(n:int)->int`、`x_isqrt(n:int)->int`、`x_is_perfect_square(n:int)->int`；仅用已经闭环的 `dif/int/比较/while/if`，无新关键字、内建、后端/运行时或 `astdio.xh` 导出改动。
- **边界：** `dif` 当前只返回值域数值/str，五个函数返回 int 1/0，条件用法显式比较；`x_isqrt` 用 `mid <= n / mid` 二分整数下取整，覆盖 int 上界 2^32；有界 int 溢出/大循环仍按现行口径，不称任意精度/标准数学库/完整原始库。
- **验证：** 新 integer-foundations 3 条，与 numeric 3、组合 4、xdif 7、dif 闭环 8 共 25 条定向通过；全量 **537 条中 536 过、1 既有 skip、0 失败/错误**。新示例默认 native-x64 PE 21,504B，exit0/stderr空、stdout 27B 十行；真实 X Studio 同十行成功。
- **不变：** 版本 `X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2`、旧标签/旧 dist、xseed 0.3.0 WIP 不动；只写 `D:\\office\\X`。种子/GUI 借 CPython/Tk，默认受支持 X 路径不借宿主；不称 Studio 完全独立/G4/自举。详见 [ADR-0070](docs/decisions/0070-纯X-dif整数基础补充切片.md) 与证据。

## 纯 X `dif` 基础数值扩展切片 · 2026-12-31（ADR-0069；默认原生与 X Studio 实跑，版本不变）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- **来源与范围：** Aster m27009 要求先以已闭环 `dif` 逐步完整 X 基础标准库，再独立化，并随时确认 `dif` 未被破坏。本轮只在显式请求的实验源库 `lib/xalg.xh` 新增 `x_factorial`、`x_fibonacci`、`x_is_prime`、`x_digit_sum` 四个纯 X `dif` 函数；`x_digit_sum` 复用 `xdif.xh` 的 `x_abs`。没有编译器/后端/运行时/关键字/AST/IR/astdio导出/白名单改动。
- **失败留档：** 初版 `x_is_prime -> bool` 及直接把返回当条件，实际触发 `XV3104`（dif 返回值仅支持数值或str）和 `XV2020`；没有改闭环或绕过诊断，改为返回 int 1/0，测试条件写 `==1`。源码注释和证据明记该边界。
- **验证：** 新增 `tests/test_dif_source_library_numeric.py` 3条；与既有 xdif7、组合4、dif闭环8合计22条 OK（4.227s）。全量 `.tmp/xalg-numeric-full.log` **`Ran 534 tests in 248.689s / OK (skipped=1)`**=533过+1既有skip、0失败/错误；既有 dif 闭环8条保持全过。
- **原生实跑：** `examples/xalg_numeric_extensions.x` 默认native-x64 PE19,456B SHA-256 `a32c4e2b…`，exit0/stderr0，stdout12B `120\n55\n1\n24\n` SHA-256 `6f883871…`；真实 X Studio 运行成功并显示未调用GCC/g++/CPython、PE与四行输出。截图 `docs/evidence/assets/XStudio-xalg数值基础扩展-2026-12-31.png`。
- **边界：** 负数阶乘/负索引斐波那契返回0、素数返回int 1/0、数位和取绝对值，均为本实验明说约定；大结果沿用有界int环回，大循环不保证终止。它们不是Aster冻结命名、astdio导出、动态ABI、完整原始库/G4/自举/完全独立Studio；种子/GUI仍借CPython/Tk。版本 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`、旧标签/旧dist/xseed0.3 WIP不动，未重打包。详见 [ADR-0069](docs/decisions/0069-纯X-dif数值基础扩展切片.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-用dif扩展xalg基础数值函数-2026-12-31.md)。
## `dif` 推断返回、无值函数、重载闭环与 `double` 更名 · 2026-12-29（ADR-0066；已发布回执）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- 验证：受影响定向65条通过；最终全量520条中519通过、1条既有skip、0失败/错误（223.172s）。新增 `tests/test_xlang_dif_closure.py` 同时覆盖前端错误与 native/cpp 真实运行；首轮前向 `sum` 误伤、旧测试变量名 `double` 冲突及取消测试时序失败均留档。

- 无返回注解的 `dif`：全部带值返回时推断首返回类型，裸 `ruturn` 或自然落尾为 `unit`；显式返回注解保持。`unit` 仅在语句位置调用，不能赋值或作为有值表达式；无返回注解不可混用裸/带值返回，有值函数所有路径必须返回。
- 同一 `dif` 可按参数个数与参数类型重载；按实参精确匹配，不做隐式转换。native 用唯一内部符号，显式 cpp 用唯一函数名；旧变参求和体保留并拒绝与同值返回组混用。
- 用户确认将 `dabou` 令牌更新为标准单词 `double`。词法保留字/类型/显式转换/错误文本、字典、`astdio.xh` 的 exports/cpp_backend_exports、审计脚本、测试和示例同步；旧 `dabou` 不再注册，按未知调用报 `XV3213`。历史证据中原文不改。
- 仍非完整原始库、全后端一致、Studio独立/G4/自举；版本/标签/旧dist不变，xseed0.3 WIP不触碰。

## 三引号多行字符串 · 2026-12-29（ADR-0064；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- 按已登记定义，默认 native 与显式 cpp 的共享前端接受 `'''...'''` 与 `"""..."""` 跨行字符串；正文保留 LF、缩进和 #，转义规则与单行字符串相同，普通单/双引号仍不得裸换行。
- 未闭合三引号报 XV1002；词法逻辑行保持后续物理行号不变。头/注释扫描与 GUI 着色不误判字符串正文。
- 新回归 5 条，合并定向 55 条 OK；全量 512 条中 511 通过、1 既有 skip、0 失败/错误。不改版本/IR/库导出，未重打包。
- 仍缺的 5 个 `declared_only` 名称不是本轮缺口；不称完整原始库、完全独立 Studio、G4 或自举。

## Compiler 公共入口默认原生后端对齐 · 2026-12-29（ADR-0063；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- `xlang.driver.Compiler()` 省略 backend 时现选择自有 `NativeBackend()`；显式 `Compiler(CppBackend())` 仍可用于诊断/对照。
- 修的是库入口与 CLI/X Studio 默认路径不一致；不改语言语法、IR、库导出、版本或旧标签。
- 旧 C++ 文本/checked 回归显式注入 CppBackend，不删除断言；新回归实际编译运行默认 native PE。
- 定向8/8；全量507中506过+1既有skip、0失败/错误。详见 [ADR-0063](decisions/0063-Compiler公共入口默认原生后端对齐.md)。

## 两操作数链接语句 `&` / `=&=` · 2026-12-29（ADR-0062；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- 按 Aster 已登记定义，默认 native-x64 与显式 cpp 接通两种等价拼写的独立二操作数链接语句；按 printif 可打印格式顺序输出两侧，以全角逗号 `，` 分隔，本版语句末补 LF。
- 未冻结的结果存储、嵌套、链式、优先级/结合性不擅自实现，对应边界明确报错。
- 新增 7 条专项，最终全量 506 条中 505 通过、1 既有 skip、0 失败/错误。
- 仍缺 `andifs/afts/ifos/rootos/rtos`；`astdio.xh` 17 导出不变且仍 partial。

## X Studio `Alt+C` 取消前台 X 控制台运行 · 2026-12-29（ADR-0061；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- **已登记交互落地：** 按《定义填空录》§57–58，Aster 已确认 X Studio 前台运行 X 程序时可按 `Alt+C` 中止，包括纯 `while` 无限循环，保留源文件与已显示输出；独立 exe 不内置快捷键。本轮没有新增关键字、函数、库导出、后端操作或工具栏按钮。
- **实现：** `xlang/proc.py` 的 `run_clean` 增加可选 `cancel_event`；触发时终止整个 Job Object、排空已刷新 stdout/stderr，再抛携带部分输出的 `RunCancelled`。`xlang/gui.py` 每次 X 控制台运行用独立事件，绑定 `Alt+C`/`Alt+c`；处理 `run_cancelled` 显示“运行已取消”、保留部分输出、耗时并回到空闲。`xlang/dictionary.py` 与欢迎说明同步。
- **边界：** 只对 X Studio 中当前前台 X 控制台运行有效；不是语言级 `break`、独立 exe API、C/Python 借用宿主取消或 `uibox` 取消。终止方式不运行 finally/析构，不恢复未刷新缓冲、不保证外部副作用回滚、不是硬实时；12 秒超时仍保留。受支持 X 的生成/执行仍是自有 native-x64；种子/GUI仍借 CPython/Tk，不称完全独立化。
- **验证：** 新增 `tests/test_studio_cancel.py` 4条，定向 `Ran 4 tests in 2.266s / OK`；最终全量 **`Ran 498 tests in 227.977s / OK (skipped=1)`** = 497通过＋1既有符号链接权限 skip、0失败/错误。真实界面运行原生无限循环，先输出 `before-cancel-1/2`，Alt+C 后约0.9秒取消并保留两行；截图与转录在证据包。
- **版本与交付：** 仍 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`，旧标签/旧 dist/xseed0.3 WIP 不动，未重打包。详见 [ADR-0061](docs/decisions/0061-XStudio-AltC取消前台X控制台运行.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-XStudio-AltC取消前台X控制台运行-2026-12-29.md)。

## 第一手方向赋值与恒等比较语法 · 2026-12-29（ADR-0060；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- **新增已确认语法：** `a <== 1+1` 与 `1+1 ==> a` 都赋给普通变量 `a`，分别指定箭头所指的接收方；`===` 为第一手恒等比较拼写，本版与 `==` 共用普通相等、返回 bool，**不是 JavaScript 式严格类型检查**，可直接用于条件和 `printif`。反向接收非法、字面量/表达式不可作接收方（`XV2001`）；复用既有赋值/比较语义，无新 AST/IR 或后端，无新增函数/库导出。
- **实现/字典：** 自有 `xlang/lexer.py` 最长匹配、`xlang/parser.py` 方向检查及既有 Assignment/Compare、`xlang/gui.py` X 着色、`xlang/dictionary.py` 说明同步；C/Python 词法表不改。新增 `tests/test_defined_operator_syntax.py` 6条与示例 `examples/x_v015_directional_identity.x`。
- **验证：** 合并定向66条OK；默认 native 示例 PE16,384 B，exit0/stderr空，stdout `7\n13\nTrue\nFalse\nidentity-ok\n`。最终全量 **`Ran 494 tests in 219.156s / OK (skipped=1)`** = 493过、1既有skip、0失败/错误。审计40例、manifest一致、native_verified仍17、未实现仍五项；新写法是额外通用语法，不占 `astdio.xh` 导出。
- **边界：** 不改 `===` 未单独冻结的跨数值细义，不外推链式赋值；**不是原始库完整、全后端一致或Studio独立化**。版本/旧标签/旧dist/xseed0.3.0 WIP不动、未重打包；默认 native 受支持路径仍不借宿主，种子/GUI仍借CPython/Tk。早期版本/可执行程序/没有数字证书/借宿主告知保留。

## 默认原生闭环算术与不定上限实参 `sum` · 2026-12-29（ADR-0059；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- **闭环算术：** 默认自有 `native-x64` 对 `int`（±2^32）和 `loint`（±2^64）普通 `+ - *` 与一元负号按模 `2L+1` 环回；字面量、超极限赋值、除零/取模零、显式缩窄与浮点范围检查不随之变成静默回绕。`loint` 乘法用自有 128 位模规范，不借宿主任意精度库。
- **循环/求和：** `for` 在 `int` 上限正常步进保留终值停止；旧式 `dif` 求和体至少2实参、无16上限，每项按闭环加。17 实参探针早期漏末项的真实失败及修复留档。
- **验证：** 新增 `tests/test_native_cyclic.py` 4条（边界/固定随机/for/大实参sum）；差分 int2,748、loint2,724 结果0不一致。定向42条、native_compat10条通过；最终全量 **`Ran 488 tests in 308.339s / OK (skipped=1)`**（487过+1既有skip+0失败/错误）。示例 PE16,384B、exit0/stderr空，stdout 三行：before wrap 4294967295 / at limit 4294967296 / after wrap -4294967296。审计39例、34 native通过、5仅登记，manifest一致、native_verified仍17。
- **边界：** Python 原生兼容 int 普通算术共用 X 闭环而非 Python大整数。**显式 cpp 仍为旧 checked 语义，未做 parity；不是完整基础库、全后端一致、G4、自举或 Studio 完全独立。** 版本/标签/旧dist/xseed0.3 WIP边界不变，未重打包。

## 原生通用 JSON 字符串字面量解码 `json.decode_string(str) -> str` · 2026-12-29（ADR-0058；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- **新增额外通用内建：** 默认自有 `native-x64` 直接从单一 `str` 解码一个完整 RFC 8259 JSON 字符串字面量；生成/运行不调用 CPython/GCC/g++ 或宿主 JSON，不依赖 CRT；不占 `astdio.xh` 17 项导出，`partial` 与五项未实现登记不变，显式 cpp 明确拒绝。字典 READY 达 28 条。
- **词法边界：** 可带外围 JSON 空白（空格/tab/LF/CR）；支持 `\" \\ \/ \b \f \n \r \t` 与大小写任意四位 `\uXXXX`；高代理 `D800–DBFF` 只接受紧随的低代理 `\uDC00–DFFF`，合并为一个标量并写最短 UTF‑8；孤立/错配代理、裸控制字节、非法转义、未闭合、尾随非空白均 `XNAT07` exit4 无部分输出。有效 `\u0000` 可产生含 NUL 的长度 str；raw 非 ASCII UTF‑8 按字节复制。与 `json.valid` 有意不同：语法验证只查四位 hex，不检查代理配对；解码器检查并真正编码。
- **内存与失败：** 输出从产物 arena 一次分配 `header+len+9`，结果字节数不超过输入；超限 `XNAT01`、失败不回收已分配空间。初版代理分支反向导致孤立低代理误接收、U+FFFF 被拒，已修为仅 `>0xDFFF` 进入编码。随机差分测试 ASCII 编码错误、raw U+007F 与码点长度预期错误均已修正，留档见 ADR/证据。
- **验证：** `tests/test_native_json.py` 20 条（新增 NativeJsonDecodeStringTests 6 条：Unicode/转义/代理/空白/大输入/24种畸形与XNAT07/类型与cpp边界/64组随机差分）；定向三文件43条通过；全量 **`Ran 484 tests in 250.775s / OK (skipped=1)`**＝483过+1既有skip、0失败/错误，日志 `.tmp/json-decode-full.log` SHA-256 `1830FDF7734AC68B61D27B02E379EB5798867716F0F5C7ABE4AD6045C0502022`。审计 `docs/evidence/astdio-audit-json-decode-2026-12-29.json` SHA-256 `DD6A703B3B6A8E21E501BB386BCE118B18356100B24DFA74A06A022FD504AA8A`：39例、manifest一致、native_verified17、extra `json.valid/json.stringify/json.decode_string=native_verified`。示例 `examples/x_v015_json_decode_string.x` PE16,384 B SHA-256 `42B62F50AFFC430BFF66DB6211DE56BA18C8D164AC30140C90FD3E4B2EF71467`，exit0/stderr空，stdout 21字节含实际tab、中、😀与 `8`、`True`。
- **边界与版本：** 只做 JSON 字符串字面量解码，不是完整 JSON；没有对象/数组/数字/bool/null 解析、字段访问、完整序列化、格式化或 X 风化；没有全面恶意输入安全审计。版本、标签、旧dist、xseed0.3 WIP边界不变；只写 `D:\office\X`，无新下载/安装/第三方包/付费云。见 [ADR-0058](docs/decisions/0058-原生JSON字符串字面量解码与代理边界.md) 与本轮证据。
## 原生通用 JSON 字符串序列化 `json.stringify(str) -> str` · 2026-12-28（ADR-0057；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- **新增额外通用内建：** 默认自有 `native-x64` 直接编码 `json.stringify(str) -> str`，返回带双引号的合法 JSON 字符串字面量；生成/运行不调用 CPython/GCC/g++、不读宿主 JSON、不依赖 CRT；它是额外通用定义，不是 `astdio.xh` 第18项导出，`partial` 状态与未实现五项登记不变。
- **转义口径与资源：** `"`、`\`、`\b`、`\t`、`\n`、`\f`、`\r` 使用短转义，其余 U+0000..001F 写小写 `\u00xx`；`/` 不转义，非 ASCII UTF-8 字节原样保留，不强制 ASCII。两遍扫描先精确求长度再请求 `header+payload+NUL`；NUL 按字符串长度转义而非终止，返回有效字节长度；产物内 arena 仍有限，超限 `XNAT01`、不截断。内建未新增语法/词法/解析树或通用值编码，显式 cpp 后端明确拒绝。
- **测试与示例：** `tests/test_native_json.py` 由10增至13（静态全控制字符+/+quote/反斜杠/`/`/U+007F/中文/emoji/U+2028/U+2029 与 Python `json.dumps(ensure_ascii=False)` 精确比对并回读；stdin 大行动态原生两遍路径；实参/类型 XV3210/XV3215 与 IR 类型）；`test_dictionary` 当前27条，`tools/audit_astdio.py` 增加转义/round-trip两例；`examples/x_v015_json_stringify.x` 实测原生 PE 14,848 B、SHA-256 `0E995C7D0C3EF188200A757CFCDCABCB9A988CCCC08B9D006D5EA1FBBBE7C08D`、exit0/stderr空。Python stdlib json 仅测试 oracle，不进生成/运行。
- **验收：** targeted35通过；全量 **`Ran 476 tests in 169.250s / OK (skipped=1)`**＝475通过+1既有skip+0失败/错误，日志 `.tmp/json-stringify-full.log` SHA-256 `D7D4C8B46ED373EACDA7C24DA2B6FD705F4B2786F6E916B14332C3C82B6C9B5D`；审计 `docs/evidence/astdio-audit-json-stringify-2026-12-28.json` SHA-256 `F46D3262FAC6F71D187416CC7CF9E89749E13E2E665A4D6BBA72096C6AF34AC5`：38用例、manifest一致、native_verified17、cpp_backend_only[]、not_implemented5、extra `json.valid`/`json.stringify`均native_verified。
- **边界与版本：** 仍只做单个字符串序列化，不是完整 JSON 库：没有对象/数组/数字/bool/null 编码、解析树、字段/值访问、数字转换/范围检查、格式化、X 风化或 Unicode 解码语义；没有全面恶意输入安全审计。`X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2` 与旧标签不动；旧 dist 未重打、xseed0.3.0 WIP 留独立分支不发布；只写 `D:\office\X`，无新下载/安装/第三方包/付费云。见 [ADR-0057](docs/decisions/0057-原生JSON字符串序列化与转义边界.md) 与本轮证据。

## 原生通用 JSON `json.valid` 深度守卫与口径更正 · 2026-12-28（ADR-0056；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- **修复真实栈溢出：** `xlang/backends/native.py` 将数组/对象递归验证深度限制为 `JSON_MAX_DEPTH=1024`；旧实现 20000/60000/150000 层嵌套以 Windows `0xC00000FD` 栈溢出终止，现在 15000 层也安全返回 `False`、退出码0。边界以容器层数计：1023层包标量True、1024层包标量False；1024层空数组True、1025层False。
- **更正过度声明：** `\uXXXX` 只检查四位十六进制语法，既不检查也不解码UTF-16代理配对；单独 `\uD800`、`\uDC00` 语法上可为True。输入仍是合法UTF-8 `str`；这不代表安全/互操作意义上的Unicode解释。README、CHANGELOG、开发策略、历史册、AGENTS、ADR-0055修订注记及证据、原生字典同步更正；旧ADR-0055/证据仅保留为历史快照并显著标注被ADR-0056修订。
- **验证：** 随机合法+变异差分 **3128 条、0 不一致、stderr_bytes=0**（Python stdlib `json` 仅作测试oracle，生成/运行仍为自有native PE）；边界日志7条；`tests.test_native_json` 10条、`test_dictionary` 15条定向25条通过；全量 **`Ran 472 tests in 189.956s / OK (skipped=1)`**＝471通过+1既有skip、0失败。示例重编PE 14,336 B、SHA-256 `C8BB8BF116EEF430006CF8DB61CC3735DA44DA6728D3850966E50EB507DA2A7D`，exit0/stdout `True\nFalse\nTrue\n`/stderr空。审计 `docs/evidence/astdio-audit-json-hardening-2026-12-28.json`：36用例、manifest一致、native_verified17、cpp_backend_only空、未实现5、额外 `json.valid=native_verified`。内部REPL换行不等于X源码原始NUL字节；CR/LF/CRLF可按RFC空白等价。
- **范围与身份不变：** 只修JSON语法验证器的资源边界并更正文案；没有实现解析树、字段/值访问、数字转换/范围检查、序列化、X风化或Unicode解码，未做全面恶意输入安全审计。不是完整JSON库、`astdio.xh`导出、原始库完整或G4/自举完成。`X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`与旧标签不动；旧dist未重打包；xseed0.3.0 WIP仍在独立分支未发布。

## 原生通用 JSON 首片 `json.valid(str) -> bool` · 2026-12-28（ADR-0055；首片历史记录，见 ADR-0056 的深度守卫与口径更正）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- 新增额外通用内建 `json.valid(str) -> bool`。默认自有 `native-x64` 直接编码并生成原生 x86-64/PE 的严格 RFC 8259 JSON **语法验证**；生成/运行不调用 CPython/GCC/g++。只有合法 JSON 文本输出 `True`，非法语法返回 `False`；实参数量/类型不符静态拒绝。
- 这是语法验证首片：**没有解析树、字段/值访问、数字转换或范围检查、序列化、X 风格模型；未做恶意输入安全审计，深嵌套有固定边界。**它不是完整 JSON 库，也不是 `astdio.xh` 函数导出。显式 `cpp` 对照后端对此额外内建明确 unsupported，默认 native 成功不回退宿主。
- `xlang/parser.py`、`sema.py`、`backends/native.py` 接通；`xlang/dictionary.py` 增加 READY `json.valid`（当前 26 条，作为实测额外内建的说明，不是库完整度计数），GUI 字典读取该新条目；本轮没有新增 JSON 专用语法高亮或补全词。审计与库描述符只把它记 `extra_definitions`，native 实测导出仍 17 项，`not_implemented` 仍 `andifs/afts/ifos/rootos/rtos`。
- 新 `tests/test_native_json.py` 9 条、示例 `examples/x_v015_json_valid.x`；全量 **`Ran 471 tests in 189.891s / OK (skipped=1)`**（470 通过 + 1 既有 skip、0 失败/错误；日志 `.tmp/json-full.log` SHA-256 `39BD1D2D3EC1886A74874C93BF4B44B9AA4730F757C497D4A389D1DFB52F1B46`）。默认 native 示例 PE 14,336 B，SHA-256 `cf47ed3ffc86a642c7de7535517ae114fbd015a43f6c850ad4c475dfa1d4be09`，exit0/stderr 空、stdout `True\nFalse\nTrue\n`。
- 审计 `docs/evidence/astdio-audit-json-2026-12-28.json`：36 用例、manifest 一致、native_verified17、cpp_backend_only空、未实现5项、extra_definitions含 `json.valid=native_verified`。仍非完整原始库/JSON库、G4或自举。软件/正式语法/兼容/IR 版本 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2` 与旧标签不动；本轮未重打包，旧 `dist` 不含本切片。`xseed0.3.0` WIP 留在独立 `wip/paused-basic-library-20261222` 分支不混入 main。见 [ADR-0055](docs/decisions/0055-原生通用JSON首片语法验证.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-原生JSON首片语法验证-2026-12-28.md)。

## 逻辑运算 `&& || !` / `and or not` 与短路求值 · 2026-12-28（ADR-0054；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- 默认自有 `native-x64` 与显式 `cpp` 诊断后端均支持已确认的 bool 逻辑运算。有头用 `&&`/`||`/`!`，无头用 `and`/`or`/`not`，模式隔离；混用或错模式报 `XV2030`。有头 `!` 为高优先级一元、`&&` 高于 `||`；无头 `not` 低于比较、`and` 高于 `or`。操作数/结果均 bool，非 bool 一元/二元报 `XV3207`/`XV3208`；左到右短路，右支未执行时不触发副作用/除零/输入消费，但仍静态检查类型。
- `xlang/ast.py` 增 `UnaryNot`/`LogicalOp`，`lexer/parser/sema/ir` 与默认 native、显式 cpp 双后端接通；字典、GUI 高亮/速览与补全词同步。新 `tests/test_logical_ops.py` 11 条、示例 `examples/x_v015_logical_ops.x`；全量 **`Ran 460 tests in 183.382s / OK (skipped=1)`**（459 通过、1 既有 skip、0 失败/错误）。真实 native 示例 exit0/stderr 空，输出 `True`、`True`、`False`、`True`；PE 12,288 B SHA-256 `f753066bd66b3ba03ddfb338e57b387dc6093e5b11000ff2f35b0801f7be262a`。
- **额外语言定义，不是 astdio 函数新导出：** 审计 34 用例、manifest 一致、native_verified 17、未实现 `andifs/afts/ifos/rootos/rtos`；逻辑符号只记 `extra_definitions`。仍非完整原始库、完整 X-0.1.5、统一 ABI、G4 或自举；默认 native 受支持 X 生成/运行不借 GCC/g++/CPython，种子/GUI 仍借 CPython/Tk，C/Python 回退边界不变。
- 软件/正式语法/兼容/IR 版本 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2` 与旧标签不动；**本轮未重打包**，旧 `dist` 不含此切片；`xseed0.3.0` WIP 保留未暂存。通用 JSON 仍只是基础库成功后的后续路线，尚未实现。见 [ADR-0054](docs/decisions/0054-逻辑运算与短路求值前瞻切片.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-逻辑运算与短路求值前瞻切片-2026-12-28.md)。

## `bool` 字面量、计算显示与 `str(str)` 转义 · 2026-12-27（ADR-0052；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- 默认自有 `native-x64` 与显式 `cpp` 诊断后端支持四种已确认布尔字面量拼写，比较结果可赋值给 `bool` 并可驱动 `if/ifs/while`。`printif` 直接布尔字面量保拼写、动态值输出 `True`/`False`；`str(bool)` 带双引号；`str(str)` 返回带双引号并转义 `\\`、`\"`、LF、CR、TAB 的显示文本。混写拼写仍 `XV3206`；逻辑 `&&` 仍未实现。
- 新 `tests/test_bool_and_str_display.py` 6 条、示例 `examples/x_v015_bool_str_display.x`；全量 **`Ran 447 tests in 194.122s / OK (skipped=1)`**（446通过+1既有skip；日志 `.tmp/bool-str-full-final.log` SHA-256 `c853b12c5d52b7357f355b0d99519eb73343a4f35319dccf3a28d416c9670977`），真实 native 示例 exit0/stderr空。审计 JSON 29用例 manifest一致、native_verified17、未实现5项；与本轮 bool/显示增强是额外通用能力、未改 `astdio.xh` 导出。
- **边界与路线：** 仍需补齐 `andifs/afts/ifos/rootos/rtos`，不能宣布基础原始库完整或立即全面三语言独立化。软件/正式语法/兼容/IR 版本、旧标签和旧 `dist` 不动；本轮未重打包，`xseed0.3.0` WIP保留未暂存。Aster m21760 已定下一步：**确认基础库成功后直接导入通用 JSON，早期不做 X 风化**；当前尚未实现 JSON。详见 [ADR-0052](docs/decisions/0052-bool字面量与字符串显示切片.md)、[ADR-0053](docs/decisions/0053-基础库后直接导入通用JSON早期不做X风化.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-bool与字符串显示切片-2026-12-27.md)。

## 固定根号 2 字面量 `^//` · 2026-12-27（ADR-0051；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- 默认自有 `native-x64` 与显式 `cpp` 对照后端新增无参数固定字面量 `^//`（√2）：默认取 `float`/binary32，`floats(^//)` / `dabou(^//)` 取 binary64；可赋值、参与同型算术/比较并显式转换。`printif(^//)` 输出 `1.41`。它不是通用开方或按位运算符；`^ //`、`^//2`、`^//(2)` 不接受。
- 本版实测 binary32 / binary64 位宽差异：`int(float(^//)*float(1000000000.0))=1414213504`，`int(floats(^//)*floats(1000000000.0))=1414213562`。这不扩大为已冻结的完整 IEEE 合同；只按现有有界浮点路径使用。
- 新 `tests/test_sqrt2_literal.py` 7条；`tests/test_astdio_audit.py`、`xlang/dictionary.py` 与 README 同步。全量 **`Ran 441 tests in 176.213s / OK (skipped=1)`**（440通过+1既有符号链接权限skip；日志 `.tmp/sqrt2-full.log` SHA-256 `c1ce66975ecdb9b4b28e5b99ef7976bfb7a08d2dc8cbe0a5619f92cb85827129`）。真实 `examples/x_v015_sqrt2.x` 默认 native/显式 cpp 输出一致，native PE 12,288 B SHA-256 `c7b648de313b414c8d6fdb0699c4ef0f2419759ac464d271d5591dd5219aac80`，exit0/stderr空。
- **`^//` 是额外通用定义，不是 `astdio.xh` 新导出**：native_verified 仍17、cpp_backend_only空，declared_only/not_implemented 仍 `andifs/afts/ifos/rootos/rtos` 5项。仍非完整原始库、完整 X-0.1.5、统一ABI、G4或自举；默认 native 生成/运行不借GCC/g++/CPython，种子/GUI仍借CPython/Tk，C/Python回退边界不变。
- 软件/正式语法/兼容/IR 版本 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2` 与旧标签不动；**本轮未重打包**，旧 `dist` 不含 `^//`；`xseed0.3.0` WIP保留未暂存。见 [ADR-0051](docs/decisions/0051-固定根号2字面量前瞻切片.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-根号2字面量前瞻切片-2026-12-27.md)。

## 默认原生 list 初始异构前瞻切片（ADR-0050，2026-12-27，不改变 X v0.1.1 Beta）

**2026-12-27 · 默认原生 list 初始异构前瞻切片（ADR-0050；原始库仍不完整）：** 默认 native-x64 直接生成 x64/PE，实测支持 []/异构字面量、非负与负索引、索引赋值、append、len、嵌套 .lst、别名共享观察、printif/str 显示；越界运行期错误 XNAT05 exit4。**边界：无切片、无所有权回收/释放、无环检测、无更多容器方法；自引用环可能泄漏，未做恶意输入安全审计。** astdio.xh 仍 partial：native 实测17项（新增 list），显式 cpp 16项不含 list 且明确拒绝；剩余 andifs/afts/ifos/rootos/rtos 5项，仍非完整原始库/完整 X-0.1.5，不称全部换血/G4/自举。软件/正式语法/兼容/IR 版本与旧标签不动，**本轮未重打包，旧 dist 快照不含 list**；xseed0.3.0 WIP 保留在本地 wip/paused-basic-library-20261222，不推不发布。新 tests/test_native_list.py 9条；最终 main 全量 Ran 434 tests in 297.177s / OK (skipped=1)（433通过+1既有skip、0失败；.tmp/native-list-main-full.log SHA-256 21abb9261f4d0ac02037ba1510b960eed28f68a62a7e4543234f533112ccc8a5）。真实 examples/x_v015_list_slice.x exit0、stderr空、六行输出；PE12800B SHA-256 d2b42b092de044feae65c9dff4fccf3c88e1ef5216c36abfef43f328d6204c29。审计 astdiod 实测 manifest一致/native_verified17/cpp_backend_only[]/not_implemented5；见 ADR-0050 与 docs/evidence/X-v0.1.1-M-0.1.1-原生list前瞻切片-2026-12-27.md。默认native生成/运行不借GCC/g++/CPython，种子/GUI仍借CPython/Tk；C/Python回退边界不变。**早期版本、可执行程序、没有数字证书的告知保留。**

## `for i in 最大值`、`break`、`continue` 前瞻循环切片 · 2026-12-22（ADR-0049；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。** 本次只补 X-0.1.5 已登记的 `for` 前瞻子集，不发布新包、标签或软件/正式语法版本。

- 新语法 `for i in <int表达式>:` 加缩进体；`i` 从 0 到 max（含端点）每轮正常 +1，上界只求值一次，`max < 0` 零次执行。`i` 是当前作用域可复用/赋值的 `int`；体内把 `i` 赋到 max 之上立即结束，赋小仍在本轮末正常 +1。退出步进遇到 `INT_MAX` 时仍按 `XRT01`，循环体可改写 `i`，**不保证所有程序终止**。`break` 只退出最内层循环；`continue` 在 for 中进步进/下一轮，在 while 中回条件；循环外跳转 `XV3303/XV3304`，非法 for 形状 `XV2006`，绑定/上界类型 `XV3302`/`XV3305`。
- 默认自有 `native-x64` 直接生成检查步进/比较/跳转的机器码，显式 `cpp` 仅保留等价 goto 对照。GUI/字典同步 READY `for` 与 `break`/`continue` 的速览、高亮、补全；`lib/astdio.xh` 仍 `partial`，exports 与实测清单升到 **16项**，`declared_only` 剩 `andifs/list/afts/ifos/rootos/rtos` 6项；通用 `len(str)` 不属导出表。
- 新 `tests/test_for_loop.py` 9条全过；全量 **`Ran 429 tests in 144.306s / OK (skipped=1)`**（428通过+1既有符号链接权限skip，0失败/错误；`.tmp/for-full.log` SHA-256 `cbcd2844129a77a826bb8a71851ddf96b571e87d82932e2765e31a0a03bc185a`）。真实默认原生 CLI 生成 PE **10752 B**，SHA-256 `0b853c94d996e2eba77ca3f4b1b9d4742cfd9f3c0e37441db080d602dfedbd7d`，运行 exit0、stdout `15,0,1,3,4,0,1,2,3` 九行、stderr 空；`tools/audit_astdio.py` exit0、26用例 manifest一致、native_verified16、cpp_backend_only空。
- **范围与边界：** 不实现通用 C 式 for、步长/反向/范围/多变量/`+=`/Alt+C；不称完整 X-0.1.5。`andifs/list/afts/ifos/rootos/rtos`、`len(list)`仍未实现，`astdio.xh`仍partial，不能宣称基础原始库已完整属实或立即全面三语言独立化。默认原生X受支持子集生成/运行不借宿主，编译器种子/GUI仍借CPython/Tk，C/Python回退边界不变；非G4/自举完成。软件/正式语法/兼容/IR版本及旧标签/旧包不动，**本轮未重打便携包**，当前`dist`是ADR-0048旧源码快照不含本切片；`xseed0.3.0`四文件未提交WIP原样保留。见 [ADR-0049](docs/decisions/0049-for循环0到最大值前瞻切片.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-for循环0到最大值前瞻切片-2026-12-22.md)。

## 当前便携包刷新与离线独立启动验证 · 2026-12-22（ADR-0048；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

- 重打当前源码的 Windows x64 onedir 便携包，并随包补入借用 CPython 3.14.2/Tk/纯 Python 标准库。新ZIP内只有一个干净根 `XStudio-v0.1.1-beta-Windows-x64/`，带 [离线 README](dist/XStudio-v0.1.1-beta-Windows-x64/README-离线便携版.txt) 与全量 `SHA256SUMS.txt`。旧13:10包不含后来提交的原生行输入、三浮点、`loint`、`len(str)`，已被本次快照替换（旧包 `.tmp` 备份可回滚）。
- [新 ZIP](dist/XStudio-v0.1.1-beta-Windows-x64.zip) **19,233,153 B**，SHA-256 `fe69cc46f1971daae6c2667e028a961bfecab475c3ad9e22cca8e9c8c92a06f7`；内层XStudio.exe **2,646,061 B**，SHA-256 `8c56055a94e26aff1ecbb2c341c2fcc19fdc7c7f828fd40a15aa2ec49f864c69`。1,753个ZIP条目CRC全过，解压后1,752条清单坏0。
- 在仅Windows系统PATH且无`PYTHONHOME/PYTHONPATH`的隔离解压副本：冻结worker exit0、`NativeBackend`编译运行示例生成11,264 B PE，实跑输出包含有界/大整数与浮点九行；真实GUI进程响应，标题`X Studio · X v0.1.1 Beta`，stderr 0。全量`Ran 420 tests in 137.236s / OK (skipped=1)`。
- **独立边界：** 便携包可以不另装Python启动，是因为携带借用的CPython/Tk/标准库；这不是自研运行时。源码树`bin\XStudio.exe`仍是调用开发机/PATH Python的薄壳；xseed原生预览只跑控制流子集。默认X受支持子集由自有x64编码器输出原生PE、不调用GCC/g++/CRT/CPython生成或执行；编译器种子/GUI仍借CPython/Tk。完整原始库仍缺7项声明，不宣称全去Python、完整语言、统一ABI、G4或自举完成。

## `len(str)` 按 Unicode 码点数计数 · 2026-12-22（ADR-0047；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。** 本次按 Aster m19232 的互补路线，在默认原生 X 与显式 cpp 诊断后端补一个基本只读函数切片，不发布新包、标签或版本。

- 新 `len(str)` 返回 Unicode 码点数：`len("") == 0`、ASCII 每字符1、中文/代理对外的 emoji 各按实际码点计数；**组合字符 `e\u0301` 返回 2**，不等于字素簇或显示宽度。只接受一个 `str`，不做规范化、不读字节长度；`XV3217` 报参数个数不是1，`XV3218` 报参数类型不是 `str`（含 `len(list)`、int、bool 等）。
- 默认 native 用自有 x64 机器码读取已验证 UTF-8 文本的字节序列，按首字节规则跳过 UTF-8 continuation bytes 计码点数；显式 cpp 用独立 UTF-8 解码参考实现，两者逐例一致。生成/运行不调用宿主 `len`、CPython、GCC 或 g++。IR 增 `ir.str_len`、解析/语义/类型检查及字典 `len` READY（22条）、补全词同步；这是通用定义，不是 `astdio.xh` 的新导出，manifest导出仍15项。
- 新 `tests/test_str_len.py`、`examples/x_v015_len_str.x`、审计副本 `docs/evidence/astdio-audit-len-str-2026-12-22.json`。定向新专项+字典18条、追加多语言/后端39条全过；全量 **`Ran 420 tests in 165.246s / OK (skipped=1)`**（419过1既有skip、0失败；日志SHA-256 `3926a9b1af22548bacbe5ef1d7b611d17efb11d041fc9cb64758b0eae48e2a83`）。CLI默认原生PE 10752B，SHA-256 `f20ca9e016aacb64528cad264b180351cba8af8eb47872e34cc069708baefaa4`，输出 `0\n2\n3\n2\n3\n10\n` exit0。
- **范围与边界：** `len(list)`、`list`、`for`、`andifs`、`afts`、`ifos`、`rootos`/`rtos` 仍未实装；`astdio.xh` 仍 `partial`，完整原始库不属实、不能立即全面三语言独立化。版本 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`、旧标签与旧包不动；种子/GUI仍借CPython/Tk，C/Python回退边界不变；未提交 `xseed 0.3.0` 四文件WIP保留。见 [ADR-0047](docs/decisions/0047-len-str按Unicode码点数前瞻切片.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-len-str按Unicode码点数前瞻切片-2026-12-22.md)。

## 默认原生浮点三型与 `astdio.xh` 实测同步 · 2026-12-22（ADR-0046；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。** 本次补齐已有定义中的浮点默认后端缺口，不发布新包、标签或软件版本。

- 默认 `native-x64` 现在直接编码并执行 `float`、`floats`、`dabou` 的 x64/SSE 机器码：有界算术/负号、跨型数值比较、显式转换、`str`/`printif` 两位小数、带浮点参数/局部/返回/递归的 `dif`。不调用 C++/CRT/float 库、GCC、g++ 或 CPython。
- 三型仍按已确认的闭区间 `±2**32` 做运行期溢出、除零及转换检查，失败 `XRT04`/exit4，保留已 flush 前缀；`int`/`loint` 到浮点越界拒绝，浮点转整向零截断一次。两位小数格式与显式 `cpp` 参照一致。
- `lib/astdio.xh` 仍 `partial`：`exports`/`cpp_backend_exports` 均 **15 项**，默认原生实测与 `cpp` 一致，`cpp_backend_only` 清空；`andifs/for/list/afts/ifos/rootos/rtos` **7 项仍未实装**。字典共21条并清除旧“浮点仅cpp”状态。**仍非完整原始库，不能立即全面三语言独立化。**
- 新 `tests/test_native_float.py` 8条；全量 **`Ran 415 tests in 164.720s / OK (skipped=1)`**（414通过1既有skip、0失败/错误）。`tools/audit_astdio.py` exit0，manifest一致；默认原生构建示例PE 11264B，CLI全输出与cpp诊断对照一致。旧407条/旧可用性保留历史；xseed0.3.0四文件WIP不暂存，版本/IR/标签不变。见 [ADR-0046](docs/decisions/0046-默认原生浮点与astdio可用性同步.md)、[证据](docs/evidence/X-v0.1.1-M-0.1.1-默认原生浮点与astdio可用性同步-2026-12-22.md)。

## `scunif`／`ifinput` 动态长行、严格 UTF-8 与 I/O 错误 · 2026-12-22（ADR-0045；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。** 本次补的是已有基本原始库定义中的输入函数缺口，不发布新包、标签或软件版本。

- **移除 65534 行长上限：** 默认 `native-x64` 输入缓冲初始 4096 字节，数据填满时容量翻倍并复制旧内容，由产物自己的机器码完成。真实回归读入 **1,000,000 数据字节 + LF** 并完整回显，紧接的下一行仍正确；不再在 65535 字节报旧 `XNAT02`。
- **§71 行语义：** LF 或 EOF 终止；仅 LF 终止时去掉其前一个 CR，单独 LF 只去 LF；EOF 尾 CR 保留为内容；EOF 无数据与空行均返回空 `str`，不报错；输入按原字节保留，包括嵌入 NUL 和合法多字节 UTF-8。
- **严格 UTF-8 与 I/O：** 非空结果由 Win32 `MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS)` 仅校验；非法序列报 `runtime error XNAT04: invalid UTF-8 on standard input`、exit4，stdout 为空。`ReadFile` 失败经 `GetLastError` 区分 `ERROR_BROKEN_PIPE`/`ERROR_HANDLE_EOF` 正常 EOF 与其它 I/O 失败；后者报 `runtime error XNAT03: standard input read failed`、exit4，不返回部分行。真实文件重定向 EOF 与只读文件作 stdin 的失败均实测。
- **剩余内存边界：** 缓冲仍来自该产物的 **32 MiB native arena**，用尽报 `XNAT01`/exit4、不截断；它不是 OS 堆上可回收的通用输入分配器，尚不能称“仅受整机可用内存限制”的 §71 完整内存口径。`float/floats/dabou` 仍只在显式 cpp，`andifs/for/list/afts/ifos/rootos/rtos` 未实装，仍非完整原始库、不能立即全面三语言独立化。
- **验收与版本：** `tests/test_native_input.py` 5 条通过；全量 **`Ran 407 tests in 130.985s / OK (skipped=1)`**（406通过1既有skip0失败/错误；`.tmp/native-input-complete-full.log` SHA-256 `10740edb4355bb0352f7a43f0ba3a1c5bd0b27bec74f96809087f7c5bb67f345`）。`tools/audit_astdio.py` exit0，manifest一致；native实测仍12、仅cpp3、未实现7。旧 ADR-0044 初始切片和406条记录保留为历史；`xseed 0.3.0` 四文件WIP不暂存。见 [ADR-0045](docs/decisions/0045-scunif与ifinput完整行输入边界.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-scunif与ifinput完整行输入-2026-12-22.md)。


## `scunif`／`ifinput` 默认原生初始行输入 · 2026-12-22（ADR-0044，历史；已由 ADR-0045 补缺）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。** 本次只补已有基本原始库定义中的一个初始输入切片，不发布新包、标签或版本。

- **默认原生可读一行：** `scunif()` 与 `ifinput()` 零参同义，返回 `str`，由 `native-x64` 自己的机器码经 Win32 `GetStdHandle`/`ReadFile` 读取标准输入，不调用宿主输入库或宿主编译器。显式 `cpp` 诊断后端使用 `getline` 提供同输出对照；带参调用报 `XV3210`。
- **行与 EOF：** LF 或 EOF 终止；CRLF 去掉 LF 前的一个 CR，单独 LF 只去 LF，中间 CR 保留，EOF 无字节返回空串。空行产生空串并返回，这与无数据 EOF 的返回值同为 `""`。
- **限制必须明说：** 本切片仍是原生固定容量缓冲，最多 65534 数据字节，超限报 `XNAT02`/exit4 且不返回截断文本；输入按原字节保留，**未做 UTF-8 合法性校验、I/O 错误分类、无限行长或完整错误文案**。因此只完成初始行输入，不满足最新 §71 的全部边界，不能称完整输入库或完整原始库。
- **声明与 UI 同步：** `lib/astdio.xh` 的默认 native 已测 exports 为 12 项（新增 `scunif`、`ifinput`）；`float/floats/dabou` 仍仅在 `cpp_backend_exports`；`andifs/for/list/afts/ifos/rootos/rtos` 仍列为未实装。字典加入两条 READY 输入条目并标注限制；真实复测工具 `tools/audit_astdio.py` 覆盖两名称的双后端正反例。
- **验收：** `tests/test_native_input.py` 4 条覆盖别名/CRLF/中文/空白与 EOF、显式 cpp 一致、65534 边界与 65535 拒绝、零参签名；全量 **`Ran 406 tests in 133.869s / OK (skipped=1)`**（405通过1既有skip0失败/错误）。CLI 原生构建输出 `hello Aster\n世界\n`、exit0。早期全量一次硬编码旧审计计数失败，期望同步后重跑全绿，已留档说明。
- **边界：** 编译器种子/GUI仍借CPython/Tk，C/Python兼容仍有借用回退，`uibox`仍原型内建，未提交的xseed0.3.0 WIP四文件保留。仍不称完整原始库、全部去宿主、G4或自举完成。见 [ADR-0044](docs/decisions/0044-scunif与ifinput默认原生初始行输入切片.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-scunif与ifinput初始行输入-2026-12-22.md)。


## `loint` 默认原生接通与 `astdio.xh` 可用性同步 · 2026-12-22（ADR-0043；不改变 X v0.1.1 Beta）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。** 本次补齐已有语法代中的一个默认后端缺口，不发布新包/标签/版本。

- **`loint` 不再只靠显式 cpp：** 默认 `native-x64` 已接通闭区间 ±2^64 的有界整数：显式转换、同型 `+ - * / %`/一元负号/比较、合法 `int/loint` 双向比较、带类型注解的递归 `dif`、局部变量、`printif`/`str(loint)`/有界 `int(loint)`。越界/除零走明确诊断非零退出，不静默回绕；混合算术仍需显式转换。当前值/文本缓冲用产物内 arena，不逐次回收，深递归/大量临时值可能报 `XNAT01`。
- **声明同步：** `lib/astdio.xh` 的 `exports` 增 `loint`，默认原生实测10项；`cpp_backend_exports` 仍13项，其中多出的仅 `float/floats/dabou`；`declared_only` 仍9项：`scunif/ifinput/andifs/for/list/afts/ifos/rootos/rtos`。`xlang/dictionary.py` 增 READY `loint`（共19条），更新相关限制/示例。
- **验收：** `tests/test_native_loint.py` 6条（边界、向零商余、转换、210个混合比较断言矩阵、递归、报错、无宿主调用）及描述符/字典同步；定向21+31条通过，全量 **402 条中 401 通过、1 条既有符号链接权限 skip、0 失败/错误**（`Ran 402 tests in 149.596s / OK (skipped=1)`，`.tmp/loint-full.log` SHA-256 `d5a338657958ba106a75251e2e5b421eb37ca4d93269f25eca2aa315f1ecd070`）。新鲜审计报告 `.tmp/astdio-audit-after-loint.json`：`loint_value` 默认原生 exit0/stdout `3\n`，manifest一致、无失配。
- **结论与边界：** 仅补齐 `loint`，**基础完整原始库仍不属实/未完成**；默认原生仍缺9项声明，浮点仍只在显式 cpp，X Studio/GUI/种子仍借 CPython/Tk，不能宣布立即全面三语言独立化、G4 或自举完成。未提交的 xseed 0.3.0 WIP四文件原样保留。见 [ADR-0043](docs/decisions/0043-loint默认原生接通与astdio可用性同步.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-loint默认原生与astdio同步-2026-12-22.md)。

## 初轮可用性声明更正（历史） · 2026-12-22（`astdio.xh` 实装审计；后继见今上条 ADR-0043）

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。** 本次没有新增语言功能或发布新包，只纠正默认原生可用性的声明并加可重跑实测。

- **实测而非按描述符推断：** `tools/audit_astdio.py` 对每项经实际前端检查、全新后端构建和运行，并要求 exit0、stdout 匹配、stderr 空。默认 `native-x64` 确认 9 项：`printif/str/dif/if/ifs/elif/else/while/int`；仅显式 `cpp` 诊断后端确认 4 项：`loint/float/floats/dabou`，默认原生会报 `XNAT9001` 且无产物；两种后端均未实装 9 项：`scunif/ifinput/andifs/for/list/afts/ifos/rootos/rtos`。`uibox` 仍是原型内建，不计入。
- **修正描述：** `lib/astdio.xh` 的 `exports` 收窄为 native 已测 9 项，单列 `cpp_backend_exports` 与 `declared_only`；`xlang/basiclib.py` 装载新字段；字典更正 `int/str/ifs/dif/printif` 等说明，把 `astdio.xh` 标为实验性基本库描述符而非完整原生库。它是 JSON 描述符，不提供独立可链接的库二进制。
- **验收：** 新增 `tests/test_astdio_audit.py` 3 条及审计工具；字典/多语言回归同步，定向 30 条通过；全量 **395 条中 394 通过、1 条既有 skip、0 失败/错误**（`Ran 395 tests in 118.507s / OK (skipped=1)`，日志 `.tmp/astdio-full.log` SHA-256 `f0c3b72e2a2909eec8d373ccc337d5e8e3c49bc84aa28916ffa084b505829651`）。审计 JSON 26 用例，`manifest_check.passed=true`。
- **结论：** **基础完整原始库不属实、尚未完成**，不能宣布可立即全面三语言独立化；应按计划补齐默认原生实现并逐项验证。版本仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`，旧标签不动；未提交的 xseed 0.3.0 阶段代码原样保留。详见 [ADR-0042](docs/decisions/0042-astdio.xh实装审计与默认原生可用性更正.md) 与 [证据](docs/evidence/astdio.xh-实装审计-2026-12-22.md)。

## 原生预览首片 · 2026-12-22（独立 Win32 界面调用 xseed；不改变 X v0.1.1 Beta）

**告知不变：这是早期实验预览；界面、`xseed` 与生成程序都是 Windows 可执行程序，我们没有数字证书。** 这是逐步解除 CPython/Tk 依赖的界面垂直切片，不是完整 X Studio，不是完整语言、自有库、G4 或自举完成。

- **新增独立界面：** `seed/xstudio_native.c` + `seed/xstudio_native.rc` 是构建期用既有 GCC/UCRT 编成的小型原生 Win32 窗口（约 70 KB），不导入/启动 Python 或 Tk。深色自绘界面、七帧 X 图标；真实可编辑源码控件、只读自动换行输出、打开/保存/另存为/新建/运行及 F5、Ctrl+O/S/N 快捷键；接受 UTF-8 ≤16 MiB 的 `.x`，保留 `##`、缩进与可选 `#xiflook<...>`。界面归属是**构建期 C 种子**，不是 X 自写 GUI。
- **真实编译当前缓冲：** F5 把当前编辑文本写到独立临时 `.x`，调用同目录 `xseed.exe`（或 `XSEED_EXE`）直接编 x64/PE，再运行并显示 stdout/errors。可用 `--open/--output/--report/--auto-run` 验收。xseed 本身为 ADR-0038/0039 独立 C 种子；没有宿主回退，找不到种子或源码超出其有限子集就诚实失败。
- **当前界面语言范围：** 完全沿用 `xseed 0.2.0` 的有界 int、整数算术、比较、`if/elif/else`、X 风 `ifs…`、while、嵌套缩进、`printif`。没有 `dif`/函数/递归、字符串变量与拼接、`loint`/浮点/list/for、输入/文件/模块/标准库、C/Python 或旧完整 Studio 的多标签、着色、补全、查找、字典等功能。
- **验证：** 新增 `tests/test_xstudio_native.py` 4 条真实 Win32/隔离运行回归全过；全量 **387 条中 386 通过、1 条既有 skip、0 失败/错误**（`Ran 387 tests in 105.519s / OK (skipped=1)`，日志 SHA-256 `8b34373659a8159708e6ff734740b40e66a4dc338d3439e576a9c2eee21ec961`）。最终包自带示例隔离运行 exit0，输出 `6\n9\neven-sum-ok\nodd-small\n`；编译报告“未调用 Python、GCC、汇编器或链接器；生成物只导 KERNEL32”，截图 `docs/evidence/assets/xstudio-native-preview-0.2.0-2026-12-22.png`。
- **交付：** `dist/xstudio-native-preview-0.2.0-win64.zip` 75,626 B，SHA-256 `c46ee2e371014db0fc4ba9f187c1f2dde9b7f86f1ee5f43314d2f743105e578b`；内含 native preview exe 70,144 B（SHA-256 `f828cd0eb58734967d128d58685a691cf6744b8c6b31e626b205eb0ca1d728b0`）、随包 `xseed.exe` 71,399 B、示例与离线 README。生成物不入 Git，旧 Tk 正式包/标签不动。
- **边界：** 新窗口没有替换旧完整 Tk Studio；旧 Studio 仍借随包 CPython/Tk/标准库，C/Python 原生兼容仍限域。没有代码签名，未做恶意输入安全审计，while 可无限运行。详见 [ADR-0040](docs/decisions/0040-XStudio原生预览首片与独立Win32种子.md) 与 [证据](docs/evidence/XStudio原生预览首片-2026-12-22.md)。

## 实验种子 · 2026-12-22（`xseed` 0.2.0 有界控制流切片；不改变 X v0.1.1 Beta）

**告知不变：这是早期实验；`xseed` 与它生成的程序都是 Windows 可执行程序，我们没有数字证书。** 仍为独立的命令行 C 种子、未接入 X Studio，不是完全独立化、完整 X、G4 或自举完成。

- **新增控制流：** 有符号整数关系比较 `== != < <= > >=`、`true/false` 条件、`if…elif…else`、X 风 `ifs…ifs…else`、`while` 与嵌套缩进块。块用冒号+换行+更深缩进，制表符按4列，DEDENT 必须回到既有外围缩进；`elif` 接在 `ifs` 链后明确报错，不悄悄解释。仍没有逻辑运算、`for`/`break`/`continue`、`dif`/任意函数/递归、字符串变量/拼接、`loint`/浮点、`list`、输入/文件/模块/库、C/Python 或原生 UI。
- **语义与归属：** 仍为有限整数表达式，闭区间±2^32；循环每轮重评条件，循环体内溢出/除零保留已输出 stdout 后写 `XNS0` 并 exit4。`xseed --version`→`xseed 0.2.0` 只是种子实验版本。构建期借既有 GCC/UCRT；编译 X 不调用 Python/GCC/汇编器/链接器，生成 PE 仍只导 KERNEL32、不含 CPython/CRT。没有宿主回退。
- **验证：** `python -B -X utf8 -m unittest tests.test_xseed -v` → `Ran 13 tests in 3.609s / OK`；新增分支矩阵、fibonacci/while、循环溢出、嵌套缩进、非法控制流/布尔赋值拒绝与版本/宿主标记测试。全量 **383 条中 382 通过、1 条既有 skip、0 失败/错误**（`Ran 383 tests in 99.715s / OK (skipped=1)`，日志 `.tmp/xseed-flow-full.log` SHA-256 `5b452eb182c508bb3431ca00a1e0e3559e5f36e209e1f96a3562f258e695809d`）。新示例 `examples/xseed-flow.x` 由发布种子在隔离 PATH 生成并运行 exit0，stdout `6\n9\neven-sum-ok\nodd-small\n`。
- **交付：** `dist/xseed-0.2.0-flow-win64.exe` 71,399 B，SHA-256 `9651f3e4e146110f0f0278d6baa6eaf1274a0c15200d3fd42aa4615c056616bc`，生成物不入 Git；旧 `dist/xseed-0.1.0-slice-win64.exe` 保留作历史。`seed/xseed.c` SHA-256 `f1af0c82966d16a38f080145ab8bb241134aa50c4bb70de30cbb823c776b3c83`、`tests/test_xseed.py` SHA-256 `50f21582322602a2cccb0b01d161eb7c0556b11fe40fd77081d2670de927c0a5`、`examples/xseed-flow.x` SHA-256 `4090ff66f08797dbd5661a426ac0fed43eee2ebff1d489f80c47932da3b3316b`。
- **边界：** 只完成 ADR-0039 的有界控制流切片，未改 `xlang` 默认流程/X Studio、旧标签或正式 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`。未做恶意输入安全审计，`while` 不保证终止。详见 [ADR-0039](docs/decisions/0039-xseed-0.2.0有界控制流切片.md) 与 [证据](docs/evidence/xseed-0.2.0-独立原生控制流切片-2026-12-22.md)。

## 实验种子 · 2026-12-22（独立原生 `xseed` 编译种子首片；不改变 X v0.1.1 Beta）

**告知不变：这是早期实验；`xseed` 与它生成的程序都是 Windows 可执行程序，我们没有数字证书。** `xseed` 是单独命令行种子，未接入 X Studio；它只证明一个有限 X 子集可以不借其他语言编译工具直接变成原生 PE，不是完全独立化、完整 X 或自举完成。

- **独立种子路径：** 新增 `seed/xseed.c`、`seed/README.md`、`examples/xseed-basic.x`、`tests/test_xseed.py`（8 条）。构建 `xseed.exe` 时只借本机既有 GCC 16.2.0 把 C 种子编译成可执行文件；之后 `xseed` 自己读源码、检查、编码 Win64 指令、写 PE32+ 并处理重定位，不启动 Python/GCC/汇编器/链接器。种子自身是 C 构建期借用（带系统 UCRT），**不是 X 写的自举种子**。
- **生成的 X 程序：** PE32+ 仅导入 Windows `KERNEL32.dll` 的 `GetStdHandle`/`WriteFile`/`ExitProcess`，不含 CPython、C/C++ CRT 或 MinGW DLL。支持顶层整数变量、`printif(整数表达式)` / `printif("字面量")`、`+ - * / %`/一元负号、括号和 `##` 注释；整数为有界闭区间 `[-2^32,+2^32]`，溢出/除零写 `XNS0` 退出4并保留已输出。不支持控制流、函数/`dif`、字符串变量、`loint`/浮点、C/Python 等；没有宿主回退。
- **验证：** `python -B -X utf8 -m unittest tests.test_xseed -v` → `Ran 8 tests in 2.573s / OK`；全量 **378 条中 377 通过、1 条既有 skip、0 失败/错误**（`Ran 378 tests in 99.890s / OK (skipped=1)`，日志 SHA-256 `a0c928dfb6001700f3821cc0cd4fc7fc022a693e7a5fd230e77bba7cc5d9d47b`）。样例输出 `42`、`hello from xseed`、`24`、exit0；失败包括 jcc 编码和 IAT 清零点错，均留档修复。种子 exe 66,695 B SHA-256 `320aebe5619ba1f5dfa9eff879f786559b716174c3d76a779808c49399491391`；生成物不入 Git。
- **边界：** 只完成 ADR-0038 的独立原生种子首片；X Studio 自身仍借 CPython/Tk，默认 `xlang` 仍是原 native 后端，C/Python 原生兼容仍限域首片，未做恶意输入安全审计。仍 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`，旧标签不动。详见 [ADR-0038](docs/decisions/0038-独立原生xseed编译种子首片.md) 与 [证据](docs/evidence/xseed-0.1.0-独立原生编译种子首片-2026-12-22.md)。

## 发布后维护 · 2026-12-22（修复示例菜单不收回与补全异位；仍是 X v0.1.1 Beta）

**早期版本告知不变：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护，不承诺生产、关键或高安全适用。** 软件仍 `X v0.1.1 Beta`、语法代 `X-0.1.3`、兼容代 `M-0.1.1`、IR `xcf-ir/0.2`；不移动旧标签。

- **示例菜单：** 收起或切换到其他首字母分组时，空 body Frame 一并退出几何管理，不再残留 44 px 空栏位；仍保持手风琴与点击当前组全关。
- **补全：** Enter/Tab 接受前先确定起始索引，只替换光标前当前前缀；修复四空格缩进被错误改成单空格并留尾随空格，以及行中后缀、中文前文的光标漂移。三语言词表与触发规则未改变。
- **验证：** 新增 `tests/test_ui_reported_bugs.py` 三条真实 Tk 回归；全量 **370 条中 369 通过、1 条既有 skip、0 失败/错误**（`Ran 370 tests in 98.491s / OK (skipped=1)`，`.tmp/ui-reported-full.log` SHA-256 `b921e8cbfd5d72a4c0100bf35cba92462c551f9809c2646d55114029f68bfde7`）。只修复 Aster 报告的两处可复现缺陷；不称穷尽 GUI 缺陷，也不称完全独立化已完成。见 [ADR-0037](docs/decisions/0037-XStudio示例菜单与补全异位修复.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1示例菜单与补全异位修复-2026-12-22.md)。

## 发布后维护 · 2026-12-22（审计加固：18 项可复现缺陷回归；仍是 X v0.1.1 Beta）

**早期版本告知不变：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护，不承诺生产、关键或高安全适用。** 软件仍 `X v0.1.1 Beta`、语法代 `X-0.1.3`、兼容代 `M-0.1.1`、IR `xcf-ir/0.2`；不移动旧标签。

- **原生安全边界：** 修正只在分支赋值的数值局部槽从 0 开始、未赋值字符串槽指向有效空串；字符串拼接写末尾 NUL 供 `uibox` 安全转换；堆分配失败走可读诊断并保证分配调用栈对齐。PE 导入描述符补零终止，IAT 连续分区且导入目录精确覆盖实际槽。
- **前后端：** `true/false` 为保留字而非静默变量；`while` 静态恒真且体每条路径返回值时保守接受；修正 `ast.pretty` 把 `ifs` 链误印 `elif`。统一 BOM/行列与基本库分隔符/空项解析；C 续行在限域首片显式拒绝；Python `while-else`、重绑 `print` 显式拒绝，过深一元链给诊断而非 traceback。
- **进程与工作台：** 借用工具超时保留已刷新 stdout 后回收整个进程树；成功父进程留下持有管道的孙进程也能及时回收。后台忙时显式允许的另存为正确更新目标标签；忙碌标签可在确认后关闭/丢弃；worker 失败保留有用堆栈尾部，不再末行异常吞掉全部诊断。
- **验收：** 新 `tests/test_audit_regressions.py` 18 条全过；全量 **367 条中 366 通过、1 条既有 skip、0 失败/错误**（`Ran 367 tests in 102.058s / OK (skipped=1)`，`.tmp/audit-full.log` SHA-256 `95208990e3fdf77f572381026d2fc862f95fa9083b409cf81bf666c230f58985`）。冻结隔离实跑默认 X flow、原生兼容 C、原生兼容 Python 均退出 0 并留图。最终便携 ZIP 19,181,587 B SHA-256 `39c2ced081b1f88b22b63b4cc7d4363c5779b674e4d275b839eeb8278fe04cce`；EXE 2,627,118 B SHA-256 `a327c290ca8e6017ef3dca8423ef4aaf2f250d133287e2e03f9a9b390049e6cb`。
- **边界：** 本轮只修已复核的可复现缺陷，不称穷尽全部历史 bug；数值溢出嫌疑未证实且无相关修复；未决名称顺序边角待 Aster 确认。编译器种子/GUI/Tk 仍借 CPython，随包标准库仍借，C/Python native 仍限域首片，不是完整 C11/Python、全部去宿主、G4 或技术自举完成。见 [ADR-0036](docs/decisions/0036-历史遗留缺陷审计与回归加固.md) 与 [审计证据](docs/evidence/X-v0.1.1-M-0.1.1历史遗留缺陷审计与回归加固-2026-12-22.md)。

## 发布后维护 · 2026-12-21（C 与 Python 原生兼容首片；仍是 X v0.1.1 Beta）

**早期版本告知不变：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护，不承诺生产、关键或高安全适用。** 软件仍 `X v0.1.1 Beta`、语法代 `X-0.1.3`、兼容代 `M-0.1.1`、IR `xcf-ir/0.2`；不移动旧标签。

- **C/Python 直接原生机码首片：** 新增 `xlang/native_compat.py`，将明确限域的 C / Python 源码降为同一自有 `xcf-ir/0.2` 类型化 IR，由 `NativeBackend` 直接编码 x86-64、写 Windows PE；`xlang/multilang.py`、`xlang/gui.py` 先尝试 native，`xlang/__main__.py` 增 `native-compat {c,python} SOURCE -o OUTPUT`。native 成功明确标“自有原生 x64”，不调用 GCC/CPython 生成/运行，不嵌入 CPython/CRT，绝不偷偷回退后冒充 native。
- **C 当前只接首片：** `#include <stdio.h>`（检查标记、不加载真实头文件）、`int main()`/`int main(void)`、单个字符串字面量 `printf("...\n")`（无 `%` 格式）或无格式 `puts("...")`、`return 0`。多实参/格式串/无换行 printf、return 后不可达语句报可读 `XNC1102/1103`；变量、普通表达式、控制流、函数/数组/指针/结构等仍不支持。缺 GCC 的隔离环境 C 首片仍原生成功；子集外仅在语法合法且本机 GCC 可用时显式借用回退，否则保留源码仅可编辑。
- **Python 当前只接首片：** 顶层 int/str 变量、int `+ - *` 与一元负号、str `+`/`+=`、整数六种比较/同型 str `==/!=`、`if/elif/else`、`while`、`+= -= *=`、`print(int/str)`；整数为 X 有界 int（±2^32，运行期溢出诊断），不是 Python 任意精度。`def/class/import`、`float/bool` 变量、`list/dict`、`for`、除法/取模、文件、异常、模块等未支持，超子集才借用随包 CPython 并在界面标明。解析/GUI/种子仍借用 CPython/Tk；无完整 Python/C11、统一 ABI、全部去 Python、G4 或自举完成声明。
- **UI 与诊断：** C/Python 模板徽标说明“自有原生后端（无 GCC 生成）/ 原生 x64（产物不运行 CPython）”；旧宿主徽标在 native 可用后正确刷新，缺 GCC/CPython 不再错误阻断 native 子集，非 native 仍显式“仅可编写”。修复 C printf 多参诊断顺序和 return 后仍继续输出的边界。旧断言失败与修复均保留测试历史，未弱化借用降级覆盖。
- **验证与交付：** 新增 `tests/test_native_compat.py` 10 条，多语言+原生兼容合跑 24/24，依赖降级 6/6；全量 `Ran 349 tests in 102.094s / OK (skipped=1)`（348 通过、1 既有符号链接权限 skip、0 失败/错误；日志 SHA-256 `0d682d5187a3e8a59c43a7c4c20986a8046d68c606953d5a4c585613f68d7b4b`）。最终冻结 onedir 在 PATH仅系统目录、去 PYTHONHOME/PYTHONPATH 下实测：无 GCC 的 C 模板输出 `Hello from C in X Studio!` exit0；Python 循环模板输出 `sum 15`/`14` exit0，均显示自有 native 归属并归档截图。最终目录 `dist\XStudio-v0.1.1-beta-Windows-x64` 1750 文件 45,617,355 B、UTF-8 manifest 1749 条坏0；ZIP **19,205,427 B** SHA-256 `2c0bddf111158c0a909950c144de9f04dd1aca67eddaf01c89bcbec0bc8dbacf`（1750条目、testzip None）；EXE **2,623,321 B** SHA-256 `6006b4a90341b6d875618e006b97dc58bdb9a67b4182778d1086e1e6b0e0f0c9`。下方 ADR-0034 包哈希为历史。生成物不入 Git；旧宣传片不改。最终快照 X used 850,520,377 B、D free 184,391,073,792 B，floor/baseline OK。授权 ¥5，无独立可信 bili 起止差分，不虚报费用。见 [ADR-0035](docs/decisions/0035-原生兼容C与Python首片.md) 与 [本轮证据](docs/evidence/X-v0.1.1-M-0.1.1原生兼容C与Python首片-2026-12-21.md)。

## 发布后维护 · 2026-12-21（自研原生 x64 后端首片成为 X 默认编译器；仍是 X v0.1.1 Beta）

**早期版本告知不变：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护，不承诺生产、关键或高安全适用。** 软件仍 `X v0.1.1 Beta`、语法代 `X-0.1.3`、兼容代 `M-0.1.1`、IR `xcf-ir/0.2`；不移动旧标签。

- **默认 X 编译切换为自有原生后端：** 新增 `xlang/backends/native_asm.py` 与 `xlang/backends/native.py: NativeBackend`；从既有自有前端/类型化 IR 直接编码 x86-64 机器码并写 PE32+，自带栈帧/调用/递归、检查整数、字符串拼接/整数转文本、输出/诊断与原生 `uibox`（Win32 API）。默认不生成 C++、不启动 g++/GCC/clang/MSVC/ld/as/CPython 编译用户 X，EXE 不嵌入 Python 解释器或 C/C++ CRT。`xlang/gui.py`/`__main__.py` 默认 native，`cpp` 只保留显式诊断/对照。
- **当前原生首片范围：** `int/str/布尔`、变量、分支/`while`、`printif`、求和与值返回/直接递归 `dif`、字符串/整数显示、错误退出与原生 `uibox`。未接通的 `loint` 全局/其他数值族由 native 报 `XNAT9001` 并拒绝生成物，不静默回退旧后端；官方 `x_v013_initial_stdlib.x` 因此诚实报“暂不支持”，已支持子集真实运行成功。不是完整语言/标准库、完全脱离 Python 工具或编译器自举。
- **边界与后续：** 编译器种子/GUI 仍借 CPython/Tk，随包标准库借 CPython；C 模式仍借 GCC，Python 模式仍借随包 CPython；原生兼容 C/Python 文件的打开与编译尚未开始，三语言共工作台不等于统一 ABI/互操作。早期版本、可执行程序、没有数字证书的告知全部保留。
- **验证与交付：** 新增原生专项 7 条；全量 `Ran 339 tests in 103.844s / OK (skipped=1)`（338通过、1既有skip；日志SHA-256 `4e1e04c00cc849d8a3be7093ce1f42c7ab0814837965ec5bcf074bd44240c70d`）。官方 hello/flow/sum 原生产物 run exit0，overflow exit4并输出XRT01；自研uibox真窗口捕获并关闭exit0；隔离冻结包X flow成功并明确显示未调用g++/GCC/Python宿主编译X。最终目录1750文件45,599,807 B、UTF-8 manifest1749条坏0、旧缓存已清；ZIP **19,257,454 B** SHA-256 `eba56fb5c80191386cb84b5f6870634ed646893f02eedaffe46f06894d17f9bb`；EXE **2,605,140 B** SHA-256 `b3b6a1452d615c3811d97b45923c2af80edc5f512d9d37e7a711349845d625be`。下方旧包哈希为历史。见 [ADR-0034](docs/decisions/0034-原生x64后端首片与默认编译器自研化.md) 与 [本轮证据](docs/evidence/X-v0.1.1-M-0.1.1自研原生x64后端首片-2026-12-21.md)。

## 发布后维护 · 2026-12-21（M-0.1.1 质量加固第二轮与最终重建；仍是 X v0.1.1 Beta）

**早期版本告知不变：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护，不承诺生产、关键或高安全适用。** 软件仍 `X v0.1.1 Beta`、语法代 `X-0.1.3`、兼容代 `M-0.1.1`、IR `xcf-ir/0.2`；不移动旧标签。

- **多标签 X Studio：** 每个标签独立保留文本、路径、语言、撤销/重做、dirty、查找、补全和后台作业结果；切换/关闭标签不互相覆盖。查找继续输入不移光标、下一处从当前高亮后开始；补全失焦关闭、Tab/Enter 先替换选区；保存中/失败/另存为/撤销等状态的 dirty 与输出不再错乱；启动示例同步载入，不再延迟覆盖编辑。
- **数值转换确定性：** `xrt_to_int`/`xrt_to_loint` 统一使用向零截断一次（`15.6 → 15`、`-2.6 → -2`、`2.59 → 2`），修正此前运行期启发式与编译期不一致的中间实现；旧的 `16` 期望已校正，新增真实编译运行回归。深/长表达式有可读 `XV2014`，不再泄漏 Python traceback；字典的数值 `str`/`printif` 说明同步。
- **借用工具不遗留子孙进程：** `xlang/proc.py` 的 `run_clean` 用 Windows Job Object 在超时回收整棵进程树（POSIX 有回退），已接入 GCC、CPython、g++ 调用；超时给出可读错误。无新依赖/下载/安装。
- **验证与交付：** `tests/test_quality_regressions.py` 21 条；最终 `Ran 332 tests in 101.564s / OK (skipped=1)`（331 通过、1既有skip、0失败/错误；日志 `.tmp/quality3-full.log` SHA-256 `ac0b1a33f12de38071941938f5620750ac1049fe9e566b745a03f3ceb10cc83a`）。PyInstaller onedir 最终重建并补随包借用 CPython 标准库，隔离环境真实 Python 与 X flow 截图/退出验证。最终便携目录 1750文件/45,565,572 B、manifest 1749条坏项0；ZIP **19,176,004 B** SHA-256 `b06df76a952cb84dc1733abbe5120c67d09eeded23cef006276bcc60932df427`；EXE **2,573,779 B** SHA-256 `afa93b2afd4a13f02452745d2c55d2bd0ae52c6fed10a84a06ba031a1e18ddb5`。下方旧包哈希为历史交付，已被本次替代；产物不入 Git。见 [ADR-0033](docs/decisions/0033-M-0.1.1质量加固第二轮与多标签编辑.md) 与 [最终证据](docs/evidence/X-v0.1.1-M-0.1.1质量加固第二轮-2026-12-21.md)。仍借 CPython/Tk/标准库与本机 GCC/g++，不称自有库/G4/自举完成；宣传片未改。

## 发布后维护 · 2026-12-20 夜间（M-0.1.1 质量加固、随包 CPython 标准库；仍是 X v0.1.1 Beta）

**早期版本告知不变：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护，不承诺生产、关键或高安全适用。** 软件仍 `X v0.1.1 Beta`、语法代 `X-0.1.3`、兼容代 `M-0.1.1`、IR `xcf-ir/0.2`；旧标签不移动。

- **编译器边界：** 普通局部变量统一为函数/程序作用域，与生成存储一致；显式浮点构造保留目标精度（`dabou(1.065)` 不再先收窄为 binary32）；旧求和形 `dif` 附加返回类型注解报 `XV2026`，不再静默忽略；顶层前向函数调用报 `XV3213`；参数名与函数名冲突报 `XV3301`；超长十进制整数字面量给 `XV3101`、深嵌套给 `XV2014`，不再泄漏 Python `ValueError`/`RecursionError` traceback。已定义的函数调用/直接递归不变。
- **X Studio：** 查找条打开时打字不再自动选首项或移动光标；点击别处关闭过期补全，Tab/Enter 只接受当前前缀的候选；Tab/Enter 先替换选中文本；Python `#!` 受保护；注释撇号不再诱发跨行字符串高亮；另存为新扩展名（如 `.py`）即时切换语言/着色/工具链。
- **便携包补全标准库：** `tools/package_cpython_stdlib.py` 从既有 CPython 3.14.2 打包完整纯Python标准库/数据及非debug扩展至 `_internal/pylib`；`frozen_host._prepare_imports()` 修正随包搜索路径与已预导入包 `__path__`，保持用户脚本/当前目录优先。真实冻结环境验证 `ctypes.wintypes`、`json.tool`、`sqlite3` 和 X Studio `import json/sqlite3/from ctypes import wintypes` 输出 `stdlib-ok 42 7`；仍为借用宿主，不称自有库。
- **验证与交付：** 新增 `tests/test_quality_regressions.py` 13 条、`tests/test_frozen_host.py` 增3条（冻结专项共10条）；最终全量 **324 条中 323 通过、1 条既有 skip、0失败/错误**（`Ran 324 tests in 89.103s / OK (skipped=1)`，日志 SHA-256 `b079df67eecc572639173ba8b732a2a3919f570276f3552474f23ee1e0e2beaf`）。新便携目录1750文件45,542,973 B；ZIP **19,153,399 B**，SHA-256 `59a8b383a13ae294ec9d0a739bb7e4a71647e2db2f662510663e7fc47c2c5f9d`；`XStudio.exe` 2,551,560 B，SHA-256 `8cc04128de496f39179d400aa6a964a12f0989982fab64468cbb07e52c610d7d`。见 [ADR-0032](docs/decisions/0032-M-0.1.1质量加固与AsterAI-XStudio早期预览宣传片.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1质量加固与宣传片-2026-12-20.md)。
- **宣传片：** `dist\AsterAI-x-XStudio-promo-2026-12-20.mp4`，1920×1080、30fps、89.3秒，无旁白，原创程序化配乐+屏显文案；真实logo与真实X Studio截图；完整保留两个项目早期/借用边界以及X Studio可执行、无数字证书告知。分镜全文见 [分镜文案](docs/promo/分镜文案-2026-12-20.md)；宣传片不改变软件版本、标签或安全属性。

## 发布后维护 · 2026-12-20（M-0.1.1：X Studio 自携借用 CPython/Tk 运行时，三语言便携包；仍是 X v0.1.1 Beta）

**早期版本告知不变：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护，不承诺生产、关键或高安全适用。** 软件仍 `X v0.1.1 Beta`，语法代仍 `X-0.1.3`，IR 仍 `xcf-ir/0.2`；本轮只更新 Aster 指定的长期 Beta 兼容代为 `M-0.1.1`，不移动旧发布标签。

- **自身可启动：** 修复“整机没有 Python 就开不了 X Studio”的发布缺口。Windows x64 onedir 便携包 `dist\XStudio-v0.1.1-beta-Windows-x64.zip` 随包附带借用 CPython 3.14.2 与 Tk；双击 `XStudio.exe` 启动，不依赖系统 python.exe。包内 `README-离线便携版.txt` 与 `SHA256SUMS.txt` 显著告知早期版本、可执行程序、无数字证书与依赖边界。没有引入第三方 Python 库，使用本机既有 PyInstaller 6.22.3 与 Pillow 打包/图标工具；打包脚本、产物和 `.tmp` 不入 Git。
- **Python 工作模式：** 打包后的同一个 `XStudio.exe` 增加内部 `--xstudio-python-host` worker；运行时/`.py` 编译按打包状态调用自带 CPython，源码工作树仍调用开发环境 Python。隔离 PATH、清除 `PYTHONHOME/PYTHONPATH` 后，自带 Python 3.14.2 worker、脚本运行（`frozen-python-ok 42`）、`py_compile` 与 X Studio Python 模式均实测成功，UI 退出码 0。
- **X / C 协同与借用边界：** X 仍自有前端/语义/IR→生成阶段借本机 g++/GCC；打包 GUI 内 X 流控示例、C 的 GCC 编译运行（`frozen-c-ok 42`）均实测成功。C++ 未实践兼容性、不保证兼容开发。C 仍使用本机 GCC，不随包；`XSTUDIO_GCC` 指向无效路径时实际显示“GCC不可用·仅可编写”并允许编辑，不能调试/编译。Python 的 `.pyc` 生成不是原生独立发布物；三语言只是同一工作台按各自规则开发/运行，没有统一跨语言 ABI、自动链接或 X 自举完成声明。
- **边界不变：** 随包 CPython/Tk 仍是借用宿主，未切换到自有库/后端换血；软件不因此脱离“早期版本/可执行程序/没有数字证书”的告知。onedir 是自携文件夹（约 28 MB，ZIP 约 12.3 MB），不是 onefile 单 EXE、安装器或代码签名。
- **验证：** `tests/test_frozen_host.py` 7 条 + 更新后的多语言/宿主依赖/版本期望；全量 `Ran 308 tests in 99.472s / OK (skipped=1)`，308 条中 307 通过、1 条既有符号链接权限 skip、0 失败；日志 SHA-256 `0cef6fd0fc0db3a98ecc39c89348970f5466d98204341e26f33971fdf1c9a272`。onefile 实测失败（静默退出 -1）留档并弃用，正式交付为 onedir。便携 ZIP 973 文件，12,260,821 B，SHA-256 `914619bfed17a308e1039ff15ed41e93bf510a5bc6c09cd9c816f48fd6882c9f`。证据 [X-v0.1.1-M-0.1.1自携运行时与三语言便携工作台](docs/evidence/X-v0.1.1-M-0.1.1自携运行时与三语言便携工作台-2026-12-20.md) 与 [ADR-0031](docs/decisions/0031-M-0.1.1自携CPython运行时与三语言便携工作台.md)。

## 发布后维护 · 2026-12-20（宿主兼容依赖探测与仅编写降级；仍是 X v0.1.1 Beta）

**早期版本告知不变：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护。** 本轮不改软件版本、语法代、IR、标签或宿主工具本身。

- **为什么检查：** C/Python 目前是借用本机宿主，未内置编译器/解释器。新增 `python -B -X utf8 -m xlang doctor [--json]`，不编译用户代码；本机实报 C = GCC 16.2.0（`D:\Dev\C-MSYS\ucrt64\bin\gcc.exe`）、Python = CPython 3.14.2（`D:\Dev\Python\python.exe`），均 READY，退出 0；缺失时退出 3。
- **明确降级：** X Studio 启动显示真实就绪状态，缺失以警示色“仅可编写”标识；按运行/编译时重新探测，缺失则拒绝并说明原因、保留编辑内容/打开/保存，不建临时产物，不进入 busy。恢复工具后重试即可。Python 是当前工作台自身借用的运行时；整机没有 CPython 时界面自身无法启动，本守卫只防御运行时失效/错误实现/旧版本，不称已经内置 Python。
- **验证：** 新增 `tests/test_host_dependencies.py` 6 项；全量 **301 条中 300 通过、1 条既有 skip**（`Ran 301 tests in 80.396s / OK (skipped=1)`）。实际界面与缺失 GCC 的 mock 截图见 [证据](docs/evidence/X-v0.1.1-宿主兼容依赖探测与仅编写降级-2026-12-20.md) 与 [ADR-0030](docs/decisions/0030-宿主兼容依赖探测与仅编写降级.md)。无下载、无新第三方包、无后台常驻；Aster 本轮最后额度 ¥1.5，未独立取得新 bili 数字，不虚构实际金额。

## 发布后维护 · 2026-12-20（语法代 X-0.1.3：初始基本数值、条件族与增强 `dif`；仍是 X v0.1.1 Beta；含 15:06 更正）

**早期版本告知不变：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护，不承诺生产/关键/高安全适用。** 仍为 `X v0.1.1 Beta`、`xcf-ir/0.2`、兼容代 `M-0.1.0`；本轮只更新执行语法代 `X-0.1.3`，不重打旧标签。

- **同日 15:06 更正优先：** Aster 明确 `ifs……else` 的多分支写作 `ifs……ifs……else`（`elif` 只属于 `if……elif……else`），并因范围太小将极限换为 2^32 和 2^64。最终口径为 `int`/`float`/`floats`/`dabou` 闭区间 ±2^32，`loint` 闭区间 ±2^64；`elif` 接在 `ifs` 链后报 `XV2021`。
- **初代基本数值（实验实装）：** `int`、`loint`、`float`、`floats`、`dabou` 均可作为类型、显式转换与变量类型；支持 `+ - * / %`、一元正负、比较、`str(数值)`、`printif`。字面量静态检查，运行期算术/负号/转换/返回值与除零、取模零检查；越界报错而非静默回绕或饱和，`int` 溢出给 `XRT01` 并提示改用 `loint`。`float`/`floats` 为单精度风实验实现（含舍入到单精度风精度），`dabou` 为双精度风实现，不宣称完整 IEEE 或已冻结 ABI。
- **条件族：** 支持 `if 条件:`、`elif 条件:`、`else:`（`elif` 只接 `if` 链）；X 风多分支为 `ifs 条件:`、再次 `ifs 条件:`、可选 `else:`；另支持 `if/else`、单独 `if`、`ifs/else`。无括号/等价括号条件与混合数值比较均可用。`andifs` 及逻辑运算仍未新增。
- **增强 `dif`：** 保留旧 `dif f(int/int……):` 固定求和体；值返回体支持 Python 风 `name: type` 参数表（1–32 个，类型 `int`/`loint`/`float`/`floats`/`dabou`/`str`）与可选 `-> 类型`；支持局部变量、条件、`while`、已定义函数调用与直接递归，返回 `int`/`loint`/`float`/`floats`/`dabou`/`str`；`ruturn` 拼写不改，函数体内仍暂禁 `printif`/`uibox`；未实现前向调用/互递归。
- **库与 UI：** `lib/astdio.xh` 描述符 `exports` 增加已接入的 `loint`/`float`/`floats`/`dabou`/`if`/`elif`/`else` 等，`declared_only` 保留未实现项；字典、示例、模板和顶栏更新为 `X-0.1.3` 的更正口径。官方示例 `examples/x_v013_initial_stdlib.x` 在真实 X Studio 编译运行成功（九行：`4294967296 / -4294967296 / 18446744073709551616 / 18446744073709551615 / 15 / negative / pass / 3.00 / 3.75`），截图归档。
- **验证：** 更新 `tests/test_xlang.py`、`test_xlang_dif.py`、`test_xlang_v013.py`、`test_xstudio.py` 的期望并新增边界回归；修复负浮点转换双重取负 bug。全量 `Ran 295 tests in 78.024s / OK (skipped=1)`（294 通过、1 既有符号链接权限 skip、0 失败/错误；日志 `.tmp/x013-corrected-final.log` 1,536 B SHA-256 `ddb25b29d90f21cc8d5cf19e104be8dfdc82d4d052be6a575fe8abc12823f752`）；CLI 更正示例原生产物 502,290 B，SHA-256 `b26d77689e33976397f8b762fdec03fbf8fc8ac0fb3a3292246c27f1e3409994`，输出正确 exit0。仍借用 Python/Tk、g++/C++/CRT/UCRT/Win32；仍不称自有库、后端换血、G4 或完整标准库。
- **文档：** 更新 ADR-0029 与证据 MD/JSON、README/AGENTS/历史/本变更录；见 [ADR-0029](docs/decisions/0029-X-0.1.3初始基本数值与dif增强.md) 与 [证据](docs/evidence/X-v0.1.1-X-0.1.3初始基本数值与dif增强-2026-12-20.md)。
## 发布后维护 · 2026-12-20（`dif` 值返回体与 X Studio 查找条；仍是 X v0.1.1 Beta）

**早期版本告知不变：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护，不承诺生产/关键/高安全适用。** 本轮不改软件版本、语法代、兼容代、IR 或标签。

- **`dif` 值返回能力：** 保留旧固定求和体，新增固定 1–2 参数（`a`、`b`，`int`/`str`）、返回 `int` 的缩进函数体。可声明局部变量、使用既有控制流、调用已定义函数与直接递归；每条路径必须以 `ruturn <表达式>` 返回。函数体暂为纯计算，不能内部 `printif`/`uibox`；仅支持返回 int，前向调用/互递归/字符串返回/通用无返回暂不纳入。`ruturn` 沿用 X 定义拼写，不改成 `return`。仍借用 g++/C++/CRT 后端，不称自有后端或库完成。
- **X Studio 查找：** 工具栏增“查找 Ctrl+F”、可关闭底部查找条；大小写不敏感的字面量高亮、当前命中/计数 `1 / N`、Enter/Shift+Enter 上下条与循环、选区作为初始查询、编辑/切换文件后刷新；`ruturn` 加入着色/补全，`dif` 字典条目更新为两型说明和递归示例。
- **验证：** 新增 `tests.test_xlang_dif` 8 项与 `tests.test_xstudio_find` 3 项；全量 `Ran 287 tests in 63.053s / OK (skipped=1)`（286 通过、1 既有符号链接权限 skip、0 失败/错误，日志 SHA-256 `65D1CA9CED209C78FA2F83E6C6A59B910D85A2BC118CB493CB5F6B77C3084D0F`）。真实 X Studio 递归运行 `sumto(5) = 15` / `fib(6) = 8`、查找条高亮6处，原生启动器 `--auto-run` exit0。

## 发布后维护 · 2026-12-20（X Studio 模式头展示：X头与C头统一为无背景语法色）

**早期版本告知不变：这是早期版本；交付物是可执行程序（Windows PE/.exe）；我们没有数字证书，SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护。** 本次仅改编辑器着色，不改版本、语法代、IR、模式规则或标签。

- Aster 指出 X 头不应依赖高亮背景承托。X 的 `#xiflook<...>` 与 C 的 `#include <...>` 现在共用同一种普通预处理器语法样式：天空蓝 `#38bdf8`、Consolas 粗体、**无背景色**；仍高于灰色斜体注释，合法头不会被误认成注释。C 识别整条预处理器行，X 仍只标合法模式头 token，注释与字符串内文本不误标。
- 全量回归 **276 条：275 通过、1 条既有符号链接权限 skip、0 失败**；X/C 两张实际界面截图入证据。详见 [ADR-0026](docs/decisions/0026-XStudio模式头与C头统一无背景着色.md) 与 [证据](docs/evidence/X-v0.1.1-XStudio-X头与C头统一样式-2026-12-20.md)。

## 发布后维护 · 2026-12-20（语法代 X-0.1.2 / 兼容代 M-0.1.0：三语言工作台、自动补全与实验性 astdio.xh）

**早期版本告知不变：这是早期版本；X Studio 与 X 生成的程序是可执行程序（Windows PE/.exe），Python 生成物是借用字节码；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护，不承诺零误报或生产/关键/高安全适用。** 软件 Beta 版本字符串、语言核心标识、IR 与既有标签不改。

- **语法代与兼容代：** Aster 指定本轮语法代 `X-0.1.2`、兼容代 `M-0.1.0`。`xlang.__version__` 仍为 `0.1.1-beta`、`X_LANGUAGE_VERSION` 仍为 `X v0.1.1`、IR 仍为 `xcf-ir/0.2`；`version/info` 与 UI 顶栏显式显示新代名。兼容代是 Aster 命名，不附加未经审定的 ABI 承诺。
- **X 头严格化：** X 源文件里 C 头 `#include<...>` 不能再编译 X（`XV1010`）；C 文件仍由借用 GCC 正常预处理。X 头 `#xiflook<>` 可留空默认包含 `astdio.xh`，非空时其他 X 库必须显式 `.xh` 文件名；非法名称报 `XV1011`，未装载/未登记库报 `XV1013`。无头 X 仍可用并默认使用 astdio 描述符。原 `#include<>` 的 X 示例已迁移。
- **`astdio.xh` 实验性实装：** 新增 `lib/astdio.xh` 基本库描述符与 `xlang/basiclib.py` 装载/校验；导出仅限现有编译器已承载的 `printif`/`str`/`dif`/条件/循环/`int` 等表面，`declared_only`（`scunif`、`ifinput`、`andifs`、`loint`、`float`、`floats`、`dabou`、`for`、`list`、`afts`、`ifos`、`rootos`）仍未实现；`uibox` 仍是原型内建而非 astdio 导出。**描述符装载不是完成原生标准库/自有后端/G4。**
- **三语言 X Studio：** 同一工作台新增“新建 C”“新建 Python”与 `.c`/`.py`/`.x` 模式；C 用借用 GCC 的 C11（`-std=c11 -O0 -static`，生成 Windows PE），Python 运行用借用 CPython（`-B` 不写源缓存），“生成 EXE”实际为 `.pyc` 字节码检查，不是原生/独立打包。**C++ 未实践兼容，不保证可开发/编译。** C/Python 不经过 X 前端/IR，不与 X 互通；各自成功不冒充 X 自举成果。
- **VSCode 式自动补全与编辑体验：** `xlang/multilang.py` 提供三语言词表/本文档前缀候选；`Ctrl+Space` 主动触发、输入 ASCII 标识符自动弹窗、上下选择、Enter/Tab 接受、Esc 关闭；C/Python 有各自轻量着色/常用内建词，候选按语言隔离。既有自动缩进/`Ctrl+/` 注释能力保留；自动补全不是 LSP/语义级理解，不保证覆盖所有宿主 API。
- **界面与字典：** 顶栏“语法代 X-0.1.2 · 兼容代 M-0.1.0”；X头/X库徽标与新建模板更新；字典仍18条，`astdio.xh` 从 REFERENCE 升为 READY（实验性描述符装载、明确非完整库），`asdrd.xh`/`asdrt.xh` 仍为 REFERENCE。X 示例 `hello/flow/window` 用 X头，`sum/overflow` 与无文件片段无头。
- **验证：** 全量 `Ran 276 tests in 58.115s / OK (skipped=1)`（275通过、1既有符号链接权限skip、0 fail/error）；专项 `test_xlang`32、`test_xstudio`16、`test_dictionary`13、`test_multilang`15、`test_xstudio_icon`4。真实 GCC/CPython 编译运行、自动补全实拍、原生启动器自动运行通过。详见 [ADR-0025](docs/decisions/0025-X-0.1.2语法代三语言工作台与基本库描述符实验.md) 与 [证据](docs/evidence/X-v0.1.1-X-0.1.2语法代三语言与实验基本库-2026-12-20.md)。

## 发布后维护 · 2026-12-20（X1-0.1.1 注释语法代与 X Studio 便利；仍是 X v0.1.1 Beta）

**早期版本告知不变：这是早期版本；X Studio 与生成物是可执行程序（Windows PE/.exe）；我们没有数字证书（无 Authenticode 签名），SmartScreen/防病毒可能提示未知发布者。请勿关闭安全防护。** 本次更新注释词法与编辑器/字典体验，不改变 `0.1.1-beta` 版本字符串、语言核心标识、IR 或既有标签。

- **注释语法代：** `##` 到行尾为推荐单行注释；`#……#` 为推荐多行块注释（可跨行、不嵌套）；单个 `#` 不再注释行尾，孤立/未闭合的 `#` 报词法错；字符串内 `#` 不开始注释。模式头仍独立识别。官方示例和文档示例改用新注释。
- **X Studio 便利：** Enter 延续缩进，行尾 `:` 再进四空格；`Ctrl+/` 切换当前行/选中多行的 `##` 注释；侧栏示例按首字母分组开合并标 `带文件/无文件`，新增可直接运行的无文件 `printif` 片段。
- **字典：** 新增 `astdio.xh`、`asdrd.xh`、`asdrt.xh` 三条基本库文件 `REFERENCE` 登记（共18条：14 READY + 4 REFERENCE）；示例正文标 `带文件（文件名）` 或 `无文件`；空白搜索按首字母分组开合、输入关键词时按相关度平铺命中。三库未加载/未实现，不宣称标准库已完成。
- **验证：** 全量 `Ran 262 tests in 51.757s / OK (skipped=1)`（261通过1既有skip）；真实 X Studio 启动运行和字典分组/搜索截图、哈希、存储快照见 [证据](docs/evidence/X-v0.1.1-X1-0.1.1语法代与XStudio便利-2026-12-20.md) 与 [ADR-0024](docs/decisions/0024-X1-0.1.1语法代注释与XStudio便利功能.md)。

## 发布后维护 · 2026-12-20（X1-0.1.0 语法代、默认通用总则与模式头高亮）

**仍是 X v0.1.1 Beta；本次是规格总则登记与 UI 呈现修复，不新增语言功能，不改版本 / IR / 标签。**

- **重要告知不变：** 这是早期版本；X Studio 与生成物是可执行程序（Windows PE，`.exe`）；我们没有数字证书（无 Authenticode 签名），SmartScreen / 防病毒可能提示未知发布者。请勿关闭安全防护，不承诺生产 / 关键 / 高安全适用。模式头高亮不是代码签名。
- **Aster 宣布 X1-0.1.0 语法代成立并给默认总则（原文）：** “X1-0.1.0语法代成立，新变动，除原始定义已声明仅有头模式才可用的函数等类，均视为通用函数。”此后凡原始定义未明确仅有头的函数等类别，默认按通用函数（有头 / 无头均可用）理解；未定语义 / 未实现项不因此冻结或实现。`andifs` 原文明确无头无效，仍为仅有头例外；`ifos` 原有明确无头限定与“有头待定新函数”未被新总则点名改写，标待 Aster 确认，不自动改归有头或通用。详见 [ADR-0023](docs/decisions/0023-X1-0.1.0语法代默认通用函数与模式头高亮.md)。
- **模式头高亮修复：** X Studio 不再把有效 `#include<...>` / `#xiflook<...>` 显示成灰色斜体注释；合法头 token 以亮青绿底、深色粗体 `mode_header` 显示。共用模式识别定位，缩进后的合法头也高亮；失效旧头、普通注释、字符串内的头不会被误标。只改呈现，不改模式规则、编译流程或头语义。
- **回归：** 新增 3 条（通用表面双模式一致、头 token 精确范围、真实 Tk 有效头优先级与编辑后重标）；`tests.test_xlang` 30、`tests.test_xstudio` 12、`tests.test_dictionary` 9、`tests.test_xstudio_icon` 4。全量 **252 条中 251 通过、1 条既有符号链接权限 skip、0 FAIL / 0 ERROR**（`Ran 252 tests in 53.388s / OK (skipped=1)`）。真实 X Studio `flow` 有效头亮青绿并运行成功；新建模板头同样高亮。详见 [证据](docs/evidence/X-v0.1.1-beta默认通用规则与模式头高亮-2026-12-20.md) 与 [JSON](docs/evidence/X-v0.1.1-beta默认通用规则与模式头高亮-2026-12-20.json)。

## v0.1.1-beta — 2026-12-20

**有头 / 无头双模式首片，直接推进到 v0.1.1 Beta。**

### 重要告知

**这是早期版本、是可执行程序、我们没有数字证书。** 当前仍是功能不完整的 Beta 工程预览；交付的 X Studio 启动器与生成物是 Windows PE（`.exe`），没有 Authenticode 签名，SmartScreen / 防病毒可能警告未知发布者。不要关闭安全防护，不承诺生产 / 关键 / 高安全适用。详见 [v0.1.1 Beta 发布说明](docs/releases/X-v0.1.1-beta.md)。

### 新增与变化

- **统一双模式：** 任一物理行出现 `#include<...>`（C 头）或 `#xiflook<...>`（X 头）即为有头，两种头等价且可共用；两者都未出现即无头。头仅作模式标记，不是 C include / 标准库。旧 `#x headed` / `#x headless` 只作普通注释，旧 `XV2003` 拒绝移除。模式进入 `Program` / `IRModule.mode`；有头 / 无头共用同一 parser / AST / 静态检查 / lowerer / 类型化 IR / 借用 C++ 后端。
- **无头真实可运行：** 无头已接通当前核心子集（有界 `int`、变量、字符串与 `str(int)`、算术与比较、`ifs/elif/else`、`while`、`dif` 求和体、`printif`、原型 `uibox`）；不是完整无头语法，不新增 `ifos` / `loint` / `for` / `list` / 输入文件等功能。
- **示例与 UI：** 五示例改为 `hello`：`#include<>`；`flow` / `window`：`#xiflook<>`；`sum` / `overflow`：无头。X Studio 侧栏“有头 / 无头示例”、编辑器徽标显示实际模式，新版模板 `#xiflook<>`；版本显示、品牌、日志、字典标签同步。保留新建文件、语言字典 `/?` / `help`、图标、AppID、桌面快捷方式。
- **版本：** 新附注标签 `v0.1.1-beta`；`xlang.__version__ = "0.1.1-beta"`、`X_LANGUAGE_VERSION = "X v0.1.1"`、IR 格式 `xcf-ir/0.2`、IR `language_version = "0.1.1"` 并有 `mode`。`v0.1.0-beta` 不移动。
- **测试：** `tests.test_xlang` 28、`tests.test_xstudio` 11、`tests.test_dictionary` 9、`tests.test_xstudio_icon` 4。全量 `Ran 249 tests in 52.888s / OK (skipped=1)`（248 通过、1 条既有符号链接权限 skip，exit0）。新增 BOM、模式规则、C/X 头等价、旧头注释化、无头共享核心、样例 / 徽标与字典验证。
- **排障：** 修了成套 Tk 自动化中的跨线程 Tk 对象回收 / 超时问题（主线程显式销毁资源，后台交回纯数据）；首轮旧版本断言漏改 1 处已修并留档。详见 [ADR-0022](docs/decisions/0022-Xv0.1.1Beta双模式编码与版本更新.md)、[发布说明](docs/releases/X-v0.1.1-beta.md)、[证据](docs/evidence/X-v0.1.1-beta有头无头双模式-2026-12-20.md) 与 [JSON](docs/evidence/X-v0.1.1-beta有头无头双模式-2026-12-20.json)。

### 已知边界

- 仍借 Python/Tk 与 g++ / C++ / CRT / UCRT / Win32；`uibox` 是原型内建，`printif` 借 CRT；标准库、自有后端换血、G4 与自举完成仍未达成。“自举原始时代”是阶段宣告，不是技术验收。
- 尚不支持 `loint`、浮点、`list`、`for`、通用返回 / 递归、`andifs` / 逻辑运算、输入 / 文件 / 模块、完整 `astdio.xh`。不宣称完整 X、稳定版或原生化完成。

## 发布后维护 · 2026-12-20

- **新增“新建”入口**：X Studio 工具栏新增“新建”，`Ctrl+N` 等效；创建独立、未保存的 `untitled.x`，内容是以 `#x headed` 开头、可直接编译运行的有头源文件模板。取消未保存询问会保留原编辑，首次保存走另存为，不覆盖内置示例。
- **任务栏身份修复**：原生启动器嵌入 `assets/xstudio.ico`，启动器与 GUI 都显式使用 `Aster.XStudio` 的 Windows AppUserModelID；经 Aster 在桌面图标授权范围内补齐既有 `C:\Users\22685\Desktop\X Studio.lnk` 的 AppID。同一桌面快捷方式实际启动后，任务栏高亮已从宿主/AsterAI 样式修复为 X Studio 的青绿白 X。标题栏与字典图标保持。
- **有头模式标识**：五个内置示例源码本来都以 `#x headed` 开头并由当前有头编译器运行；本轮加强为侧栏“有头示例程序”、编辑器“● 有头模式 · #x headed”和明确的新建提示，消除误以为示例走无头的歧义。不改示例语义，不伪称修复了不存在的无头代码；当前无头仍未接线。
- **回归与发布边界**：新增/补强按钮与快捷键、模板可编译、取消新建不丢修改、有头示例首行、原生图标资源/AppID 测试；全量 **244 条中 243 通过、1 条既有 skip**。仍是 `X v0.1.0 Beta` / `0.1.0-beta`，`X_LANGUAGE_VERSION`、`xcf-ir/0.2`、后端不变；`v0.1.0-beta` 标签不移动，修复提交推进 `main`。早期版本、可执行程序、没有数字证书的告知继续有效。见 [ADR-0021](docs/decisions/0021-XStudio新建文件与任务栏身份修复.md) 与[验收证据](docs/evidence/XStudio-新建与任务栏图标修复-2026-12-20.md)。

## 发布前最终补强 · 自举原始时代启幕（2026-12-19 夜）

- **X Studio 桌面图标与快捷方式**：新增七帧青绿白 X 图标；按 Aster 授权安装用户级 C 盘图标并创建桌面 `X Studio.lnk`，快捷方式启动实测正常。X Studio 主窗与语言字典标题栏使用同一 X 图标；`iconbitmap` 受保护，缺资产不阻塞 UI。
- **测试**：新增 ICO/PNG 资产回归 3 条，Tk 图标断言 1 条；全量 241 条中 240 通过、1 条既有 skip。无语言、IR 或编译器行为变更。
- **重要告知：早期版本 · 可执行程序 · 没有数字证书**：X 语言/X Studio 是早期版本，功能与兼容性尚不完整；交付或生成的 `.exe` 是 Windows 可执行程序；项目没有 Authenticode 数字证书，Windows SmartScreen 或防病毒软件可能显示未知发布者或安全提示。请只从独立 X 仓库的正式渠道获取并核对版本/哈希，不要关闭安全防护；不承诺生产、关键或高安全适用性。详见 [自举原始时代宣言与重要告知](docs/releases/自举原始时代宣言-2026-12-19.md) 与 [ADR-0019](docs/decisions/0019-自举原始时代与发布告知.md)。
- **自举原始时代启幕**：Aster 于 2026-12-19 正式宣告“经过我们的共同合作努力现在起，X 语言（X Studio）正式进入自举原始时代”。这是 Aster 对发展阶段的命名与方向宣告，不是自举完成；标准库、自有后端换血与自举仍未完成，当前仍借 Python/Tk、g++/C++、CRT/UCRT、Win32。
- **发布状态**：Aster 已确认 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 两端准备就绪，结束此前 Git 等待；图标、告知与时代材料纳入最终 Beta 发布，实际提交/标签与推送核验见 [Git 发布回执](docs/evidence/X-v0.1.0-beta-GitHub-Gitee发布回执-2026-12-19.md)。图标细节见 [ADR-0018](docs/decisions/0018-XStudio桌面图标与快捷方式.md) 与[验收证据](docs/evidence/XStudio-桌面图标与快捷方式-2026-12-19.md)。

## v0.1.0-beta — 2026-12-19

首个 Beta。把已经跑通的最小闭环冻结为可分发版本，**不新增语言表面**。

### 发布前补强：语言字典命令

- **X Studio 右栏命令栏**：输入 `/?` 或 `help` 打开 X 语言字典（Aster 随后把原 `holp` 更正为标准拼写 `help`）；未知输入只提示可用命令，不清空已有编译结果。
- **可搜索的 X 语言字典**：15 条词条（14 条本版可用 + 1 条规划边界），按主题查看语法、可直接编译的示例、边界与常见错误；全部“可用”示例由当前前端回归验证。支持 Esc 关闭、Ctrl+F 搜索、单例重开。
- **回归**：新增 `tests.test_dictionary` 8 条；全量变为 **238 条中 237 通过、1 条既有 skip**。仍无语言表面、IR 格式或后端改动。

### 新增

- **X 编译器 `xlang`（`0.1.0-beta`，通道 `beta`）**：自有词法、语法/AST、静态检查、降级、类型化 IR（`xcf-ir/0.2`）和可注入的 `Backend` 契约；当前唯一后端 `cpp` 借 C++20/g++ 16.2.0 生成 Windows x64 原生 PE。
- **X Studio 桌面编译器工作台**：原生窗口、深色三栏、5 个内置示例、行号与语法着色、后台编译、stdout/stderr/退出码面板、打开/保存/另存为、运行（F5）、生成 EXE（Ctrl+B）、查看 IR（F6）。Python/Tk 与 g++ 仍是临时借用。
- **五种官方示例**：`hello`、`sum`、`flow`、`window`、`overflow`，覆盖控制台输出、有界整数求和、分支/循环、原生 MessageBox 和溢出诊断。
- **Beta 版本标识**：`xlang.__version__ == "0.1.0-beta"`、`RELEASE_CHANNEL == "beta"`；CLI `version` 输出 `X v0.1.0; compiler 0.1.0-beta; xcf-ir/0.2`，X Studio 标题与品牌区显示 `X v0.1.0 Beta`。
- **回归保护**：版本测试核对 beta 标识与通道；X Studio 测试核对实际窗口标题含 `Beta`。

### 兼容性

- 语言核心标识仍为 `X v0.1.0`；IR 格式与 IR 内 `language_version`（`"0.1.0"`）不因发布标签变化。
- 官方样例的程序输出保持原口径；旧 `X-v0.1.0` 工程预览证据保留为历史记录，本次新增 Beta 复验证据与 Beta 截图。

### 已知边界

- 这是工程 Beta，不是完整语言、稳定版、自有标准库/后端、正式原生化、自举或 G4 验收。
- 当前只支持有头表面、有界 `int`（`-16..+16` 实验口径）、`str` 字面量/拼接/`str(int)`、普通局部变量与算术、比较、`ifs/elif/else`、`while`、固定求和 `dif`、`printif`、原型内建 `uibox`。
- 尚无 `loint`、浮点、`list`、`for`、通用函数返回/递归、输入/文件/模块、无头模式、自有标准库/后端或自举；`uibox` 是 DSH 原型内建，不是 Aster 审定的标准库函数。
- 全部 238 条测试中 237 通过、1 条既有符号链接权限跳过；核心 Beta 首次冻结的 230 条证据保留，发布前字典补强见 [语言字典命令证据](docs/evidence/X-v0.1.0-beta语言字典命令-2026-12-19.md)。

详见 [X v0.1.0 Beta 发布说明](docs/releases/X-v0.1.0-beta.md)、[ADR-0016](docs/decisions/0016-Xv0.1.0Beta发布与版本标识.md) 与 [ADR-0017](docs/decisions/0017-XStudio语言字典与命令.md)。
