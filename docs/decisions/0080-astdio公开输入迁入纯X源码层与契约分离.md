# ADR-0080：`astdio.xh` 公开输入入口迁入纯 X 源码层，契约独立为 JSON

- 日期：2027-01-01
- 来源：Aster m29385：“很好，现在先把astdio.xh独立，随后可以开始IDE独立了。”
- 性质：基础库独立的首个真实垂直片；修改库装载、源码解析、语义与两输入的生成映射，不改语言语法、后端种类、版本或标签

## 决定

1. **源码与机器可读契约定点分离。** `lib/astdio.contract.json` 保留基本库角色、`exports`、`cpp_backend_exports`、`declared_only` 等机器可读契约（`kind`、`partial` 状态与 17/16/5 清单不变）；`lib/astdio.xh` 现在是可解析的纯 X 源码，只含说明注释和公开零参 `dif scunif() -> str` / `dif ifinput() -> str`，各自 `ruturn __astdio_readline_raw()`。`BasicLibrary.path` 指向独立 JSON 契约，供审计和库发现继续读取。
2. **默认库不预塞函数体，按调用按需装入。** 空 X 头仍默认包含 astdio 契约；`Parser` 默认解析普通程序时，等真正加载的源库确定后，才按当前源码里出现的公开输入调用名选择 `scunif`、`ifinput` 或两者，保持声明顺序放入 IR 的 `functions`。没有调用的程序不携带包装体；空 X 头默认、显式 `#xiflook<astdio.xh>`、与 xdif/xalg/xlkf 混用都走同一规则；包装自身的新增依赖不重复递归加载 astdio。`astdio.xh` 不加入显式 `SOURCE_LIBRARY_NAMES`，不参与 `xlkf.xh` 聚合，不改 C/Python 兼容。
3. **公开输入走普通 X 函数调用，仅私有行输入边界留给编译器。** `xlang/sema.py` 移除对公开 scunif/ifinput 的直接内建特判，保留预留名/实参个数检查；两个公开包装是真正由 astdio AST 形成的 `IRFunction`，体内唯一调用 `__astdio_readline_raw()`。该内部符号只接受来自已校验 `lib/astdio.xh` 的零参 `str` 调用；用户源码直接写它报 `XV3213`，普通用户零参 `dif` 仍报 `XV3108`，用户重定义 scunif/ifinput 仍报 `XV3102`。默认 native 将该内部边界降到自有运行时 `rt_read_line`，显式 cpp 降到原有 `xrt_input_line()`；两者不读取其他语言的库实现，亦不因本片而成为自有标准库。
4. **语言字典同步说明混合现状。** `astdio.xh` 条目标题改为“基本库源码层与契约（实验性）”，说明公开两项已是纯 X 包装、契约独立文件、17 项默认原生实测不变，同时明确 printif、类型、控制流、str 等仍由编译器/后端承载，另五项未实现。字典仍为 41 READY + 3 REFERENCE，不把源码层首片说成完整原始库或完全独立。

## 边界与归属

- 本片让**两个公开输入函数**的代码从编译器内建特判迁到 X 源库，且编译器/后端不再按公开名直接生成输入；它没有把 `printif`、控制流、类型系统或其他 15 项编译器承载能力迁入纯 X，因此 `astdio.xh` 仍是源码与宿主承载混合的 `partial` 首片，不能宣布标准库完整独立、全部去宿主、G4 或自举完成。
- 默认 X 的原生生成/运行仍由自有 `native-x64` 机器码/PE 后端承担，不借 GCC/g++/CPython 生成或运行受支持子集；低层行输入边界是 X 运行时对 Win32 的调用，不是由 CPython/GCC 实现的 X 函数。编译器种子与 Tk 界面仍借 CPython/Tk；C/Python 兼容边界和显式 cpp 对照保持，借宿主标注不撤销。
- 版本保持 `X v0.1.1 Beta` / 语法代 `X-0.1.3` / 兼容代 `M-0.1.1` / `xcf-ir/0.2`；旧标签、旧 `dist`、xseed WIP 均不动，不重打包、不安装依赖。

## 实测摘要

- 新 `tests/test_astdio_source_independent.py` 5 条全过：契约/源码分离且 X 源只有两个零参 `dif`；按需装载与混用顺序；包装体内调用私有边界且用户不可调用；公开名不可重定义；mock 宿主代码生成时两个包装由 native-x64 真实编译运行，输入 `hello\n世界\n` 得 `A:hello\nB:世界\n`、stderr 空、exit0。
- 新 `examples/astdio_source_input.x` 默认 CLI native-x64 构建 16,384 B，实跑 exit0、stderr 空、stdout 原始字节 `A:hello\nB:世界\n`；PE SHA-256 `9a1817a79de3a2baec18f6043008c7d359b2ff3423e7321e310eea8955580d3c`。
- 定向 81 条通过（68.119s），字典/多语言 33 条通过（8.359s），全量 **574 条中 573 通过、1 条既有符号链接权限测试跳过、0 失败/错误**（215.081s）。`tools/audit_astdio.py` manifest 一致，native_verified 仍 17、cpp_backend_only/frontend_only 空、未实现仍五名；实际 Tk 字典截图显示更新后的混合首片与 41 READY + 3 REFERENCE。
- 详细日志哈希、存储快照与发布回执以 [本片证据](../evidence/X-v0.1.1-M-0.1.1-astdio源码层与契约分离首片-2027-01-01.md) 及同名 JSON 为准。

## 后续

Aster 要求的随后 IDE 独立尚未开始；下一步仍需沿真实依赖逐项评估，不把本片说成该后续目标已实现。
