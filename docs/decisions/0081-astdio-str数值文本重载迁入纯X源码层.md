# ADR-0081：`astdio.xh` 继续独立——六个数值/文本 `str` 重载迁入纯 X 源码层

- 日期：2027-01-01
- 来源：Aster m29746：“继续独立astdio，随后可以开始IDE独立了。请更新当前开发策略版本为0.1.4同时保留旧版本……保持当前版本，直到开发完全结束”
- 性质：基础库独立的第二垂直片；修改源码库、机器契约与语义装载，不改语言语法、后端、版本或旧标签

## 决定

1. **六个 `str` 重载进入纯 X 源码。** `lib/astdio.xh` 新增 `dif str(v: T) -> str`，`T` 为 `int`、`loint`、`float`、`floats`、`double`、`str`；每个函数体只有 `ruturn __astdio_str_value(v)`。它们是可解析的 `DifFunction`，不是旧式求和体、宿主 C/Python 函数或动态库 ABI。
2. **按调用名按需装入，内部边界保留在编译器/后端。** `Parser` 在程序或已选源库实际调用 `str` 时按名从已验证源码装入六个重载，不携带无关输入包装。`xlang/sema.py` 允许受信任 astdio 源码定义保留名 `str`，仅放行受信任源码调用内部 `__astdio_str_value`；该内部名进入保留名单，用户直接调用报 `XV3213`，用户重定义 `str` 或内部名报 `XV3102`，内部调用实参数错报 `XV3210`。内部边界落回原有类型化 IR 节点（整数/浮点数值、字符串转义），默认 native 与显式 cpp 的生成逻辑未改。
3. **只迁完整重载，不把 `str` 整体标成全源码。** `str(bool)`、`str(list)`、`str(any)` 继续走编译器现有节点：bool 字面量拼写/动态显示、list 表示及显式 cpp 不能携带 list 参数；它们不冒充新源码重载。`lib/astdio.contract.json` 的 `exports` 仍 17、`cpp_backend_exports` 16、`declared_only` 5、`source_backed_exports` 仍仅 `scunif`/`ifinput`；新增 `source_backed_overloads.str` 六项和 `compiler_retained_str_overloads` 三项，声明 `str` 仅部分源化。
4. **实测與字典同步。** 五条新专项覆盖源码形状、类型化 IR 降级（非原始 IRCall）、native 与显式 cpp 六重载真实输出（mock 断言默认 native 不调用宿主代码生成）、bool/any/list 旧语义保留、私有边界访问和重定义拒绝。X Studio 字典更新 `astdio.xh` 与总览说明、标签页与语法，条数仍 44 = 41 READY + 3 REFERENCE。真实界面搜索显示新标签与新说明。

## 边界与归属

- 本片仅将六个数值/文本 `str` 重载的公开壳层迁入 X 源码；真正格式化/转义的内部边界仍由自有编译器/后端生成，且 bool/list/any 及 `printif`、类型、控制流、`dif` 等仍未迁出。`astdio.xh` 仍是源码与编译器承载混合的 `partial` 实验库；不是完整原始库独立、全部换血、G4、自举、X Studio/IDE 已独立。
- 默认 X 成功路径仍为自有 native-x64 直接编码/写 PE，不调用 GCC/g++/CPython 生成或运行；编译器种子/Tk 界面与随包标准库仍借 CPython/Tk，显式 cpp 是可选对照。无可执行文件重新打包，不下载/安装第三方包、不付费云调用。
- 版本仍 `X v0.1.1 Beta` / 语法代 `X-0.1.3` / 兼容代 `M-0.1.1` / `xcf-ir/0.2`；旧标签、旧 `dist` 与 xseed 0.3.0 WIP 不动。开发策略更新到 v0.1.4 并保留旧版本另行落档，不等于软件版本提升。
- 早期版本、可执行程序、没有数字证书的显著告知保留。

## 实测摘要

- 新 `tests/test_astdio_str_wrappers.py` 5 条通过；最终专项日志 10 条与后续定向 24 条通过，字典/多语言 56 条通过，最终全量 **579 条中 578 通过、1 条既有跳过、0 失败/错误**（278.894s）。官方 `examples/astdio_str_wrappers.x` 默认 native 构建 PE 16,896 B，八行输出为 `-42`、`4294967297`、`3.75`、`-1.25`、`2.67`、`"A\"B"`、`"true"`、`[1, "a"]`，exit0；真实 X Studio 成功运行。
- `tools/audit_astdio.py` exit0：manifest 一致、native_verified 17、declared_only 5 未实装；契约仍 `partial`，不把新增元数据当实现完成。
- 失败留档：实现期间初始定向 47 条中 4 error + 1 fail，系旧测试仍期待 `str` 的整型转换直接由编译器处理；已按源码边界更新测试期望，最终通过。首轮字典同步后 3 条旧 tagline 断言失败，更新过时标签后通过。未用回退实现或放宽产品断言掩盖失败。
- 详细日志哈希、真实截图、存储及发布回执以 [本片证据](../evidence/X-v0.1.1-M-0.1.1-astdio-str重载迁源码层-2027-01-01.md) 及同名 JSON 为准。

## 后续

`str(bool/list/any)`、`printif`、类型、控制流、`dif` 及已登记未实现项仍需逐项处理；X Studio/IDE 完全独立在库独立之后，当前未开始、未声称完成。

## 发布回执

- 功能提交 `17ff67024d2368555a96e203f5ebe7ce7e082f67`（父 `622d0f536adfdd9deb74eb78daac7494f75b74f6`）已推 Gitee/GitHub `main`，两端回读同 SHA；推送后 X used 1,467,740,223 B、D free 155,394,416,640 B、headroom 48,020,234,240 B，floor/baseline OK、warnings=[]。回执只改文档/证据/账本，不改代码、旧标签、旧 dist 或 xseed WIP。
