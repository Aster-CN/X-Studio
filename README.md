**2026-12-29 · 三引号多行字符串（ADR-0064；已登记语言表面落地，不改版本/导出）：** 按《定义填空录》§27d–f 的 Aster 补答，单/双引号仍为单行，三单引号或三双引号可跨行；正文保留换行与缩进，# 不成为注释，另一引号字符可直接出现，反斜杠转义与单行共用规则；未闭合三引号/单行裸换行/非法转义报 XV1002。实现更新 `xlang/lexer.py` 的逻辑行分组、`xlang/modes.py` 头注释扫描、`xlang/gui.py` 跨行字符串着色与 `xlang/dictionary.py`；共享前端同时供默认 NativeBackend 与显式 CppBackend，值仍是普通 str，无新库导出。新 `tests/test_multiline_strings.py` 5条与 dictionary/xlang 合并定向 **55条 OK**；最终全量 **`Ran 512 tests in 225.810s / OK (skipped=1)`**（511通过、1既有skip、0失败/错误；`.tmp/multiline-full.log` 150,958B SHA-256 `0A7E309C1BA2032ECEB983DCFE67E56FDF7621EE4B395D03E7DA21F7E229D8DA`）。原生样例 `examples/x_v015_multiline_string.x` exit0/stderr空、stdout 128B；PE SHA-256 `aa19633e9e922e9c3f3279f43c0f1f27c5d95791de355c7e1f1425909b90511c`。审计仍为17个导出实测、5项延期名称未实现；这不是完整原始库/G4/Studio独立化/自举。版本 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`、旧标签/旧dist/xseed0.3 WIP不动。**早期版本、可执行程序、没有数字证书的告知保留。**

**2026-12-29 · `Compiler()` 公共入口默认后端对齐原生（ADR-0063；第一代闭环入口审计，不改语言/版本）：** 发现在 CLI 与 X Studio 显式 NativeBackend 之外，库入口 `xlang.driver.Compiler()` 省略 backend 时仍默认旧 `CppBackend`，会让公共 API 新代码误走借 g++ 的 C++ 映射及旧 checked 语义。改 `backend is None` 为延迟创建 `NativeBackend()`；显式 `Compiler(CppBackend())` 仍可选，不删历史后端、不静默回退。旧 C++ 文本/checked 测试显式标记 CppBackend，新增 `test_compiler_without_backend_uses_native_default` 实际编译运行 PE。定向8/8 OK；全量 **507条中506通过、1既有skip、0失败/错误**（`.tmp/default-native-full.log` SHA-256 `4f8d9b5fa64561641778bd292f353e56645ebc661c5c6d4c547fbddaac779394`）。仅修入口不一致，不改语法/IR/导出/机器码；版本/旧标签/旧dist/xseed WIP不动，不称完整原始库/G4/完全独立/自举。见 [ADR-0063](docs/decisions/0063-Compiler公共入口默认原生后端对齐.md) 与证据。早期版本、可执行程序、没有数字证书告知保留。

**2026-12-29 · 两操作数链接语句 `&` / `=&=` 默认原生与显式 cpp 接通（ADR-0062；语言前沿片，不改库导出/版本）：** 按《定义填空录》§31b 的 Aster 第一手口径，两种拼写是同一链接算子：在本版独立二操作数语句中，左值先输出，再输出一个全角逗号「，」，再输出右值；两侧按既有 printif 可打印值规则显示，本版语句末补 LF 并刷新。实现新增自有 lexer/parser AST/IR/sema 与 native-x64 直接输出，同时让显式 cpp 诊断对照一致；未定义的结果存储、作实参/返回、括号嵌套、第三操作数、优先级/结合性及链式分隔契约均不猜测，越界写法报 `XV2031`，返回型 `dif` 体内副作用限制报 `XV3403`；`&` 不是按位/逻辑与，`=&=` 不是复合赋值。新 `tests/test_link_operator.py` 7条；字典新增 READY `link` 条目并更新 `&`/`=&=` 着色；合并定向40条通过，全量 **`Ran 506 tests in 360.119s / OK (skipped=1)`**（505通过+1既有skip、0失败/错误，`.tmp/link-operator-full-final.log` SHA-256 `fe5d06f403afbac6d23e3c0124a1a15000c524480448fcde24f654b8deec7818`）。默认 native 示例 `examples/x_v016_link.x` 实跑 exit0/stderr空、输出四行 `1，2` / `3，4` / `true，false` / `Aster，中文`；PE16,384 B SHA-256 `06165e62680b150e5612d7e85368483e39361b53b451801598786b05e73ff294`。最终审计42例、manifest一致、native_verified仍17、额外定义 `&`/`=&=` 已实测；未实现仍 `andifs/afts/ifos/rootos/rtos`，**不是完整链接算子/完整第一代原始库/Studio完全独立/G4/自举**。版本 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`、旧标签/旧dist/xseed0.3 WIP不动，未重打包。见 [ADR-0062](docs/decisions/0062-两操作数链接语句与原生实现.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-两操作数链接语句-2026-12-29.md)。**早期版本、可执行程序、没有数字证书的告知保留。**
**2026-12-29 · X Studio `Alt+C` 取消前台 X 控制台运行（ADR-0061；已登记交互落地，不改语言表面/版本）：** 按《定义填空录》§57–58，Aster 已确认 X Studio 前台运行 X 程序时可按 `Alt+C` 中止，包括纯 `while` 无限循环，保留源代码与界面已显示输出，独立 exe 不内置快捷键。自助 `xlang/proc.py: run_clean(..., cancel_event=...)` 取消时终止同一 Windows Job Object 并排空已刷新管道输出，`RunCancelled` 携带部分 stdout/stderr；`xlang/gui.py` 每次 X 控制台运行独立事件、绑定 `<Alt-c>`/`<Alt-C>`、`run_cancelled` 回主线程显示取消报告与耗时并复原空闲；不新增工具栏按钮，改由快捷键、欢迎说明与字典提示。仅 X Studio 前景 X 控制台运行，不是语言 `break`/独立 exe 终止 API，不含构建、`uibox` 或 C/Python 借用宿主取消，不执行 finally/析构、不承诺未刷新缓冲或硬实时。新 `tests/test_studio_cancel.py` 4条（真实进程树/真实 Tk 绑定/真实原生无限循环），定向 `Ran 4 tests in 2.266s / OK`；最终全量 **`Ran 498 tests in 227.977s / OK (skipped=1)`**（497通过+1既有skip+0失败/错误，`.tmp/altc-full.log` SHA-256 `E04FD31938B04844C199951D552A050624B6985EEFD166D8FF241A3A9C0D0B6A`）。真实界面源先后输出 `before-cancel-1/2`，Alt+C 后在 0.9 秒内显示“已取消运行”并保留两行输出；截图 `docs/evidence/assets/XStudio-AltC取消运行-2026-12-29.png` SHA-256 `EA36615A132529E449A3E00214C16AC54B5228E8B444807FE24DCAAD3FD27398`。受支持 X 仍由自有 native-x64 直接生成 PE，不调用 GCC/g++/CPython 编译或执行；种子/GUI仍有借用 CPython/Tk。版本 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`、旧标签/旧dist/xseed0.3 WIP边界不动，未重打包。见 [ADR-0061](docs/decisions/0061-XStudio-AltC取消前台X控制台运行.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-XStudio-AltC取消前台X控制台运行-2026-12-29.md)。**早期版本、可执行程序、没有数字证书的告知保留。**
**2026-12-29 · 第一手方向赋值与恒等比较语法接通（ADR-0060；只补已确认语言前沿，不改库导出）：** 按《定义填空录》§23/§31 的 Aster 第一手原文，默认自有 `native-x64` 与显式 `cpp` 现都接受 `变量 <== 表达式`、`表达式 ==> 变量` 同义赋值（箭头只指向普通变量接收方，沿用 `=` 的作用域/类型，逆写或指向字面量报 `XV2001`），以及 `===` 恒等比较拼写（本版与 `==` 共用普通相等并返回 bool，**不是 JS 严格类型检查**）。改自有 lexer/parser、字典补全说明、X 运算符着色；未新增 AST/IR，后端语义不变。新 `tests/test_defined_operator_syntax.py` 6条通过，合并定向66条OK；默认 native 示例 `examples/x_v015_directional_identity.x` 真编译为原生 PE16,384 B、exit0/stderr空、stdout 28字节 `7\n13\nTrue\nFalse\nidentity-ok\n`。最终全量 **`Ran 494 tests in 219.156s / OK (skipped=1)`**（493过+1既有skip、0失败/错误；`.tmp/defined-operators-full.log` SHA-256 `5CF06ED4138ECE66A9E8E53BB108E157B174EADD31BE3B5D9B6E2326A33C866A`）。审计最终40例、manifest一致、native_verified仍17、未实现仍 `andifs/afts/ifos/rootos/rtos`，三新写法登记为额外通用语法、不占导出。**这不是完整第一代原始库、全面三语言独立化、G4或自举；版本 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`、旧标签/旧dist/xseed0.3 WIP边界不动，未重打包。** 见 [ADR-0060](docs/decisions/0060-第一手方向赋值与恒等比较语法.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-方向赋值与恒等比较语法-2026-12-29.md)。**早期版本、可执行程序、没有数字证书的告知保留。**

# X 编程语言（X Studio）

Aster 开源计划第二项目的工作区：`D:\office\X`。

- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
- 第二署名（代码开发支持）：**DSH Agent**

## 重要告知：早期版本 · 可执行程序 · 没有数字证书

**X 语言与 X Studio 目前是早期版本，是可执行程序，我们没有数字证书。**

**2026-12-29 · 默认原生 `int`/`loint` 闭环算术与不定上限实参旧式 `sum`（ADR-0059；仍为未完整的基础库切片）：** 默认自有 `native-x64` 现在按已确认的 X-0.1.5 口径，对 `int`（±2^32）与 `loint`（±2^64）闭区间内普通二元 `+ - *` 和一元负号按模 `2L+1` 首尾环回；字面量/超极限赋值/除零取模零/显式缩窄/浮点检查仍分别报错。`loint` 乘法自有 128 位模规范；`for` 自动步进在 `int` 上限保留终值停止；旧式 `dif` 求和至少两个实参、**不设 16 个上限**，16 个以后不再漏加，逐步闭环。Python 原生兼容的普通 int 算术共用 X 闭环，`4294967296 + 1 → -4294967296` 而非 Python 大整数。差分 `int` 2,748、`loint` 2,724 结果0不一致；新 `tests/test_native_cyclic.py` 4条，定向42条通过、native_compat 10条通过；最终全量 **`Ran 488 tests in 308.339s / OK (skipped=1)`**（487过+1既有skip、0失败/错误）；默认 native 示例 PE16,384 B，exit0/stderr空，输出三行 `before wrap: 4294967295` / `at limit: 4294967296` / `after wrap: -4294967296`。审计39例、native结果34 passed/5未实现，manifest一致，native_verified仍17、未实现仍 `andifs/afts/ifos/rootos/rtos`、额外JSON/逻辑等边界不改。**显式 cpp 仍是旧 checked 算术，未做 parity；这不是完整第一代基础库、全后端一致、G4 或 Studio 完全独立。** 版本 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`、旧标签/旧dist/xseed0.3 WIP边界不动，未重打包。见 [ADR-0059](docs/decisions/0059-原生闭环算术与不定上限实参求和.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-原生闭环算术与不定上限实参求和-2026-12-29.md)。**早期版本、可执行程序、没有数字证书的告知保留。**
**2026-12-29 · 原生通用 JSON 字符串字面量解码 `json.decode_string(str) -> str`（ADR-0058；额外通用内建，不占 `astdio.xh` 导出）：** 默认自有 `native-x64` 直接编码解码器与 PE，生成/运行不调用 CPython/GCC/g++、不读宿主 JSON，不新增第三方包或 X 风化模型。输入是一个完整 RFC 8259 JSON 字符串字面量，可带外围空白（空格/tab/LF/CR）；支持 `\" \\ \/ \b \f \n \r \t` 与 `\uXXXX`，高代理必须紧跟低代理合成一个 Unicode 标量并写最短 UTF-8；孤立/错配代理、裸控制字节、非法转义、未闭合和尾随非空白均运行期 `XNAT07` exit4、无部分输出。有效 `\u0000` 保留为长度字符串；输出从产物 arena 分配，超限沿用 `XNAT01`。**这是字符串词法反序列化最小片，不是完整 JSON：没有对象/数组/数字/bool/null 解析、解析树、字段访问或完整序列化。** 与 `json.valid` 的历史语法验证有意不同：后者只查四位 hex 语法，本内建还检查代理配对并解码。`tests.test_native_json`共20条（新增6条含64组随机Unicode差分），定向三文件43条通过；全量 **`Ran 484 tests in 250.775s / OK (skipped=1)`**（483过、1既有skip、0失败/错误）。审计 `docs/evidence/astdio-audit-json-decode-2026-12-29.json` 39例、manifest一致、native_verified仍17、cpp_backend_only[]、未实现仍五项、额外 `json.valid/json.stringify/json.decode_string` 均 native_verified；字典28条。示例PE16,384 B，SHA-256 `42B62F50AFFC430BFF66DB6211DE56BA18C8D164AC30140C90FD3E4B2EF71467`，实跑exit0/stderr空，输出含实际tab/中/😀的三行 `Aster<TAB>中😀`、`8`、`True`。`X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`、旧标签与旧dist不动（未重打包，旧dist不含此切片）；xseed0.3.0 WIP留独立分支不发布。见 [ADR-0058](docs/decisions/0058-原生JSON字符串字面量解码与代理边界.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-原生JSON字符串字面量解码-2026-12-29.md)。**早期版本、可执行程序、没有数字证书的告知保留。**
**2026-12-28 · 原生通用 JSON 字符串序列化 `json.stringify(str) -> str`（ADR-0057；额外通用内建，不占 `astdio.xh` 导出）：** 默认自有 `native-x64` 直接编码字符串转义和两遍精确长度分配，生成/运行不调用 CPython/GCC/g++ 或宿主 JSON，不新增语言语法或 X 风化模型。返回带双引号的合法 JSON 字符串字面量：`"`→`\"`、`\`→`\\`、退格/制表/换行/换页/回车→`\b\t\n\f\r`，其余 U+0000..001F→小写 `\u00xx`；`/` 不转义，非 ASCII UTF-8（含中文、emoji、U+2028/U+2029）原样保留，不强制 ASCII。输出受产物内 32 MiB arena 边界约束，超限沿用 `XNAT01`、不截断。定向 `tests.test_native_json`13 + `test_dictionary` + `test_astdio_audit` 共35条通过；全量 **`Ran 476 tests in 169.250s / OK (skipped=1)`**（475过、1既有skip、0失败/错误），新示例 PE 14,848 B，SHA-256 `0E995C7D0C3EF188200A757CFCDCABCB9A988CCCC08B9D006D5EA1FBBBE7C08D`；审计 `docs/evidence/astdio-audit-json-stringify-2026-12-28.json` 38例、manifest一致、native_verified17、额外 `json.valid`/`json.stringify`，未实现仍五项。**边界：只做单个 `str` 的 JSON 字符串字面量序列化，不是对象/数组/数字/bool/null 的完整编码器，没有解析树/字段访问/数值转换/反序列化/格式化；未做全面恶意输入安全审计，不是完整 JSON 库、原始库完整、G4、Studio 独立化或自举。** `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`、旧标签与旧 dist 不动（未重打包）；xseed0.3.0 WIP 仍独立分支，不发布。见 [ADR-0057](docs/decisions/0057-原生JSON字符串序列化与转义边界.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-原生JSON字符串序列化-2026-12-28.md)。**早期版本、可执行程序、没有数字证书的告知保留。**
**2026-12-28 · 原生通用 JSON `json.valid(str) -> bool` 首片加固（ADR-0055/0056；额外通用内建，不改库导出）：** 默认自有 `native-x64` 直接生成 x86-64/PE 的 RFC 8259 **语法验证**代码，生成/运行不调用 CPython/GCC/g++且不读取宿主JSON；生成物不依赖CPython/CRT。`json.valid` 接收一个UTF-8 `str` 返回 `bool`；只接受 RFC 8259 语法，资源上限为数组/对象递归深度 **1024**（1023层包标量=True，1024层包标量=False；1024层空数组=True，1025层=False）。`\uXXXX` 仅检查四位十六进制语法，**不检查、不解码UTF-16代理配对**（单独的 `\uD800`/`\uDC00` 也属于语法合法；不提供Unicode语义）。**更正**：ADR-0055 早期文字曾声称验证代理配对，实测不支持，已在 ADR-0056 撤回。定向10条、3128条差分0不一致、472条全量471通过+1既有skip；新示例PE 14,336 B、SHA-256 `C8BB8BF116EEF430006CF8DB61CC3735DA44DA6728D3850966E50EB507DA2A7D`。仍是语法验证首片，没有解析树、字段/值访问、数字转换或范围检查、序列化、X风化模型；未做全面恶意输入安全审计，不是完整JSON库、非`astdio.xh`导出。当前UI字典27条、审计native_verified17/额外json.valid；旧dist不含本轮及其后的源码切片，未重打包。

**2026-12-28 · 逻辑运算 `&& || !` / `and or not` 与短路求值前瞻切片（ADR-0054；额外语言语法，不改库导出）：** 默认自有 `native-x64` 和显式 `cpp` 对照后端均实测 bool 逻辑运算：有头 C 风 `&&`/`||`/`!`，无头 Python 风 `and`/`or`/`not`，按模式隔离，混用/错模式报 `XV2030`；有头 `!` 为高优先级一元、`&&` 高于 `||`；无头 `not` 低于比较、`and` 高于 `or`。操作数/结果均为 `bool`（非 bool 报 `XV3207`/`XV3208`），左到右短路：跳过的右支不执行、不触发运行期错误、不消耗输入，但类型仍静态检查。新 `tests/test_logical_ops.py` 11 条、示例 `examples/x_v015_logical_ops.x`；全量 **`Ran 460 tests in 183.382s / OK (skipped=1)`**（459 通过 + 1 既有 skip、0 失败/错误；`.tmp/logical-full.log` SHA-256 `b84922401899f6622d3a3d3344af267433b3bf2d386b413f2dd83037a28284e9`）。默认 native 示例 PE 12,288 B SHA-256 `f753066bd66b3ba03ddfb338e57b387dc6093e5b11000ff2f35b0801f7be262a`，exit0/stderr 空、输出 `True\nTrue\nFalse\nTrue\n`。审计 `docs/evidence/astdio-audit-logical-2026-12-28.json` 34 用例、manifest 一致、native_verified 17、未实现仍 `andifs/afts/ifos/rootos/rtos`；逻辑运算是 `extra_definitions` 的语言级定义，不计入 `astdio.xh` 导出。**基础原始库仍不完整；本轮未重打包，旧 dist 不含此切片；xseed0.3.0 四份 WIP 保留未暂存；编译器种子/GUI 仍借 CPython/Tk；不称完全独立化/G4/自举。** 见 [ADR-0054](docs/decisions/0054-逻辑运算与短路求值前瞻切片.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-逻辑运算与短路求值前瞻切片-2026-12-28.md)。**早期版本、可执行程序、没有数字证书的告知保留。**

**2026-12-27 · `bool` 字面量与字符串显示切片（ADR-0052；额外通用能力，不改库导出）：** 默认自有 `native-x64` 和显式 `cpp` 均支持已确认的四种布尔字面量拼写 `true/True/false/False`；比较结果可存为 `bool` 并驱动条件/循环。`printif` 对直接 bool 字面量保留拼写、对计算值输出 `True`/`False`；`str(bool)` 额外带双引号；`str(str)` 返回带转义 `\`、`"`、LF、CR、TAB 的显示字符串。混写拼写仍 `XV3206`；`&&` 仍未实现。新 `tests/test_bool_and_str_display.py` 6 条；全量 **`Ran 447 tests in 194.122s / OK (skipped=1)`**（446 通过 + 1 既有 skip；日志 `.tmp/bool-str-full-final.log` SHA-256 `c853b12c5d52b7357f355b0d99519eb73343a4f35319dccf3a28d416c9670977`）。默认 native 真实示例 `examples/x_v015_bool_str_display.x` exit0、stderr空、九行输出；PE 12,288 B SHA-256 `4f90264deb2356e851641261fa0e3ec4bb83d3a4c8cb8e439de04064cf2dae1c`；审计 JSON 29 用例 manifest一致、native_verified 仍17、未实现仍 `andifs/afts/ifos/rootos/rtos`。**基础原始库仍不完整；本轮未重打包，旧 dist 不含此切片；xseed0.3.0 WIP保留未暂存。** 详见 [ADR-0052](docs/decisions/0052-bool字面量与字符串显示切片.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-bool与字符串显示切片-2026-12-27.md)。**后续路线（Aster m21760，ADR-0053）：基础原始库确认成功后直接导入通用 JSON，早期不做 X 风化；当前尚未实现 JSON。** **早期版本、可执行程序、没有数字证书的告知保留。**

**2026-12-27 · `^//` 固定根号 2 字面量（ADR-0051；额外通用定义，不改库导出数）：** 默认 `native-x64` 与显式 `cpp` 均支持无参数 `^//`：默认取 `float`/binary32，`floats(^//)` / `dabou(^//)` 保留 binary64；可赋值、参与同型算术/比较并显式转换。`printif(^//)` 输出 `1.41`；本版把 `int(float(^//) * float(1000000000.0))` 记为 `1414213504`，而 binary64 的 `int(floats(^//) * floats(1000000000.0))` 为 `1414213562`。它不是通用开方或按位运算符；`^ //`、`^//2`、`^//(2)` 仍拒绝。`astdio.xh` 导出 **native 实测仍 17 项**（`^//` 为额外通用定义，不是库导出）；剩余 `andifs/afts/ifos/rootos/rtos` 仍未实装，不能宣布完整原始库或全面三语言独立化。新增 `tests/test_sqrt2_literal.py` 7条、示例 `examples/x_v015_sqrt2.x`；全量测试与审计以随轮证据为准。软件/正式语法/兼容/IR 版本、旧标签与旧 `dist` 便携包不动；本轮未重打包。详见 [ADR-0051](docs/decisions/0051-固定根号2字面量前瞻切片.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1-根号2字面量前瞻切片-2026-12-27.md)。**早期版本、可执行程序、没有数字证书的告知保留。**

**2026-12-27 · 默认原生 list 初始异构前瞻切片（ADR-0050；原始库仍不完整）：** 默认 native-x64 直接生成 x64/PE，实测支持 []/异构字面量、非负与负索引、索引赋值、append、len、嵌套 .lst、别名共享观察、printif/str 显示；越界运行期错误 XNAT05 exit4。**边界：无切片、无所有权回收/释放、无环检测、无更多容器方法；自引用环可能泄漏，未做恶意输入安全审计。** astdio.xh 仍 partial：native 实测17项（新增 list），显式 cpp 16项不含 list 且明确拒绝；剩余 andifs/afts/ifos/rootos/rtos 5项，仍非完整原始库/完整 X-0.1.5，不称全部换血/G4/自举。软件/正式语法/兼容/IR 版本与旧标签不动，**本轮未重打包，旧 dist 快照不含 list**；xseed0.3.0 WIP 保留在本地 wip/paused-basic-library-20261222，不推不发布。新 tests/test_native_list.py 9条；最终 main 全量 Ran 434 tests in 297.177s / OK (skipped=1)（433通过+1既有skip、0失败；.tmp/native-list-main-full.log SHA-256 21abb9261f4d0ac02037ba1510b960eed28f68a62a7e4543234f533112ccc8a5）。真实 examples/x_v015_list_slice.x exit0、stderr空、六行输出；PE12800B SHA-256 d2b42b092de044feae65c9dff4fccf3c88e1ef5216c36abfef43f328d6204c29。审计 astdiod 实测 manifest一致/native_verified17/cpp_backend_only[]/not_implemented5；见 ADR-0050 与 docs/evidence/X-v0.1.1-M-0.1.1-原生list前瞻切片-2026-12-27.md。默认native生成/运行不借GCC/g++/CPython，种子/GUI仍借CPython/Tk；C/Python回退边界不变。**早期版本、可执行程序、没有数字证书的告知保留。**

**2026-12-22 · `for i in 最大值`、`break`、`continue` 的 X-0.1.5 前瞻切片（ADR-0049，最新；原始库仍不完整）：** 默认 `native-x64` 与显式 `cpp` 对照后端均接通一步长、闭区间 `0..max` 的 `for`：上界只求值一次，`max<0` 零次，绑定 `i` 为当前作用域可复用/可赋值的 `int`，正常步进沿用检查范围并触发 `XRT01`；体内改到 max 以上立即结束、改小仍在本轮末 +1。`break` 只退出最内层循环，`continue` 在 `for` 进下一轮/在 `while` 回条件；循环体可改写 `i`，**不保证所有程序终止**。新增 `tests/test_for_loop.py` 9 条；全量 **`Ran 429 tests in 144.306s / OK (skipped=1)`**（428 通过、1 既有 skip、0 失败/错误；`.tmp/for-full.log` SHA-256 `cbcd2844129a77a826bb8a71851ddf96b571e87d82932e2765e31a0a03bc185a`）。默认原生 CLI 真实 PE **10752 B**，SHA-256 `0b853c94d996e2eba77ca3f4b1b9d4742cfd9f3c0e37441db080d602dfedbd7d`，输出九行 `15,0,1,3,4,0,1,2,3`、exit0、stderr 空。`astdio.xh` 仍 `partial`，实测清单现为 **native 16 项**，`declared_only` 剩 `andifs/list/afts/ifos/rootos/rtos` 6 项。**仍非完整原始库/完整 X-0.1.5，不能立即全面三语言独立化；** 受支持原生 X 生成/执行不调用 GCC/g++/CPython，种子/GUI仍借CPython/Tk。软件/正式语法/兼容/IR 版本与旧标签不动；**本轮未重建便携包**，`dist` 仍是 ADR-0048 快照，尚不含本切片；`xseed0.3.0` WIP逐字保留、未暂存。详见 [ADR-0049](docs/decisions/0049-for循环0到最大值前瞻切片.md)、[证据](docs/evidence/X-v0.1.1-M-0.1.1-for循环0到最大值前瞻切片-2026-12-22.md) 与 [本轮审计JSON](docs/evidence/astdio-audit-for-2026-12-22.json)。**早期版本、可执行程序、没有数字证书的告知保留。**

**2026-12-22 · `len(str)` 按 Unicode 码点数计数与前瞻切片（ADR-0047，最新；原始库仍不完整）：** 默认 `native-x64` 与显式 `cpp` 均已接通 `len(str)`：返回 Unicode 码点数，空串为 0；代理项不成对、非 `str`、无参或 excess 参数分别给 `XV3217` / `XV3218`；`len(list)` 与列表本身尚未实现。组合字符 `e\u0301` 计 **2**、埃/emoji 等按码点而不按 UTF-8 字节或显示宽度。新增 `tests/test_str_len.py`、`examples/x_v015_len_str.x`、字典 READY `len`（22条）与补全词；`tests/test_dictionary.py`同步。真实默认原生 CLI PE **10752 B**，SHA-256 `f20ca9e016aacb64528cad264b180351cba8af8eb47872e34cc069708baefaa4`，输出 `0\n2\n3\n2\n3\n10\n` exit0。全量 **`Ran 420 tests in 165.246s / OK (skipped=1)`**（419过1既有skip、0失败；`.tmp/len-str-full.log` SHA-256 `3926a9b1af22548bacbe5ef1d7b611d17efb11d041fc9cb64758b0eae48e2a83`）。`tools/audit_astdio.py` exit0、manifest一致，native/cpp均实测仍为 **15项**，`len`为额外通用定义非库新增导出；`andifs/for/list/afts/ifos/rootos/rtos` 仍缺。**仍非完整原始库，不能立即全面三语言独立化，不称全部去宿主/G4/自举。** 版本仍 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`，旧标签/旧包不动；`xseed0.3.0` 四文件 WIP 保留未暂存。见 [ADR-0047](docs/decisions/0047-len-str按Unicode码点数前瞻切片.md)、[证据](docs/evidence/X-v0.1.1-M-0.1.1-len-str按Unicode码点数前瞻切片-2026-12-22.md)。**早期版本、可执行程序、没有数字证书的告知保留。**

**2026-12-22 21:04 · 当前便携包刷新与离线独立启动验证（ADR-0048；不改语言/软件版本）：** 重新从当前源码打 onedir 便携包并补随包借用 CPython/Tk/标准库，根目录改为干净的 `XStudio-v0.1.1-beta-Windows-x64/`，加入 README 与全量 SHA256SUMS。最终 [ZIP](dist/XStudio-v0.1.1-beta-Windows-x64.zip) **19,233,153 B**、SHA-256 `fe69cc46f1971daae6c2667e028a961bfecab475c3ad9e22cca8e9c8c92a06f7`；内层 `XStudio.exe` **2,646,061 B**、SHA-256 `8c56055a94e26aff1ecbb2c341c2fcc19fdc7c7f828fd40a15aa2ec49f864c69`。在仅系统 PATH、无 `PYTHONHOME/PYTHONPATH` 的解压副本环境：冻结worker exit0、`NativeBackend`直接用当前源码生成11,264 B PE并实跑9行输出（含 loint/floats），真实GUI响应且标题正确、stderr 0。全量 **`Ran 420 tests in 137.236s / OK (skipped=1)`**。**源码 `bin\XStudio.exe` 只是薄启动壳，仍需要开发机/PATH 的 Python/Tk；冻结便携包可带着借用的 CPython/Tk 独立启动，`xseed` 原生预览仅限控制流子集。** 默认 X 的受支持子集由自有 native 后端直接生成原生 PE，不调用 GCC/g++/CRT/CPython 生成或运行；编译器种子/GUI仍借用。这不是自有运行时/完整原始库/全部换血/G4/自举。未提交 `xseed0.3.0` WIP 原样保留。详见 [ADR-0048](docs/decisions/0048-刷新当前便携包并验证离线独立启动.md)、[证据](docs/evidence/X-v0.1.1-M-0.1.1-刷新便携包与离线独立启动-2026-12-22.md)。早期版本/可执行程序/没有数字证书告知保留。

**2026-12-22 · 默认原生接通 `float` / `floats` / `dabou`，同步 `astdio.xh`（ADR-0046，最新；原始库仍不完整）：** 默认 `native-x64` 现直接编码 x64/SSE 机器码并运行 `float`、`floats`、`dabou`，覆盖同型有界算术/负号、混合数值比较、显式转换（向零截断）、`str`/`printif` 两位小数输出、带类型参数/局部/返回值/递归 `dif`；闭区间 `±2**32`，溢出/除零/越界转换自有 `XRT04` exit4，保留已 flush 前缀。默认原生与显式 `cpp` 均已实测 **15 项**，`cpp_backend_only=[]`，`andifs/for/list/afts/ifos/rootos/rtos` 7 项仍未实装，`astdio.xh` 仍 `partial`。新增 `tests/test_native_float.py` 8 条；全量 **`Ran 415 tests in 164.720s / OK (skipped=1)`**（414 通过、1 既有 skip、0 失败/错误）；`tests/test_native_float.py` 与审计/字典/多语言/输入/后端定向通过。审计 JSON `manifest_check.passed=true`、native_verified 15、not_implemented 7。**仍不能宣布完整原始库属实或立即全面三语言独立化**；默认 X 生成不借宿主浮点库，编译器种子/GUI 仍借 CPython/Tk，显式 cpp 与 C/Python 回退保留，未提交 xseed0.3.0 WIP 保留。版本 `X v0.1.1 Beta`/`X-0.1.3`/`M-0.1.1`/`xcf-ir/0.2`、旧标签/旧包不动。详见 [ADR-0046](docs/decisions/0046-默认原生浮点与astdio可用性同步.md) 与 [本轮证据](docs/evidence/X-v0.1.1-M-0.1.1-默认原生浮点与astdio可用性同步-2026-12-22.md)。早期版本、可执行程序、没有数字证书的告知保留。

**2026-12-22 · `scunif`／`ifinput` 动态长行、严格 UTF-8 与 I/O 错误（ADR-0045，最新；原始库仍不完整）：** 默认 `native-x64` 的无参 `scunif()`／`ifinput()` 仍返回 `str`，沿用自有 x64 运行时和 Win32 读边界；本轮移除旧 **65534 字节行长上限**，初始 4096 字节缓冲填满后翻倍复制，默认原生实测 **1,000,000 数据字节**的一行完整返回且不吞下一行。LF 或 EOF 终止；CRLF 仅 LF 终止时去 CRLF，单独 LF 去 LF，EOF 尾 CR 保留，EOF 无数据与空行均返回 `""`。非空输入严格按 UTF-8 校验（含 NUL/合法多字节保留原字节）；非法 UTF-8 报 `XNAT04`/exit4，`ReadFile` 非 EOF 失败报 `XNAT03`/exit4，均不返回部分行。**仍有限制：** 行缓冲从产物内 **32 MiB native arena** 分配，放大耗尽时报 `XNAT01`/exit4、不截断，尚不是仅受整机可用内存限制的可回收通用分配器。默认原生实测仍 12 项：`printif/scunif/ifinput/str/dif/if/ifs/elif/else/while/int/loint`；`float/floats/dabou` 仅显式 cpp，`andifs/for/list/afts/ifos/rootos/rtos` 未实装。`tests/test_native_input.py` 5 条通过；全量 **407 条中 406 通过、1 既有 skip、0 失败/错误**；审计 manifest 一致、两输入 native/cpp 均通过。仍非完整原始库，不能宣布可立即全面三语言独立化。未提交 xseed 0.3.0 WIP 四文件保留未暂存；版本/标签不变；详见 [ADR-0045](docs/decisions/0045-scunif与ifinput完整行输入边界.md)、[证据](docs/evidence/X-v0.1.1-M-0.1.1-scunif与ifinput完整行输入-2026-12-22.md)。**早期版本、可执行程序、没有数字证书的告知保留。**

**2026-12-22 · `scunif`／`ifinput` 默认原生初始行输入（ADR-0044，历史；已被 ADR-0045 补缺）：** 默认 `native-x64` 无参读一行返回 `str`，自有 x64 运行时经 Win32 `GetStdHandle`/`ReadFile` 读取；默认原生实测 12 项、`float/floats/dabou` 仅显式 cpp、7 项未实装。当时仍是初始切片：65534 数据字节上限（`XNAT02`）、未做 UTF-8 校验/I/O 分类，未达到 §71；全量 406 条中 405 通过、1 既有 skip。旧证据保留为当时事实；后续修复见上条 ADR-0045。

**2026-12-22 · `loint` 默认原生接通与 `astdio.xh` 可用性同步（ADR-0043，当前有效口径）：** 承接 ADR-0042 的逐项审计，默认 `native-x64` 现已真实编译/运行通过 **10 项**：`printif/str/dif/if/ifs/elif/else/while/int/loint`。`loint` 闭区间 ±2^64，支持显式转换/检查算术/向零商余/比较/递归 `dif`/`str/printif/int`；值/文本缓冲用产物内 arena、不逐次回收，深递归可能报 `XNAT01`。仅显式 `cpp` 诊断后端可用的现为 `float/floats/dabou` 3 项（默认 native 诚实报 `XNAT9001`）；`scunif/ifinput/andifs/for/list/afts/ifos/rootos/rtos` 共 **9 项未实装**。`lib/astdio.xh` 的 `exports` 为 10 项、`cpp_backend_exports` 13 项、`declared_only` 9 项；它仍是实验性 JSON 描述符，不是完整/可独立链接的原生标准库。字典新增 READY `loint` 后共19条。新增 `tests/test_native_loint.py` 6 条并通过真实运行（含210个混合比较断言边界矩阵）；定向21+31条全过，审计JSON 26用例且 `manifest_check.passed=true`，全量 **402 条中 401 通过、1 条既有 skip、0 失败/错误**（`Ran 402 tests in 149.596s / OK (skipped=1)`，日志 `.tmp/loint-full.log` SHA-256 `d5a338657958ba106a75251e2e5b421eb37ca4d93269f25eca2aa315f1ecd070`）。版本仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`，旧标签不动、无新包/外部依赖/下载/付费 API。**`loint` 缺口已补，但基础完整原始库仍不属实/未完成，仍不能立即全面三语言独立化；** `xseed 0.3.0` 四文件未提交WIP原样保留。见 [ADR-0043](docs/decisions/0043-loint默认原生接通与astdio可用性同步.md)、[ADR-0042 审计](docs/decisions/0042-astdio.xh实装审计与默认原生可用性更正.md)、[本轮证据](docs/evidence/X-v0.1.1-M-0.1.1-loint默认原生与astdio同步-2026-12-22.md)（其9项/仅cpp含loint为初轮历史）。早期版本、可执行程序、没有数字证书的告知保持显著。

**2026-12-22 · X Studio 原生预览首片（ADR-0040，最新实验）：** 新增不经 CPython/Tk 启动的 Win32 原生预览 `seed/xstudio_native.c/.rc`：可打开/编辑/保存 UTF-8 `.x`、F5 用同目录独立 `xseed.exe` 编译并运行**当前缓冲**，供独立进程验收的 `--open/--output/--report/--auto-run` 也已接通。它仍是**构建期 C 种子界面**（Win32/UCRT 系统 DLL，约 70 KB，无 Python/Tk 导入），只调用 `xseed 0.2.0` 的有限整数/比较/分支/while/printif 子集；没有 `dif`/函数/字符串变量/浮点/loint/list/C或Python，无宿主回退。打包版 `dist\xstudio-native-preview-0.2.0-win64.zip`（75,626 B，SHA-256 `c46ee2e371014db0fc4ba9f187c1f2dde9b7f86f1ee5f43314d2f743105e578b`）隔离运行成功并留图。新专项 4/4，全量 **387 条中 386 通过、1 条既有 skip、0 失败/错误**。旧完整 Tk Studio 与既有包保留，**仍不是完整 X Studio 已完全独立化、完整语言/库/统一 ABI/G4/自举完成**；早期版本、可执行程序、没有数字证书告知不变。见 [ADR-0040](docs/decisions/0040-XStudio原生预览首片与独立Win32种子.md) 与 [本轮证据](docs/evidence/XStudio原生预览首片-2026-12-22.md)。

**2026-12-22 · 独立原生 `xseed` 0.2.0 有界控制流切片（ADR-0039，最新）：** 在 ADR-0038 的独立 C 种子上增加 `int` 关系比较、`true/false` 条件、`if…elif…else`、X 风 `ifs…ifs…else`、`while`、嵌套缩进块。`xseed` 仍自己读 X、检查、直接编码 x64、写 PE32+ 并只用 KERNEL32；编译 X 时不调用 Python/GCC/汇编器/链接器，生成 PE 不含 CPython/CRT。它仍是**单独的构建期 C 种子、尚未接入 X Studio**；无 `dif`/函数/递归、字符串变量、`loint`/浮点、`list`、输入/文件、C/Python 或原生 UI。专项 **13/13**，全量 **383 条中 382 通过、1 条既有 skip、0 失败/错误**；发布种子 `dist\xseed-0.2.0-flow-win64.exe` 71,399 B SHA-256 `9651f3e4e146110f0f0278d6baa6eaf1274a0c15200d3fd42aa4615c056616bc`，生成物不入 Git。**不是 Studio 已完全独立化、完整 X/G4 或自举完成**；早期版本/可执行程序/没有数字证书告知不变。见 [ADR-0039](docs/decisions/0039-xseed-0.2.0有界控制流切片.md) 与 [本轮证据](docs/evidence/xseed-0.2.0-独立原生控制流切片-2026-12-22.md)。

**2026-12-22 · Aster 报告的两处 X Studio 界面缺陷修复（ADR-0037，最新）：** 示例手风琴分组切换/关闭时，空 body `Frame` 现在一并退出 pack，不再累计空栏位；补全接受前先解析确定的起始索引，再删除前缀、插入补全词和设置光标，修复缩进后 `pri` 变成 ` printif   `、行中后缀漂移等异位填充。新增真实 Tk 回归 `tests/test_ui_reported_bugs.py` 3 条；全量 **370 条中 369 通过、1 条既有 skip、0 失败/错误**（`Ran 370 tests in 98.491s / OK (skipped=1)`，`.tmp/ui-reported-full.log` SHA-256 `b921e8cbfd5d72a4c0100bf35cba92462c551f9809c2646d55114029f68bfde7`）。只修这两处已复现缺陷，未改语言/版本/标签；完全独立化仍进行中，不能称已完全去宿主。见 [ADR-0037](docs/decisions/0037-XStudio示例菜单与补全异位修复.md) 与 [证据](docs/evidence/X-v0.1.1-M-0.1.1示例菜单与补全异位修复-2026-12-22.md)。

**2026-12-22 · 历史遗留缺陷审计与回归加固（ADR-0036，最新交付）：** 在原生 x64 后端与 C/Python 原生兼容首片之上，集中修复 **18 个可复现缺陷**并全部留下回归：原生数值/字符串槽清零与有效空串、拼接结尾 NUL、OOM 走诊断、栈 16 字节对齐；PE 导入描述符零终止与精确 IAT；BOM 行列、混合库列表分隔符、`ifs` 调试打印、布尔保留字、恒真 `while` 必返回识别；C 续行拒绝、Python `while-else`/重绑 `print` 拒绝及过深一元链诊断；超时保留已刷新输出并回收孙进程、阻塞管道；后台忙时另存为与关闭确认、worker 失败保留堆栈。全量 **367 条中 366 通过、1 既有 skip、0 失败/错误**；隔离冻结 X flow、原生兼容 C、原生兼容 Python 三项均实跑退出 0 并留图。最终便携 ZIP **19,181,587 B** SHA-256 `39c2ced081b1f88b22b63b4cc7d4363c5779b674e4d275b839eeb8278fe04cce`；EXE 2,627,118 B SHA-256 `a327c290ca8e6017ef3dca8423ef4aaf2f250d133287e2e03f9a9b390049e6cb`。版本仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`，旧标签不动。**这不是“全部历史 bug 已修”或完全去宿主声明**：已证实缺陷有限集修复，数值嫌疑未证实不计；编译器种子/GUI/Tk仍借CPython，随包标准库仍借，C/Python原生仅限域首片。见 [ADR-0036](docs/decisions/0036-历史遗留缺陷审计与回归加固.md) 与 [审计证据](docs/evidence/X-v0.1.1-M-0.1.1历史遗留缺陷审计与回归加固-2026-12-22.md)。下方旧包哈希均为历史。

**2026-12-21 · C 与 Python 原生兼容首片（ADR-0035，上一交付）：** 在默认 X 继续走自有 `native-x64` 后端之上，X Studio 新建/打开的 **C11 与 Python 限域子集**现已接入同一自有 `xcf-ir/0.2` 类型化 IR → 自有 x86-64 机器码 → Windows PE32+，native 成功不经 GCC/CPython 生成或运行。C 首片接 `#include <stdio.h>` 标记、`int main`、单字符串 `printf("...\n")`/`puts("...")`、`return 0`；Python 首片接顶层 `int`/`str` 变量、整数 `+ - *`/一元负号、字符串拼接、比较、`if/elif/else`、`while`、增广赋值与 `print(int/str)`，有界 `int` 运行期检查 ±2^32。子集外若语法合法，才显式回退借用 GCC/随包 CPython，界面/输出如实标“借用”；宿主缺失则只可编辑。**这不是完整 C11/Python，也不是完全脱离 Python**：解析/GUI 仍借 CPython/Tk 种子；未接通的 C 变量/表达式/控制流、Python def/class/import/list/float/for 等拒绝或走明确借用回退，无统一 ABI/自动互操作；不称 G4/自举。隔离冻结环境中无 GCC 的 C 模板、无 CPython 运行的 Python 循环模板均实测原生 exit0 并留图。新增原生兼容专项 10 条，全量 **349 条中 348 通过、1 既有 skip、0 失败/错误**（`Ran 349 tests in 102.094s / OK (skipped=1)`，日志 SHA-256 `0d682d5187a3e8a59c43a7c4c20986a8046d68c606953d5a4c585613f68d7b4b`）。最终便携 ZIP **19,205,427 B** SHA-256 `2c0bddf111158c0a909950c144de9f04dd1aca67eddaf01c89bcbec0bc8dbacf`；EXE 2,623,321 B SHA-256 `6006b4a90341b6d875618e006b97dc58bdb9a67b4182778d1086e1e6b0e0f0c9`。版本仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`，旧标签不动；见 [ADR-0035](docs/decisions/0035-原生兼容C与Python首片.md) 与 [本轮证据](docs/evidence/X-v0.1.1-M-0.1.1原生兼容C与Python首片-2026-12-21.md)。下方旧包哈希均为历史。

**2026-12-21 · 自研原生 x64 后端首片与默认编译器自研化（ADR-0034，上一交付）：** X 的默认 `check → xcf-ir/0.2 → build → run` 已切换为**自有 x86-64 机器码编码器与 PE32+ 写出器**，不再生成 C++、不调用 g++/GCC/MSVC/ld/as，产物不嵌入 CPython 解释器。默认 X 子集的 `int/str/布尔`、变量、分支/循环、`printif`、求和与值返回/递归 `dif`、原生 `uibox` 由自有机器码运行时直接经 Windows API 执行；界面显示“自有前端 → xcf-ir/0.2”和“原生 x64 后端 · 自有首片”。真实示例 hello/flow/sum/overflow 与 uibox 已测；冻结隔离包中 `XStudio.exe --auto-run --sample flow` 成功，证明默认 X 路径不借其他语言编译器。**仍只是首片**：`loint` 全局等未接通数值在 native 报 `XNAT9001` 并诚实拒绝、不偷偷回退；“X Studio 自身与 GUI 仍借 CPython/Tk”，C 仍借 GCC、Python 仍借随包 CPython，原生兼容 C/Python 文件编译在本轮之前尚未开始，不称完全脱离 Python 工具、完整 X、G4 或自举完成。旧 `--backend cpp` 保留显式诊断对照。全量 **339 条中 338 通过、1 条既有 skip、0 失败**（103.844s，日志 SHA-256 `4e1e04c00cc849d8a3be7093ce1f42c7ab0814837965ec5bcf074bd44240c70d`）。最终便携 ZIP **19,257,454 B** SHA-256 `eba56fb5c80191386cb84b5f6870634ed646893f02eedaffe46f06894d17f9bb`；EXE 2,605,140 B SHA-256 `b3b6a1452d615c3811d97b45923c2af80edc5f512d9d37e7a711349845d625be`。版本不变：`X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`，旧标签不动。见 [ADR-0034](docs/decisions/0034-原生x64后端首片与默认编译器自研化.md) 与 [本轮证据](docs/evidence/X-v0.1.1-M-0.1.1自研原生x64后端首片-2026-12-21.md)。下方旧哈希均为历史。

**2026-12-21 M-0.1.1 质量加固第二轮（ADR-0033，最终重建）：** X Studio 增加**多标签编辑**：每个标签独立保存文本、路径、语言、撤销／重做、dirty、查找、补全与后台作业归属，后台结果不会写到另一标签。修复查找继续输入误移光标、过期补全、保存／失败另存为／撤销的 dirty 状态、启动示例延时覆盖等状态问题；补全与查找行为仍有回归。编译器端把浮点转整数统一为**向零截断一次**（例如 `15.6 → 15`、`-2.6 → -2`，含真实运行期回归），深表达式／超长加法链给 `XV2014` 而非 Python traceback；借用 GCC／CPython／g++ 工具超时用进程树清理，避免遗留子孙进程。最终全量 **332 条中 331 通过、1 条既有 skip、0 失败／错误**（`Ran 332 tests in 101.564s / OK (skipped=1)`，日志 SHA-256 `ac0b1a33f12de38071941938f5620750ac1049fe9e566b745a03f3ceb10cc83a`）。最终重新打包的 `dist\XStudio-v0.1.1-beta-Windows-x64.zip` 为 19,176,004 B，SHA-256 `b06df76a952cb84dc1733abbe5120c67d09eeded23cef006276bcc60932df427`；`XStudio.exe` 2,573,779 B，SHA-256 `afa93b2afd4a13f02452745d2c55d2bd0ae52c6fed10a84a06ba031a1e18ddb5`。仍为早期 M-0.1.1，不改版本号／标签；下方 2026-12-20 夜间交付哈希已被本次最终重建替代，保留为历史记录。见 [ADR-0033](docs/decisions/0033-M-0.1.1质量加固第二轮与多标签编辑.md) 与 [最终证据](docs/evidence/X-v0.1.1-M-0.1.1质量加固第二轮-2026-12-21.md)。

**2026-12-20 本轮更新（ADR-0029，语法代 X-0.1.3，含同日 15:06 Aster 更正）：** `dif` 增强为固定 1–32 个 Python 风类型参数（`int`/`loint`/`float`/`floats`/`dabou`/`str`），支持局部变量、条件、`while`、调用与直接递归，值返回支持 `int`/`loint`/`float`/`floats`/`dabou`/`str`（`loint` 返回仍受范围检查）；`int`、`float`、`floats`、`dabou` 为闭区间 ±2^32，`loint` 为闭区间 ±2^64，均接入算术、转换和 `printif`。`if……elif……else` 的 `elif` 只接到 `if` 链；X 风多分支写作 `ifs……ifs……else`（重复 `ifs`，不是 `elif`），并支持 `if/else`、`if`、`ifs…else`。`lib/astdio.xh` 描述符、字典与 X Studio 模板同步标注，仍为 `X v0.1.1 Beta`，不改软件版本/IR/标签；详见 [本轮证据](docs/evidence/X-v0.1.1-X-0.1.3初始基本数值与dif增强-2026-12-20.md)。

**2026-12-20 15:31 宿主兼容依赖更新（ADR-0030）：** C 与 Python 仍为借用宿主、尚未内置。新增 `python -B -X utf8 -m xlang doctor [--json]` 与 X Studio 启动/运行前实时检查：本机已就绪为 GCC 16.2.0 与 CPython 3.14.2；缺少 C 编译器时仍可编写和保存 `.c`，但运行/编译明确拒绝并提示“仅可编写”，不会伪造成功或进入编译；工具恢复后重新检查即可使用。当前整机没有 CPython 时 X Studio 自身（借用 Tk/CPython）尚无法启动，内置运行时留待后续，不夸大降级范围。详见 [兼容依赖证据](docs/evidence/X-v0.1.1-宿主兼容依赖探测与仅编写降级-2026-12-20.md)。

**2026-12-20 15:45 自携运行时与兼容代 M-0.1.1（ADR-0031）：** 新增 Windows x64 便携包 `dist\XStudio-v0.1.1-beta-Windows-x64.zip`（生成物不入 Git），用 PyInstaller **onedir（不是 onefile）** 将 X Studio 与借用 CPython 3.14.2/Tk 一起交付；隔离环境中不依赖系统安装 Python，应用自身、X/C 和 Python 工作模式均可启动。打包后的同一个 `XStudio.exe` 增加内部 worker 入口，Python 模式运行/编译使用随包 CPython，不再调用外部 Python。软件仍 `X v0.1.1 Beta`、语法代 `X-0.1.3`、IR `xcf-ir/0.2`；仅 Aster 指定的**长期 Beta 兼容代更新为 `M-0.1.1`**。**借用边界不变：随包的 CPython/Tk 仍是借用宿主，不是 X 自有库；X 生成仍借本机 g++/GCC，C 仍借本机 GCC（包不带 GCC），缺失时仅可编写；C++ 未实践不保证；尚无跨语言 ABI/自动链接或自举完成。**早期版本、可执行程序、没有数字证书的告知继续显著保留；自携运行时不等于代码签名。

**2026-12-20 夜间质量加固与宣传片（ADR-0032）：** 修复编译器与编辑器一组可复现边界缺陷：程序/函数作用域统一、显式浮点精度保持、旧求和 `dif` 忽略返回注解、顶层前向调用、参数遮蔽函数名、超长整数/深嵌套崩溃、查找时误改光标、过期补全弹窗、Tab/Enter 替换选区、shebang被注释、注释撇号跨行污染、另存为不同扩展名未切换语言。便携包补齐**借用 CPython 标准库**：新增 `_internal/pylib`（771个标准库文件；另有30个扩展/伴随DLL）与 worker 搜索路径修正，冻结实测 `ctypes.wintypes`/`json.tool`/`sqlite3`、用户本地模块优先、`-c/-m` 与X Studio Python模式。最终全量 **324 条中 323 通过、1 条既有 skip、0 失败**（`Ran 324 tests in 89.103s / OK (skipped=1)`）。重新打包的 `dist\XStudio-v0.1.1-beta-Windows-x64.zip` 为 19,153,399 B，SHA-256 `59a8b383a13ae294ec9d0a739bb7e4a71647e2db2f662510663e7fc47c2c5f9d`；目录1750文件45,542,973 B。仍为早期 M-0.1.1，不重打标签；随包标准库仍属借用宿主，不是自有库/G4/自举完成。

**AsterAI × X Studio 早期预览宣传片：** `dist\AsterAI-x-XStudio-promo-2026-12-20.mp4`，1920×1080、30 fps、89.3秒（≤1分半）。无旁白；以真实 logo/真实 X Studio 运行截图、原创动效排版与原创程序化配乐，简述 AsterAI 火种/模型/记忆试验和 X Studio 三语言工作台；片尾显著保留早期版本、可执行程序、没有数字证书告知。见 [分镜全文](docs/promo/分镜文案-2026-12-20.md) 与 [ADR-0032](docs/decisions/0032-M-0.1.1质量加固与AsterAI-XStudio早期预览宣传片.md)。

- **早期版本：** 当前是 **X v0.1.1 Beta** 工程预览，功能与兼容性不完整，可能有缺陷或发生不兼容变更；不是稳定版、完整语言、安全审计背书，也不适合直接用于生产、关键或高安全场景。
- **可执行程序：** X Studio 的原生启动器和当前编译器生成的程序是 Windows PE 可执行文件（`.exe`）；执行前请自行评估风险，只从独立 X 仓库的正式渠道取得，并核对版本与哈希。
- **没有数字证书：** 项目没有 Authenticode 代码签名证书，无法证明“已验证发布者”。Windows SmartScreen、系统或防病毒软件可能提示未知发布者或安全警告。请勿为运行软件而关闭安全防护。
- 上述不足是公开告知，不因版本更新、图标显示正常或发布到 Git 托管而消失。

完整口径见 [重要告知与自举原始时代宣言](docs/releases/自举原始时代宣言-2026-12-19.md) 与 [ADR-0019](docs/decisions/0019-自举原始时代与发布告知.md)。

> **自举原始时代已开启。** Aster-ded（Aster）于 2026-12-19 宣告：“经过我们的共同合作努力现在起，X 语言（X Studio）正式进入自举原始时代。”这是 Aster 对发展阶段的正式命名与方向宣告，**不是自举已完成的技术验收**。当前仍借 Python / Tk 实现工具，借 g++ / C++ / CRT / UCRT / Win32 完成后端落地；标准库、自有后端换血与最终自举尚未完成。

## 当前版本：X v0.1.1 Beta · 语法代 X-0.1.3 / 兼容代 M-0.1.1

软件版本仍为 **X v0.1.1 Beta**，不重打旧版本/标签。当前实验语法代为 **X-0.1.3**，长期 Beta 兼容代更新为 **M-0.1.1**：在 X-0.1.2 三语言工作台、无背景头着色与自动补全之上，实装初代基本数值、完整条件族与增强 `dif`，并提供随包借用 CPython/Tk 的可启动便携版。**截至 2026-12-22：默认 X 生成已切到自有原生 x64/PE 后端（ADR-0034）；限域 C/Python 原生兼容仅到首片（ADR-0035）；独立 C 种子 `xseed` 已从有界整数/输出扩展到比较、分支与 `while` 控制流（ADR-0038/0039），并新增调用 xseed 的原生 Win32 预览界面首片（ADR-0040）。** 这不是完全独立化：旧完整 `xlang` 的编译器种子仍是 CPython，旧 X Studio 界面仍借 Tk，xseed 是 C 种子，新原生预览也只是 C 种子小界面且尚未替代旧工作台；完整标准库、整套语言与 G4 自举仍未完成。详见 [ADR-0029](docs/decisions/0029-X-0.1.3初始基本数值与dif增强.md)、[ADR-0040](docs/decisions/0040-XStudio原生预览首片与独立Win32种子.md)、[ADR-0039](docs/decisions/0039-xseed-0.2.0有界控制流切片.md)、[ADR-0038](docs/decisions/0038-独立原生xseed编译种子首片.md) 与 [ADR-0031](docs/decisions/0031-M-0.1.1自携CPython运行时与三语言便携工作台.md)。

| 项 | 当前值 |
|---|---|
| 发布标签 | `v0.1.1-beta`（旧 `v0.1.0-beta` 不动） |
| 编译器 / 渠道 / 显示名 | `0.1.1-beta` / `beta` / `X v0.1.1 Beta` |
| 语言核心标识 | `X v0.1.1` |
| IR 格式 | `xcf-ir/0.2`；`IRModule.language_version = "0.1.1"`，并带 `mode` |
| 语法代 / 兼容代 | `X-0.1.3` / `M-0.1.1`（执行代名；不是新 Beta 版本或新标签） |

### 模式规则

- **有头（X-0.1.3）**：任一物理行可带前导空格 / 制表符，出现 **X 头 `#xiflook<...>`**。`#include<...>` 不再作为 X 模式头、也不允许用于编译 X；X 源文件写 C 头报 `XV1010`，如写 C 请保存为 `.c`。
- **无头**：X 源文件没有 X 头；同样默认包含 `astdio.xh`。
- 旧 `#x headed` / `#x headless` 现在**只是普通注释，不再切换模式**；旧的无头拒绝分支 `XV2003` 已取消。
- **X 头参数：** `#xiflook<>` 留空默认包含 `astdio.xh`；其他 X 库文件必须明确填入 `.xh` 名（缺 `.xh`/未知形式报 `XV1011`，当前未装载的库报 `XV1013`）。当前只实验性装载 `lib/astdio.xh` 描述符；`asdrd.xh`、`asdrt.xh` 等仍未装载。
- **`astdio.xh` 的边界（最新实测）：** 它仍是 `partial` 实验描述符，不是完整标准库实现；当前 `exports` **17 项**已由默认 `native-x64` 实测通过：`printif/scunif/ifinput/str/dif/if/ifs/elif/else/while/int/loint/float/floats/dabou/for/list`。`cpp_backend_exports` 为其中除 `list` 外的 16 项，显式 cpp 对 list 明确拒绝。`declared_only` 仍为 `andifs/afts/ifos/rootos/rtos` 5 项；逻辑运算 `&&/||/!/and/or/not`、`len(str)`、`^//`、`json.valid` 等是额外定义（见审计 `extra_definitions`），其中 `json.valid` 是默认 native 已实测的通用 JSON 语法首片，`uibox` 仍是原型内建，都不是 astdio 导出。描述符装载不等于完成标准库，不能称基础原始库已经完整属实。
- X 头的 `<...>` 在 X-0.1.2 中用于基本库选择（实验中只识别默认 `astdio.xh`），不是 C 预处理 include；C 文件仍由借用 GCC 正常预处理。
- 两种模式共享同一个 parser、AST、语义检查、lowering 与类型化 IR；默认 `native-x64` 直接编码机器码/PE，`cpp` 仅显式对照；模式不会绕过检查或开启第二套语义。
- “无头已接线”指当前核心子集都可以无头编译运行；**不等于定义稿中所有无头设施均已实现**。`ifos`、`andifs`、`list`、`afts`、`rootos`/`rtos`、输入 / 文件、完整原生标准库仍待后续；`for i in 最大值`、最内层 `break`/`continue` 与 `scunif`/`ifinput`、`loint`、`float`/`floats`/`dabou`、通用 `len(str)` 已接通，但不等于完整循环/输入/数值/标准库。`dif` 的增强值返回体已支持显式 `ruturn`、1–32 个 Python 风类型参数、局部变量、条件、循环、已定义函数调用与直接递归，支持 `int`/`loint`/`float`/`floats`/`dabou`/`str` 返回。
- **X1-0.1.0 语法代 · 默认通用总则（2026-12-20 Aster 第一手）：** Aster 宣布“X1-0.1.0语法代成立”，并明确：除原始定义已声明仅有头模式才可用的函数等类，均视为通用函数。该规则是模式可用性的默认；未定语义、未实现项、版本与标签不变。原始定义明确“无头模式下此函数无效”的 `andifs` 保留为仅有头例外；`ifos` 原有“无头使用，有头待定新函数”的限定尚未被新总则明确改写，标待 Aster 确认，不自动归有头或通用。当前编译器两者都未实现，不因本总则新增语言功能。见 [ADR-0023](docs/decisions/0023-X1-0.1.0语法代默认通用函数与模式头高亮.md)。
- **X1-0.1.1 注释语法代（2026-12-20 Aster 任务）：** `##` 到行尾为推荐单行注释；`#……#` 为推荐多行块注释（可跨行，不嵌套）；单个 `#` 不再吞掉行尾，孤立或未闭合的 `#` 是词法诊断，字符串内的 `#` 不开始注释。模式头仍按独立规则识别。本次只改注释规则及编辑器/字典易用性，不改变 `0.1.1-beta` 版本字符串、IR 或标签。见 [ADR-0024](docs/decisions/0024-X1-0.1.1语法代注释与XStudio便利功能.md)。

### 当前实现表面

- 初代数值可用：有符号 `int`、`loint`、单精度风 `float`/`floats` 与 `dabou`；闭区间范围分别是 `int`/`float`/`floats`/`dabou` ±2^32、`loint` ±2^64。字面量/运算静态范围或运行期范围检查，除零/取模零报错；`str`、`str(数值)`、数值间显式转换、局部变量、算术、比较与 `printif` 均接通。浮点范围/舍入是当前实验实现，不等于完整 IEEE/已冻结浮点 ABI。
- 条件：`if 条件:`、`elif 条件:`、`else:` 属于 `if` 链；X 风多分支为 `ifs 条件:`、再次 `ifs 条件:`、`else:`（即 `ifs……ifs……else`），并支持 `if/else`、`if`、`ifs/else`；把 `elif` 接到 `ifs` 链报 `XV2021`。无括号条件与等价括号条件均可。`dif` 两种形式：旧的 `dif 名称(int/int……)：` / `名称=a+b+……` 固定求和体保留；增强值返回体为 `dif 名称(参数表)：`（可带 `-> 类型`）+ 缩进体，参数为 1–32 个 Python 风 `name: type`（类型含 `int`/`loint`/`float`/`floats`/`dabou`/`str`），支持局部变量、条件、`while`、调用已定义函数/直接递归；每条路径须 `ruturn`，返回类型遵循调用签名并进行边界检查；函数体内仍暂禁 `printif`/`uibox`。
- `printif` 追加 LF 并刷新；`ruturn` 是 X 的显式返回拼写，不是 C 的 `return`。
- DSH 临时原型内建 `uibox(标题,正文)` → Win32 `MessageBoxW`；**不是审定标准库函数**，不写入正式库定义冒充实现。
- **默认后端的实际边界（更新到 2026-12-27）：** 默认 `xlang build`/Studio 的 X 路径消费自有前端/`xcf-ir/0.2`，由自有 `NativeBackend` 直接生成 x64/PE，不再生成 C++ 或调用 g++/GCC/MSVC/ld/as/CPython。已实测 native 支持 `astdio.xh` 17项（含 `loint`、`float/floats/dabou`、`scunif/ifinput`、`for`/`break`/`continue`、`list`）及额外 `len(str)`、`^//`、`uibox`；仍有 `andifs/afts/ifos/rootos/rtos` 与 `true/false/&&` 等未实现，不支持项显式拒绝，不静默回退。`cpp` 只是显式诊断/对照后端。编译器种子 CPython、GUI 的 Tk、C/Python 子集外借用回退仍是借用边界；没有完全去宿主、代码证书或 G4 自举完成声明。`astdio.xh` 仍为 `partial`，描述符装载不等于完整标准库。本轮 `dist` 便携包未刷新，仍是 ADR-0048 快照。

### X Studio

`XStudio.pyw` / `xlang/gui.py` / 本机启动器 `bin\XStudio.exe`（源码在 `tools/`，二进制不入 Git，可按下文重建）。提供深色三栏工作台、多标签编辑（每标签独立撤销、保存、查找、补全与后台结果）、语法着色与行号、示例片段、新建 / 打开 / 保存 / 另存为、后台编译、输出与诊断、F5 编译运行、Ctrl+B 生成 EXE、F6 查看 IR、查找条、自动补全与三语言开关。顶栏显示“语法代 X-0.1.3 · 兼容代 M-0.1.1”。**旧完整 X Studio 的编译器种子与 GUI 仍借 CPython/Tk。另有一个原生预览首片 `dist\xstudio-native-preview-0.2.0-win64.zip`：它用不依赖 Python/Tk 的独立 Win32 C 种子窗口直接调用 xseed，当前只支持打开/编辑/保存/运行有界控制流 X 子集，不是完整工作台替代，更不代表 Studio 已完全独立化。**

- 工具栏**新建** / `Ctrl+N` 创建 `untitled.x` 有头模板（`#xiflook<>`）；另设 **新建 C**（`untitled.c`，C11 借用 GCC 模板）与 **新建 Python**（`untitled.py`，借用 CPython 模板）。保存/打开按扩展名 `.x`/`.c`/`.py` 切换语言，其余仍按 X 扩展名习惯处理。
- **三语言运行边界（2026-12-22 更新）：** X 默认走自有前端/IR→自有 native x64/PE；C/Python 先尝试限域自有 native 兼容首片，子集外才显式借用 GCC/随包 CPython 回退并明示归属，宿主缺失则仅可编写、不伪造产物；C++ 未实践兼容、不保证。借用回退路径的 Python“生成 EXE”实际为 `.pyc`，不是原生/独立打包。三语言共工作台不等于统一 ABI、自动互操作或 X 自举。
- **随包运行时（便携交付）：** `dist\XStudio-v0.1.1-beta-Windows-x64\XStudio.exe` 内置借用 CPython/Tk，应用与 Python 模式用同一个打包后的宿主 worker；隔离 PATH、无 `PYTHONHOME/PYTHONPATH` 实测 X/Python 成功，外部 GCC 可用时 C 也成功。它不是 onefile 单 EXE，也不是安装器、自有库或新后端；不需要系统 Python 的是这个便携包，源码工作树仍按开发环境运行。详见 [本轮证据](docs/evidence/X-v0.1.1-M-0.1.1自携运行时与三语言便携工作台-2026-12-20.md)。
- **自动补全（VSCode 式基础便利）：** `Ctrl+Space` 或输入 ASCII 标识符前缀弹出当前语言词表与本文档标识符；上下选择、`Enter`/`Tab` 接受、`Esc` 关闭。三语言候选隔离；C/Python 有相应关键字/常用内建着色。不是 LSP/语义级补全，不保证覆盖全部宿主库 API。
- 右栏底部命令栏输入 `/?` 或 `help` 打开可搜索的 **X 语言字典**（18 条：15 条 READY + 3 条仅登记未实现/路线）。`astdio.xh` 条目说明“X-0.1.3 默认库·描述符实验装载·不等于完整标准库”；`asdrd.xh`、`asdrt.xh` 仍是未装载的 REFERENCE。`holp` 是较早笔误，现已不接受。
- 示例按新规则更新：`hello`、`flow`、`window` 用 `#xiflook<>`（`hello` 用空头默认 astdio）；`sum`、`overflow` 与无文件片段无头。侧栏按首字母折叠分组，条目注明“带文件/无文件”；编辑器徽标显示“有头 · X头 #xiflook<>”或“无头 · 默认 astdio.xh”等。
- **编辑与索引便利：** Enter 延续缩进（行尾 `:` 再进一级四空格）；`Ctrl+/` 对当前行或选区多行切换 `##` 注释；示例侧栏按首字母分组开合并明确“带文件/无文件”，新 `无文件片段 · Hello` 可直接 F5 运行。字典空白搜索按首字母分组开合，输入搜索词时按相关度平铺并支持文件名/说明搜索；示例正文明确 `带文件（文件名）` 或 `无文件`。三个基本库条目是 `REFERENCE`，本版未加载，不能据此宣称标准库已实现。
- **文档内查找（2026-12-20 新增）：** 工具栏“查找 Ctrl+F”或 `Ctrl+F` 打开编辑器底栏；不区分大小写的字面量搜索（非正则），全部命中琥珀底高亮、当前命中选中并滚入视野。`Enter` 下一个、`Shift+Enter` 上一个、`Esc` 关闭；显示 `1 / N`/无匹配提示，有选区先搜所选，编辑或切换文件后重算，关闭清高亮。查找不改源码或编译结果。
- **模式头采用普通语法着色（2026-12-20 更新）：** X 的 `#xiflook<...>` 与 C 的预处理器头共用 `mode_header`：天空蓝 `#38bdf8`、Consolas 粗体、**无背景色**，不再以青绿底 chip 承托。C 的整条预处理器行与 X 的合法头同样显示；缩进后的合法头同样生效，注释/字符串内的文本不误标。只改呈现，不改变模式判定、语法或编译。
- 原生启动器嵌入七帧 X 图标并与 GUI 共用 Windows AppID `Aster.XStudio`；主窗与字典标题栏使用同一青绿白 X 图标。图标只是身份呈现，**不是代码签名**。

## 快速开始

环境：Windows x64；`xlang` 编译器种子/X Studio 仍需 Python 3.14.2 + Tk（便携包借随包 CPython/Tk），本机 MinGW-w64 g++ 16.2.0 仅在显式 `cpp` 对照或 X 借用路径使用；C/Python 子集外回退另需同目录 GCC/随包 CPython。X 的 `check` / `ir` / 默认 `build` 不调用 g++。`xseed` 是另一个独立实验种子（当前 0.2.0）：支持有界整数表达式、比较、分支与 `while`；构建它自己时借本机 GCC，用它编译并运行受支持 X 源时不调用 Python、GCC 或汇编器/链接器；用法见 [seed/README.md](seed/README.md)。

```powershell
cd D:\office\X
$py = 'D:\Dev\Python\python.exe'

# 版本与归属
& $py -B -X utf8 -m xlang version
# X v0.1.1; compiler 0.1.1-beta; xcf-ir/0.2; grammar X-0.1.3; compat M-0.1.1
& $py -B -X utf8 -m xlang info

# 有头 X 示例：#xiflook<>（不再允许在 X 里使用 C 头 #include）
& $py -B -X utf8 -m xlang check examples\x_v010_flow.x
& $py -B -X utf8 -m xlang build examples\x_v010_flow.x -o .tmp\flow.exe
& .\.tmp\flow.exe

# 无头示例：没有任何模式头
& $py -B -X utf8 -m xlang check examples\x_v010_sum.x
& $py -B -X utf8 -m xlang build examples\x_v010_sum.x -o .tmp\sum.exe
& .\.tmp\sum.exe

# 查看类型化 IR / 生成的 C++（纯前端）
& $py -B -X utf8 -m xlang ir examples\x_v010_sum.x -o .tmp\sum-ir.json
& $py -B -X utf8 -m xlang emit-cpp examples\x_v010_flow.x -o .tmp\flow.cpp

# X Studio 桌面工作台
& .\bin\XStudio.exe

# 原生预览首片（解压后，两个 exe 同目录；当前仅支持 xseed 0.2.0 子集）
# dist\xstudio-native-preview-0.2.0-win64\xstudio-native-preview.exe

# 专项与全量回归
& $py -B -X utf8 -m unittest tests.test_xlang -v
& $py -B -X utf8 -m unittest tests.test_xstudio -v
& $py -B -X utf8 -m unittest discover -s tests
```

v0.1.1 实测：`flow.x` 有头生成 499,884 B PE，stdout 为 `X v0.1.1 · even=6, odd=4` / `add=11` / `precedence=7`，exit 0；无头 `sum.x` 生成 497,314 B PE，stdout 为 `sum(1, 2, 3, 4) = 10` / `sum(-16, 16, 16) = 16`，exit 0。详细结果、哈希、失败修复与边界见 [v0.1.1 证据](docs/evidence/X-v0.1.1-beta有头无头双模式-2026-12-20.md) 与 [JSON](docs/evidence/X-v0.1.1-beta有头无头双模式-2026-12-20.json)。

重建本机原生启动器（`tools/xstudio.rc` 与图标资源在仓；生成的 EXE 不入 Git）：

```powershell
$bin = 'D:\Dev\C-MSYS\ucrt64\bin'
New-Item -ItemType Directory -Path .tmp -Force | Out-Null
& "$bin\windres.exe" -I tools -i tools\xstudio.rc -O coff -o .tmp\xstudio_icon.o
& "$bin\g++.exe" -std=c++20 -O2 -Wall -Wextra -pedantic -static -municode -mwindows `
  tools\xstudio_launcher.cpp .tmp\xstudio_icon.o -o .tmp\XStudio-new.exe
Copy-Item .tmp\XStudio-new.exe bin\XStudio.exe -Force
```

## 验证状态

- 2026-12-22 原生预览首片：新增 `tests/test_xstudio_native.py` 4 条真实 Win32/隔离子进程编辑保存运行回归，全过；全量 **387 条中 386 通过、1 条既有 skip、0 失败/错误**（`Ran 387 tests in 105.519s / OK (skipped=1)`，日志 SHA-256 `8b34373659a8159708e6ff734740b40e66a4dc338d3439e576a9c2eee21ec961`）。独立预览 exe 70,144 B（SHA-256 `f828cd0eb58734967d128d58685a691cf6744b8c6b31e626b205eb0ca1d728b0`），包内 xseed 71,399 B，ZIP 75,626 B（SHA-256 `c46ee2e371014db0fc4ba9f187c1f2dde9b7f86f1ee5f43314d2f743105e578b`）。最终包隔离运行自己示例：编译成功、编译链未调用 Python/GCC/汇编器/链接器、只导 KERNEL32，输出 `6\n9\neven-sum-ok\nodd-small\n` exit0；截图和失败修复见 [本轮证据](docs/evidence/XStudio原生预览首片-2026-12-22.md)。这只是原生界面首片，不是完整独立化。
- 2026-12-20 夜间质量加固与重新打包：新增 `tests/test_quality_regressions.py` 13 条、`tests/test_frozen_host.py` 增3条；全量 **324 条中 323 通过、1 条既有 skip、0 失败/错误**（`Ran 324 tests in 89.103s / OK (skipped=1)`，日志 SHA-256 `b079df67eecc572639173ba8b732a2a3919f570276f3552474f23ee1e0e2beaf`）。新便携ZIP 19,153,399 B，SHA-256 `59a8b383a13ae294ec9d0a739bb7e4a71647e2db2f662510663e7fc47c2c5f9d`；`XStudio.exe` 2,551,560 B，SHA-256 `8cc04128de496f39179d400aa6a964a12f0989982fab64468cbb07e52c610d7d`。冻结 worker 探针证明随包标准库可用。详见 [质量证据](docs/evidence/X-v0.1.1-M-0.1.1质量加固与宣传片-2026-12-20.md)。宣传片亦已生成，见 [分镜文案](docs/promo/分镜文案-2026-12-20.md)。
- 2026-12-20 `dif` 值返回（`ruturn`/局部变量/分支/直接递归）与 X Studio 查找条：新增 `test_xlang_dif` 8、`test_xstudio_find` 3；全量 **287 条中 286 通过、1 条既有符号链接权限 skip、0 失败/错误**（`Ran 287 tests in 63.053s / OK (skipped=1)`，日志 SHA-256 `65D1CA9CED209C78FA2F83E6C6A59B910D85A2BC118CB493CB5F6B77C3084D0F`）。真实 X Studio 运行递归示例输出 `sumto(5) = 15`/`fib(6) = 8`，查找 `ruturn` 命中6处，原生启动器自动运行退出0。未改版本/IR/标签。详见 [本轮证据](docs/evidence/X-v0.1.1-XStudio查找与dif值返回-2026-12-20.md) 与 [ADR-0027](docs/decisions/0027-XStudio查找与dif值返回扩展.md)。
- 2026-12-20 v0.1.1：`tests.test_xlang` 28、`tests.test_xstudio` 11、`tests.test_dictionary` 9、`tests.test_xstudio_icon` 4；全量 **249 条，248 通过、1 条既有符号链接权限 skip，0 FAIL / 0 ERROR**（`Ran 249 tests in 52.888s / OK (skipped=1)`，日志 SHA-256 `8a7091e08efa0b34be51adfa77bced9a87f4e7c7af2c4037f1e097b309722001`）。
- 2026-12-20 v0.1.1 发布后维护（默认通用总则登记 + 模式头高亮）：`tests.test_xlang` 30、`tests.test_xstudio` 12、`tests.test_dictionary` 9、`tests.test_xstudio_icon` 4；全量 **252 条，251 通过、1 条既有符号链接权限 skip，0 FAIL / 0 ERROR**（`Ran 252 tests in 53.388s / OK (skipped=1)`，日志 SHA-256 `e38f5849a535a74f7c3dc1e046452f16429222ef678d607c5cdb03b12e6a9aaa`）。真实 X Studio 有头 flow 显示亮青绿有效头并运行成功；新建模板有效头同样高亮。版本仍 `0.1.1-beta`、IR `xcf-ir/0.2`、旧 `v0.1.1-beta` 标签不移动。详见 [本轮证据](docs/evidence/X-v0.1.1-beta默认通用规则与模式头高亮-2026-12-20.md)。
- 2026-12-20 X1-0.1.1 注释语法代 + X Studio 便利 + 基本库字典：`tests.test_dictionary` 13、`tests.test_xstudio` 15、`tests.test_xlang` 30（本轮最终全量如下）；全量 **`Ran 262 tests in 51.757s / OK (skipped=1)`**（261 通过、1 既有 skip、0 fail/error；日志 SHA-256 `947a15ad125e6e79e57aa31af30cb98500893253bb313573544bf1a7e33ed34b`）。真实 `bin\XStudio.exe --auto-run` 与真实字典分组/搜索截图留证。版本仍 `0.1.1-beta`、IR `xcf-ir/0.2`、旧标签不移动。详见 [本轮证据](docs/evidence/X-v0.1.1-X1-0.1.1语法代与XStudio便利-2026-12-20.md)。
- 新增覆盖：UTF-8 BOM、C/X 头等价、双头/旧标记注释/无头/仅包含注释的判定、BOM 与词法诊断、`dif` 求和体、五样例头分布与徽标、全部字典 READY 示例过新前端、版本同步。
- 真实启动器 `bin\XStudio.exe --auto-run`（有头 flow）与 `--sample sum --auto-run`（无头 sum）均显示 `X Studio · X v0.1.1 Beta`，后台构建运行成功并正常退出。
- **后续已验收但此处历史保留：** ADR-0034 的自有 native x64 后端默认化、ADR-0035 的限域原生 C/Python 兼容、ADR-0036 的 18 项可复现缺陷回归、ADR-0037 的示例菜单/补全状态修复、ADR-0038 的独立 `xseed` 首片及 ADR-0039 的 `xseed` 0.2.0 控制流切片。最新专项/全量数字与哈希见各 ADR 对应证据；旧条目只代表当时基线，不表示当前仍是借用 g++ 默认编译。
- 复现排障：成套连续实启 Tk 时发现交叉线程回收会触发 `_tkinter.Tcl_Obj` / 主线程 Tk 资源错误并导致后续测试占位超时。修为主线程显式销毁 UI 资源、后台只交回纯数据与释放线程；早期临时延长等待已撤回。完整失败与最终结果见证据。

## 归属与尚未完成

**自有实验代码：**词法、模式识别、parser/AST、静态检查、lowering、类型化 IR、诊断、CLI、字典、X Studio 编排、默认 native x64 编码/PE 写出，以及单独的 C 种子 `seed/xseed.c`（仅在构建该种子时借 GCC/系统 UCRT）和原生预览界面 `seed/xstudio_native.c/.rc`（构建期同样借 GCC/UCRT，不是 X 自写 GUI）。
**借用 / 系统边界：**Python 3.14.2 与 Tkinter（旧完整 `xlang` 编译器种子与 GUI 运行时，便携包随包附带仍是借宿主）、C/Python native 子集外回退的 GCC/CPython、显式 `cpp` 对照后端的 g++/C++/CRT/UCRT，以及各原生程序使用的 Win32 OS API。`xseed` 编译后生成的 PE 只导入 KERNEL32；新预览窗口只导入系统 GUI/COM 对话框/UCRT DLL，启动和编译 X 时不调用 Python/Tk。这都不等于整个 X Studio 已独立化。

**未实现 / 边界：**`andifs/afts/ifos/rootos/rtos` 仍只有登记，完整原生 `astdio.xh` 标准库、让 X Studio 自身脱离 CPython/Tk 的完整独立编译器、自举验收、代码签名仍缺。默认 native 已覆盖 17 项导出及 bool、逻辑运算、`len(str)`、`^//`、`json.valid` 等当前已确认的前瞻切片；不支持语法明确诊断，不把额外通用定义算成导出。`uibox` 仍是原型内建；没有 G4，也不称“X Studio 完全独立化/库已完成”。**通用 JSON 已交付 `json.valid` 严格语法验证首片，但没有解析树/字段访问/数值转换/序列化，也未做 X 风化或恶意输入安全审计；不能称完整 JSON 库。** 基础原始库仍不完整，后续继续逐项实核补缺并保留借宿主边界。

## 文档与历史

- [开发策略 v0.4 及后续执行更新](docs/00-开发策略.md)
- [当前 v0.1.1 Beta 发布说明](docs/releases/X-v0.1.1-beta.md) · [CHANGELOG](CHANGELOG.md) · [ADR-0022](docs/decisions/0022-Xv0.1.1Beta双模式编码与版本更新.md) · [默认通用与高亮 ADR-0023](docs/decisions/0023-X1-0.1.0语法代默认通用函数与模式头高亮.md) · [X1-0.1.1 注释与便利 ADR-0024](docs/decisions/0024-X1-0.1.1语法代注释与XStudio便利功能.md)
- [定义填空录 v0.1-draft](docs/specs/X-定义填空录-v0.1.md) · [标准库与函数定义 v0.2-draft](docs/specs/X-标准库与函数定义-v0.2.md) · [内核编译库定义 v0.1-draft](docs/specs/X-内核编译库定义-v0.1.md)（Aster 第一手定义原稿不改、未冻结项不自动实现）
- [历史册](docs/history/历史册.md) · [存储账本](docs/STORAGE-LEDGER.md) · [并线协议](docs/01-并线协议.md)
- 历史版本：[v0.1.0-beta 发布说明](docs/releases/X-v0.1.0-beta.md) · [v0.1.0-beta GitHub/Gitee 发布回执](docs/evidence/X-v0.1.0-beta-GitHub-Gitee发布回执-2026-12-19.md)
- 独立公开镜像：[GitHub · Aster-CN/X-Studio](https://github.com/Aster-CN/X-Studio) · [Gitee · Aster-home/X-Studio](https://gitee.com/Aster-home/X-Studio)。推送、标签与远端核验以 [v0.1.1 证据](docs/evidence/X-v0.1.1-beta有头无头双模式-2026-12-20.md) 为准；绝不把 X 推入 AsterAI 仓库。

## 存储与目录边界

只写 `D:\office\X`（唯一历史例外为 Aster 明确授权安装的用户级图标和桌面快捷方式）；AsterAI 目录只读，原 Word 第一手增补不覆盖，不下载 LLVM / Android / 新依赖。D 盘可用始终 ≥ **100GiB（107,374,182,400 B）**，X 常态 ≤ **50GB（50,000,000,000 B）**，所有构建 / 发布 / 回执快照见 [存储账本](docs/STORAGE-LEDGER.md)。

```text
X/
├─ xlang/                 # 自有编译器核心与 X Studio（modes.py 为 v0.1.1 模式规则）
├─ XStudio.pyw            # UI 入口
├─ bin/XStudio.exe        # 本机构建的原生启动器（不入 Git，可重建）
├─ assets/                # X Studio 图标与预览
├─ examples/              # 有头 / 无头官方样例（文件名沿用 x_v010_*，内容版本 0.1.1）
├─ tests/                 # 编译器 / UI / 字典 / 图标与历史回归
├─ xcf/ xb*.py x.py       # 历史框架与实验，保留回归，不冒充当前主线
├─ docs/decisions/        # ADR-0001..0023
├─ docs/releases/         # 当前与历史发布说明、时代宣言
├─ docs/specs/ docs/evidence/ docs/history/
└─ tools/                 # 存储守卫、发布校验、UI 构建辅助
```

**下一步：**继续按 Aster 指示逐项核对并补齐剩余已定义但未实现的基础能力；只有基础原始库实测确认成功后才直接导入通用 JSON（早期不做 X 风化），再推进三语言协作及 X Studio 独立化。不自动猜写未定语义，不把规划写成已完成。
