# ADR-0018 · X Studio 桌面图标、快捷方式与窗口标识

- 状态：已实施（2026-12-19；最终发布归属由 [ADR-0019](0019-自举原始时代与发布告知.md) 接管）
- 第一署名：Aster-ded（Aster）
- 代码开发支持：DSH Agent

## 背景与授权

Aster 对 Beta 界面验收后指示：

> “很好，在C盘注册图标，拉一个快捷方式到桌面，git那边等待指令”

这是 Aster 对本次图标安装的明确授权：仅允许把 X Studio 的用户级图标和桌面快捷方式写到 C 盘指定位置。授权不扩展到 AsterAI、系统目录、全局工具链或注册表；也不授权 Git 提交、移动标签或推送。

## 决定

1. **图标由项目自有生成脚本制作。** `tools/make_xstudio_icon.py` 以 X Studio 的青绿色品牌区为基准，绘制透明圆角方块、青绿渐变底和圆头白色 X，输出 `assets/xstudio.ico` 与 256 px PNG 预览。ICO 含 16/24/32/48/64/128/256 七帧；小尺寸使用较粗的 X 保持可辨认。生成脚本使用本机已有 Pillow 仅作线下资产绘制与编码，运行时不导入 Pillow；未安装新包。
2. **按用户范围安装，不改系统。** 图标复制到 `C:\Users\22685\AppData\Local\XStudio\XStudio.ico`；桌面放置 `C:\Users\22685\Desktop\X Studio.lnk`，目标为本仓库的原生启动器 `D:\office\X\bin\XStudio.exe`，工作目录 `D:\office\X`，图标位置为上述 `.ico,0`。这里“注册图标”指将资产装到用户 Windows Shell 可见位置并由 `.lnk` 的 IconLocation 引用；没有写注册表或系统全局图标缓存。
3. **运行中的窗口使用同一品牌。** `xlang/gui.py` 在 Tk 根窗口创建时以 `iconbitmap(default=...)` 设置 `assets/xstudio.ico`；缺资产或平台不支持时捕获 `tk.TclError` 并继续，不阻塞编译器 UI。`default` 同时覆盖之后创建的 X Studio 字典 Toplevel。该改动不改变语言表面、版本号、IR、编译器语义或输出。
4. **Git 当时等待指令（后续已解除）。** 本 ADR 记录时 `HEAD` 保持 `96628f6`，资产、脚本、测试和 GUI 图标增强仅留工作区，未提交、未打新标签、未连接或推送任何远端。随后 Aster 确认 GitHub/Gitee 两端就绪并授权正式推送、要求增加早期/可执行/无数字证书告知并宣告“自举原始时代”；最终发布归属、远端与回执按 [ADR-0019](0019-自举原始时代与发布告知.md) 执行，本 ADR 保留当时决定原貌。

## 后果与边界

- 快捷方式有效依赖 `D:\office\X` 位于给定路径；若仓库搬家，需要同步更新快捷方式目标，图标是 C 盘独立副本。
- 这是用户级开发机展示与启动入口，不是安装器、卸载器、代码签名或 Windows 应用商店打包；未保证其他账户或其他机器拥有相同文件。
- WPS/AsterAI 等无关应用、Aster 原始 Word、D:\AsterAI* 与 AsterAI 仓库均未触碰。

## 验收

- `tests.test_xstudio_icon` 3 条检查 ICO 目录、七个尺寸/32 位 RGBA、PNG 预览；`tests.test_xstudio` 实 Tk 用例检查窗口图标已应用。全量 241 条中 240 通过、1 条既有 skip。
- Shell `SHGetFileInfo` 取出的桌面快捷方式 32 px 图标确认为青绿方块白 X（附快捷方式小箭头）；实际 `os.startfile` 从 `.lnk` 启动，主窗口可见，PrintWindow 主窗及标题栏放大图、Tk 字典窗口图均显示 X 标识，关闭后 UI exit 0。
- 详见 `docs/evidence/XStudio-桌面图标与快捷方式-2026-12-19.md/.json`。
