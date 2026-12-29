# ADR-0067：用 `dif` 编写的原生源函数库首片 `xdif.xh`

- 日期：2026-12-29
- 状态：实验首片已实现，默认原生后端与真实 X Studio 实跑通过；发布回执见证据包
- 署名：Aster-ded（Aster）为理论开发者／项目发起人；DSH Agent 为代码开发支持
- 版本：不改 `X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2`，旧标签、旧 `dist` 与
  `xseed 0.3.0` WIP 不动

## 依据与目的

Aster 2026-12-29 m26534 指示实验使用已闭环的 `dif` 定义原生库、函数与关键字，
必要时可借 C/Python 辅助独立化但须明示。本轮选择最小且完全属于 X 的一步：不新增
关键字，不借宿主，只把现有 `dif` 的普通值函数写成 X 源文件，由同一个自有前端
解析、检查、降到 `xcf-ir/0.2`，再由默认 `NativeBackend` 直接编码 x64/PE。

这验证“库可以由 X 写成并原生编译”，不是动态库格式、完整模块系统、通用包管理、
标准库自举或完全独立 X Studio。

## 首片内容

`lib/xdif.xh` 是普通 UTF-8 文本，只能贡献 `dif` 定义。四个函数均用 X 编写：

- `x_abs(n: int) -> int`：利用闭区间 `±2^32` 的现有整数语义，负则取反，否则返回 `n`。
- `x_gcd(a: int, b: int) -> int`：先取输入绝对值，再以既有 `%` 做欧几里得算法；
  `x_gcd(0,0)=0`，不新增输入验证。
- `x_repeat(text: str, count: int) -> str`：用既有字符串拼接重复文本；
  `count<=0` 返回 `""`；大次数仍受产物 arena 等现行资源边界约束。
- `x_clamp(value: int, low: int, high: int) -> int`：小于下界返回下界，大于上界返回上界；
  不替调用者检查不合理的上下界次序。

使用方必须显式写 `#xiflook<xdif.xh>`，默认 `astdio.xh` 仍自动随附，不会自动加载
`xdif.xh`。函数不是编译器内建，也不是 `astdio.xh` 新导出；不设置该 X 头时调用
未知函数仍报 `XV3213`。

## 实现与边界

- `xlang/basiclib.py` 增加 `SOURCE_LIBRARY_NAMES={"xdif.xh"}`、
  `SOURCE_LIBRARY_MAX_BYTES=2 MiB` 与 `read_source_library`：仅允许
  `D:\office\X\lib\` 内白名单名字、UTF-8（可带 BOM），没有通用搜索路径、下载、
  动态装载或第三方安装。`resolve_libraries` 对源库走此加载器，对描述符继续走
  `load_library`。
- `xlang/parser.py` 在普通程序解析完成后，对显式请求的源库由同一 `Parser` 解析，
  把其函数定义前置于主程序。首片只接收 `dif` 定义；库内有顶层可执行语句、嵌套模式头
  或旧变参求和体时明确报 `XV1014`，不静默忽略。
- `xlang/sema.py` 记录函数来源文件：导入的函数属于不同源文件，在调用方顶层可用；
  同一源文件“顶层使用必须在定义之前”的规则仍保留。同名重复仍按既有重载/冲突规则
  报错，不做静默覆盖；首片不扩重载规则，也不新增模块命名空间、动态库 ABI 或链接器。
- 解析/语义给出来源路径；后端仍只消费普通 `IRFunction`。受支持例子在默认 native
  路径不产生 C++、不调用 g++/GCC/CPython、不依赖 CRT/CPython；源库本身是 X 文本，
  不是伪造的 `.xc/.xd` 二进制。
- 编译器种子与 Tk GUI 仍借 CPython/Tk，显式 cpp 对照/C/Python 兼容回退与其他既有
  借用边界不变。本轮没有可宣称的 C/Python 协作新接口、完整原始库、统一 ABI、G4
  或完全独立 X Studio。

## 验收

- 新 `tests/test_dif_source_library.py` 7 条全过：显式白名单；文件只含 `dif`；
  真实 native 构建/运行；`mock` 将 `subprocess.Popen` 设为抛错仍能构建；
  无头不隐式可用；同源顶层前向调用仍拒绝；重复名 `XV3103`；非法库语句/嵌套头
  `XV1014`。定向 `Ran 7 tests in 0.506s / OK`。
- `examples/xdif_native_library.x` 经 CLI 真编译：native-x64 console PE17,408 B，
  SHA-256 `08a75a2feaa74d020c2eb72a84adeb9b0200dd2b12abe308c6751f75fd91a556`；
  exit0、stderr 0 B、stdout 17 B 十六进制 `390a360a360a6162616261620a3130300a`
  （显示为 `9`、`6`、`6`、`ababab`、`100` 五行），stdout SHA-256
  `d1572429d444718e8a0cbd1d4d5c5dc9df391120e5bb2bbbab57bc3c71481a68`。
- 真实 Tk `XStudio` 打开同示例并 F5；输出面板显示“自有原生后端”“未调用 g++、
gcc 或 Python 宿主编译 X”“已生成原生 PE 17,408 bytes”“运行成功”以及同五行输出，
  耗时约0.47 s。截图 `docs/evidence/assets/XStudio-xdif原生函数库-2026-12-29.png`，
  1400×900、257,398 B、SHA-256
  `f925c9295d60ac18e32df40fa69ade8ca0e15fe400448ab3dc385b0a8c8da45c`。
- 最终全量 `Ran 527 tests in 227.201s / OK (skipped=1)`：526通过＋1既有skip、
  0失败/错误；日志 `.tmp/xdif-source-library-full.log`、156,026 B、SHA-256
  `b34b2f4e749d22f30542851ccaf1323c340bb144d7c43b19a900e57688cff351`。

## 边界与后续

这只是单个自带白名单源库，不是开放第三方库系统；不保证恶意或资源耗尽源码安全，
不提供新关键字、命名空间、模块缓存/单独编译、动态装载、ABI 或包发布格式。
`astdio.xh` 清单与导出仍为原实测17项；没有被重新冒充完整原始库。
后续可沿“用 X 写更多真实工具函数，再让编译器自身的非借宿主部分逐步用它们”
继续，但须逐片审查资源、安全、契约和证据，不从本首片直接跳到自举结论。
早期版本、可执行程序、没有数字证书的告知继续保留。
