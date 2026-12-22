# ADR-0040 · X Studio 原生预览首片：独立 Win32 外壳调用 xseed 0.2.0

- 日期：2026-12-22
- 状态：实验性换血首片；旧 Tk X Studio 保留，不是完整独立化交付
- 第一署名（理论开发者／项目发起人）：Aster-ded（Aster）
- 第二署名（代码开发支持）：DSH Agent
- 前置：[ADR-0038](0038-独立原生xseed编译种子首片.md)、[ADR-0039](0039-xseed-0.2.0有界控制流切片.md)

## 背景

ADR-0039 的 `xseed.exe` 已能独立读有限 X、检查、编码 x86-64、写 PE，
但只是命令行种子；完整 X Studio 仍由 CPython/Tk 启动。Aster 要求推进
“完全独立化 X Studio/X 语言”。本轮先打通一个不经过 Python/Tk 的原生
窗口到独立编译器的垂直切片：让用户能在原生窗口中编辑、保存真实 `.x`
文件、按 F5 调用 `xseed` 编译运行并看到真实输出。**不把旧 Tk Studio
说成已完成换血；同时明确新窗口只是预览子集。**

## 决定

1. 新增 `seed/xstudio_native.c` 与资源 `seed/xstudio_native.rc`。它是
   **构建期用既有 GCC/UCRT 编成的 C 种子界面**，不是 X 自写 GUI，
   也不是 CPython/Tk。构建产物为独立 Windows 原生程序，导入 USER32、
   GDI32、COMdlg32、SHELL32、KERNEL32 及系统 UCRT；不导入 Python/Tk。
2. 运行时外壳用 `CreateProcessW` 调用同目录 `xseed.exe`（或明确
   `XSEED_EXE`），重定向 stdout/stderr 到缓存，不借用其他语言运行时来
   “托管 X 编译”。找不到种子/编译拒绝/无产物时显示失败，**不静默回退
   CPython/Tk、GCC 或其他后端**。
3. 预览窗口提供真实 EDIT 源码缓冲、只读诊断输出、原生按钮和快捷键：
   `F5`、`Ctrl+O`、`Ctrl+S`、`Ctrl+N`、另存为。`F5` 编译运行**当前编辑
   缓冲**而非磁盘旧文；保存按 UTF-8/CRLF。只接受 UTF-8、≤16 MiB 的 `.x`。
   提供 `--open/--output/--report/--auto-run` 供独立子进程验收；窗口标题
   和源码标题均反映真实文件/脏状态。
4. 为命令行可选 `--xiflook<...>`、`##`、真实文件读取提供 LF→CRLF 显示
   规范化；只读输出开启自动换行。自绘深色标题/按钮、嵌入七帧 X 图标
   （资源 ID 1）。
5. 此预览编译语言仍完全由 `xseed 0.2.0` 决定：有界整数、算术、关系
   比较、`true/false` 条件、if/elif/else、X 风 ifs 链、while、缩进和
   printif。没有 dif/函数/递归、字符串变量/拼接、loint/浮点/list/for、
   输入/文件/模块/原生库、C/Python。仍不支持的字会得到真实编译失败。
6. 正式软件仍 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`；
   旧标签、旧 Tk Studio、旧 xseed 发布件不改。新预览包是额外实验交付，
   不称完整 X Studio 已完全独立化、完整语言、G4 或自举完成。

## 归属与边界

- **构建期借用**：GCC/UCRT/Windows SDK 资源编译器/链接器只用于把 C 种子
  界面编成 exe；`xseed.exe` 本身仍是 ADR-0038/0039 的 C 构建期种子。
- **运行期**：预览 exe 不启动 CPython/Tk；xseed 自己编译 X；生成程序仅
  导入 KERNEL32。当前预览 exe 的界面仍是 C+系统 DLL，不是 X 写的 GUI。
- **旧完整工作台**：`xlang/gui.py`/`XStudio.exe`（旧 PyInstaller 完整
  便携包）保留多标签、着色、补全、查找、字典、C/Python 等能力，仍借
  CPython/Tk，不能与这个原生预览混称同一完成度。
- **下一步**：把 xseed 的更多语言能力（函数/递归、字符串变量、数值族、
  原生库）接到原生界面，并逐步替换旧 Tk 工作台/完整兼容 C/Python；
  当前未完成。仍保留早期版本、可执行程序、没有数字证书告知；xseed 未做
  恶意输入安全审计，while 不保证终止。

## 验证摘要

- 新 `tests/test_xstudio_native.py` 4 条真实 Win32/GUI 回归通过：PE 导入表、
  隔离 PATH 无 Python/Tk 下编译运行、编辑/保存/运行当前缓冲、拒绝源无
  产物/不回退。打包最终 exe 在隔离环境打开自己的 `examples/seed-flow.x`
  并由同目录 `xseed.exe` 成功编译运行：输出 `6\n9\neven-sum-ok\nodd-small\n`，
  exit0。原生对话框 `uibox` 等 xseed 未支持能力被诚实拒绝；本预览仅
  确认其调用的 xseed 0.2.0 子集。
- 最终全量 `Ran 387 tests in 105.519s / OK (skipped=1)`：386 通过、
  1 条既有 skip、0 失败/错误；日志 `.tmp/native-studio-build/full-suite-final.log`，
  SHA-256 `8b34373659a8159708e6ff734740b40e66a4dc338d3439e576a9c2eee21ec961`。
- 最终预览 exe 70,144 B SHA-256 `f828cd0eb58734967d128d58685a691cf6744b8c6b31e626b205eb0ca1d728b0`；
  包内 xseed 71,399 B SHA-256 `9651f3e4e146110f0f0278d6baa6eaf1274a0c15200d3fd42aa4615c056616bc`；
  ZIP 75,626 B SHA-256 `c46ee2e371014db0fc4ba9f187c1f2dde9b7f86f1ee5f43314d2f743105e578b`。
- 打包版截图 `docs/evidence/assets/xstudio-native-preview-0.2.0-2026-12-22.png`
  为真实 `PrintWindow` 捕获（由最终包 exe 打开包内示例）；不拿屏幕
  截图避开环境浮层，也不把完整旧 Studio 截图冒充预览。

## 失败与更正留档

- 初版窗口标题早于路径更新、EDIT 的 LF-only 文本连成一段、PrintWindow
  受 150% DPI 影响把逻辑窗画在物理画布一角并留黑，均留中间图并修正
  验证流程（先复制路径再 settext、CRLF 显示规范化、按逻辑窗裁剪）。
- 自定义 W32 资源 `.res` 扩展被链接器误判，改资源 `.o`/`-O coff` 后正常。
- 跨进程 `WM_SETTEXT` 不触发 EN_CHANGE，测试改用 `EM_SETSEL/EM_REPLACESEL`
  模拟真实用户编辑；不是放宽 dirty/保存/当前缓冲验收。
- 打包时外部示例路径在运行环境出现短暂不可访问；重建交付目录、保留
  ZIP 内容哈希并重测最终包从自己的示例成功打开，保留失败记录不夸称
  “从未出错”。（实际最终运行已通过。）
- 重新干净 `-s` 构建，PE 导入表/大小/Hash 以上述最终产物为准；中间未
  strip exe、旧截图哈希只作过程记录。

## 证据

- [本轮证据 MD](../evidence/XStudio原生预览首片-2026-12-22.md)
- [本轮证据 JSON](../evidence/XStudio原生预览首片-2026-12-22.json)
- [xseed 说明](../../seed/README.md)
