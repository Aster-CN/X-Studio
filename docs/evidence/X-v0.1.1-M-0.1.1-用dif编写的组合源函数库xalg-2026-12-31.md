# X v0.1.1 Beta · 用 `dif` 编写的组合源函数库 `xalg.xh`：验收证据

- 日期：2026-12-31
- 切片：纯 X `dif` 源库 `xalg.xh` 调用 `xdif.xh`，默认 native-x64 与 X Studio
- 决策：[ADR-0068](../decisions/0068-纯X源dif组合库xalg与显式依赖排序.md)
- 版本不变：`X v0.1.1 Beta`／语法代 `X-0.1.3`／兼容代 `M-0.1.1`／`xcf-ir/0.2`
- 结论：**实验性组合源库切片已通过定向、全量、真实原生与真实 X Studio 验收。**
  不是新关键字、不是 `astdio.xh` 导出、不是 `.xc` 动态库或 ABI、不是完整原始库。

## 1. 实现范围

- 新增 `lib/xalg.xh`（纯 X `dif`）：`x_min`、`x_max`、`x_lcm`、`x_power`。
  `x_lcm` 调用 `xdif.xh` 的 `x_abs` 与 `x_gcd`；`x_power` 用 `while` 累乘。
  负指数返回 0、指数 0 返回 1，是明确写出的实验算法约定；有界 `int` 乘法溢出
  仍走 X 运行期检查，不借宿主溢出行为。
- 修改 `xlang/basiclib.py`：第二源库进入显式白名单，并登记源库间依赖；新
  `ordered_source_libraries()` 只重排调用方已经显式请求的库，不自动补依赖。
- 修改 `xlang/parser.py`：按依赖顺序前置源库，用同一 Parser 与语义检查；
  `xalg.xh` 的 header 写在前面也能使用 `xdif.xh`。缺 `xdif.xh` 仍诊断为
  `XV3213`。没有新增 Parser 语法、AST 节点、IR 指令、关键字或内建函数。
- 新增 `examples/xalg_native_library.x`、`tests/test_dif_source_library_composition.py`；
  另将既有 `tests/test_studio_cancel.py` 的固定等待 0.25→1.0 秒，用于消除全量
  高负载下新建进程尚未被调度产生的时序误报，语义和断言未弱化。

## 2. 定向回归与发现过程

命令（工作目录 `D:\office\X`）：

```powershell
D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_dif_source_library_composition tests.test_dif_source_library -v
```

首跑 11 条中两处失败/错误已留档、已修：

1. header `#xiflook<xalg.xh, xdif.xh>` 反向顺序：处理 `xalg.xh` 时 `x_abs` 占位符
   尚未注册，误报 `XV3213 x_abs(...) 尚不可调用`。加入仅针对显式请求名字的
   依赖拓扑排序后通过，没有自动加载。
2. “缺少 xdif”测试把 `str(DiagnosticError)` 当作带 span 的文案，实际只含 message；
   改为断言结构化 `diagnostic.span.source.endswith("xalg.xh")` 与 message 含 x_abs，
   未放宽诊断断言。

修后 4 条组合测试 + 7 条既有 xdif 测试：**11/11 OK（1.269s）**。最终合并取消测试
的定向日志 `.tmp/xalg-targeted.log`：`Ran 15 tests in 3.615s / OK`，SHA-256
`6F4DAB4EC960612E73C2B27997C6C01040635389BA395507D9209A2A5AC709EA`。
为排查全量唯一失败，取消/组合合并定向曾连续跑三轮，三轮均 `Ran 15 tests / OK`。

## 3. 真实原生编译运行

```powershell
D:\Dev\Python\python.exe -B -X utf8 -m xlang build examples\xalg_native_library.x -o .tmp\xalg_native_library.exe
```

实际输出：`BUILT D:\office\X\.tmp\xalg_native_library.exe (18432 bytes, backend=native-x64, console)`。
用 Python `subprocess` 直接启动该原生 PE，结果保存在 `.tmp/xalg-native-run.json`：

- returncode `0`、stderr `0` 字节；
- stdout `23` 字节：`-7\n3\n12\n42\n0\n1024\n1\n-8\n`；
- stdout SHA-256：`6a4c457c70401847bd579933b18f64d0f21fb56dfb79da2615a5956065de5931`；
- PE 18,432 字节 SHA-256：`30b7b73c5704576d2d031c0871af2c8afa96ebc69a33e878632ef43856fcca49`。

八项依次覆盖：`x_min(-7,3)=-7`、`x_max(-7,3)=3`、`x_lcm(4,6)=12`、
`x_lcm(-21,6)=42`、`x_lcm(0,9)=0`、`x_power(2,10)=1024`、
`x_power(5,0)=1`、`x_power(-2,3)=-8`。

## 4. 真实 X Studio

使用真实 Tk `XStudio` 窗口，载入官方示例后经默认原生动作运行；不是只测后端。
`.tmp/xalg-native-studio.json` 记录 tab=`xalg_native_library.x`、状态“✓ 运行成功”，
输出面板显示 `8 条顶层语句`、原生 PE 18,432 bytes、未调用 g++/GCC/Python 宿主编译 X、
运行上述八行、退出码 0（约 0.20s）。截图归档
`docs/evidence/assets/XStudio-xalg原生组合函数库-2026-12-31.png`，1400×900、
291,599 字节、SHA-256 `65a5122728fdc15574821a9b7a2422e4bb5c2a03823b9f7a2187d0fdd2b12adc`。

## 5. 全量回归、失败留档与磁盘

- 首轮全量 `.tmp/xalg-full.log`：`Ran 531 tests in 269.068s`，1 failure、1 skipped。
  唯一失败为既有 `test_studio_cancel...test_real_native_infinite_loop...` 第 138 行：
  全量负载下 0.25 秒内新建原生程序尚未输出 `1`，取消后的部分输出为空。日志保留，
  SHA-256 `51A2D90D4C07D3D90844E00FFD1DCFCC74FCD27AC66DFDD633C3DC22E7FE7439`。
  此为测试等待时序脆弱，不是 xalg 编译/运行回归；不删除失败日志、不将其改写成通过。
- 延长等待到 1 秒后，组合/取消定向连续三轮各 15 条全通过；最终全量
  `.tmp/xalg-full-final.log`：**`Ran 531 tests in 254.767s / OK (skipped=1)`**，
  530 通过 + 1 个既有符号链接权限 skip，0 failure/error；日志 157,534 B，SHA-256
  `7329e75a75cf353c1e462a55f2f3be742baf01bc632e834354519627ea890218`。
- 文档写后 `xdisk --json`（2026-12-31T21:41:46+08:00）：X used 1,344,891,119 B、D free 155,474,411,520 B、headroom 48,100,229,120 B；ok/floor/baseline=true，warnings=[]。较写前变化含六份现势文档、ADR/证据/截图与临时日志，不能当外部下载量；未超 X 50GB 基线或 D 100GiB 硬底线。
- 写文档前 `xdisk --json`（2026-12-31T21:28:20+08:00）：X used 1,344,203,777 B、
  D free 155,475,116,032 B、headroom 48,100,933,632 B；quota 50,000,000,000 B、
  floor 107,374,182,400 B；ok/floor/baseline=true，warnings=[]。未下载、未安装
  第三方包、未做付费云端调用、未改系统/其他项目、未长期后台驻留。测试缓存清理与
  文档增量另由证据 JSON 的存储字段记录，不把文件大小差当精确净增。

## 6. 借宿主与能力边界

- **默认原生：** 本示例的 X 词法/语法/静态检查/IR/机器码/PE 均由自有代码链完成，
  生成与运行没有调用 GCC/g++/CPython，未链接 C 运行时或嵌入解释器；仅是当前
  受支持语言子集和 Windows x86-64。
- **仍是借用：** X Studio 种子与 GUI 仍借 CPython/Tk（以及随包宿主标准库）；
  默认原生成功路径不调用它们生成/执行 X，但不等于 X Studio 整程序已去掉宿主。
  C/Python 兼容的显式借用回退规则不变；本切片未新增其协作 ABI/FFI。
- `xalg.xh` 是实验源库，不是稳定标准库/第三方包/动态链接。依赖顺序功能只处理
  白名单中的显式请求，不提供包发现、版本解析、循环依赖诊断或跨语言互操作。
  `astdio.xh` 17 个现有导出、5 个延期名称和额外通用内建的清单不变。
- 版本/标签/旧 `dist` 未更新，未重打包；xseed0.3.0 WIP 保留独立分支不混入 main。
  仍须显著告知：**这是早期版本；X Studio 与生成程序是可执行程序；我们没有数字证书。**
  不称完整原始库、全后端一致、G4、自举或完全独立 X Studio。

## 7. 发布回执

功能提交 `517af934c1272a2c8be1aa9a15377cf2d861b0fc`（`feat(xlang): add pure-X dif composition library xalg`），父 `11a5102b12cd8ae4e5d3f40ee1d9f15ae624faa1`。已于 2026-12-31 推送 Gitee 与 GitHub `main`：Gitee `git push gitee HEAD:main` 成功，`git ls-remote gitee refs/heads/main` 回读 `517af934c1272a2c8be1aa9a15377cf2d861b0fc`；GitHub 用既有 `.tmp/github_api_push_json_decode.py` 经授权的 push API 写入并回读 `github_main=517af934c1272a2c8be1aa9a15377cf2d861b0fc`，父提交一致。

推送后 `xdisk --json`（2026-12-31T21:44:28+08:00）：X used 1,345,640,659 B、D free 155,473,625,088 B、headroom 48,099,442,688 B，ok/floor_ok/baseline_ok=true、warnings=[]。旧版本/标签、旧 `dist` 和 xseed0.3 WIP 未动，未重打包；无新下载、依赖、付费云或后台驻留。回执提交另记于账本/历史；本切片完成，但更广目标仍待继续。


回执提交 `de5a51938c04b88f19135692eee087942e119970`（`docs: record xalg feature release receipt`，父 `517af934c1272a2c8be1aa9a15377cf2d861b0fc`）已推 Gitee 与 GitHub main；Gitee ls-remote 与 GitHub 授权接口回读 `de5a51938c04b88f19135692eee087942e119970`，父为功能提交。回执提交后的 `xdisk --json`（2026-12-31T21:45:50+08:00）：X used 1,345,916,613 B、D free 155,473,334,272 B、headroom 48,099,151,872 B，ok/floor/baseline=true、warnings=[]。收据文件自身哈希不能再写进自身所在提交；最后仅更新本证据/账本/历史中的回执 SHA 与最终存储，不会再生成新的功能或产品变更。

- 收到功能推送回执后 `.tmp/xalg-postpush-xdisk.json`（2026-12-31T21:44:28+08:00）：X used 1345640659 B、D free 155473625088 B、headroom 48099442688 B，ok/floor/baseline=true。

- 回执提交推送后 `.tmp/xalg-postreceipt-xdisk.json`（2026-12-31T21:45:50+08:00）：X used 1345916613 B、D free 155473334272 B、headroom 48099151872 B，ok/floor/baseline=true。
