# 验收证据：宿主兼容依赖探测与仅编写降级

- 日期：2026-12-20（Asia/Shanghai）
- 第一署名 / 项目发起人：Aster-ded（Aster）
- 开发支持：DSH Agent
- 授权：Aster 本轮最后额度 **¥1.5**；要求检查尚未内置的 C/Python 兼容依赖，本机没有时可编写但不能调试编译。
- 决定：[ADR-0030](../decisions/0030-宿主兼容依赖探测与仅编写降级.md)
- 版本口径：软件仍 `0.1.1-beta`、语言 `X v0.1.1`、语法代 `X-0.1.3`、兼容代 `M-0.1.0`、IR `xcf-ir/0.2`；旧标签不动。

早期版本 · 可执行程序（Windows PE/.exe）· 没有数字证书；继续显著告知，未新增签名或降低安全防护要求。

## 实机检查

`D:\Dev\Python\python.exe -B -X utf8 -m xlang doctor --json`（exit 0）实际输出：

```json
{"ok": true, "borrowed": true, "tools": [{"language": "C", "tool": "GCC", "available": true, "executable": "D:\\Dev\\C-MSYS\\ucrt64\\bin\\gcc.exe", "version": "16.2.0", "detail": ""}, {"language": "Python", "tool": "CPython", "available": true, "executable": "D:\\Dev\\Python\\python.exe", "version": "3.14.2", "detail": ""}]}
```

本机已有 C/Python 借用依赖，不下载、不安装、不新引入第三方包。`gcc` 不在默认 PATH 时按已登记 D 盘路径找到；X 的借用 `g++` 16.2.0 后端继续可用。C++ 兼容性仍未扩大承诺。

## 实现

- `xlang/multilang.py`：`HostDependency`、`check_host_dependency`、`host_dependencies` 实时报告 C/Python；C 探针执行 `gcc --version`，Python 探针验证 CPython ≥ 3.10；缺工具返回数据而非伪装成功。`run_host_action` 在创建临时产物前先验依赖。
- `xlang/__main__.py`：新增只读 `doctor [--json]`；不编译用户代码。就绪 exit 0；任一不可用 exit 3。
- `xlang/gui.py`：欢迎输出列出两项宿主兼容依赖真实状态；缺依赖显示 ROSE“不可用 · 仅可编写”，点运行/编译/调试时重探、拒绝、保留文本与编辑能力、不创建生成目录或不进入 busy；恢复后重探可正常动作。
- C 缺失时：给 `XSTUDIO_GCC` 指向不存在的文件，`doctor` 为 `[MISSING] C: 无法编译/运行；仍可编辑源文件。`，Python 仍 READY，exit 3；真实完成 X `bin\XStudio.exe --auto-run` 退出 0，说明正常路径未被检查破坏。
- Python 边界：当前 X Studio 自身借用 CPython/Tk，整机没有 Python 时它自身也无法启动；本实现防御性报告和拒绝失效 Python，不宣称“没有 Python 仍能启动工作台”，内置运行时留待后续。

## 自动测试

- 新增 `tests/test_host_dependencies.py` 6 项；验证实机报告、缺失 GCC 拒绝且不建目录、失效/旧 Python 拒绝、doctor JSON/人类输出及退出码、X Studio 缺 C 仅编写、文本可编辑保留、不清编辑内容。
- 聚焦：`tests.test_host_dependencies` 6 OK 0.808 s；加 `tests.test_multilang` 合计 20 OK 4.042 s。
- 全量：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests` → **Ran 301 tests in 80.396s / OK (skipped=1)**，300 通过、1 条既有符号链接权限 skip、0 fail/error。日志 `.tmp/deps-full.log`，1,548 B，SHA-256 `57337e05c244f4eab00b8ace1ec530eb326b1f1491e2f8bd3902776dfdbd19c8`。

## 实际界面与证据资产

- 实机两项 READY：`assets/X-v0.1.1-宿主兼容依赖-实机就绪-2026-12-20.png`（1416×939，146,071 B，SHA-256 `14cb8fe4e31c0628e0b53c929ea9a336c801af8748181c5301c74e90f3b22d41`）。欢迎区可见“C 兼容依赖 · ✓ GCC 16.2.0（借用，未内置） / Python 兼容依赖 · ✓ CPython 3.14.2（借用，未内置）”。
- 缺失 GCC 模拟：`assets/X-v0.1.1-宿主兼容依赖-缺失GCC模拟-仅编写-2026-12-20.png`（1416×939，100,685 B，SHA-256 `a1a0fa9a237f2fa721a8ff8f85e1f600f541563a3748ff7c98e4f852912a5d2c`）。这是 mock 缺失状态的真实 Tk 渲染，**不是实机缺 GCC**；显示“仅可编写”、错误输出及仍保留的 C 编辑文本。
- 真启动器 `bin\XStudio.exe --auto-run`：启动器退出 0、UI 退 0，自动运行 sample 成功，截图 `.tmp/deps-launcher-autorun.png`（1416×939，136,964 B，SHA-256 `7d10713b531592c01d606b092403f4136e940bce181dd5ec69a4dbba8c6577ef`）。

## 存储与花费口径

写文档前 `tools\xdisk.py --json`（2026-12-20T15:37:42+08:00）：X used **74,146,812 B**；D free **187,389,444,096 B**；headroom **80,015,261,696 B**。文档落盘后再次实测（2026-12-20T15:39:13+08:00）：X used **74,412,715 B**；D free **187,389,173,760 B**；headroom **80,014,991,360 B**；两次均 `ok/floor_ok/baseline_ok=true`，`over_baseline/experiment=false`，无 reasons/warnings。仅写 `D:\office\X`；无下载、无后台常驻、无付费外部 API。实际 bili 新读数未独立取得，不虚构金额；本轮授权为上一条第一手 ¥1.5。

## 发布回执

实现、回归测试、文档与证据提交 `b56204c4c08dad5d0ad3fe0b17fa9bca4a19fb25`（`feat: detect borrowed host dependencies and degrade to write-only`）已推送 GitHub `origin`（Aster-CN/X-Studio）与 Gitee `gitee`（Aster-home/X-Studio）的 `main`；推送后两端 `git ls-remote refs/heads/main` 均返回同一完整 SHA，与本地 HEAD 一致。既有标签未移动、未创建新标签；不外推为内置 C/Python、独立发布或签名。发布回执仅再提交文档更新。
