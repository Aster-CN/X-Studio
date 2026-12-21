# X v0.1.1 Beta / M-0.1.1 · 自研原生 x64 后端首片验收

日期：2026-12-21（+08:00）；授权：Aster 本轮专项 ¥5，要求优先 X Studio 不借助其他语言原生编译 X，再继续原生兼容 C/Python。第一署名：Aster-ded（Aster）；开发支持：DSH Agent。决定见 [ADR-0034](../decisions/0034-原生x64后端首片与默认编译器自研化.md)。

> 早期版本告知：这是早期版本；X Studio 与生成物是可执行程序；我们没有数字证书，Windows 可能提示未知发布者，请勿关闭安全防护。本轮不重打标签：仍 X v0.1.1 Beta / 语法代 X-0.1.3 / 兼容代 M-0.1.1 / IR xcf-ir/0.2。

## 做了什么

1. 新增自有 `xlang/backends/native_asm.py`、`xlang/backends/native.py: NativeBackend`：消费原自有前端/语义产生的类型化 IR，直接编码 x86-64 机器码并组装 PE32+，包含自有栈帧/调用/递归、检查整数与字符串运行时、Win32 输出/错误/消息框集成。
2. 默认 CLI 与 X Studio 的选择改为 `native-x64`；显式 cpp 后端保留诊断，不再承担默认 X 编译。默认构建不生成 C++ 文本、不启动 g++/GCC/CPython 等外部编译器或解释器，产物不嵌入 CPython。
3. 真实范围：`int/str/boolean`、变量、控制流、`printif`、求和/值返回/递归 `dif`、字符串转换/输出、原生 `uibox` 等当前子集。未接通 `loint` 全局/浮点族等在 native 抛出 `XNAT9001` 并拒绝生产物，不静默回退。编译器种子和 GUI 仍借 CPython/Tk；C/Python 文件的原生兼容编译尚未开始，不称完整 X、全部换血、完全脱离 Python 工具或自举完成。

## 真实运行

| 对象 | 命令/条件 | 实际结果 |
|---|---|---|
| 原生专项 | `python -B -X utf8 -m unittest tests.test_native_backend -v` | 7/7 通过；含递归 fib(10)=55、向零截断、溢出、uibox WM_CLOSE→exit0、默认 native、cpp 对照 |
| 全量回归 | `python -B -X utf8 -m unittest discover -s tests -v` | `Ran 339 tests in 103.844s / OK (skipped=1)`，338通过/1既有符号链接权限skip/0失败；日志 94,606 B，SHA-256 `4e1e04c00cc849d8a3be7093ce1f42c7ab0814837965ec5bcf074bd44240c70d` |
| hello | 原生 CLI build/run | exit0：`你好，Aster！` / `X v0.1.1 已就绪。` / `1 + 2 + 3 + 4 = 10`；PE 3,584 B，SHA-256 `b1ccf1140c529b35d21dd0404437e6e1bfcfdcc5d65b720228fc5716c3f7f000` |
| flow | 原生 CLI build/run | exit0：`X v0.1.1 · even=6, odd=4` / `add=11` / `precedence=7`；PE 5,632 B，SHA-256 `da369849d37b55824e272edd0051e244f59dc06ecb801eded9e21a469c687c4d` |
| sum | 原生 CLI build/run | exit0：`sum(1, 2, 3, 4) = 10` / `sum(4294967294, 2, -1) = 4294967295`；PE 4,608 B，SHA-256 `179cb7604b73fb9165cd3e1c8349e0d49990855e499ea36f679503846ebd5a60` |
| overflow | 原生 CLI build/run | 退出4；溢出前 stdout/上限行保留，stderr `runtime error XRT01: int overflow in + (…)` 提示 loint；PE 4,096 B，SHA-256 `f276720fc5896fb52e9d8a269b15d74f31fa71e521e612306785e2668be5906f` |
| x_v013_initial_stdlib.x | 默认 native build | exit2、`XNAT9001: 原生后端首片暂不支持 全局变量 l（类型 loint）；X Studio 不会偷偷调用其他语言代替`；未生成 exe，诚实拒绝不冒充成功 |
| uibox | 自研 native PE + PrintWindow + WM_CLOSE | 真实286×211对话框，标题`X v0.1.1 · 你的第一个 X 窗口`、正文正确；关闭 exit0 |
| 冻结便携 GUI | PATH仅系统目录、去PYTHONHOME/PYTHONPATH，`.tmp/native-dist/XStudio/XStudio.exe --auto-run --sample flow --file …` | 实际工作台显示默认 native 成功，`未调用 g++、GCC 或 Python 宿主编译 X`，退出0；输出正确，截图见下 |
| 随包 Python 兼容 | 最终重建前同一 onedir 冻结包 Python 模式 | json/sqlite3/ctypes.wintypes 输出 `stdlib-ok 42 7`，JSON正常，退出0；修复 docstring 后重建主要以原生专项/冻结X流程再验，不重跑全部旧矩阵 |

示例矩阵文件 `.tmp/native-final-examples/matrix.json` SHA-256 `11714b3ad31394428d847aa7fbe1efc20731edf56599bb92b407b4afbc57b8bc`。专项初始新测日志 `.tmp/native-new-tests.log` SHA-256 `0f806e60328a19d55976dd5870b94c9a0e665da783da0977af4212236c514ce2`。历史截图 `.tmp/native-source-studio-xflow.png` 源码运行时真实成功；最终隔离截图用于归档资产。

## 最终交付物（重新打包，旧ZIP作废）

- 目录：`D:\office\X\dist\XStudio-v0.1.1-beta-Windows-x64\`，1750 文件、45,599,807 B；README保留早期/可执行/无证书告知。`SHA256SUMS.txt` 为UTF-8，1749条逐项重新计算，坏0；`_internal\.tmp\xstudio-builds` 的验收临时编译缓存已清出交付包。首次 ASCII 清单破坏中文路径已纠正，不以坏清单交付。
- ZIP：`D:\office\X\dist\XStudio-v0.1.1-beta-Windows-x64.zip`，19,257,454 B，SHA-256 `eba56fb5c80191386cb84b5f6870634ed646893f02eedaffe46f06894d17f9bb`；`testzip()` None；只读复验清单与CRC。生成物不入 Git；既有宣传片照留不重做。
- EXE：`…\XStudio.exe` 2,605,140 B，SHA-256 `b3b6a1452d615c3811d97b45923c2af80edc5f512d9d37e7a711349845d625be`。最终重建后隔离实跑并exit0；正式发布后若再改文档/回执使Git SHA更新，以回执提交/容器哈希与本证据为准，不改二进制。
- 归档截图：`assets/X-v0.1.1-M-0.1.1原生x64后端-XStudio隔离实跑-2026-12-21.png`（SHA-256 `3c035158bb4a2e3f32ab697ddcc41e3e395e5ce5b0e107f19851c6056ee0aa68`）；`assets/X-v0.1.1-M-0.1.1原生x64后端-uibox真实对话框-2026-12-21.png`（SHA-256 `66cb288f741006eacfeac414fee30760f696af771f824f750f4ba3272ce5dfca`）。

## 存储与借用边界

写入仅 `D:\office\X`（源码/测试/文档/证据/生成物/.tmp）；未改 AsterAI/系统/全局工具链，无下载、无新包、无付费云调用、无后台常驻。重建后即刻快照 D free 184,469,565,440 B、X used 775,149,410 B；文档收尾后的最终 `tools\xdisk.py --json`（`.tmp\native-final-disk.json`，2026-12-21T20:57:32+08）为 D free **184,469,553,152 B**、X used **775,153,814 B**、headroom **77,095,370,752 B**，floor_ok/baseline_ok=true、over_baseline=false；最终值同步至证据JSON与账本。Aster 本轮授权 ¥5；无独立可信 bili 起止差分，不虚报实际花费/余额，最终报告以用户侧为准。

借用声明：自有=前端/语义/IR/原生后端/机器码运行时辅助；借用=Python 种子与 PyInstaller 构建、Tk 工作台、随包 CPython 3.14.2 及其标准库（Python 兼容模式）、C 模式的本机 GCC；OS边界=Windows PE 加载器/kernel32/user32。旧 cpp 后端及旧质量包为历史/显式对照。未完成原生 C/Python 编译兼容、更大数值/库覆盖、编译器自举；不称 G4/完整自有库/完全原生工具链。

## 发布回执

- 实现/证据/文档提交：`1d9c4053b82d7241e215c1e42a566ad2763bed41`（2026-12-21 21:04:31 +08），已推 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 的 `main`；`ls-remote` 两端 main 同 SHA。旧标签 `v0.1.0-beta^{}`=`bffa87cccad367939f233cbca9ddc54b4ac45766`、`v0.1.1-beta^{}`=`b8616d8…` 未变，不新打标签。
- 首次默认 SSH 主机密钥校验失败；后只用仓内既有 `.tmp/git-ssh-wrapper.cmd`（指定既有密钥/known_hosts，保持校验）重试，两端成功。未改全局 git/系统配置。最终包为上述不变哈希，生成物不入 Git；回执文档另以docs提交同步两端。
