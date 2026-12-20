# X v0.1.1 Beta · M-0.1.1 质量加固、便携包与 AsterAI × X Studio 宣传片

- 日期：2026-12-20（夜间收尾，Asia/Shanghai）
- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
- 第二署名（代码开发支持）：**DSH Agent**
- 本轮授权：Aster m11543 给 **¥1**，要求“修复绝大多数的已知问题，更新 X Studio”，并制作 **≤1分30秒**、简洁易懂的 AsterAI × X Studio 宣传片。
- 状态：代码修复、回归、重打包、冻结环境探针、宣传片编码/审阅与文档收尾。**仍是早期版本，不重打标签。**
- 相关决定：[ADR-0032](../decisions/0032-M-0.1.1质量加固与AsterAI-XStudio早期预览宣传片.md)、[分镜文案](../promo/分镜文案-2026-12-20.md)、[ADR-0031](0031-M-0.1.1自携CPython运行时与三语言便携工作台.md)。

## 1. 范围内实际修复（有回归证据，不称“零缺陷”）

| 范围 | 问题与修复 | 验证 |
|---|---|---|
| 编译器/静态语义 | 普通局部变量统一到函数/程序作用域，消除控制块同名变量与生成存储错位；显式 `float/floats/dabou` 构造保留目标精度；旧求和形 `dif` 附加返回注解不再静默忽略，报 `XV2026`；顶层语句调用稍后定义的函数报 `XV3213`；参数遮蔽函数名报 `XV3301`。 | `tests/test_quality_regressions.py` 13条；旧 `test_xlang`/`test_xlang_dif`/`test_xlang_v013` 回归。 |
| 解析器健壮性 | 超长十进制整数字面量转 `XV3101` 用户诊断，不再泄漏 Python `ValueError`；深嵌套转 `XV2014`，不再泄漏 `RecursionError` traceback。 | 同上 |
| X Studio 编辑体验 | Ctrl+F 查找条打开时继续打字不再自动选首项/移动光标；候选弹窗按当前前缀有效，失焦关闭，过期时 Tab 仅缩进；Tab/Enter 对选区先替换；Python shebang `#!` 受保护；X 单行注释中的撇号不再污染下一行字符串高亮；另存为别的扩展名时即时切换语言/着色/工具链。 | 同上；实际界面与冻结模式截图审阅 |
| 借用 CPython 标准库 | 构建机既有 CPython 3.14.2 的纯 Python 标准库/数据 771 文件 15,599,000 B、非 debug 扩展/伴随 DLL 30 文件 14,543,736 B 进入 `_internal/pylib`；冻结 worker 调整搜索路径并补齐已预导入包的 `__path__`，保持脚本目录/用户模块优先。 | 冻结探针；`tests/test_frozen_host.py` 共10条；真实 X Studio Python 模式跑 `json`/`sqlite3`/`ctypes.wintypes` 输出 `stdlib-ok 42 7`。 |

边界：没有新增语法代；没有实现通用模块/自动链接/统一 ABI。随包 CPython、Tk 和标准库是**借用宿主**的随包副本；没有将其称为 X 自有库、G4 或自举完成。C 仍需本机 GCC，X 原生生成仍需本机 g++/GCC，C++ 兼容承诺未扩大。

## 2. 最终验证与重新打包

- 全量命令：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`（从 `D:\office\X`）。
- 最终日志 `.tmp/quality-final-full.log`：`Ran 324 tests in 89.103s` / `OK (skipped=1)`，即 **323 通过、1 条既有符号链接权限 skip、0 fail/error**；SHA-256 `b079df67eecc572639173ba8b732a2a3919f570276f3552474f23ee1e0e2beaf`。
- 冻结 worker 专项日志 `.tmp/quality-frozen-tests.log`：`Ran 10 tests in 0.160s` / OK，SHA-256 `e293359c7d82c1e5b2886dea729d20dac36c2e0f12009d18533417e9f2e6bc6f`。
- 新增/扩展回归：`tests/test_quality_regressions.py` 13 条；`tests/test_frozen_host.py` 增3条（总10条）。只报告定向套件覆盖；不存在据此声称“所有未知问题为零”。
- 重打包沿用既有 PyInstaller 6.22.3 **onedir**（旧 onefile 静默退出失败留档，不采用）；`tools/package_cpython_stdlib.py` 只复制本机已有 CPython 文件，未下载/安装新包。生成物在 `dist`，不入 Git。

| 交付对象 | 大小 | SHA-256 |
|---|---:|---|
| `dist/XStudio-v0.1.1-beta-Windows-x64/XStudio.exe` | 2,551,560 B | `8cc04128de496f39179d400aa6a964a12f0989982fab64468cbb07e52c610d7d` |
| `dist/XStudio-v0.1.1-beta-Windows-x64/`（1,750 文件） | 45,542,973 B | 包内 `SHA256SUMS.txt` 可复核 |
| `dist/XStudio-v0.1.1-beta-Windows-x64.zip` | 19,153,399 B | `59a8b383a13ae294ec9d0a739bb7e4a71647e2db2f662510663e7fc47c2c5f9d` |

冻结运行探针（PATH仅System32、剥离PYTHONHOME/PYTHONPATH）报告：Python 3.14.2、sqlite 3.50.4、来源 `D:\office\X\dist\XStudio-v0.1.1-beta-Windows-x64\_internal\pylib\sqlite3\__init__.py`、`ctypes.wintypes.DWORD(7).value == 7`、`json.dumps` 输出正常、`host` 为 `XStudio.exe`、本地模块优先。真实界面图：[便携包 Python 模式实跑](assets/X-v0.1.1-M-0.1.1-修复后-便携包Python标准库实跑-2026-12-20.png)。

## 3. 宣传片验收

- 成片：`D:\office\X\dist\AsterAI-x-XStudio-promo-2026-12-20.mp4`，**53,912,648 B**，SHA-256 `3d10d7040c34daa23cd7a7aca63ad4132a61a9129a2721ff375e1cd45f36adc7`。
- `ffmpeg -i` 流探测：容器 `mov,mp4,m4a,3gp,3g2,mj2`，标题 `AsterAI × X Studio · 从一颗火种，到自己的工具`；时长 `00:01:29.32`，总码率约 4,828 kb/s；H.264 High `yuv420p(tv, bt709)`，**1920×1080，30 fps，约4,629 kb/s**；AAC-LC、48,000 Hz 立体声、fltp、192 kb/s。`-c copy -f null` 读到 **2679 视频帧**，解码检查退出0；本机无独立 ffprobe，使用已有的 ffmpeg `N-92722-gf22fcd4483` 探测（不是失败隐瞒）。
- 配乐：原创程序化 pad/bass/bell，无取样/无版权旋律，AAC音轨实测非静音：`n_samples 8,572,928`，平均 **−13.4 dB**，峰值 **−2.4 dB**；原始 PCM `docs/promo/AsterAI-x-XStudio-配乐.wav` 15,752,564 B，SHA-256 `1721777a5d67379e56709b9c1835b821ba0e935d994777b2e427ff15ae44de0b`。
- **无旁白**：SAPI/OneCore/WinRT 路线因本机无默认音频输出设备失败，没有取得可用的合成语音；未采用第三方联网TTS，不假称有配音。全片重要信息均有清晰屏显文字，文案全文留档于分镜文案，可被屏幕阅读器读取。
- 审阅：8场预览逐张检查，修正预览时间轴 bug 以及 X Studio / 三语言页两处文字与截图/卡片可能溢出；最终从编码后 MP4 抽取 03、10、17、25、32、41、53、65、75、86 秒十帧拼接审阅，确认封面、AsterAI、模型数字、记忆试验、X Studio、三语言、诚实片尾均在实际成片中。审阅图 [成片抽帧](assets/AsterAI-x-XStudio-成片抽帧-2026-12-20.jpg)，SHA-256 `df62682525c25690f332e3cf3e579ebbc9a68742d040f0d937092e90e7daf0bf`。海报源图在 `docs/promo/海报-*.png`。
- 内容范围：8场、89.32秒（≤90秒且在1分半内），无真人/用户评价/虚构产品界面；X Studio 使用真实运行截图，AsterAI 使用真实透明 logo 与其文档已记载的早期预览事实。只读参考 AsterAI 的版本/模型/记忆功能，未改其目录或文件；宣传不是性能/生产/AGI/技术验收或代码签名。
- **显著告知在成片片尾与海报中：**早期版本不是完成时；X Studio 是可执行程序；我们没有数字证书，Windows 可能提示未知发布者；请核对官方 SHA-256，不要求关闭安全防护；自举原始时代已宣告但真正自举未完成。片中也标注X Studio仍有借用宿主、统一工作台不等于统一ABI/自动互操作。

## 4. 存储与费用

- 写证据前 `tools/xdisk.py --json`（2026-12-20T21:01:36+08:00）：`ok/floor_ok/baseline_ok=true`，`over_baseline=false`、`experiment=false`，无 reasons/warnings；X used **472,044,897 B**，D free **186,981,117,952 B**（约174.14 GiB），headroom **79,606,935,552 B**。无超基线实验；生成物/中间渲染只在 `D:\office\X\.tmp`、`dist`、`docs`。
- 工具只用本机既有 Python/Pillow/numpy/ffmpeg，未下载新第三方包、未训练、未调用付费 API；未改系统盘/AsterAI。授权额度 **¥1**。收尾实读 `token_report.py`（2026-12-20T21:04:25+08:00，1 USD=6.7¥）：bili X 会话累计 **¥39.521884**、3,763 请求；未保存本轮起始账单读数，因此**不把含之前多轮的全累计差额冒充本轮消耗，也不虚构剩余余额**，实际以用户侧计量为准。最终 JSON 已记录读数并保留 `round_delta_cny=null`。

## 5. 复核命令与结论

- 测试/打包/冻结探针及限制见上；文件哈希可用 `Get-FileHash -Algorithm SHA256` 复核。
- 结论：在现有时间/额度与本地验证范围内，完成一轮**有证据的质量加固**和可交付宣传片；不把有限修复写成完整语言、无缺陷、稳定版、代码签名、自有库或自举完成。

## 6. 提交、推送与回执

- 实现/测试/资产/文档收尾提交：`ee253da5a2c99f81af5125afb2a3669687b196cf`（`feat: harden X Studio and add early preview promo`，28 文件，1,738 insertions / 23 deletions）。该提交的产物在 `dist`，不纳入 Git。
- 两端 `main` 均推至 `ee253da5a2c99f81af5125afb2a3669687b196cf` 并各自 `git ls-remote refs/heads/main` 核验：GitHub `Aster-CN/X-Studio`、Gitee `Aster-home/X-Studio`。旧标签 `v0.1.0-beta`（对象 a960d4ae…、解引用 bffa87cc…）与 `v0.1.1-beta`（对象 c3bea911…、解引用 b8616d83…）两端均未移动；本轮未建新标签。
- 首次直连 Git 自带 ssh 报 `fatal error - couldn't create signal pipe, Win32 error 5`（两次 push exit128，网络未成功）；按本项目既有方式设置 `GIT_SSH` 为只读仓库内 `.tmp\git-ssh-wrapper.cmd`，改用系统原生 OpenSSH 后两次 push exit0。未复制/输出私钥，未改全局 SSH 或系统配置。回执为本文档/JSON的后续 docs 提交；旧标签和代码哈希保持上条。
