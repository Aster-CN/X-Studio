# astdio.xh 独立的第二垂直片：六个数值/文本 str 重载迁入纯 X 源码

- 日期：2027-01-01（Asia/Shanghai）
- 决定：ADR-0081
- 来源：Aster m29746“继续独立astdio，随后可以开始IDE独立了。请更新当前开发策略版本为0.1.4同时保留旧版本……保持当前版本，直到开发完全结束”
- 软件：`X v0.1.1 Beta` / `0.1.1-beta`；语法代 `X-0.1.3`；兼容代 `M-0.1.1`；IR `xcf-ir/0.2`
- 状态：实现、原生/显式 cpp 实测、审计、字典与账号外证据完成；发布回执见文末或同名 JSON。质量等级仍是早期 Beta，版本/旧标签/旧 dist/xseed WIP 不动。

## 目标、范围与归属

在 ADR-0080 已迁出 `scunif()`/`ifinput()` 两个纯 X 包装、保留机器契约的基础上，本片把 `str` 的六个数值/文本重载迁入 `lib/astdio.xh`：

| 重载 | 纯 X 源码体 | 归属 |
|---|---|---|
| `str(v: int) -> str` | `ruturn __astdio_str_value(v)` | 公开壳在 X 源库，类型化转换仍由自有编译器/后端生成 |
| `str(v: loint) -> str` | 同上 | 同上 |
| `str(v: float) -> str` | 同上 | 同上 |
| `str(v: floats) -> str` | 同上 | 同上 |
| `str(v: double) -> str` | 同上 | 同上 |
| `str(v: str) -> str` | 同上 | 同上 |
| `str(bool)` / `str(any)` / `str(list)` | 不写进源库 | 仍为编译器承载，既有字面量拼写/动态显示/list 表示保持不变 |

本片改了三个实现面：`lib/astdio.xh` 新增六个普通 `DifFunction`；`xlang/sema.py` 让受信任的 astdio 源码保留名 `str`、私有符号 `__astdio_str_value` 仅受信任源码可调用并落到既有类型化 `IRIntToStr`/`IRNumberToStr`/`IRStrQuote` 等节点；`lib/astdio.contract.json` 和 `xlang/dictionary.py` 同步部分源化的现势。**未修改 native/cpp 生成逻辑，未改语言语法、IR 格式、后端选择、运行时、C/Python 兼容或版本。**

边界：六个公开壳层在 X 源码，不等于底层格式化/转义已用 X 重写；`str(bool/list/any)` 等仍编译器承载，`printif`、类型、控制流、`dif` 和五个 declared-only 项仍未迁出。默认 X 的成功路径仍是自有 native-x64 直接写 PE，不调用 GCC/g++/或 CPython 生成/运行该子集；编译器种子与 Tk 界面仍借 CPython/Tk，显式 cpp 仍是对照后端且自身借 g++。**不能说完整原始库独立、全部换血、G4、自举完成、Studio/IDE 独立。**

## 实现约定

1. astdio 的 `str` 源码重载是六参数类型各一个的普通 `dif`，按 `dif` 重载解析选择；调用名 `str` 进入需求集合时按名装入全部六个源码重载，不装无关输入包装；无 `str` 调用不携带。
2. `__astdio_str_value` 仅在受信任 astdio 源码体内允许；用户调用 `__astdio_str_value(1)` 为 `XV3213`，用户定义 `dif str(...)` 或 `dif __astdio_str_value(...)` 为保留名/内建名冲突 `XV3102`；边界只允许 1 个参数，错误参数数目为 `XV3210`；非法类型仍走 `XV3211`。
3. `str(bool/list/any)` 保持原编译器节点/显示语义；默认 native 成功构建、运行，显式 cpp 能构建本轮六种公开重载的对照结果，不因此声称 cpp 支持 list 参数。内部边界落到已有类型化节点而不是隐藏宿主调用。
4. 契约保留 `experimental-basic-library-descriptor`/`partial`、17 exports、16 cpp_backend_exports、5 declared_only 与 `source_backed_exports=["scunif","ifinput"]`；新增 `source_backed_overloads.str=[int,loint,float,floats,double,str]`、`compiler_retained_str_overloads=[bool,any,list]`，并改写 implementation_note 明示 `str` 仅部分重载源化，不能整体列入 fully source-backed exports。
5. X Studio 字典的 `astdio.xh` 标签/摘要/语法/notes 与总览 notes 同步，不改变条目总数（44 = 41 READY + 3 REFERENCE）或任何可点击示例验证。真实 Tk 截图见下。

## 验证证据

| 验证 | 结果 | 原始日志/资产与 SHA-256 |
|---|---|---|
| 初轮聚焦 | **47 条中 4 error + 1 fail**，失败断言仍期待 `str` 是旧直接内建路径；未放宽产品逻辑 | `.tmp/astdio-str-focused.log`，SHA-256 `A5640428C8DF8C2C21AE4D1CEBDD8C2785ECDF729AE8468F50097CF37D2ED809` |
| 新专项首轮 | 10 条 OK（1.894s；包含新增包装测试与相关转换测试） | `.tmp/astdio-str-new-tests.log`，SHA-256 `97B6F4D12EE33ED917E65110FDB721BD1DAC070B3A7DAAFFC7264D9D7B82738E` |
| 聚焦修正后 | 24 条 OK（9.206s） | `.tmp/astdio-str-focused-final.log`，SHA-256 `2416E87352596138B8927EE16C71DF907A15F0648478EDCA56A41F26EC146440` |
| 字典相关 | 56 条 OK（14.443s） | `.tmp/astdio-str-dictionary-tests.log`，SHA-256 `E27152D2404E45642742EA8E9D4B496924D67F5A4112F13B6D654D99F6D4B55F` |
| 最终全量 | **Ran 579 tests in 278.894s / OK (skipped=1)** = 578 pass + 1 既有 skip，0 fail/error | `.tmp/astdio-str-final-full.log`，SHA-256 `BBAB7027B4F55266BD6BEBFD42DF29D08AAEE06AB538766DF59A901BCEFBC53C` |
| v0.1.3 审计 | `tools/audit_astdio.py --workdir .testtmp\astdio-str-audit --json .tmp\astdio-str-audit.json` exit0；manifest passed/mismatches=[]；native_verified 17；declared_only 5 未实装 | `.tmp/astdio-str-audit.json`，SHA-256 `9AEF85FE0A2E206A3A4F383282E9781E8AC00164CB8679646C578ACDF2FA4408` |
| 官方示例 | `examples/astdio_str_wrappers.x` 默认 CLI native-x64 构建成功，PE 16,896 B，执行 exit0；stderr 空；stdout 八行 `-42 / 4294967297 / 3.75 / -1.25 / 2.67 / "A\"B" / "true" / [1, "a"]` | `.tmp/astdio_str_wrappers.exe` SHA-256 `437bd5ca7e9f3b209ce11a2efb22664eac801d57d23057df51df00e233796b57`；stdout `.tmp/astdio-str-example.stdout.txt` SHA-256 `8e418fd901c98bd6ffe547970e9692da33ff2ddb16b7627b0b57db738e0aeb49` |
| 真实 X Studio | 官方示例打开、编译、运行成功；标签 `astdio_str_wrappers.x`，输出八行、退出码0；界面真截图已归档 | `docs/evidence/assets/astdio-str-studio.png` SHA-256 `15efe7076395b7e7c6db6b8fd82a009766c90f2e288f1583f00d286f2861a61f`（1400×900，归一化） |
| 字典真图 | 搜索 `astdio.xh` 显示 44条=41 READY+3边界；标题/标签“输入2项+数值/文本str 6重载为纯X包装…”与新 summary/old boundaries显示 | `docs/evidence/assets/astdio-str-dictionary.png` SHA-256 `364a4a9126f0c6f2464bf0e5b6dff2447900543ba89e1f3711194a27f3de95e5`（1400×900，归一化） |

首轮错误是预期迁移后的测试基准过期，不是新包装运行失败：四个 error 涉及旧 `str` 直接 IRCall/IRIntToStr 断言，另一个 fail 是 astdio 源码函数计数从二变八的旧断言；按新的来源和结果更新测试、没有删除/跳过测试、没有改回旧内建来骗过失败。随后 24/56/579 全过；首次字典文本同步后另有 3 个旧 tagline 断言失败，已更新到实际新 tagline，最终 56 与全量 579 通过。全部失败与修正已在 ADR/历史册留档。

## 存储、版本与发布

- 存储：写前 `.tmp/astdio-str-prefinal-xdisk.json` X used **1,444,272,711 B**、D free 155,418,050,560 B、headroom 48,043,868,160 B；写文档后 `.tmp/astdio-str-postdoc-xdisk.json`（20:27:45）X used **1,466,361,357 B**、D free 155,395,842,048 B、headroom 48,021,659,648 B；功能推送后 `.tmp/astdio-str-postpush-xdisk.json`（20:33:23）X used **1,467,740,223 B**、D free **155,394,416,640 B**、headroom **48,020,234,240 B**。quota 50,000,000,000 B / floor 107,374,182,400 B；三次快照 ok/floor_ok/baseline_ok=true、warnings=[]。详见 `docs/STORAGE-LEDGER.md`。
- 版本保持 X v0.1.1 Beta、语法代 X-0.1.3、兼容代 M-0.1.1、IR xcf-ir/0.2；不移动旧标签、不重打新版、不重打包旧 dist，xseed WIP 留在原分支。开发策略文档版本更新到 v0.1.4 仅文档版本，**软件仍保持当前版本直到开发完全结束**（Aster m29746）。
- 无新下载、安装、第三方包、付费云、新网络依赖。只在 `D:\office\X` 写代码/测试/文档/evidence。早期版本、Windows PE 可执行程序、没有数字证书的告知继续显著保留。

## 发布回执

- 回执提交 `4da5fb468f0039b830f692e85e402c9b8a1fffac` 已推 Gitee/GitHub `main`，两端回读同 SHA。收尾快照 `.tmp/astdio-str-postreceipt-xdisk.json`（2027-01-01T20:38:13+08:00）：X used **1,468,110,043 B**、D free **155,394,019,328 B**、headroom **48,019,836,928 B**，ok/floor_ok/baseline_ok=true、warnings=[]。收尾只改文档/证据/账本，不改代码、旧标签、旧 dist 或 xseed WIP；不重打包。
- 功能提交 `17ff67024d2368555a96e203f5ebe7ce7e082f67`（父 `622d0f536adfdd9deb74eb78daac7494f75b74f6`）已推 Gitee/GitHub `main`，两端回读同 SHA；Gitee `622d0f5..17ff670 main -> main`，GitHub 以 Git Data API 精确复建同 tree/commit 并快进。推送日志 `.tmp/astdio-str-push-gitee.log` SHA-256 `1CCB72F9B5F7F1BDAEE321AC7E3F887AFCFE0D1ABB2F5DDEA05F245EF1E3EE42`，`.tmp/astdio-str-push-github.log` SHA-256 `AFC4D03E1999F2180CBBB7DE7D5A21A5ADA639C04E4EB678221E283F67D8992E`。回执只改文档/证据/账本，不改代码、旧标签、旧 dist 或 xseed WIP；不重打包。

## 后续切片

后续按公开名称/重载逐项迁出 `printif`、类型、控制流、`dif` 等编译器承载部分；再议其余声明项与 IDE 独立。此片只封闭六个数值/文本重载的源码壳层，不是整个 astdio 的完成，也不是 IDE 独立开始/完成。
