# ADR-0068：纯 X 源 `dif` 组合库 `xalg.xh` 与显式依赖顺序

- 日期：2026-12-31
- 状态：默认原生与 X Studio 实测通过；发布回执见证据包
- 来源：Aster m26534 的实验方向——把已闭环的 `dif` 当工具，定义原生库、函数与关键字；先做可验证的最小纵向切片
- 署名：Aster-ded（Aster）为理论开发者／项目发起人；DSH Agent 为代码开发支持
- 版本：`X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2` 与旧标签不变

## 本切片做了什么

沿用 ADR-0067 的显式、仓库白名单 X 源函数库入口，新增第二个实验源库
`lib/xalg.xh`。它只使用 X 自身的 `dif`、局部变量、条件、`while` 和
`ruturn`，没有 C/Python 函数体、编译器内建或宿主导入。四个库函数是：

- `x_min(a:int, b:int) -> int`：返回较小者，相等时返回 `b`。
- `x_max(a:int, b:int) -> int`：返回较大者，相等时返回 `a`。
- `x_lcm(a:int, b:int) -> int`：任一参数为 0 返回 0；否则调用 `xdif.xh` 的
  `x_abs` 与 `x_gcd`，返回二者非空乘积的绝对值。结果必须是 `int` 范围内的
  可表示值；检查乘法溢出时按既有 X 运行期错误处理，不借宿主溢出定义 X。
- `x_power(base:int, exponent:int) -> int`：本实验约定负指数返回 0，指数 0 返回 1
  （包括底数 0），非负指数用 `while` 累乘，乘法沿用 `int` 有界检查。

这些是 DSH 为纵向切片编写的实验作者库，不是 Aster 命名或审定的原始库导出，
不加入 `astdio.xh`，不是新关键字、编译器内建、`.xc` 动态库或稳定 ABI。

## 显式组合与依赖顺序

调用方仍须自己写出两个名字，例如
`#xiflook<xdif.xh, xalg.xh>`。`xlang/basiclib.py` 登记
`SOURCE_LIBRARY_NAMES={"xdif.xh","xalg.xh"}` 与
`SOURCE_LIBRARY_DEPENDENCIES={"xdif.xh":(),"xalg.xh":("xdif.xh",)}`；
`ordered_source_libraries(names)` 仅对调用方已明确请求的名字做稳定拓扑排序，
不发现、不补入、不隐式加载依赖。`xlang/parser.py` 按这个顺序把源库函数前置到
同一 Parser／语义检查／IR，所以 header 中 `xalg.xh` 写在 `xdif.xh` 前面不再
决定注册顺序。若只写 `xalg.xh`，缺 `xdif.xh` 的函数仍是编译诊断 `XV3213`，
诊断位置指向 `xalg.xh` 的调用处；本切片没有包管理器、搜索路径或循环依赖的
用户级新诊断（现有两库依赖为无环条目）。

## 为何这样选

已有 `xdif.xh` 只验证了“X 写函数”的首片，本切片继续验证“一个 X 写库调用另一个
X 写库”，且算法是整数最小／最大／最小公倍数／幂，可逐项用简单输入算出预期。
所有内部调用都是普通 `dif`，默认 NativeBackend 从同一类型化 IR 直接编码
x86-64/PE，没有新增后端机制或宿主函数。`x_power` 的负指数返回 0 是为保持最小
整数切片而明说的实验语义，不冒充数学库或正式标准算法库。

## 验收与边界

- `tests/test_dif_source_library_composition.py` 4 条：xalg 注册及结构；mock 禁止
  `subprocess.Popen` 时仍原生编译并跨库调用；header 逆序不影响依赖注册；缺
  xdif 时诊断 XV3213 且 span 指向 xalg。与既有 `xdif` 7 条一起定向 11/11 通过。
- `examples/xalg_native_library.x`：八行输出为 `-7\n3\n12\n42\n0\n1024\n1\n-8\n`
  （23 字节，exit 0、stderr 空）；覆盖 min/max、正负与零的 lcm、幂的 0 次、
  负指数和负底数。默认 native PE 18,432 字节。真实 X Studio 输出面板显示
  `x_min(-7,3)` 等八条原生运行结果；截图见证据包。
- 首轮全量套件出现一条**既有 Alt+C 测试的调度时序不稳定**：全量高负载时新建
  进程在 0.25 秒等待内尚未输出，取消后的部分输出为空；不是 xalg 回归。把
  `tests/test_studio_cancel.py` 的固定等待延长到 1 秒并加注释后，取消/组合定向
  连跑三轮均通过，再复跑全量。不把第一次失败抹去，证据包保留日志和说明。
- 这是更多实验性源库的开始，仍不是完整第一代原始库、通用模块系统、动态链接、
  编译器自举、G4 或完全独立化的 X Studio。编译器种子/GUI仍借 CPython/Tk；
  受支持 X 的成功路径默认 native-x64 不调用宿主编译或执行工具。C/Python 的
  原有借用边界不变。旧 `dist` 未重打包，xseed0.3.0 WIP 未并入。
